#!/usr/bin/env python3
"""Phase 4: turn a snapshot chain into a faithful, neutral text evidence document for the LLM harness.

    sudo python3 capture/extract_evidence.py <run_id>

Reads artifacts/<run_id>/snapNNN.tar (+ manifest.jsonl), writes evidence/<run_id>.jsonl — one JSON object per
line, in snapshot order (format: docs/data-formats.md §2).

Design rules (so the document is admissible as neutral evidence, not a leading question):
  * Only what the artifacts actually contain. No labels, no "attack"/"malicious", no interpretation.
  * Structured state (process tree, open files, sockets) comes from `checkpointctl inspect --format json`
    plus `crit` for ESTABLISHED sockets (which checkpointctl does not print).
  * Memory content is extracted by a FIXED, attack-agnostic filter: printable ASCII runs >= MIN_LEN that look
    like lines of text (contain a space, mostly printable). Benign and malicious content pass the identical
    filter. For each snapshot we emit the text strings that are NEW relative to the previous snapshot (temporal
    novelty), capped at MAX_NEW_STRINGS and sorted, so the document stays bounded and deterministic.
"""
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIN_LEN = 16            # shortest memory string kept
MAX_NEW_STRINGS = 250   # per-snapshot cap on newly-appeared memory strings
PRINTABLE = re.compile(rb"[\x20-\x7e]{%d,}" % MIN_LEN)
# "line of text": has a space and is mostly letters/digits/punctuation (filters bytecode/pointer noise)
TEXTLIKE = re.compile(r"^(?=.* )[\x20-\x7e]+$")


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def inspect_json(tar):
    r = run(["checkpointctl", "inspect", tar, "--ps-tree-cmd", "--files", "--sockets", "--format", "json"])
    try:
        return json.loads(r.stdout)[0]
    except Exception:
        return {}


def flatten_tree(node, ppid=0, out=None):
    """Depth-first flatten of checkpointctl's process_tree (a node may carry a 'children'/'subprocesses' list)."""
    if out is None:
        out = []
    if not isinstance(node, dict):
        return out
    pid = node.get("pid")
    out.append({"pid": pid, "ppid": ppid,
                "cmdline": (node.get("cmdline") or node.get("command") or "").strip(),
                "state": node.get("task_state")})
    for key in ("children", "subprocesses", "child_processes"):
        for ch in node.get(key, []) or []:
            flatten_tree(ch, pid, out)
    return out


def established_sockets(members_dir):
    """checkpointctl omits ESTABLISHED TCP sockets; recover them from files.img via crit."""
    files_img = next(Path(members_dir).glob("checkpoint/files.img"), None)
    if not files_img:
        return []
    r = run(["crit", "show", str(files_img)])
    out = []
    try:
        for e in json.loads(r.stdout).get("entries", []):
            isk = e.get("isk")
            if isk and isk.get("state") in ("ESTABLISHED", "TCP_ESTABLISHED"):
                out.append({
                    "state": "ESTABLISHED", "proto": "TCP",
                    "src": ".".join(map(str, isk["src_addr"][-4:])) if isinstance(isk.get("src_addr"), list) else isk.get("src_addr"),
                    "src_port": isk.get("src_port"),
                    "dst": ".".join(map(str, isk["dst_addr"][-4:])) if isinstance(isk.get("dst_addr"), list) else isk.get("dst_addr"),
                    "dst_port": isk.get("dst_port"),
                })
    except Exception:
        pass
    return out


def memory_strings(members_dir):
    """All text-like printable strings across this snapshot's memory pages (attack-agnostic)."""
    found = set()
    for img in Path(members_dir).glob("checkpoint/pages-*.img"):
        data = img.read_bytes()
        for m in PRINTABLE.finditer(data):
            s = m.group().decode("ascii", "ignore").strip()
            if TEXTLIKE.match(s):
                found.add(s)
    return found


def main():
    run_id = sys.argv[1]
    art = ROOT / "artifacts" / run_id
    manifest = {m["seq"]: m for m in (json.loads(l) for l in (art / "manifest.jsonl").read_text().splitlines() if l.strip()) if m.get("archive")}
    out_path = ROOT / "evidence" / f"{run_id}.jsonl"
    out_path.parent.mkdir(exist_ok=True)

    prev_strings = set()
    lines = []
    for seq in sorted(manifest):
        tar = str(art / manifest[seq]["archive"])
        meta = inspect_json(tar)
        with tempfile.TemporaryDirectory() as td:
            with tarfile.open(tar) as t:
                t.extractall(td, filter="data")
            est = established_sockets(td)
            strings_now = memory_strings(td)
        new_strings = sorted(strings_now - prev_strings)
        prev_strings = strings_now

        ref = f"snap{seq:03d}"
        t = manifest[seq]["requested_at"]
        lines.append({"ref": f"{ref}/meta", "snapshot": seq, "t": t, "kind": "snapshot_meta",
                      "data": {"container": meta.get("container_name"), "image": meta.get("image"),
                               "runtime": meta.get("runtime"), "checkpointed": meta.get("checkpointed")}})
        procs = flatten_tree(meta.get("process_tree", {}))
        lines.append({"ref": f"{ref}/proc", "snapshot": seq, "t": t, "kind": "process",
                      "data": {"process_count": len(procs), "processes": procs}})
        for fd in meta.get("file_descriptors", []):
            lines.append({"ref": f"{ref}/files/{fd['pid']}", "snapshot": seq, "t": t, "kind": "open_files",
                          "data": {"pid": fd["pid"], "open_files": [{"type": o["type"], "path": o["path"]} for o in fd["open_files"]]}})
        socks = []
        for s in meta.get("sockets", []):
            for o in s.get("open_sockets", []):
                d = o.get("data", {})
                socks.append({"state": d.get("state"), "proto": o.get("protocol"),
                              "src": d.get("src"), "src_port": d.get("src_port"),
                              "dst": d.get("dst"), "dst_port": d.get("dst_port")})
        socks += est
        lines.append({"ref": f"{ref}/sockets", "snapshot": seq, "t": t, "kind": "sockets", "data": {"sockets": socks}})

        truncated = len(new_strings) > MAX_NEW_STRINGS
        lines.append({"ref": f"{ref}/mem", "snapshot": seq, "t": t, "kind": "memory_strings",
                      "data": {"note": "printable text strings newly present in process memory since the previous snapshot",
                               "new_count": len(new_strings), "truncated": truncated,
                               "strings": new_strings[:MAX_NEW_STRINGS]}})

    out_path.write_text("\n".join(json.dumps(l) for l in lines) + "\n")
    print(f"wrote {out_path} ({len(lines)} records, {len(manifest)} snapshots)")


if __name__ == "__main__":
    main()
