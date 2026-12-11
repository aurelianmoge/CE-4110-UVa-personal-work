"""One-page summary of the findings across the three systems (Dutch rings, Loire vals, French coast).
Reads results already computed; no model runs. Run from dike-project: ../venv/bin/python src/plot_summary.py
Writes results/fig_summary.png"""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
here = os.path.dirname(os.path.abspath(__file__)); res = os.path.join(here, "..", "results")
read = lambda *p: list(csv.DictReader(open(os.path.join(res, *p))))
plt.rcParams.update({"font.size": 9.5, "axes.spines.top": False, "axes.spines.right": False})
INK = "#333333"
SYS = {"Netherlands": "#2a9d8f", "Loire": "#8e44ad", "French coast": "#e09f3e"}

# shift of investment to the below-average income group, risk-neutral, e=0 -> e=1.2 (real incomes / gaps x5)
nl = {(r["standards"], r["planner"]): r for r in read("21rings", "uncertainty_benchmarks_by_kind.csv")
      if r["dimension"] == "income" and r["group"] == "below average"}
lo = {(r["standards"], r["planner"]): r for r in read("france", "vals_by_kind.csv") if r["group"] == "below average"}
def coast_shift(case, std, planner="risk-neutral"):
    rows = [r for r in read("france_coast", "by_site.csv") if r["standards"] == std and r["planner"] == planner and r["income"] == "below average"]
    a = sum(float(r["investment"]) for r in rows if r["case"] == "e=0"); b = sum(float(r["investment"]) for r in rows if r["case"] == case)
    return 100*(b/a - 1)
real = [float(nl[("without standards", "risk-neutral")]["change e=1.2 (%)"]),
        float(lo[("no standard (French practice)", "risk-neutral")]["change e=1.2 (%)"]), coast_shift("e=1.2", "no standard")]
gap5 = [float(nl[("without standards", "risk-neutral")]["change e=1.2, gap x5 (%)"]),
        float(lo[("no standard (French practice)", "risk-neutral")]["change e=1.2, gap x5 (%)"]), coast_shift("gap5", "no standard")]
withstd = [float(nl[("with standards", "risk-neutral")]["change e=1.2, gap x5 (%)"]),
           float(lo[("Dutch-style 1/1250 standard", "risk-neutral")]["change e=1.2, gap x5 (%)"]), coast_shift("gap5", "Dutch-style 1/2000 standard")]

fig, axs = plt.subplots(2, 2, figsize=(12.5, 8.6))
names = list(SYS); xs = range(3)
ax = axs[0, 0]
for j, (vals, lab, alpha) in enumerate(((real, "real incomes", 0.45), (gap5, "income gaps × 5", 1.0))):
    ax.bar([x + (j - 0.5)*0.36 for x in xs], vals, 0.34, color=list(SYS.values()), alpha=alpha, zorder=3)
    for x, v in zip(xs, vals): ax.text(x + (j - 0.5)*0.36, v + 0.2, f"+{v:.1f}", ha="center", fontsize=8.5, color=INK)
ax.set_xticks(list(xs), names); ax.set_ylim(0, 13.5)
ax.set_ylabel("Investment shift to below-average\nincome areas (%), risk-neutral, no standard")
ax.set_title("1. Equity weights (ε = 1.2) matter little with real incomes\n(light: real incomes; dark: income gaps × 5)", fontsize=10)

ax = axs[0, 1]
for j, (vals, alpha) in enumerate(((gap5, 1.0), (withstd, 0.45))):
    ax.bar([x + (j - 0.5)*0.36 for x in xs], vals, 0.34, color=list(SYS.values()), alpha=alpha, zorder=3)
    for x, v in zip(xs, vals): ax.text(x + (j - 0.5)*0.36, v + 0.2, f"{v:+.1f}", ha="center", fontsize=8.5, color=INK)
ax.set_xticks(list(xs), ["Netherlands\n(actual standards)", "Loire\n(1/1250)", "French coast\n(1/2000)"]); ax.set_ylim(0, 13.5)
ax.set_ylabel("Investment shift to below-average\nincome areas (%), gaps × 5, risk-neutral")
ax.set_title("2. Safety standards absorb most of the equity effect\n(dark: no standard; light: with standard)", fontsize=10)

