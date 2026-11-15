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
