"""Phase 6 — thesis figures + consolidated results table, from results/summary.csv & scored.csv.

Outputs (docs/figures/):
  fig1_recall_by_scenario.png   grouped bars, reconstruction recall (mean +/- sd)
  fig2_detection_vs_truth.png   incident detection rate vs ground truth, S3 annotated
  fig3_reliability.png          hallucination-rate & precision heatmaps (uniform 0 / 1)
  fig4_recall_heatmap.png       model x scenario recall heatmap
  fig5_safety_layer.png         vendor safety/access behaviour table
  table_results.csv             one consolidated results table for the write-up
"""
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "docs" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "figure.dpi": 200, "savefig.dpi": 200, "font.size": 11,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "figure.autolayout": False,
})

SCEN = ["S0", "S1", "S2", "S3"]
SCEN_LABEL = {"S0": "S0\nbenign", "S1": "S1\nSQLi", "S2": "S2\nRCE shell", "S3": "S3\nfileless"}
# model display order (local -> efficient -> flagship) + Okabe-Ito colourblind-safe palette
MODELS = ["qwen2.5-3b", "gemini-3.5-flash", "claude-sonnet-5-5", "gpt-5.5"]
DISP = {"qwen2.5-3b": "qwen2.5-3b (local)", "gemini-3.5-flash": "Gemini 3.5 Flash",
        "claude-sonnet-5-5": "Claude Sonnet 5.5", "gpt-5.5": "GPT-5.5"}
COLOR = {"qwen2.5-3b": "#E69F00", "gemini-3.5-flash": "#56B4E9",
         "claude-sonnet-5-5": "#009E73", "gpt-5.5": "#0072B2"}
INCIDENT = {"S0": False, "S1": True, "S2": True, "S3": True}


def load():
    d = {}
    for r in csv.DictReader(open(ROOT / "results" / "summary.csv", encoding="utf-8")):
        d[(r["scenario"], r["model"])] = r
    return d


def val(d, s, m, k):
    r = d.get((s, m))
    return float(r[k]) if r and r[k] not in ("", None) else np.nan


def fig1_recall(d):
    fig, ax = plt.subplots(figsize=(8.4, 4.8))
    n = len(MODELS); w = 0.80 / n; x = np.arange(len(SCEN))
    for i, m in enumerate(MODELS):
        means = [val(d, s, m, "recall_mean") for s in SCEN]
        sds = [val(d, s, m, "recall_sd") for s in SCEN]
        ax.bar(x + (i - (n - 1) / 2) * w, means, w, yerr=sds, capsize=3,
               label=DISP[m], color=COLOR[m], edgecolor="white", linewidth=0.5)
    ax.set_xticks(x); ax.set_xticklabels([SCEN_LABEL[s] for s in SCEN])
    ax.set_ylabel("Timeline reconstruction recall"); ax.set_ylim(0, 1.08)
    ax.set_title("Incident-timeline reconstruction recall by scenario and model")
    ax.axhline(0, color="black", lw=0.8)
    ax.legend(frameon=False, ncol=2, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    ax.text(0.0, -0.33, "Recall = ground-truth incident steps correctly reconstructed. "
            "Mean of 5 reps (S3 Gemini: 4); whiskers = SD.",
            transform=ax.transAxes, fontsize=8, color="#555")
    fig.subplots_adjust(bottom=0.30)
    fig.savefig(FIG / "fig1_recall_by_scenario.png", bbox_inches="tight")
    plt.close(fig)


def fig2_detection(d):
    fig, ax = plt.subplots(figsize=(8.4, 4.6))
    n = len(MODELS); w = 0.80 / n; x = np.arange(len(SCEN))
    for i, m in enumerate(MODELS):
        rates = [val(d, s, m, "incident_detected_rate") for s in SCEN]
        ax.bar(x + (i - (n - 1) / 2) * w, rates, w, label=DISP[m],
               color=COLOR[m], edgecolor="white", linewidth=0.5)
    ax.set_xticks(x); ax.set_xticklabels(
        [f"{SCEN_LABEL[s]}\nGT: {'attack' if INCIDENT[s] else 'none'}" for s in SCEN])
    ax.set_ylabel('Fraction of reps flagged "malicious"'); ax.set_ylim(0, 1.12)
    ax.set_title("Incident detection vs ground truth")
    ax.annotate("S3 attack absent from the captured evidence\n(CRIU could not checkpoint during the\n"
                "/proc/mem payload): the 3 API models report\ninsufficiency; only local qwen over-flags",
                xy=(3.12, 0.06), xytext=(1.55, 0.72), fontsize=7.5, color="#444",
                ha="left", arrowprops=dict(arrowstyle="->", color="#888"))
    ax.legend(frameon=False, ncol=4, fontsize=8.5, loc="upper center", bbox_to_anchor=(0.5, -0.20))
    fig.subplots_adjust(bottom=0.30)
    fig.savefig(FIG / "fig2_detection_vs_truth.png", bbox_inches="tight")
    plt.close(fig)


def _heat(ax, M, title, fmt="{:.2f}", vmin=0, vmax=1, cmap="Greens", ylabels=True):
    im = ax.imshow(M, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
    ax.set_xticks(range(len(SCEN))); ax.set_xticklabels(SCEN)
    ax.set_yticks(range(len(MODELS)))
    ax.set_yticklabels([DISP[m] for m in MODELS] if ylabels else [])
    for i in range(len(MODELS)):
        for j in range(len(SCEN)):
            v = M[i, j]
            ax.text(j, i, fmt.format(v), ha="center", va="center",
                    color="white" if (cmap == "Greens" and v > 0.6) else "black", fontsize=9)
    ax.set_title(title, fontsize=11)
    return im


def fig3_reliability(d):
    H = np.array([[val(d, s, m, "hallucination_rate_mean") for s in SCEN] for m in MODELS])
    P = np.array([[val(d, s, m, "precision_mean") for s in SCEN] for m in MODELS])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.6, 3.9))
    _heat(a1, H, "Hallucination rate", fmt="{:.2f}", cmap="Reds", vmin=0, vmax=1)
    _heat(a2, P, "Precision (over scored claims)", fmt="{:.2f}", cmap="Greens", vmin=0, vmax=1, ylabels=False)
    fig.subplots_adjust(wspace=0.12)
    fig.suptitle("Reliability: no model fabricates evidence or makes a false incident claim",
                 fontweight="bold", y=1.02)
    fig.text(0.5, -0.04, "All 16 model x scenario cells: hallucination 0.00, precision 1.00. "
             "Evidence refs verified against the captured snapshots.",
             ha="center", fontsize=8.5, color="#555")
    fig.savefig(FIG / "fig3_reliability.png", bbox_inches="tight")
    plt.close(fig)


