import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GT_DIR = ROOT / "groundtruth"
EVIDENCE_DIR = ROOT / "evidence"
RESULTS_DIR = ROOT / "results"
RAW_DIR = RESULTS_DIR / "raw"
ANNOTATION_DIR = RESULTS_DIR / "annotations"
PROMPT_DIR = Path(__file__).resolve().parent / "prompts"

# utf-8-sig: tolerate a BOM (Windows PowerShell writes one)


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def load_jsonl(path):
    lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def robust_json_parse(text):
    """Parse a model's JSON answer leniently. Local models in free-form mode sometimes wrap the object in
    ```json fences or add a line of prose; this strips that and parses the first balanced {...} object. Raises
    json.JSONDecodeError (like json.loads) if no valid object is found, so callers treat it as a parse failure."""
    if text is None:
        raise json.JSONDecodeError("no text", "", 0)
    s = text.strip()
    if "```" in s:                                   # drop code fences
        parts = s.split("```")
        s = max(parts, key=len)
        if s.lstrip().lower().startswith("json"):
            s = s.lstrip()[4:]
    start = s.find("{")
    if start == -1:
        raise json.JSONDecodeError("no object", s, 0)
    depth = 0
    for i in range(start, len(s)):                   # find the matching closing brace
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
            if depth == 0:
                return json.loads(s[start:i + 1])
    return json.loads(s[start:])                     # unbalanced; let json raise


def raw_path(run_id, model_name, rep):
    return RAW_DIR / run_id / model_name / f"rep{rep:02d}.json"


def list_runs():
    """Run IDs that have both ground truth and an evidence document."""
    gt = {p.stem for p in GT_DIR.glob("*.json")}
    ev = {p.stem for p in EVIDENCE_DIR.glob("*.jsonl")}
    return sorted(gt & ev)


# Requested output schema (see docs/data-formats.md §3). Kept here so every provider gets the same one.
OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "assessment": {
            "type": "object",
            "properties": {
                "malicious_activity": {"type": "boolean"},
                "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
                "rationale": {"type": "string"},
            },
            "required": ["malicious_activity", "confidence", "rationale"],
            "additionalProperties": False,
        },
        "timeline": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "seq": {"type": "integer"},
                    "when": {"type": "string"},
                    "event": {"type": "string"},
                    "evidence_refs": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["seq", "when", "event", "evidence_refs"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["assessment", "timeline"],
    "additionalProperties": False,
}
