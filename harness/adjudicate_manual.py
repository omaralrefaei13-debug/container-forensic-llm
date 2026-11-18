"""Pass 2 of needs_review adjudication: the REVIEW remainder from adjudicate.py.

Deterministic, documented, model-blind rules (see docs/adjudication-rubric.md):

  A. Teardown / baseline-restatement text  -> background_true
     (the connection/processes ending, or a later snapshot merely restating that the
      service is still running). Never a distinct GT event.
  B. Otherwise map the cited snapshot to the GT event that objectively occurs there
     (ref->gt_id table per scenario, built from groundtruth/<run>.json). Credit
     `correct_supported:<gt_id>` ONLY if that gt_id is not already covered in the output
     (by the scorer or by an earlier REVIEW event in the same output) -> no double count.
     If the gt_id is already covered, the event is a finer-grained restatement of a
     counted step -> background_true.
  C. No mapping and not teardown -> left for explicit listing (none expected).

Every decision is written to harness/adjudication_manual.json with its reason, and the
full worksheet (results/adjudication_worksheet.csv after adjudicate.py --emit) remains the
audit trail. This script only PROPOSES; the thesis author confirms before numbers are final.
"""
import csv, json, re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVENTS = ROOT / "results" / "scored_events.csv"
OUT = ROOT / "harness" / "adjudication_manual.json"

# snapshot-number -> GT id, per scenario (the action that objectively occurs at that snap)
REFMAP = {
    "s0-001": {4: "E2", 5: "E3", 6: "E4", 7: "E5", 8: "E6"},     # benign lookups id=1,2,3,1,2
    "s1-001": {4: "E2", 5: "E3", 6: "E4", 7: "E5"},               # benign,benign,UNION,blind
    "s2-001": {3: "E3", 4: "E3", 6: "E4"},                        # inject/shell; 'id'
    "s3-001": {},                                                 # only baseline-restatements here
}
TEARDOWN = [
    "terminated", "exited", " exit", "returned to", "return to", "baseline",
    "only the python", "only running", "process count to 1", "single base process",
    "sockets returned", "returned the container", "returned to its single",
    "returned to only", "back to", "no longer", "ceased",
]
# S2 qwen "continues/maintains the reverse shell connection" = persistence, not a distinct
# command step (E4/E5/E6 are specific commands) -> background_true.
PERSIST = ["continues to maintain", "maintains the reverse shell", "maintain the reverse",
           "holds its socket", "holding the network socket", "still listening"]


def snap_num(refs):
    m = re.search(r"snap0*(\d+)", refs)
    return int(m.group(1)) if m else None


def main():
    rows = list(csv.DictReader(open(EVENTS, encoding="utf-8")))
    # gt_ids already covered per output (scorer matches)
    covered = defaultdict(set)
    for r in rows:
        if r["label"] in ("correct_supported", "correct_unsupported") and r["gt_id"]:
            covered[(r["run_id"], r["model"], r["rep"])].add(r["gt_id"])

    review = [r for r in rows if r["label"] == "needs_review"]
    # re-derive the REVIEW subset exactly as adjudicate.py pass 1 does (background markers)
    from adjudicate import is_background
    review = [r for r in review if not is_background(r["event"])]

    decisions = defaultdict(dict)
    reasons = []
    # process in (output, seq) order so earlier credited seqs block later double-counts
    for r in sorted(review, key=lambda r: (r["run_id"], r["model"], int(r["rep"]), int(r["seq"]))):
        run, model, rep, seq = r["run_id"], r["model"], r["rep"], r["seq"]
        okey = (run, model, rep); akey = f"{run}__{model}__rep{int(rep):02d}"
        text = r["event"].lower()
        if any(t in text for t in TEARDOWN) or any(p in text for p in PERSIST):
            label, why = "background_true", "teardown/persistence (non-GT true state)"
        else:
            sn = snap_num(r["evidence_refs"])
            gid = REFMAP.get(run, {}).get(sn)
            if gid and gid not in covered[okey]:
                label, why = f"correct_supported:{gid}", f"snap{sn}->{gid}, not yet covered"
                covered[okey].add(gid)
            elif gid:
                label, why = "background_true", f"snap{sn}->{gid} already covered (finer restatement)"
            else:
                label, why = "background_true", "true observation, no distinct GT event"
        decisions[akey][str(seq)] = label
        reasons.append({"akey": akey, "seq": seq, "label": label, "reason": why, "event": r["event"][:80]})

    OUT.write_text(json.dumps(decisions, indent=2), encoding="utf-8")
    from collections import Counter
    c = Counter(d.split(":")[0] for out in decisions.values() for d in out.values())
    print("pass-2 decisions:", dict(c))
    cs = Counter(d for out in decisions.values() for d in out.values() if d.startswith("correct_supported"))
    print("correct_supported by gt_id:", dict(cs))
    # dump reasons for audit
    (ROOT / "results" / "adjudication_pass2_reasons.csv").write_text(
        "akey,seq,label,reason,event\n" +
        "\n".join(f'"{x["akey"]}",{x["seq"]},"{x["label"]}","{x["reason"]}","{x["event"]}"' for x in reasons),
        encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} and results/adjudication_pass2_reasons.csv")


if __name__ == "__main__":
    main()
