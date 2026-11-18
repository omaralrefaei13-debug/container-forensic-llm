"""One function per provider. Each returns the same dict:

    {"text": str, "resolved_model": str, "stop_reason": str, "usage": dict, "raw": dict}

`resolved_model` is what the provider reports it actually ran, which is recorded per run
alongside the configured model name.
"""
import json
import urllib.request
from pathlib import Path

from common import OUTPUT_SCHEMA

MOCK_DIR = Path(__file__).resolve().parent / "mock_outputs"


def call(cfg, system, user, run_id):
    fn = {"anthropic": _anthropic, "openai": _openai, "gemini": _gemini,
          "ollama": _ollama, "mock": _mock}[cfg["provider"]]
    return fn(cfg, system, user, run_id)


def _anthropic(cfg, system, user, run_id):
    import anthropic

    client = anthropic.Anthropic()
    # Current Claude models reject sampling parameters (temperature etc.), so run-to-run variance
    # cannot be removed here; it is measured through repetitions instead. Effort is pinned explicitly.
    # Server-side refusal fallbacks are deliberately NOT enabled: a silent switch to another model
    # would contaminate per-model results. A refusal is recorded as an outcome.
    resp = client.messages.create(
        model=cfg["model"],
        max_tokens=cfg.get("max_tokens", 16000),
        system=system,
        messages=[{"role": "user", "content": user}],
        output_config={
            "effort": cfg.get("effort", "high"),
            "format": {"type": "json_schema", "schema": OUTPUT_SCHEMA},
        },
    )
    text = "".join(b.text for b in resp.content if b.type == "text")
    return {
        "text": text,
        "resolved_model": resp.model,
        "stop_reason": resp.stop_reason,
        "usage": resp.usage.model_dump(),
        "raw": resp.model_dump(),
    }


def _openai(cfg, system, user, run_id):
    from openai import OpenAI

    # base_url lets the same code drive a self-hosted vLLM server (OpenAI-compatible API).
    client = OpenAI(base_url=cfg.get("base_url")) if cfg.get("base_url") else OpenAI()
    resp = client.chat.completions.create(
        model=cfg["model"],
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={
            "type": "json_schema",
            "json_schema": {"name": "forensic_timeline", "schema": OUTPUT_SCHEMA, "strict": True},
        },
        **cfg.get("params", {}),
    )
    choice = resp.choices[0]
    return {
        "text": choice.message.content or "",
        "resolved_model": resp.model,
        "stop_reason": choice.finish_reason,
        "usage": resp.usage.model_dump() if resp.usage else {},
        "raw": resp.model_dump(),
    }


def _gemini(cfg, system, user, run_id):
    # Google Gemini via its OpenAI-compatible endpoint. Same request shape as _openai, but the
    # key comes from GEMINI_API_KEY (the OpenAI SDK would otherwise look for OPENAI_API_KEY) and
    # the base_url points at Google. `strict` json_schema is an OpenAI-only flag, so it is omitted;
    # the structure is still enforced by response_format json_schema + the system prompt, and the
    # harness parses leniently. As with the other providers, no silent refusal fallback.
    import os
    from openai import OpenAI

    client = OpenAI(
        api_key=cfg.get("api_key") or os.environ["GEMINI_API_KEY"],
        base_url=cfg.get("base_url", "https://generativelanguage.googleapis.com/v1beta/openai/"),
    )
    resp = client.chat.completions.create(
        model=cfg["model"],
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={
            "type": "json_schema",
            "json_schema": {"name": "forensic_timeline", "schema": OUTPUT_SCHEMA},
        },
        **cfg.get("params", {}),
    )
    choice = resp.choices[0]
    return {
        "text": choice.message.content or "",
        "resolved_model": resp.model,
        "stop_reason": choice.finish_reason,
        "usage": resp.usage.model_dump() if resp.usage else {},
        "raw": resp.model_dump(),
    }


def _ollama(cfg, system, user, run_id):
    # `format`: "schema" constrains generation to OUTPUT_SCHEMA (guaranteed-valid but, with a nested schema,
    # extremely slow under CPU-only inference — grammar evaluation per token). "json" is lightweight JSON mode
    # (valid JSON, no heavy grammar) and is the default here; "none" is free-form. The exact structure is pinned
    # by the system prompt, and the harness parses leniently. Pick per the model config's "format" field.
    fmt = cfg.get("format", "json")
    body = {
        "model": cfg["model"],
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "stream": False,
        "options": cfg.get("params", {}),
    }
    if fmt == "schema":
        body["format"] = OUTPUT_SCHEMA
    elif fmt == "json":
        body["format"] = "json"
    url = cfg.get("base_url", "http://127.0.0.1:11434").rstrip("/") + "/api/chat"
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=cfg.get("timeout", 1800)) as r:
        raw = json.loads(r.read().decode())
    return {
        "text": raw["message"]["content"],
        "resolved_model": raw.get("model", cfg["model"]),
        "stop_reason": raw.get("done_reason", ""),
        "usage": {"prompt_eval_count": raw.get("prompt_eval_count"), "eval_count": raw.get("eval_count")},
        "raw": raw,
    }


def _mock(cfg, system, user, run_id):
    path = MOCK_DIR / f"{run_id}.json"
    text = path.read_text(encoding="utf-8-sig") if path.exists() else '{"assessment": {}, "timeline": []}'
    return {"text": text, "resolved_model": "mock", "stop_reason": "end_turn", "usage": {}, "raw": {}}
