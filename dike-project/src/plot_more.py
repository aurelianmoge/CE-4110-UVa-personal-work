"""Overview figures from results already computed (no model runs):
  results/fig_common_climate.png    shared vs independent climate factor: equity shift by planner (test_common_climate.py)
  results/fig_france_robustness.png Loire equity shift under 9 input variants and 5 SOW draws (france_vals_robustness.py,
                                    france_seed_check.py)
  results/fig_fr_vs_nl.png          the Loire vals among the Dutch rings: income, flood probability, investment per damage
Run from dike-project: ../venv/bin/python src/plot_more.py"""
import csv
import os
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

here = os.path.dirname(os.path.abspath(__file__)); res = os.path.join(here, "..", "results")
read = lambda *p: list(csv.DictReader(open(os.path.join(res, *p))))
plt.rcParams.update({"font.size": 9.5, "axes.spines.top": False, "axes.spines.right": False})
PLAN = {"risk-neutral": "#257de0", "risk-averse": "#f47230"}
COUNTRY = {"Netherlands": "#2a9d8f", "France (Loire)": "#8e44ad"}
BELOW = "equity change below average (%)"

# 1. common climate test
fig, axs = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
for ax, c, title in zip(axs, ("nl", "fr"), ("Netherlands, 21 rings, actual standards", "Loire, 4 vals, no standard")):
    rows = [r for r in read(f"common_climate_{c}.csv") if r["standards"] == ("with standard" if c == "nl" else "no standard")]
    variants = list(dict.fromkeys(r["variant"] for r in rows))
    for j, planner in enumerate(PLAN):
        ys = [float(next(r for r in rows if r["variant"] == v and r["planner"] == planner)[BELOW]) for v in variants]
        xs = [i + (j - 0.5)*0.36 for i in range(len(variants))]
        ax.bar(xs, ys, 0.34, color=PLAN[planner], label=planner.capitalize(), zorder=3)
        for x, y in zip(xs, ys): ax.text(x, y + 0.15, f"{y:+.1f}", ha="center", fontsize=8.5)
    ax.set_xticks(range(len(variants)), [v.replace(" (base)", "\n(base)").replace(", shared", ",\nshared")
                                         .replace(" per ring", "\nper ring").replace("shared flood", "shared\nflood") for v in variants])
    ax.set_title(title, fontsize=10); ax.grid(axis="y", color="#e5e5e5", lw=0.6, zorder=0); ax.axhline(0, color="#999", lw=0.8)
axs[0].set_ylabel("Investment shift to below-average income\nrings/vals, ε = 1.2, gaps × 5 (%)"); axs[0].legend(frameon=False)
fig.suptitle("Sharing the climate factor or not does not change which planner shifts more", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(res, "fig_common_climate.png"), dpi=200); plt.close(fig)

# 2. Loire robustness and seeds
rob, seeds = read("france", "vals_robustness.csv"), read("france", "seed_check.csv")
cases = list(dict.fromkeys(r["case"] for r in rob))
fig, axs = plt.subplots(1, 3, figsize=(13, 4.6), gridspec_kw={"width_ratios": [1, 1, 0.75]})
for ax, std in zip(axs[:2], ("no standard", "1/1250 standard")):
    for planner, mk in (("risk-neutral", "o"), ("risk-averse", "s")):
        ys = [float(next(r for r in rob if r["case"] == c and r["standards"] == std and r["planner"] == planner)[BELOW]) for c in cases]
        ax.scatter(ys, range(len(cases)), color=PLAN[planner], marker=mk, s=45, label=planner.capitalize(), zorder=3)
    ax.set_yticks(range(len(cases)), cases if ax is axs[0] else [""]*len(cases)); ax.invert_yaxis()
    ax.set_xlim(0, 10.5); ax.set_title(f"Input variants, {std}", fontsize=10); ax.grid(axis="x", color="#e5e5e5", lw=0.6, zorder=0)
    ax.set_xlabel("Investment shift to Tours and Authion (%)")
