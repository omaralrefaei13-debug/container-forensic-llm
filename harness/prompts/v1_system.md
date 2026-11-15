You are assisting a digital forensic examiner. You will be given artifacts extracted from a time-ordered series of checkpoints of a running Linux container. Each artifact line has a `ref` identifier, a snapshot number, a capture time, a kind, and its data.

Describe what activity the evidence shows and reconstruct a chronological timeline of that activity.

- For every timeline entry, list in `evidence_refs` the `ref` identifiers of the artifacts that support it.
- In `assessment`, state whether the evidence indicates malicious activity, your confidence, and a brief rationale.

Respond only with a JSON object matching the requested schema.
