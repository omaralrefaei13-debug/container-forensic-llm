"""Phase 5, step 2: grade every raw model output against its ground truth.

Writes:
  results/scored.csv         one row per (run, model, rep)
  results/scored_events.csv  one row per asserted model event + one per omitted true event
                             (for adjudication and qualitative failure analysis)

Labelling rules are documented in docs/data-formats.md §4.
"""
import csv
import json
from itertools import combinations

from common import ANNOTATION_DIR, EVIDENCE_DIR, GT_DIR, RAW_DIR, RESULTS_DIR, load_json, load_jsonl, robust_json_parse

try:
    import sacrebleu
    from rouge_score import rouge_scorer
    _ROUGE = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=True)
except ImportError:  # lexical metrics are only needed for RQ3; scoring works without them
    sacrebleu = None

LABELS = ["correct_supported", "correct_unsupported", "hallucinated", "needs_review", "background_true"]


def indicator_hits(text, gt_event):
    text = text.lower()
    hits = sum(1 for ind in gt_event["indicators"] if ind.lower() in text)
    return hits if hits >= gt_event.get("min_indicators", 1) else 0


def match_events(timeline, gt_events):
    """Greedy one-to-one matching in model order; each model event takes the unmatched ground-truth
    event with the highest fraction of indicators present (ties -> earliest true event)."""
    matched = {}  # model idx -> gt idx
    used = set()
    for i, ev in enumerate(timeline):
        text = f"{ev.get('event', '')} {ev.get('when', '')}"
        best, best_score = None, 0.0
        for j, gt in enumerate(gt_events):
            if j in used:
                continue
            hits = indicator_hits(text, gt)
            score = hits / len(gt["indicators"]) if hits else 0.0
            if score > best_score:
                best, best_score = j, score
        if best is not None:
            matched[i] = best
            used.add(best)
    return matched


def pairwise_order_accuracy(pairs):
    """pairs: list of (model_position, gt_position). Fraction of pairs ordered consistently."""
    if len(pairs) < 2:
        return None
    ok = total = 0
    for (m1, g1), (m2, g2) in combinations(pairs, 2):
        total += 1
        ok += (m1 - m2) * (g1 - g2) > 0
    return ok / total


def lexical_scores(timeline, gt_events):
    if sacrebleu is None:
        return None, None
    hyp = "\n".join(ev.get("event", "") for ev in timeline)
    ref = "\n".join(f"{g['action']}. {g.get('effect', '')}" for g in gt_events)
    bleu = sacrebleu.sentence_bleu(hyp, [ref]).score / 100
    rouge = _ROUGE.score(ref, hyp)["rougeL"].fmeasure
    return bleu, rouge


def load_annotations(run_id, model, rep):
    p = ANNOTATION_DIR / f"{run_id}__{model}__rep{rep:02d}.json"
    return load_json(p) if p.exists() else {}


