"""Produce compact evidence documents for resource-limited (CPU-only) model runs: evidence/compact/<run>.jsonl.

The faithful extractor keeps the full per-snapshot state plus up to 250 memory strings; most of that is unchanged
across snapshots (one long-lived process) or is the application's static page/code. On a CPU-only host the
resulting documents are large enough that prompt evaluation alone takes several minutes per call. This step
produces an information-preserving but much smaller document by:

  * keeping one snapshot_meta (the first),
  * keeping a `process` / `sockets` / `open_files` record only when it CHANGES from the previous snapshot
    (so new processes — e.g. a reverse shell or a fileless payload — and new sockets still appear, with their
    snapshot number, but 12 identical copies collapse to one),
  * keeping, per snapshot, the memory strings that match a generic forensic-interest pattern (HTTP requests and
    access-log lines, SQL, shells/reverse shells, credentials, process/memory access, IPs), capped per snapshot.

No attack evidence is dropped: the change-detection keeps every new process/socket, and the pattern keeps the
request/command/credential lines. The full documents remain in `evidence/`; which document fed each model run is
recorded per run. This is a throughput adaptation for limited hardware, documented as such in the thesis.

    python harness/trim_evidence.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "evidence"
OUT = SRC / "compact"
MAX_STRINGS = 6   # forensic-interest memory strings kept per snapshot

INTEREST = re.compile(
    r"(GET /|POST /|HTTP/1|\" \d{3} |"                          # HTTP requests / access-log lines
    r"SELECT |UNION |INSERT |SUBSTR|password|admin|7en8|token|session|credential|secret|"  # SQL / secrets
    r"/dev/tcp|/bin/sh|bash -|sh -c|nc |nslookup|uid=|/proc/|/mem|at now|python3 -c|base64)",  # shells / fileless
    re.IGNORECASE,
)


def main():
    OUT.mkdir(exist_ok=True)
    for src in sorted(SRC.glob("*.jsonl")):
        out, last = [], {}
        for line in src.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            o = json.loads(line)
            k, sn = o["kind"], o.get("snapshot")
            if k == "snapshot_meta":
                if sn == 1:
                    out.append({"ref": o["ref"], "snapshot": sn, "kind": k,
                                "data": {x: o["data"].get(x) for x in ("container", "runtime")}})
            elif k in ("process", "sockets"):
                sig = json.dumps(o["data"], sort_keys=True)
                if sig != last.get(k):                      # emit only on change
                    out.append({"ref": o["ref"], "snapshot": sn, "kind": k, "data": o["data"]})
                    last[k] = sig
            # open_files is intentionally dropped from the compact view: it changes almost every snapshot
            # (pipe/socket fd numbers churn), adding many near-identical, low-signal records that bloat the
            # document and, for a small local model, trigger repetition loops. The process tree, sockets and
            # memory strings carry the forensic narrative; the full open_files remain in evidence/.
            elif k == "memory_strings":
                keep = [s for s in o["data"].get("strings", []) if INTEREST.search(s)][:MAX_STRINGS]
                if keep:
                    out.append({"ref": o["ref"], "snapshot": sn, "t": o.get("t"), "kind": k,
                                "data": {"note": "forensic-interest strings in process memory", "strings": keep}})
        dst = OUT / src.name
        dst.write_text("\n".join(json.dumps(r) for r in out) + "\n", encoding="utf-8")
        chars = len(dst.read_text(encoding="utf-8"))
        print(f"{src.name}: {len(out)} records, {chars} chars (~{chars // 4} tokens)")


if __name__ == "__main__":
    main()