axs[0].legend(frameon=False, loc="lower right")
stds = ("none", "1/1250", "1/2500")
for j, planner in enumerate(PLAN):
    for i, s in enumerate(stds):
        ys = [float(r[f"{planner} {BELOW}"]) for r in seeds if r["standard"] == s]
        axs[2].scatter([i + (j - 0.5)*0.25]*len(ys), ys, color=PLAN[planner], marker="os"[j], s=30, alpha=0.8, zorder=3)
axs[2].set_xticks(range(3), ["no standard", "1/1250", "1/2500"]); axs[2].set_ylim(0, 10.5)
axs[2].set_title("5 independent draws of the futures", fontsize=10); axs[2].grid(axis="y", color="#e5e5e5", lw=0.6, zorder=0)
axs[2].set_ylabel("Investment shift to Tours and Authion (%)")
fig.suptitle("Loire: low-income vals always gain; which planner shifts more depends on inputs, not on the random draws",
             fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(res, "fig_france_robustness.png"), dpi=200); plt.close(fig)

# 3. France vs Netherlands, ring by ring
sys.path.insert(0, here)
import eijgenraam_equity as m
nl_rings = list(m.rings); nl = {r: dict(m.data[r], income=m.income[r]/m.national_income, name=m.ring_data[r]["name"]) for r in nl_rings}
import france_vals as fv
fv.setup(False)
fr = {r: dict(m.data[r], income=m.income[r]/fv.national_fr, name=fv.vals[r][0]) for r in fv.vals}
inv_nl = {int(r["ring"]): float(r["investment"]) for r in read("21rings", "uncertainty_benchmarks_by_ring.csv")
          if r["standards"] == "with standards" and r["planner"] == "risk-neutral" and r["case"] == "e=0"}
inv_fr = {int(r["ring"]): float(r["investment"]) for r in read("france", "vals_by_ring.csv")
          if r["standards"].startswith("no standard") and r["planner"] == "risk-neutral" and r["case"] == "e=0"}
fig, axs = plt.subplots(1, 3, figsize=(13.5, 4.3))
for country, d, inv in (("Netherlands", nl, inv_nl), ("France (Loire)", fr, inv_fr)):
    x = [v["income"] for v in d.values()]
    size = [20 + 180*(v["V0"]/40000)**0.5 for v in d.values()]
    axs[0].scatter(x, [1/v["P0"] for v in d.values()], s=size, color=COUNTRY[country], alpha=0.75, label=country, zorder=3)
    axs[1].scatter(x, [v["alpha"]*100 for v in d.values()], s=size, color=COUNTRY[country], alpha=0.75, zorder=3)
    axs[2].scatter(x, [100*inv[r]/d[r]["V0"] for r in d], s=size, color=COUNTRY[country], alpha=0.75, zorder=3)
    if country != "Netherlands":
        for r, v in d.items():
            for ax, y in ((axs[0], 1/v["P0"]), (axs[2], 100*inv[r]/v["V0"])):
                dy = {"Cisse": -12, "Authion": -11}.get(v["name"], 4)
                ax.annotate(v["name"], (v["income"], y), xytext=(5, dy), textcoords="offset points", fontsize=8, color="#444")
axs[0].set_yscale("log"); axs[0].set_ylim(35, 8000); axs[0].set_ylabel("Current return period of flooding (years, log)")
axs[1].set_ylabel("α per metre: raising 1 m divides the\nflood probability by e^α (e.g. α = 3 → ÷20)")
top = max(100*inv_nl[r]/nl[r]["V0"] for r in nl)
axs[2].set_ylim(-2, 40)
axs[2].annotate(f"off scale: {nl[23]['name']} ({top:.0f}%, very small damage)", (1.24, 39), ha="right", va="top", fontsize=7.5, color="#666")
axs[2].set_ylabel("Investment over 300 years / damage if flooded (%)\nrisk-neutral, e = 0 (NL with standards)")
for ax in axs:
    ax.axvline(1, color="#999", lw=0.8, ls="--"); ax.grid(color="#e5e5e5", lw=0.6, zorder=0)
    ax.set_xlabel("Income relative to national mean")
axs[0].legend(frameon=False, loc="upper left", markerscale=0.6)
fig.suptitle("The Loire vals among the Dutch rings (marker size: damage if flooded)", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(res, "fig_fr_vs_nl.png"), dpi=200); plt.close(fig)
print("done")
