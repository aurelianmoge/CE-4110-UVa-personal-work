"""Bar chart of the equity effect under uncertainty: change in DP-benchmark investment
(vs e=0) for below- and above-average income rings, by planner, with and without standards.
Run from dike-project after summarize_uncertainty.py: ../venv/bin/python src/plot_equity_summary.py
Writes results/21rings/fig_equity_by_income.png"""
import csv, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

here = os.path.dirname(os.path.abspath(__file__))
base = os.path.join(here, "..", "results", "21rings")
rows = [r for r in csv.DictReader(open(os.path.join(base, "uncertainty_benchmarks_by_kind.csv"))) if r["dimension"] == "income"]
value = {(r["standards"], r["planner"], r["group"], c): float(r[f"change {c} (%)"])
         for r in rows for c in ("e=1.2", "e=1.2, gap x5")}

groups = (("below average", "Below-average income rings (18)", "#257de0"),
          ("above average", "Above-average income rings (3)", "#f47230"))
planners = ("risk-neutral", "risk-averse")
standards = ("with standards", "without standards")
cases = (("e=1.2", "Real incomes (ε = 1.2)"), ("e=1.2, gap x5", "Income gaps × 5 (stylized)"))

plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#9c9c9c", "axes.labelcolor": "#333333",
                     "xtick.color": "#555555", "ytick.color": "#555555"})
fig, axes = plt.subplots(2, 2, figsize=(9, 6.5), sharey=True)
lim = max(abs(v) for v in value.values()) * 1.25
x, width = np.arange(len(planners)), 0.36
for i, (case, case_label) in enumerate(cases):
    for j, std in enumerate(standards):
        ax = axes[i, j]
        for k, (g, label, color) in enumerate(groups):
            v = [value[(std, p, g, case)] for p in planners]
            pos = x + (k - 0.5) * (width + 0.02)
            ax.bar(pos, v, width, color=color, label=label, zorder=2)
            for xp, val in zip(pos, v):
                ax.annotate(f"{val:+.1f}%", (xp, val), xytext=(0, 3 if val >= 0 else -3), textcoords="offset points",
                            ha="center", va="bottom" if val >= 0 else "top", fontsize=9, color="#333333")
        ax.axhline(0, color="#555555", linewidth=0.8, zorder=3)
        ax.grid(axis="y", color="#e5e5e5", linewidth=0.6, zorder=0)
        ax.set_xticks(x, [p.capitalize() for p in planners])
        ax.set_ylim(-lim, lim)
        for s in ("top", "right"): ax.spines[s].set_visible(False)
        ax.set_title(f"{case_label}, {std}", fontsize=10, color="#333333")
        if j == 0: ax.set_ylabel("Change in investment vs ε = 0 (%)")
axes[0, 0].legend(frameon=False, loc="upper left", fontsize=9)
fig.suptitle("Change in dike investment by ring income group\n"
             "(DP benchmark plans over 500 states of the world)", fontsize=11)
fig.tight_layout()
out = os.path.join(base, "fig_equity_by_income.png")
fig.savefig(out, dpi=200)
print(out)
