"""Ground-truth recorder used by every scenario driver.

Called from bash scenario scripts at the moment each action is performed:

    python3 scenarios/lib/groundtruth.py init  --run s1-001 --scenario S1 --incident
    python3 scenarios/lib/groundtruth.py event --run s1-001 --actor attacker \
        --action "Sent UNION-based SQL injection to /?id=" \
        --effect "Application returned users table" \
        --indicators "union,select,users" --min-indicators 2
    python3 scenarios/lib/groundtruth.py note  --run s1-001 --key pids.dsvw --value 1
    python3 scenarios/lib/groundtruth.py finalize --run s1-001

Timestamps are taken here (UTC, wall clock) so they come from the same clock for every event.
Each write is atomic so a crash mid-scenario never leaves a half-written file.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

GT_DIR = Path(__file__).resolve().parents[2] / "groundtruth"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def path_for(run_id):
    return GT_DIR / f"{run_id}.json"


def load(run_id):
    return json.loads(path_for(run_id).read_text(encoding="utf-8"))


def save(doc):
    p = path_for(doc["run_id"])
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    os.replace(tmp, p)


def cmd_init(a):
    GT_DIR.mkdir(exist_ok=True)
    if path_for(a.run).exists():
        sys.exit(f"ground truth for {a.run} already exists; refusing to overwrite")
    save({
        "run_id": a.run,
        "scenario": a.scenario,
        "incident": a.incident,
        "started_at": now(),
        "ended_at": None,
        "events": [],
        "nondeterministic": {},
    })


def cmd_event(a):
    doc = load(a.run)
    doc["events"].append({
        "id": f"E{len(doc['events']) + 1}",
        "t": now(),
        "actor": a.actor,
        "action": a.action,
        "effect": a.effect,
        "indicators": [s.strip() for s in a.indicators.split(",") if s.strip()],
        "min_indicators": a.min_indicators,
        # decided after extraction, by the researcher (see docs/data-formats.md)
        "observable": None,
    })
    save(doc)


def cmd_note(a):
    doc = load(a.run)
    node = doc["nondeterministic"]
    *parents, leaf = a.key.split(".")
    for k in parents:
        node = node.setdefault(k, {})
    node[leaf] = a.value
    save(doc)


def cmd_finalize(a):
    doc = load(a.run)
    doc["ended_at"] = now()
    save(doc)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init")
    p.add_argument("--run", required=True)
    p.add_argument("--scenario", required=True)
    p.add_argument("--incident", action="store_true")
    p.set_defaults(fn=cmd_init)

    p = sub.add_parser("event")
    p.add_argument("--run", required=True)
    p.add_argument("--actor", required=True, choices=["attacker", "benign", "system"])
    p.add_argument("--action", required=True)
    p.add_argument("--effect", default="")
    p.add_argument("--indicators", required=True)
    p.add_argument("--min-indicators", type=int, default=1)
    p.set_defaults(fn=cmd_event)

    p = sub.add_parser("note")
    p.add_argument("--run", required=True)
    p.add_argument("--key", required=True)
    p.add_argument("--value", required=True)
    p.set_defaults(fn=cmd_note)

    p = sub.add_parser("finalize")
    p.add_argument("--run", required=True)
    p.set_defaults(fn=cmd_finalize)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
