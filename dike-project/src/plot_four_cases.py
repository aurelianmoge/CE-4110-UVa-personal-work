"""Figure: the four named cases (standard yes/no x water rising yes/no) side by side.
Run from dike-project after four_cases.py: ../venv/bin/python src/plot_four_cases.py   Writes results/fig_four_cases.png"""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
here = os.path.dirname(os.path.abspath(__file__)); res = os.path.join(here, "..", "results")
rows = list(csv.DictReader(open(os.path.join(res, "four_cases.csv"))))
plt.rcParams.update({"font.size": 9.5, "axes.spines.top": False, "axes.spines.right": False})
INK = "#333333"
COL = {"A": "#1f7a6f", "B": "#7cc5ba", "C": "#e09f3e", "D": "#8e44ad"}
labels = {"A": "A  Dutch coast\nstandard · sea rising", "B": "B  Dutch rivers\nstandard · slow rise",
          "C": "C  French coast\nno standard · sea rising", "D": "D  Loire\nno standard · no rise"}
keys = [r["case"][0] for r in rows]; ys = list(range(len(rows)))[::-1]
f = lambda r, k: float(r[k])
fig, axs = plt.subplots(1, 4, figsize=(15, 4.6), sharey=True, gridspec_kw={"width_ratios": [1, 1, 1.25, 1.1]})

ax = axs[0]
v = [f(r, "median_return_period_now") for r in rows]
ax.barh(ys, v, color=[COL[k] for k in keys], height=0.55, zorder=3)
for y, x in zip(ys, v): ax.text(x*1.08, y, f"1/{x:.0f}", va="center", fontsize=8.5, color=INK)
ax.set_xscale("log"); ax.set_xlim(30, 5000)
ax.set_title("Flood probability today\n(median return period, years)", fontsize=10)
ax.set_yticks(ys, [labels[k] for k in keys])

ax = axs[1]
v = [f(r, "cost_of_ignoring_uncertainty_pct") for r in rows]
ax.barh(ys, v, color=[COL[k] for k in keys], height=0.55, zorder=3)
for y, x in zip(ys, v): ax.text(x + 1.5, y, f"+{x:.0f}%" if x >= 1 else f"+{x:.1f}%", va="center", fontsize=8.5, color=INK)
ax.set_xlim(0, 100); ax.set_title("Cost of ignoring uncertainty\n(% extra total cost, no standard)", fontsize=10)

ax = axs[2]
for j, (key, alpha, lab) in enumerate((("shift no standard risk-neutral (%)", 1.0, "no standard"),
                                       ("shift with standard risk-neutral (%)", 0.4, "with standard"))):
    v = [f(r, key) for r in rows]
    ax.barh([y + (0.5 - j)*0.34 for y in ys], v, height=0.32, color=[COL[k] for k in keys], alpha=alpha, zorder=3, label=lab)
    for y, x in zip(ys, v): ax.text(max(x, 0) + 0.3, y + (0.5 - j)*0.34, f"{x:+.1f}", va="center", fontsize=8, color=INK)
ax.axvline(0, color="#999", lw=0.8); ax.set_xlim(-1, 18)
ax.set_title("Equity shift to low-income areas, risk-neutral\n(%, ε = 1.2, gaps × 5; dark: no standard, light: with)", fontsize=10)

ax = axs[3]
for j, (key, mk, col, lab) in enumerate((("shift with standard risk-neutral (%)", "o", "#257de0", "risk-neutral"),
                                         ("shift with standard risk-averse (%)", "s", "#f47230", "risk-averse"))):
    ax.scatter([f(r, key) for r in rows], ys, marker=mk, color=col, s=55, zorder=3, label=lab)
for y, r in zip(ys, rows):
    ax.plot([f(r, "shift with standard risk-neutral (%)"), f(r, "shift with standard risk-averse (%)")], [y, y], color="#bbb", lw=1.5, zorder=2)
ax.axvline(0, color="#999", lw=0.8); ax.set_xlim(-1, 8); ax.legend(frameon=False, loc="upper right", fontsize=8.5)
ax.set_title("With a standard: which planner shifts more?\n(equity shift %, gaps × 5)", fontsize=10)
for a in axs: a.grid(axis="x", color="#e5e5e5", lw=0.6, zorder=0)
fig.suptitle("Four cases: what changes with a safety standard, and with rising water", fontsize=12)
fig.tight_layout(); fig.savefig(os.path.join(res, "fig_four_cases.png"), dpi=200)