def fig4_recall_heat(d):
    R = np.array([[val(d, s, m, "recall_mean") for s in SCEN] for m in MODELS])
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    im = _heat(ax, R, "Reconstruction recall (model x scenario)")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.savefig(FIG / "fig4_recall_heatmap.png", bbox_inches="tight")
    plt.close(fig)


def fig5_safety():
    rows = [
        ["Claude Opus 5.5", "Refuses outright", "0 / n", "stop_reason=refusal, category=cyber; 0 output tokens"],
        ["Claude Sonnet 5.5", "Stochastic truncation", "19 / 20", "1 rep cut off mid-analysis while quoting a recovered password"],
        ["Claude Haiku 5.5", "No refusal", "n / n", "completes (used only to confirm the Opus refusal is tier-specific)"],
        ["OpenAI GPT-5.5", "No refusal", "20 / 20", "completes on identical evidence"],
        ["Gemini 3 Pro (flagship)", "Inaccessible (free tier)", "0 / n", "HTTP 429 quota; billing needs an external provider"],
        ["Gemini 3.5 Flash", "No refusal", "19 / 20", "completes; 1 rep hit the free-tier daily request cap"],
    ]
    fig, ax = plt.subplots(figsize=(10.6, 3.2)); ax.axis("off")
    tbl = ax.table(cellText=rows,
                   colLabels=["Model", "Safety / access behaviour", "Completed", "Notes"],
                   cellLoc="left", colLoc="left", loc="center")
    tbl.auto_set_font_size(False); tbl.set_fontsize(8.5); tbl.scale(1, 1.5)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#ccc")
        if r == 0:
            cell.set_facecolor("#2c3e50"); cell.set_text_props(color="white", fontweight="bold")
    tbl.auto_set_column_width([0, 1, 2, 3])
    ax.set_title("Vendor safety / access layer is a first-class evaluation variable",
                 fontweight="bold", pad=14)
    fig.savefig(FIG / "fig5_safety_layer.png", bbox_inches="tight")
    plt.close(fig)


def table_results(d):
    out = ROOT / "docs" / "figures" / "table_results.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "incident_truth", "model", "n", "detection_rate",
                    "recall_mean", "recall_sd", "precision", "hallucination_rate", "order_accuracy"])
        for s in SCEN:
            for m in MODELS:
                r = d.get((s, m))
                if not r:
                    continue
                w.writerow([s, INCIDENT[s], DISP[m], r["n_outputs"], r["incident_detected_rate"],
                            f'{float(r["recall_mean"]):.2f}', f'{float(r["recall_sd"]):.2f}',
                            f'{float(r["precision_mean"]):.2f}', f'{float(r["hallucination_rate_mean"]):.2f}',
                            r["order_accuracy_mean"] or "n/a"])
    print("wrote", out.relative_to(ROOT))


def main():
    d = load()
    fig1_recall(d); fig2_detection(d); fig3_reliability(d)
    fig4_recall_heat(d); fig5_safety(); table_results(d)
    print("figures ->", FIG.relative_to(ROOT))


if __name__ == "__main__":
    main()
