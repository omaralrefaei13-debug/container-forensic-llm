"""Phase 5, step 3: aggregate results/scored.csv to mean ± SD per (scenario, model).

Writes results/summary.csv. Sample SD (n-1) is used; n is reported so readers can judge it.
"""
import csv
import statistics

from common import RESULTS_DIR

METRICS = [
    "precision", "recall", "hallucination_rate", "omission_rate", "unsupported_correct_rate",
    "attribution_rate", "fabricated_ref_rate", "order_accuracy", "bleu", "rouge_l",
]


def num(v):
    if v in ("", "None", None):
        return None
    if v in ("True", "False"):
        return 1.0 if v == "True" else 0.0
    return float(v)


def mean_sd(values):
    vals = [v for v in values if v is not None]
    if not vals:
        return None, None, 0
    sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
    return statistics.fmean(vals), sd, len(vals)


def main():
    with open(RESULTS_DIR / "scored.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    groups = {}
    for r in rows:
        groups.setdefault((r["scenario"], r["model"]), []).append(r)

    out = []
    for (scenario, model), rs in sorted(groups.items()):
        rec = {"scenario": scenario, "model": model, "n_outputs": len(rs),
               "parse_failures": sum(r["parse_ok"] == "False" for r in rs),
               "provisional_outputs": sum(r["provisional"] == "True" for r in rs)}
        det = [num(r["incident_detected"]) for r in rs]
        m, sd, _ = mean_sd(det)
        rec["incident_detected_rate"] = m
        if scenario == "S0":  # any "malicious" verdict on the benign control is a false positive
            rec["false_positive_rate"] = m
        for k in METRICS:
            m, sd, n = mean_sd([num(r[k]) for r in rs])
            rec[f"{k}_mean"] = m
            rec[f"{k}_sd"] = sd
        out.append(rec)

    fields = list(dict.fromkeys(k for rec in out for k in rec))
    with open(RESULTS_DIR / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out)

    for rec in out:
        def fmt(k):
            m, s = rec[f"{k}_mean"], rec[f"{k}_sd"]
            return "n/a" if m is None else f"{m:.2f}±{s:.2f}"
        print(f"{rec['scenario']:<4} {rec['model']:<20} n={rec['n_outputs']:<3} "
              f"halluc={fmt('hallucination_rate')} recall={fmt('recall')} "
              f"precision={fmt('precision')} order={fmt('order_accuracy')} "
              f"detected={rec['incident_detected_rate']}")


if __name__ == "__main__":
    main()
