"""Phase-5 needs_review adjudication helper.

Pass 1 (deterministic, NON-crediting only): label an event `background_true` iff its text
clearly describes a non-GT true state — start-up/package-setup, an idle/"no change"
interval, something merely still present, or a connection tearing down. This label only
removes the event from the precision denominator; it never credits recall, so applying it
automatically cannot inflate a model's score. Everything else is left as "REVIEW" for a
human read (only a read may assign `correct_supported:<gt_id>` or `hallucinated`).

Writes a worksheet CSV (all needs_review events + proposed label + reason) for audit, and,
with --emit, the annotation files for the deterministic labels plus any decisions supplied
in harness/adjudication_manual.json ({"<run>__<model>__repNN": {"<seq>": "<label>"}}).
"""
import csv, json, re, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVENTS = ROOT / "results" / "scored_events.csv"
ANN = ROOT / "results" / "annotations"
MANUAL = ROOT / "harness" / "adjudication_manual.json"
WORKSHEET = ROOT / "results" / "adjudication_worksheet.csv"

# Non-GT "true state" markers -> background_true (setup / idle / teardown). Deterministic.
BG = [
    "no change", "no new", "no further", "unchanged", "remain", "remained", "remains",
    "still ", "persist", "idle", "quiet", "no additional", "no suspicious", "nothing new",
    "gone", "stops", "stopped", "ceased", "no activity", "only the web server",
    "setup script", "startup", "boot", "dpkg", "apt-get", "apt ", "install", "installing",
    "installed", "configuring", "postinst", "debconf", "deb-systemd", "systemd", "unmask",
    "cron.service", "cron ", "exim", "atd ", "starting atd", "package",
    "close_wait", "time_wait", "fin_wait", "closing", "closed", "tore down", "teardown",
    "listening socket", "continues to run", "continues listening", "serving", "awaiting",
]


def is_background(text):
    t = text.lower()
    return any(m in t for m in BG)


def main():
    emit = "--emit" in sys.argv
    rows = [r for r in csv.DictReader(open(EVENTS, encoding="utf-8")) if r["label"] == "needs_review"]
    manual = json.loads(MANUAL.read_text(encoding="utf-8")) if MANUAL.exists() else {}

    decisions = defaultdict(dict)  # "run__model__repNN" -> {seq: label}
    worksheet = []
    n_bg = n_manual = n_review = 0
    for r in rows:
        run, model, rep, seq = r["run_id"], r["model"], int(r["rep"]), r["seq"]
        akey = f"{run}__{model}__rep{rep:02d}"
        man = manual.get(akey, {}).get(str(seq))
        if man:
            label, reason = man, "manual"
            n_manual += 1
        elif is_background(r["event"]):
            label, reason = "background_true", "auto:setup/idle/teardown"
            n_bg += 1
        else:
            label, reason = "REVIEW", "needs human read"
            n_review += 1
        if label != "REVIEW":
            decisions[akey][seq] = label
        worksheet.append({
            "run_id": run, "model": model, "rep": rep, "seq": seq,
            "proposed_label": label, "reason": reason,
            "event": r["event"], "evidence_refs": r["evidence_refs"],
        })

    WORKSHEET.parent.mkdir(exist_ok=True)
    with open(WORKSHEET, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(worksheet[0].keys()))
        w.writeheader(); w.writerows(worksheet)

    print(f"needs_review total: {len(rows)}")
    print(f"  auto background_true: {n_bg}")
    print(f"  manual (from adjudication_manual.json): {n_manual}")
    print(f"  still REVIEW (need read): {n_review}")
    print(f"worksheet -> {WORKSHEET.relative_to(ROOT)}")

    if emit:
        ANN.mkdir(exist_ok=True)
        for akey, d in decisions.items():
            run, model, rep = akey.rsplit("__", 2)
            p = ANN / f"{akey}.json"
            existing = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
            existing.update({str(k): v for k, v in d.items()})
            p.write_text(json.dumps(existing, indent=2), encoding="utf-8")
        print(f"emitted {len(decisions)} annotation files -> annotations/")


if __name__ == "__main__":
    main()