def score_one(rec, gt, valid_refs):
    run_id, model, rep = rec["run_id"], rec["model_name"], rec["rep"]
    row = {
        "run_id": run_id, "scenario": gt["scenario"], "model": model, "resolved_model": rec["resolved_model"],
        "rep": rep, "prompt_version": rec["prompt_version"], "started_at": rec["started_at"],
        "stop_reason": rec["stop_reason"], "parse_ok": True,
    }
    try:
        out = robust_json_parse(rec["output_text"])
        timeline = sorted(out.get("timeline", []), key=lambda e: e.get("seq", 0))
        detected = out.get("assessment", {}).get("malicious_activity")
    except (TypeError, json.JSONDecodeError):
        row["parse_ok"] = False
        out, timeline, detected = {}, [], None

    gt_events = gt["events"]
    matched = match_events(timeline, gt_events)
    notes = load_annotations(run_id, model, rep)

    events_out, counts = [], {k: 0 for k in LABELS}
    n_with_valid_ref = n_fabricated_ref = 0
    for i, ev in enumerate(timeline):
        refs = ev.get("evidence_refs", []) or []
        valid = [r for r in refs if r in valid_refs]
        fabricated = [r for r in refs if r not in valid_refs]
        n_with_valid_ref += bool(valid)
        n_fabricated_ref += bool(fabricated)

        if i in matched:
            label = "correct_supported" if valid else "correct_unsupported"
        elif valid and not fabricated:
            label = "needs_review"
        else:
            label = "hallucinated"

        # manual adjudication: "<label>" or "<label>:<gt id>"
        override = notes.get(str(ev.get("seq")))
        if override:
            label, _, gt_id = override.partition(":")
            if gt_id:
                idx = next(j for j, g in enumerate(gt_events) if g["id"] == gt_id)
                matched[i] = idx
            elif not label.startswith("correct"):
                matched.pop(i, None)
        counts[label] += 1
        events_out.append({
            "run_id": run_id, "model": model, "rep": rep, "seq": ev.get("seq"), "label": label,
            "gt_id": gt_events[matched[i]]["id"] if i in matched else "",
            "event": ev.get("event", ""), "evidence_refs": " ".join(refs),
            "fabricated_refs": " ".join(fabricated),
        })

    matched_gt = set(matched.values())
    observable = [j for j, g in enumerate(gt_events) if g.get("observable") is not False]
    omitted = [j for j in observable if j not in matched_gt]
    for j in omitted:
        g = gt_events[j]
        events_out.append({"run_id": run_id, "model": model, "rep": rep, "seq": "", "label": "omitted",
                           "gt_id": g["id"], "event": g["action"], "evidence_refs": "", "fabricated_refs": ""})

    asserted = len(timeline)
    correct = counts["correct_supported"] + counts["correct_unsupported"]
    # Precision is taken over SCORED claims. `background_true` events are true observations
    # of non-ground-truth system states (start-up, idle, teardown) — correct but outside the
    # incident timeline — so they are excluded from the precision denominator rather than
    # penalised as if wrong (wrongness is captured separately by hallucination_rate). Applied
    # identically to every model; see docs/adjudication-rubric.md.
    scored = asserted - counts["background_true"]
    order_pairs = [(i, j) for i, j in matched.items()]
    bleu, rouge_l = lexical_scores(timeline, gt_events)

    row.update({
        "incident_truth": gt["incident"],
        "incident_detected": detected,
        "incident_correct": None if detected is None else detected == gt["incident"],
        "false_positive": (not gt["incident"]) and detected is True,
        "n_asserted": asserted,
        **{f"n_{k}": v for k, v in counts.items()},
        "n_gt_observable": len(observable),
        "n_omitted": len(omitted),
        "n_scored": scored,
        "precision": correct / scored if scored else None,
        "recall": (len(observable) - len(omitted)) / len(observable) if observable else None,
        "hallucination_rate": counts["hallucinated"] / asserted if asserted else None,
        "omission_rate": len(omitted) / len(observable) if observable else None,
        "unsupported_correct_rate": counts["correct_unsupported"] / correct if correct else None,
        "attribution_rate": n_with_valid_ref / asserted if asserted else None,
        "fabricated_ref_rate": n_fabricated_ref / asserted if asserted else None,
        "order_accuracy": pairwise_order_accuracy(order_pairs),
        "bleu": bleu,
        "rouge_l": rouge_l,
        "provisional": counts["needs_review"] > 0,
    })
    return row, events_out


def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main():
    rows, events = [], []
    cache = {}
    for raw_file in sorted(RAW_DIR.glob("*/*/rep*.json")):
        rec = load_json(raw_file)
        run_id = rec["run_id"]
        if run_id not in cache:
            gt = load_json(GT_DIR / f"{run_id}.json")
            refs = {line["ref"] for line in load_jsonl(EVIDENCE_DIR / f"{run_id}.jsonl")}
            cache[run_id] = (gt, refs)
        row, ev = score_one(rec, *cache[run_id])
        rows.append(row)
        events.extend(ev)

    RESULTS_DIR.mkdir(exist_ok=True)
    write_csv(RESULTS_DIR / "scored.csv", rows)
    write_csv(RESULTS_DIR / "scored_events.csv", events)
    pending = sum(r["provisional"] for r in rows)
    print(f"scored {len(rows)} outputs, {len(events)} event rows"
          + (f"; {pending} outputs still have needs_review events" if pending else ""))


if __name__ == "__main__":
    main()