ax = axs[1, 0]
for name, path, actual in (("Netherlands", ("sweep_standard_nl.csv",), "x1"), ("Loire", ("sweep_standard_fr.csv",), None),
                           ("French coast", ("france_coast", "sweep.csv"), None)):
    rows = read(*path)
    rn = {r["standard"]: r for r in rows if r["planner"] == "risk-neutral"}
    ra = {r["standard"]: r for r in rows if r["planner"] == "risk-averse"}
    pts = sorted((float(rn[s]["binding_rn_pct"]), float(ra[s]["equity change below average (%)"]) - float(rn[s]["equity change below average (%)"]))
                 for s in rn)
    noisy = name == "Loire"
    ax.plot(*zip(*pts), marker="o", ms=4 if noisy else 5, lw=1.0 if noisy else 2.0, alpha=0.55 if noisy else 1.0, color=SYS[name],
            label=name + (" (4 vals: noisy below 30%)" if noisy else ""), zorder=2 if noisy else 3)
    if actual:
        x, y = float(rn[actual]["binding_rn_pct"]), float(ra[actual]["equity change below average (%)"]) - float(rn[actual]["equity change below average (%)"])
        ax.annotate("actual Dutch standards", (x, y), xytext=(10, -2), textcoords="offset points", fontsize=8, color="#555")
ax.axhline(0, color="#999", lw=0.8); ax.set_xscale("symlog", linthresh=5); ax.set_xlim(-0.5, 260)
ax.set_xticks([0, 5, 10, 20, 50, 100, 200], ["0", "5", "10", "20", "50", "100", "200"])
ax.set_ylim(-3.6, 3.6)
ax.text(0.27, 0.53, "↑ risk aversion strengthens the shift", transform=ax.transAxes, ha="left", va="bottom", fontsize=7.5, color="#555")
ax.text(0.27, 0.47, "↓ risk aversion weakens the shift", transform=ax.transAxes, ha="left", va="top", fontsize=7.5, color="#555")
ax.set_xlabel("How hard the standard binds: risk-neutral investment above its no-standard plan (%)")
ax.set_ylabel("Risk-averse minus risk-neutral\ninvestment shift (percentage points)")
ax.set_title("3. Risk aversion strengthens the equity shift once the standard binds", fontsize=10); ax.legend(frameon=False, loc="lower right", fontsize=8.5)

ax = axs[1, 1]
cap = {r["system"]: float(r["cost_of_ignoring_uncertainty_pct"]) for r in read("check_probability_cap.csv") if "capped" in r["evaluation"]}
labels = ["Netherlands", "Loire", "French coast\n+60 cm by 2100", "French coast\n+120 cm by 2100"]
vals = [cap["Netherlands, 21 rings"], cap["Loire, 4 vals"], cap["French coast, base (+60 cm by 2100)"], cap["French coast, +120 cm by 2100"]]
cols = [SYS["Netherlands"], SYS["Loire"], SYS["French coast"], SYS["French coast"]]
ax.bar(range(4), [min(v, 60) for v in vals], color=cols, width=0.55, zorder=3)
for i, v in enumerate(vals):
    ax.text(i, min(v, 60) + 1.2, f"+{v:,.0f}%" if v >= 1 else f"+{v:.1f}%", ha="center", fontsize=9, color=INK)
ax.text(3, 52, "off scale", ha="center", fontsize=8, color="white")
ax.set_xticks(range(4), labels); ax.set_ylim(0, 66)
ax.set_ylabel("Extra total cost of planning for the median future\ninstead of all 500 futures (%, e = 0, no standard)")
ax.set_title("4. Ignoring uncertainty is costly where the water rises\n(flood probability capped at 1; ranges with δ, α and sea-level rise)", fontsize=10)
for a in axs.flat: a.grid(axis="y", color="#e5e5e5", lw=0.6, zorder=0)
fig.suptitle("Equity, risk and standards in dike planning: three systems compared", fontsize=12)
fig.tight_layout(); fig.savefig(os.path.join(res, "fig_summary.png"), dpi=200)
print(real, gap5, withstd, vals)
