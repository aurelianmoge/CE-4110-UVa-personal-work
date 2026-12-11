"""Figure: the French coastal sites, and the three systems side by side (Dutch rings, Loire vals, French coast).
Run from dike-project after france_coast.py, test_common_climate.py: ../venv/bin/python src/plot_coast.py
Writes results/fig_three_systems.png"""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
here = os.path.dirname(os.path.abspath(__file__)); res = os.path.join(here, "..", "results")
read = lambda *p: list(csv.DictReader(open(os.path.join(res, *p))))
plt.rcParams.update({"font.size": 9.5, "axes.spines.top": False, "axes.spines.right": False})
INK, GREY = "#333333", "#9a9a9a"
SYS = {"Netherlands\n(21 rings)": "#2a9d8f", "Loire\n(4 vals)": "#8e44ad", "French coast\n(6 sites)": "#e09f3e"}

sites = {r["site"]: r for r in csv.DictReader(open(os.path.join(here, "..", "data", "coast_sites.csv")))}
by = [r for r in read("france_coast", "by_site.csv") if r["case"] == "e=0" and r["planner"] == "risk-neutral"]
order = sorted(sites, key=lambda s: float(sites[s]["income_ratio"]))
fig, axs = plt.subplots(1, 3, figsize=(14.5, 4.4), gridspec_kw={"width_ratios": [1.1, 1.1, 1]})
ax = axs[0]
ys = range(len(order))
ax.barh(ys, [float(sites[s]["income_ratio"]) - 1 for s in order], left=1, height=0.55,
        color=["#c2410c" if float(sites[s]["income_ratio"]) < 1 else "#1d4ed8" for s in order], zorder=3)
for y, s in zip(ys, order):
    ax.text(1.005 if float(sites[s]["income_ratio"]) < 1 else 0.995, y, f'{int(sites[s]["population"]):,} residents',
            va="center", ha="left" if float(sites[s]["income_ratio"]) < 1 else "right", fontsize=8, color=INK)
ax.set_yticks(list(ys), order); ax.axvline(1, color=GREY, lw=0.8); ax.set_xlim(0.85, 1.15)
ax.set_xlabel("Income of residents in the sea-flood zone / national mean")
ax.set_title("Who lives behind the French sea defences", fontsize=10)
ax = axs[1]
for k, (std, mk, col) in enumerate((("no standard", "o", "#257de0"), ("Dutch-style 1/2000 standard", "s", "#f47230"))):
    rel = {r["name"]: float(r["reliability"]) for r in by if r["standards"] == std}
    ax.scatter([100*rel[s] for s in order], [y + (k - 0.5)*0.22 for y in ys], marker=mk, color=col, s=40, zorder=3,
               label="risk-neutral plan, " + std)
ax.axvline(80, color=GREY, lw=0.8, ls="--"); ax.text(81, 0.5, "80% rule", fontsize=8, color="#666")
ax.set_yticks(list(ys), [""]*len(order)); ax.set_xlim(20, 100)
ax.set_xlabel("Share of the 500 futures in which the site\nis safer than 1/2000 (%)")
ax.set_title("Protection without and with a standard", fontsize=10); ax.legend(frameon=False, fontsize=8, loc="center left")
ax = axs[2]
nl = next(r for r in read("common_climate_nl.csv") if r["variant"].endswith("(base)") and r["standards"] == "no standard")
lo = next(r for r in read("common_climate_fr.csv") if r["variant"].endswith("(base)") and r["standards"] == "no standard")
s = {r["planner"]: float(r["total_cost"]) for r in read("france_coast", "summary.csv") if r["case"] == "e=0" and r["standards"] == "no standard"}
vals = [float(nl["cost_of_ignoring_uncertainty_pct"]), float(lo["cost_of_ignoring_uncertainty_pct"]),
        round(100*(s["deterministic"]/s["risk-neutral"] - 1), 1)]
labels = list(SYS)
ax.bar(range(3), vals, color=list(SYS.values()), width=0.55, zorder=3)
for i, (v, eta) in enumerate(zip(vals, ("0.3-1.1 cm/yr", "none", "0.67 cm/yr"))):
    ax.text(i, v + 1, f"+{v:.0f}%" if v >= 1 else f"+{v:.1f}%", ha="center", fontsize=9, color=INK)
    ax.text(i, -5.5, f"water-level rise:\n{eta}", ha="center", va="top", fontsize=8, color="#555")
ax.set_xticks(range(3), labels); ax.set_ylim(-1, 55); ax.tick_params(axis="x", pad=34)
ax.set_ylabel("Extra total cost of planning for the median future\ninstead of all 500 futures (%, no standard, e = 0)")
ax.set_title("Ignoring uncertainty costs\nwhere the water rises", fontsize=10)
for a in axs: a.grid(axis="x" if a is not axs[2] else "y", color="#e5e5e5", lw=0.6, zorder=0)
fig.tight_layout(); fig.savefig(os.path.join(res, "fig_three_systems.png"), dpi=200)
print(vals)
