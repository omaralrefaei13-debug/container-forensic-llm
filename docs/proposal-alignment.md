# Proposal alignment

Checklist mapping *Proposal Project1 — Omar Alrefaei* to what the repository implements. Keep this ticking.

## Research questions → implementation
| | proposal | implemented in |
|---|---|---|
| RQ1 interpretation accuracy (correct events, correct order) | §4.6 Reconstruction accuracy | `score.py` precision + `order_accuracy`; `metrics.py` |
| RQ2 hallucination + false positives | §4.6 Hallucination rate, False-positive incident rate | `score.py` `hallucination_rate`, `false_positive`; S0 control |
| RQ3 metric adequacy (BLEU/ROUGE vs factual correctness) | §4.6 + §4.7 correlation | `score.py` `bleu`/`rouge_l`; correlation to be computed in `analysis/` (Phase 6) |

## Metrics in the proposal (§4.6) → columns
- Reconstruction accuracy → `precision`, `order_accuracy` ✅
- Hallucination rate → `hallucination_rate` ✅
- Omission rate → `omission_rate` ✅
- False-positive incident rate → `false_positive` (S0) ✅
- **Source attribution rate** → `attribution_rate` ✅ (proposal lists this as a named metric; already implemented)
- BLEU / ROUGE → `bleu`, `rouge_l` ✅

## Method steps (§4.2, §4.5) → status
1. Single-node Kubernetes, checkpointing enabled — ✅ Phase 1
2. Deploy vulnerable web app (DSVW) — ✅ Phase 2
3. Per scenario: attack script + fixed-interval checkpoint loop — `checkpoint_loop.sh` done; scenario scripts = Phase 3 (now)
4. Parse with checkpointctl → plaintext evidence document — Phase 4
5. Neutral prompt → model timeline — ✅ harness `prompts/v1`, `run.py`
6. Score vs ground truth, ≥5 repetitions, report mean ± SD — ✅ `run.py --reps`, `score.py`, `metrics.py`

## Scenario set (§4.3, Table 3) — matches reference paper and our `docs/reference-paper-notes.md`
S1 SQL injection · S2 RCE→reverse shell · S3 fileless persistence (`at` + memory-only payload) · S0 benign control.

## One refinement beyond the proposal (document in thesis Methodology)
Proposal §4.5 step 4 classifies each event as **correct / hallucinated / omitted**. The harness splits "correct"
into `correct_supported` vs `correct_unsupported` (true but not grounded in a cited artifact) and adds
`needs_review` for manual adjudication. This is a strict superset: the three proposal categories are still
produced, and `attribution_rate` (a proposal metric) depends on the finer split. No conflict.

## Ethics / safety (§4.9) — honoured in lab build
Isolated cluster, synthetic workloads, no real credentials, techniques from public research + MITRE ATT&CK.
S3 will be built as a benign in-lab simulation preserving the forensic signature (scheduled task, memory-only
payload, outbound connection to a lab-internal sink), not a real data-exfiltration tool.
