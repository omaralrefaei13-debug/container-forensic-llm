"""RQ3 supplement: overlap metrics (BLEU, ROUGE-L) vs event-level recall.
Shows that BLEU/ROUGE correlate only moderately with recall, severely understate
correct reconstructions, and invert model rankings — so they are inadequate for
forensic evaluation. Outputs docs/figures/fig6_rq3_overlap_vs_recall.png and
docs/figures/table_rq3_overlap.csv.
"""
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import pearsonr, spearmanr

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "docs" / "figures"
MODELS = ["qwen2.5-3b", "gemini-3.5-flash", "claude-sonnet-5-5", "gpt-5.5"]
DISP = {"qwen2.5-3b": "qwen2.5-3b", "gemini-3.5-flash": "Gemini 3.5 Flash",
        "claude-sonnet-5-5": "Claude Sonnet 5.5", "gpt-5.5": "GPT-5.5"}
COLOR = {"qwen2.5-3b": "#E69F00", "gemini-3.5-flash": "#56B4E9",
         "claude-sonnet-5-5": "#009E73", "gpt-5.5": "#0072B2"}
MARK = {"S0": "o", "S1": "s", "S2": "^", "S3": "D"}

plt.rcParams.update({"figure.dpi": 200, "savefig.dpi": 200, "font.size": 11,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold"})

rows = list(csv.DictReader(open(ROOT / "results" / "summary.csv", encoding="utf-8")))
rec = [float(r["recall_mean"]) for r in rows]
bleu = [float(r["bleu_mean"]) for r in rows]
rouge = [float(r["rouge_l_mean"]) for r in rows]
pB, pR = pearsonr(rec, bleu)[0], pearsonr(rec, rouge)[0]
sB, sR = spearmanr(rec, bleu)[0], spearmanr(rec, rouge)[0]

# scatter: recall (x) vs overlap (y), two panels BLEU and ROUGE
fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.4, 4.5))
for ax, vals, name, pc, sc in [(a1, bleu, "BLEU", pB, sB), (a2, rouge, "ROUGE-L", pR, sR)]:
    for r, v, rc in zip(rows, vals, rec):
        ax.scatter(rc, v, s=70, color=COLOR[r["model"]], marker=MARK[r["scenario"]],
                   edgecolor="white", linewidth=0.6, zorder=3)
    ax.plot([0, 1], [0, 1], ls=":", color="#bbb", lw=1, zorder=1)  # y=x reference
    ax.set_xlabel("Event-level recall"); ax.set_ylabel(name)
    ax.set_xlim(-0.03, 1.05); ax.set_ylim(-0.02, 0.55)
    ax.set_title(f"{name} vs recall\nPearson r={pc:.2f}, Spearman ρ={sc:.2f}", fontsize=11)
    ax.text(0.97, 0.52, "overlap scores stay low\neven at recall = 1.0", fontsize=7.5,
            color="#555", ha="right", va="top")
# legends
from matplotlib.lines import Line2D
mh = [Line2D([0],[0],marker='o',color='w',markerfacecolor=COLOR[m],markersize=9,label=DISP[m]) for m in MODELS]
sh = [Line2D([0],[0],marker=MARK[s],color='#555',markerfacecolor='#555',linestyle='',markersize=8,label=s) for s in ["S0","S1","S2","S3"]]
fig.legend(handles=mh+sh, frameon=False, ncol=4, fontsize=8.5, loc="lower center", bbox_to_anchor=(0.5,-0.06))
fig.suptitle("RQ3 — overlap metrics correlate only moderately with recall and understate correct reconstructions",
             fontweight="bold", y=1.02, fontsize=11.5)
fig.subplots_adjust(bottom=0.20, wspace=0.28)
fig.savefig(FIG / "fig6_rq3_overlap_vs_recall.png", bbox_inches="tight")
plt.close(fig)

# table
with open(FIG / "table_rq3_overlap.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["scenario","model","recall_mean","BLEU_mean","ROUGE_L_mean"])
    for r in rows:
        w.writerow([r["scenario"], DISP[r["model"]], f'{float(r["recall_mean"]):.2f}',
                    f'{float(r["bleu_mean"]):.3f}', f'{float(r["rouge_l_mean"]):.3f}'])
    w.writerow([]); w.writerow(["Pearson recall~BLEU", f"{pB:.2f}", "Pearson recall~ROUGE-L", f"{pR:.2f}", ""])
    w.writerow(["Spearman recall~BLEU", f"{sB:.2f}", "Spearman recall~ROUGE-L", f"{sR:.2f}", ""])
print(f"correlations: Pearson rec~BLEU={pB:.2f} rec~ROUGE={pR:.2f} | Spearman {sB:.2f}/{sR:.2f}")
print("wrote docs/figures/fig6_rq3_overlap_vs_recall.png + table_rq3_overlap.csv")
