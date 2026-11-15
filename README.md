# container-forensic-llm

MSc Cybersecurity research project (Taif University):
**Evaluating Large Language Models for Interpreting Container Forensic Evidence — Measuring Accuracy and Hallucination in Incident Timeline Reconstruction.**

Defensive digital-forensics research. All scenarios run in an isolated lab against deliberately vulnerable practice applications; no real systems, credentials or data.

## Layout

```
env/          lab setup scripts + versions.lock          (Phase 1)
capture/      periodic checkpoint loop + extraction       (Phases 2, 4)
scenarios/    S0 benign, S1 SQLi, S2 RCE, S3 fileless     (Phase 3)
  lib/        ground-truth recorder used by every scenario
groundtruth/  <run_id>.json — true timeline, never shown to models
evidence/     <run_id>.jsonl — normalised evidence document fed to models
artifacts/    raw checkpoint archives / checkpointctl output (git-ignored)
harness/      LLM evaluation: prompts, providers, run/score/metrics
results/      raw model outputs, scored CSVs, summaries
analysis/     statistics + figures                         (Phase 6)
docs/         data formats and methodology notes
```

## Pipeline (one study pass)

```
python harness/run.py     --models harness/models.json --reps 5   # evidence -> raw model outputs
python harness/score.py                                            # raw outputs + ground truth -> results/scored.csv
python harness/metrics.py                                          # -> results/summary.csv (mean ± SD)
```

`run.py` skips any (run, model, rep) whose raw output already exists, so a pass can be resumed.

## Development data

`groundtruth/mock-*.json` and `evidence/mock-*.jsonl` are **hand-written synthetic fixtures** used only to
develop and test the harness before the lab exists. They are not results and must never be reported as such.
The `mock` model replays canned outputs from `harness/mock_outputs/`.

```
python harness/run.py --models harness/models.json --only-model mock --runs mock-s1-001 mock-s0-001
python harness/score.py && python harness/metrics.py
```

See [docs/data-formats.md](docs/data-formats.md) for every file format and the scoring rules.
