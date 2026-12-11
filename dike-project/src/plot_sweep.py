"""Figure: equity shift of each planner against how hard the safety standard binds, Netherlands and Loire.
Run from dike-project after sweep_standard.py (both countries): ../venv/bin/python src/plot_sweep.py
Writes results/fig_standard_sweep.png"""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
here = os.path.dirname(os.path.abspath(__file__)); res = os.path.join(here, "..", "results")
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
fig, axs = plt.subplots(1, 3, figsize=(15, 4.3), sharey=True)
for ax, (c, title, actual) in zip(axs, (("nl", "21 Dutch rings (each ring's standard × factor)", "x1"),
                                        ("fr", "4 Loire vals (uniform standard 1/T)", "none"),
                                        ("coast", "6 French coastal sites (uniform standard 1/T)", "none"))):
    path = os.path.join(res, "france_coast", "sweep.csv") if c == "coast" else os.path.join(res, f"sweep_standard_{c}.csv")
    rows = list(csv.DictReader(open(path)))
    for planner, color, marker in (("risk-neutral", "#257de0", "o"), ("risk-averse", "#f47230", "s")):
        sel = [r for r in rows if r["planner"] == planner]
        x = [float(r["binding_rn_pct"]) for r in sel]; y = [float(r["equity change below average (%)"]) for r in sel]
        ax.plot(x, y, color=color, lw=2, marker=marker, ms=6, label=planner.capitalize(), zorder=3)
        for r, xi, yi in zip(sel, x, y):
            if planner == "risk-neutral" and r["standard"] in (actual, "1/1250", "1/2000", "1/5000", "x2", "x0.5", "x4"):
                ax.annotate(r["standard"] + (" (actual)" if r["standard"] == actual else ""), (xi, yi), xytext=(4, -12),
                            textcoords="offset points", fontsize=8, color="#555555")
    ax.set_title(title, fontsize=10); ax.grid(color="#e5e5e5", lw=0.6, zorder=0)
    ax.set_xlabel("How hard the standard binds:\nrisk-neutral investment above its no-standard plan (%)")
axs[0].set_ylabel("Investment shift to below-average income\nrings/vals, ε = 1.2 and income gaps × 5 (%)")
axs[0].legend(frameon=False)
fig.suptitle("Risk aversion strengthens the equity shift only once the standard binds", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(res, "fig_standard_sweep.png"), dpi=200)
