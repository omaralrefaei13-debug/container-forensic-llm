"""Phase 5, step 1: send every evidence document to every enabled model, N repetitions each.

Each call's verbatim output and metadata are written to results/raw/<run_id>/<model>/repNN.json.
Existing outputs are skipped, so an interrupted pass can simply be re-run.
"""
import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import providers
from common import EVIDENCE_DIR, PROMPT_DIR, list_runs, load_json, raw_path


def build_prompt(version, run_id, evidence_dir=None):
    system = (PROMPT_DIR / f"{version}_system.md").read_text(encoding="utf-8")
    template = (PROMPT_DIR / f"{version}_user.md").read_text(encoding="utf-8")
    ev_dir = evidence_dir or EVIDENCE_DIR
    evidence = (ev_dir / f"{run_id}.jsonl").read_text(encoding="utf-8-sig").strip()
    return system, template.replace("{evidence}", evidence)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="harness/models.json")
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--prompt", default="v1")
    ap.add_argument("--runs", nargs="*", help="run IDs (default: every run with ground truth + evidence)")
    ap.add_argument("--only-model", help="run just this model name, even if disabled")
    ap.add_argument("--evidence-dir", help="evidence directory (e.g. evidence/compact for the compacted docs)")
    a = ap.parse_args()
    ev_dir = Path(a.evidence_dir) if a.evidence_dir else None

    models = load_json(a.models)
    if a.only_model:
        models = [m for m in models if m["name"] == a.only_model]
    else:
        models = [m for m in models if m.get("enabled")]
    runs = a.runs or list_runs()
    if not models or not runs:
        sys.exit("nothing to do: no enabled models or no runs")

    failures = 0
    for run_id in runs:
        system, user = build_prompt(a.prompt, run_id, ev_dir)
        prompt_sha = hashlib.sha256((system + "\n" + user).encode()).hexdigest()
        for cfg in models:
            for rep in range(1, a.reps + 1):
                out = raw_path(run_id, cfg["name"], rep)
                if out.exists():
                    continue
                started = datetime.now(timezone.utc)
                t0 = time.monotonic()
                try:
                    res = providers.call(cfg, system, user, run_id)
                    error = None
                except Exception as e:  # recorded, not fatal: one bad call must not kill a study pass
                    res, error = {}, f"{type(e).__name__}: {e}"
                    failures += 1
                record = {
                    "run_id": run_id,
                    "model_name": cfg["name"],
                    "model_config": cfg,
                    "resolved_model": res.get("resolved_model"),
                    "rep": rep,
                    "prompt_version": a.prompt,
                    "prompt_sha256": prompt_sha,
                    "started_at": started.isoformat(),
                    "latency_s": round(time.monotonic() - t0, 3),
                    "stop_reason": res.get("stop_reason"),
                    "usage": res.get("usage"),
                    "error": error,
                    "output_text": res.get("text"),
                    "provider_response": res.get("raw"),
                }
                if error:
                    print(f"[error] {run_id} {cfg['name']} rep{rep}: {error}", file=sys.stderr)
                    continue  # don't persist failed calls, so a re-run retries them
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(json.dumps(record, indent=2, default=str), encoding="utf-8")
                print(f"[ok] {run_id} {cfg['name']} rep{rep} ({record['latency_s']}s)")

    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
