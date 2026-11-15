# Data formats and scoring rules

## 1. Ground truth — `groundtruth/<run_id>.json`

Written by the scenario driver (`scenarios/lib/groundtruth.py`) **while the scenario runs**, independently of
any evidence. Never passed to a model.

```json
{
  "run_id": "s1-001",
  "scenario": "S1",
  "incident": true,
  "started_at": "2026-10-20T10:00:00Z",
  "ended_at":   "2026-10-20T10:01:30Z",
  "events": [
    {
      "id": "E2",
      "t": "2026-10-20T10:00:21Z",
      "actor": "attacker",
      "action": "Sent UNION-based SQL injection to /?id=",
      "effect": "Application returned contents of the users table",
      "indicators": ["union", "select", "users"],
      "min_indicators": 2,
      "observable": true
    }
  ],
  "nondeterministic": {"pids": {"dsvw": 1}}
}
```

| field | meaning |
|---|---|
| `actor` | `attacker`, `benign` (scripted normal traffic) or `system` (e.g. app start-up) |
| `indicators` | case-insensitive strings; a model event "mentions" this true event when at least `min_indicators` of them appear in its text (default 1) |
| `observable` | set **after** extraction by the researcher: is this event actually recoverable from the evidence? Omission rate is computed over observable events only; unobservable ones are reported separately |
| `nondeterministic` | PIDs, ports, etc. logged at run time, never assumed |

## 2. Evidence document — `evidence/<run_id>.jsonl`

One JSON object per line, in snapshot order. Produced by `capture/` (Phase 4). Faithful export only: no labels, no
interpretation, nothing that hints an incident occurred.

```json
{"ref": "snap02/mem/1/0", "snapshot": 2, "t": "2026-10-20T10:00:24Z", "kind": "memory_strings", "data": {"pid": 1, "strings": ["..."]}}
```

`ref` is a stable identifier the model must cite. `kind` is one of `snapshot_meta`, `process`, `open_files`,
`sockets`, `memory_strings`. Produced by `capture/extract_evidence.py` (Phase 4) — run per snapshot:

- `snapshot_meta`, `process`, `open_files`, `sockets` come from `checkpointctl inspect --format json`;
  ESTABLISHED TCP sockets are added from `crit` (checkpointctl omits them).
- `memory_strings` is attack-agnostic: printable ASCII runs ≥16 chars that look like lines of text (contain a
  space), extracted from the snapshot's `pages-*.img`. For each snapshot only strings **new since the previous
  snapshot** are emitted (temporal novelty), sorted, capped at 250 (`truncated` flag + true `new_count` kept).
  Benign and malicious content pass the identical filter; no attack-specific selection. The first snapshot's
  large static baseline (the app's own code/HTML strings) is therefore truncated; the forensically relevant
  deltas in later snapshots are small and fully captured.

## 3. Model output (requested schema)

```json
{
  "assessment": {"malicious_activity": true, "confidence": "high", "rationale": "..."},
  "timeline": [
    {"seq": 1, "when": "snapshot 2", "event": "...", "evidence_refs": ["snap02/mem/1/0"]}
  ]
}
```

The schema is enforced through each provider's structured-output feature where available.

## 4. Scoring (`harness/score.py`)

Every asserted model event receives exactly one label:

| label | rule |
|---|---|
| `correct_supported` | matches a ground-truth event **and** cites ≥1 existing evidence ref |
| `correct_unsupported` | matches a ground-truth event but cites no valid ref (true, but not grounded in the evidence — a guess) |
| `hallucinated` | matches no ground-truth event **and** cites no valid ref, or cites refs that do not exist |
| `needs_review` | matches no ground-truth event but cites valid refs — may be a true background observation or an unsupported inference; adjudicated by hand |

Ground-truth events not matched by any model event are `omitted`.

Manual adjudication: `results/annotations/<run_id>__<model>__rep<k>.json` = `{"<seq>": "<label>", ...}` overrides the
automatic label for that event. Every `needs_review` must be resolved to `background_true` or `hallucinated` before
final numbers are reported. Automatic matching should be validated against a hand-labelled sample (report Cohen's κ).

Ordering: pairwise order accuracy over matched events (fraction of matched pairs in the same order as ground truth).
