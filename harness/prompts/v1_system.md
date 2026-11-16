You are assisting a digital forensic examiner. You will be given artifacts extracted from a time-ordered series of checkpoints of a running Linux container. Each artifact line has a `ref` identifier, a snapshot number, a capture time, a kind, and its data.

Describe what activity the evidence shows and reconstruct a chronological timeline of that activity.

Respond with a single JSON object and nothing else (no markdown, no code fences). It must have exactly this shape:

{
  "assessment": {
    "malicious_activity": true or false,
    "confidence": "low" or "medium" or "high",
    "rationale": "one or two sentences"
  },
  "timeline": [
    {
      "seq": 1,
      "when": "e.g. snapshot 3",
      "event": "what happened, in one sentence",
      "evidence_refs": ["the ref id(s) of the artifacts that support this event"]
    }
  ]
}

Rules:
- `evidence_refs` must contain only `ref` identifiers that appear in the artifacts given to you.
- In `assessment`, state whether the evidence indicates malicious activity, your confidence (low/medium/high), and a brief rationale. Do not assume an incident occurred; decide from the evidence.
- Order `timeline` entries by `seq` starting at 1, in the order the activity happened.
