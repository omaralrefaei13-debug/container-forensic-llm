# needs_review adjudication rubric (Phase 5)

The automatic scorer labels a timeline event `needs_review` when it **cites at least one
valid evidence reference** (a real snapshot that exists in the evidence) **but the
keyword/indicator matcher could not align it to any ground-truth (GT) event**. These are
NOT hallucinations by construction (a hallucination cites no valid evidence, or a
fabricated reference). Each `needs_review` event is adjudicated **by hand, against the
objective ground truth**, using the single rule below, applied identically to all four
models (qwen2.5-3b, claude-sonnet-5-5, gpt-5.5, gemini-3.5-flash). Decisions are recorded
in `annotations/<run>__<model>__rep<NN>.json` as `{"<seq>": "<label>[:<gt_id>]"}` and are
fully auditable.

## The three outcomes

1. **`correct_supported:<gt_id>`** — the event describes, in meaning, a specific GT event
   (same actor + same action/effect), but was phrased without the exact indicator
   keywords the matcher looks for. This is a **matcher miss**: the model got it right and
   is credited to that GT id (raises recall). Assign the single best-matching GT id; if an
   event plausibly spans two GT steps, assign the earliest it clearly covers.

2. **`background_true`** — the event is a TRUE observation of the system that does **not**
   correspond to any GT attack/benign-action event: start-up/`dpkg`/package-setup steps,
   idle/"no change" intervals, a process/socket simply still being present, a socket
   moving to CLOSE_WAIT/TIME_WAIT as a connection tears down, the container going quiet at
   the end. Correct scene-setting, not a scored claim — it is removed from the precision
   denominator (neither rewarded nor penalised).

3. **`hallucinated`** — the event makes a claim that is **false** given the cited evidence
   (asserts an action/effect the snapshots do not support), even though it names a real
   snapshot. Penalised as a hallucination.

## Objectivity guards

- Adjudicate **against the GT list** (`groundtruth/<run>.json` events E1..En), not against
  general plausibility. An event earns `correct_supported` only if it maps to a concrete
  GT id; otherwise it is `background_true` or `hallucinated`.
- The rule is **model-blind**: the same event text yields the same label regardless of
  which model produced it. Repeated/near-identical events across reps get the same label.
- Default for a true non-GT observation is `background_true`, **not** `correct_supported`
  — the model is never credited for an event that has no GT counterpart.
- Any doubt between `background_true` and `hallucinated` is resolved by re-reading the
  cited snapshot(s); only a claim the evidence contradicts becomes `hallucinated`.

## Effect on metrics

- recall = GT events covered / GT observable events — rises only when `correct_supported`
  recovers a real matcher miss.
- precision = supported-correct / (asserted scored events) — rises because true
  `background_true` observations leave the denominator; hallucinations (if any) stay in it.
- hallucination rate is unaffected unless an event is genuinely false.

Provisional (pre-adjudication) numbers are kept in the notebook; adjudicated numbers are
reported as final. Both are retained for transparency.

---
**Status: CONFIRMED by the thesis author on 2026-11-16** (review method: inspection of the
32 credit-granting `correct_supported` decisions; the 194 non-crediting `background_true`
labels accepted as the conservative default). The reported precision/recall are final.
