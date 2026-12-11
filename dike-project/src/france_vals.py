"""French multi-val system: the four main levee systems of the middle Loire (vals of Orléans, Tours, Authion, Cisse),
run through the same uncertainty / risk / equity machinery as the 21 Dutch rings (eijgenraam_uncertainty.py).

Calibration per val (sources in the comments; [A] = assumption, tested in france_loire.py for Orléans):
  P0     effective safety level from the danger studies (EDD): Orléans T170 (Loiret), Tours T70 (EDD 2013, DDRM 37),
         Authion T50-T70 (EDD 2014, SLGRI 2016 p. 174) -> T60, Cisse T170 (EDD val de Cisse-Vouvray) [A: unclear whether
         safety or apparent level]
  alpha  Orléans gauge fit (as in france_loire.py), used for all vals [A]
  V0     potential damage of flooding each val, Plan Loire 1999 synthesis p. 16: Tours 13, Orléans and Authion 5.5-6,
         Cisse 4 billion francs; / 6.55957 F per €, x 1.22 to 2011 prices [A: approx. CPI 1999-2011]
  costs  French cost reference (Cerema/Eau France 2014) as in france_loire.py, with each val's levee length from the
         TRI protection-work layers: Orléans 40 km (Guilly, Darvoy, Jargeau), Tours 48 km (Loire left bank and Cher
         right bank), Authion 80 km, Cisse 46.7 km (Loir-et-Cher DDT) ; height 6.5 m [A]
  eta 0, zeta Dutch river median [A]
  income data/loire_vals.csv (INSEE Filosofi 2019 200 m grid in the TRI flood zones; Cisse: whole communes)
  residential share of losses 0.25 for all vals: housing = 25% of assessable damages (Plan Loire 1999, p. 16)
Run from dike-project: ../venv/bin/python src/france_vals.py
Writes results/france/vals_summary.csv, vals_by_kind.csv, fig_france_equity.png"""
import csv
import math
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import eijgenraam_uncertainty as u
import france_loire as fl

m, n_sows = u.m, u.n_sows
FRANC = 6.55957
vals = {  # id: name, safety return period (yr), damage (billion F, 1999), levee km
    901: ("Orléans", 170, 5.75, 40.0),
    902: ("Tours", 70, 13.0, 48.0),
    903: ("Authion", 60, 5.75, 80.0),
    904: ("Cisse", 170, 4.0, 46.7),
}
with open(os.path.join(m.here, "..", "data", "loire_vals.csv")) as f:
    loire = {r["val"]: r for r in csv.DictReader(f)}
national_fr = 24.0                                # k€, mean standard of living 2019 over the INSEE grid (build_loire_data.py)

def setup(enforce_standard, seed=901):
    """Replace the Dutch rings by the French vals in both modules."""
    rings = list(vals)
    rng = np.random.default_rng(seed)
    for r, (name, T_safe, damage_F, km) in vals.items():
        fl.length_m = km*1000
        m.data[r] = dict(fl.fr, P0=1/T_safe, V0=damage_F*1000/FRANC*1.22, **fl.fr_costs())
        m.ring_data[r] = dict(name=name)
        m.income[r] = float(loire[name]["income_keur"])
        m.shares[r] = (0.25, 0.0, 0.75)
        m.kinds[r] = {"income": "below average" if m.income[r] < national_fr else "above average",
                      "area": "urban" if name in ("Orléans", "Tours") else "rural", "economy": "-", "standard": "none"}
        u.f_P0[r] = np.exp(rng.uniform(math.log(0.5), math.log(2), n_sows))
        u.f_V0[r] = rng.uniform(0.7, 1.3, n_sows)
    m.rings[:] = rings; u.rings = m.rings
    m.national_income = national_fr
    m.enforce_standard = enforce_standard

