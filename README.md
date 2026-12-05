# container-forensic-llm

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24723757.svg)](https://doi.org/10.5281/zenodo.24723757)

MSc Cybersecurity research project (Taif University):
**Evaluating Large Language Models for Interpreting Container Forensic Evidence — Measuring Accuracy and Hallucination in Incident Timeline Reconstruction.**

Defensive digital-forensics research. Every scenario runs in an isolated single-node lab
against a deliberately vulnerable practice application (DSVW); no real systems, credentials
or data are involved. The project reproduces and extends the forensic container-checkpointing
work presented at DFRWS USA 2026, adding an LLM evaluation layer that measures how accurately —
and how hallucination-free — large language models reconstruct an incident timeline from the
captured checkpoint evidence.

**Final report:** [`docs/final-report.html`](docs/final-report.html) (English, thesis-ready) ·
[`docs/final-report-ar.html`](docs/final-report-ar.html) (Arabic review copy).
**Full chronological record:** [`docs/lab-notebook.md`](docs/lab-notebook.md).

## Models evaluated

| Model | Provider | Role |
|-------|----------|------|
| `qwen2.5-3b` | local (Ollama) | open-weight baseline |
| `claude-sonnet-5-5` | Anthropic | flagship-class (Claude family) |
| `gpt-5.5` | OpenAI | flagship-class (OpenAI family) |
| `gemini-3.5-flash` | Google (OpenAI-compatible endpoint) | best free-tier-accessible tier |

Four scenarios × five repetitions each (≈ 79 model outputs). API keys are read from the
environment (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`) and are never stored in
the repository.

## Layout

```
env/          lab setup scripts + versions.lock                 (Phase 1)
capture/      periodic checkpoint loop + evidence extraction     (Phases 2, 4)
scenarios/    S0 benign, S1 SQLi, S2 RCE, S3 fileless            (Phase 3)
  lib/        ground-truth recorder used by every scenario
groundtruth/  <run_id>.json — true timeline, never shown to models
evidence/     <run_id>.jsonl — normalised evidence document fed to models
              compact/ — token-reduced variant for CPU-only local inference
artifacts/    raw CRIU checkpoint archives                        (git-ignored, large)
harness/      LLM evaluation harness (see below)
results/      raw model outputs, scored CSVs, summary, adjudication worksheet + annotations
docs/         lab notebook, methodology notes, figures, final report
```

## Harness scripts (`harness/`)

```
run.py              build prompt, call each model, save results/raw/<run>/<model>/repNN.json
providers.py        one function per provider: anthropic, openai, gemini, ollama, mock
common.py           OUTPUT_SCHEMA, lenient JSON parsing, shared paths
prompts/            v1 neutral forensic prompt (system + user)
score.py            raw outputs + ground truth -> results/scored.csv + scored_events.csv
adjudicate.py       pass 1: deterministic non-crediting labels for needs_review events
adjudicate_manual.py pass 2: snapshot-ref -> ground-truth-id with no-double-count guard
metrics.py          -> results/summary.csv (mean ± SD per scenario × model)
figures.py          -> docs/figures/*.png + table_results.csv            (Phase 6)
figure_rq3.py       -> docs/figures/fig6_rq3_overlap_vs_recall.png + table_rq3_overlap.csv
build_report.py     -> docs/final-report.html + final-report-ar.html
trim_evidence.py    evidence/ -> evidence/compact/ (for CPU-only local runs)
```

## Reproducing the study

```bash
pip install -r requirements.txt

# 1. Evaluate (resumable — skips any (run, model, rep) already present)
python harness/run.py --models harness/models.json --reps 5 \
    --runs s0-001 s1-001 s2-001 s3-001

# 2. Score against ground truth
python harness/score.py

# 3. Adjudicate the needs_review events (documented rule, confirmed by the author)
python harness/adjudicate.py --emit
python harness/adjudicate_manual.py
python harness/score.py            # re-score with the annotations

# 4. Metrics, figures, report
python harness/metrics.py
python harness/figures.py
python harness/build_report.py
```

The lab itself (Phases 1–4) is built on an isolated Ubuntu 22.04 VM; see
[`env/`](env/), [`capture/`](capture/), [`scenarios/`](scenarios/) and
[`env/versions.lock`](env/versions.lock) for the pinned toolchain
(CRI-O 1.32.13, Kubernetes v1.32.13, CRIU 4.3, checkpointctl 1.7.0).

## Methodology & adjudication

Scoring definitions, the evidence/ground-truth formats and the needs_review adjudication
rule are documented in [`docs/data-formats.md`](docs/data-formats.md) and
[`docs/adjudication-rubric.md`](docs/adjudication-rubric.md). The prompt template hash and
the per-run rendered-prompt SHA-256 values are in
[`docs/prompt-hashes.md`](docs/prompt-hashes.md). The adjudication was reviewed
and confirmed by the author; every per-event decision is recorded in
[`results/adjudication_worksheet.csv`](results/adjudication_worksheet.csv).

## Development data

`groundtruth/mock-*.json` and `evidence/mock-*.jsonl` are **hand-written synthetic fixtures**
used only to develop and test the harness; they are not results and are never reported as
such. The `mock` provider replays canned outputs from `harness/mock_outputs/`.

## Reproducibility & data availability

See [`docs/DATA-AVAILABILITY.md`](docs/DATA-AVAILABILITY.md). The verbatim model outputs
(`results/raw/`, ≈ 0.8 MB) are included for inspection; the raw CRIU checkpoint archives
(`artifacts/`) are large and archived separately with the thesis data package.

## How to cite

If you use this lab, harness or data, please cite the artifact (see [`CITATION.cff`](CITATION.cff))
and the accompanying paper (under submission to *Forensic Science International: Digital
Investigation*). The repository is archived with a permanent DOI on Zenodo; the DOI and the
public repository URL are recorded in `CITATION.cff` and `.zenodo.json`.

Archived release: **https://doi.org/10.5281/zenodo.24723757**

## License

Code and documentation are released under the MIT License ([`LICENSE`](LICENSE)).