if __name__ == "__main__":
    out = os.path.join(m.here, "..", "results", "france"); os.makedirs(out, exist_ok=True); m.results_dir = out
    cases = (("e=0", 0.0, 1), ("e=1.2", 1.2, 1), ("e=1.2, gap x5", 1.2, 5))
    summary, by_ring, by_kind = [], [], []
    for std in (False, True):
        setup(std)
        std_name = "Dutch-style 1/1250 standard" if std else "no standard (French practice)"
        inv = {}
        for case, e, g in cases:
            w = {r: m.equity_weight(r, e, g) for r in m.rings}
            plans = {"deterministic": {r: tuple(m.solve_dp(r, w[r])[:2]) for r in m.rings},
                     "risk-neutral": {r: u.robust_policy(r, w[r]) for r in m.rings},
                     "risk-averse": u.cvar_policy(w)}
            for planner, pol in plans.items():
                total, rows = u.summarize(pol, w)
                summary.append(dict(standards=std_name, case=case, planner=planner, **total))
                for x in rows:
                    by_ring.append(dict(standards=std_name, case=case, planner=planner, **x))
                    inv[(case, planner, x["ring"])] = x["investment"]
            print(std_name, case, [s["total_cost"] for s in summary[-3:]], flush=True)
        for planner in ("risk-neutral", "risk-averse"):
            for group in ("below average", "above average"):
                members = [r for r in m.rings if m.kinds[r]["income"] == group]
                v = {c: sum(inv[(c, planner, r)] for r in members) for c, _, _ in cases}
                by_kind.append(dict(standards=std_name, planner=planner, group=group, vals=" ".join(vals[r][0] for r in members),
                                    **{f"investment {c}": round(v[c], 1) for c, _, _ in cases},
                                    **{f"change {c} (%)": round(100*(v[c]/v["e=0"] - 1), 1) for c, _, _ in cases[1:]}))
    m.write("vals_summary.csv", summary); m.write("vals_by_ring.csv", by_ring); m.write("vals_by_kind.csv", by_kind)
    for r in by_kind: print(r)

    # figure: equity effect, same layout as results/21rings/fig_equity_by_income.png
    value = {(r["standards"], r["planner"], r["group"], c): r[f"change {c} (%)"] for r in by_kind for c in ("e=1.2", "e=1.2, gap x5")}
    stds = ("no standard (French practice)", "Dutch-style 1/1250 standard")
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#9c9c9c"})
    fig, axes = plt.subplots(2, 2, figsize=(9, 6.5), sharey=True)
    lim = max(1.0, max(abs(v) for v in value.values())*1.25)
    x, width = np.arange(2), 0.36
    for i, (case, label) in enumerate((("e=1.2", "Real incomes (ε = 1.2)"), ("e=1.2, gap x5", "Income gaps × 5 (stylized)"))):
        for j, std_name in enumerate(stds):
            ax = axes[i, j]
            for k, (g, glabel, color) in enumerate((("below average", "Below-average income vals (Tours, Authion)", "#257de0"),
                                                    ("above average", "Above-average income vals (Orléans, Cisse)", "#f47230"))):
                v = [value[(std_name, p, g, case)] for p in ("risk-neutral", "risk-averse")]
                pos = x + (k - 0.5)*(width + 0.02)
                ax.bar(pos, v, width, color=color, label=glabel, zorder=2)
                for xp, val in zip(pos, v):
                    ax.annotate(f"{val:+.1f}%", (xp, val), xytext=(0, 3 if val >= 0 else -3), textcoords="offset points",
                                ha="center", va="bottom" if val >= 0 else "top", fontsize=9, color="#333333")
            ax.axhline(0, color="#555555", lw=0.8, zorder=3); ax.grid(axis="y", color="#e5e5e5", lw=0.6, zorder=0)
            ax.set_xticks(x, ["Risk-neutral", "Risk-averse"]); ax.set_ylim(-lim, lim)
            for s in ("top", "right"): ax.spines[s].set_visible(False)
            ax.set_title(f"{label}, {std_name}", fontsize=9.5, color="#333333")
            if j == 0: ax.set_ylabel("Change in investment vs ε = 0 (%)")
    axes[0, 0].legend(frameon=False, loc="upper left", fontsize=8.5)
    fig.suptitle("Loire vals: change in levee investment by income group\n(DP benchmark plans over 500 states of the world)", fontsize=11)
    fig.tight_layout(); fig.savefig(os.path.join(out, "fig_france_equity.png"), dpi=200)
