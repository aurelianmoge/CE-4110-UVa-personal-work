"""Robustness of the Loire multi-val equity results to the assumed inputs of france_vals.py.
No stage-frequency data were found for the Tours, Saumur or Blois gauges, so alpha (Orléans fit) is varied instead:
for all vals, and for the below-average vals only (Tours, Authion) since a per-val error could create or hide a shift.
Also: Cisse safety level T70 instead of T170, damages x1.5 (growth since 1999), levee height 4 m / 9 m.
Equity shift = change in investment of the below/above-average group, e=0 -> e=1.2 gap x5.
Run from dike-project: ../venv/bin/python src/france_vals_robustness.py   Writes results/france/vals_robustness.csv"""
import os
import france_vals as fv
u, m, fl = fv.u, fv.u.m, fv.fl

poorer = lambda r: m.kinds[r]["income"] == "below average"
cases = {
    "base": lambda: None,
    "alpha x0.7, all vals": lambda: [m.data[r].update(alpha=m.data[r]["alpha"]*0.7) for r in m.rings],
    "alpha x1.3, all vals": lambda: [m.data[r].update(alpha=m.data[r]["alpha"]*1.3) for r in m.rings],
    "alpha x0.7, Tours and Authion only": lambda: [m.data[r].update(alpha=m.data[r]["alpha"]*0.7) for r in m.rings if poorer(r)],
    "alpha x1.3, Tours and Authion only": lambda: [m.data[r].update(alpha=m.data[r]["alpha"]*1.3) for r in m.rings if poorer(r)],
    "Cisse safety T70": lambda: m.data[904].update(P0=1/70),
    "damages x1.5": lambda: [m.data[r].update(V0=m.data[r]["V0"]*1.5) for r in m.rings],
    "levee height 4 m": lambda: heights(4.0),
    "levee height 9 m": lambda: heights(9.0),
}
def heights(H0):
    for r in m.rings:
        fl.length_m = fv.vals[r][3]*1000
        m.data[r].update(fl.fr_costs(H0=H0))

rows = []
for name, change in cases.items():
    for std in (False, True):
        fv.setup(std); change()
        inv = {}
        for c, e, g in (("e=0", 0.0, 1), ("gap5", 1.2, 5)):
            w = {r: m.equity_weight(r, e, g) for r in m.rings}
            for planner, pol in (("risk-neutral", {r: u.robust_policy(r, w[r]) for r in m.rings}), ("risk-averse", u.cvar_policy(w))):
                for r in m.rings: inv[(c, planner, r)] = u.eval_sows(r, *pol[r])[0]
        for planner in ("risk-neutral", "risk-averse"):
            row = dict(case=name, standards="1/1250 standard" if std else "no standard", planner=planner,
                       investment_e0=round(sum(inv[("e=0", planner, r)] for r in m.rings), 1))
            for grp in ("below average", "above average"):
                rs = [r for r in m.rings if m.kinds[r]["income"] == grp]
                a, b = (sum(inv[(c, planner, r)] for r in rs) for c in ("e=0", "gap5"))
                row[f"equity change {grp} (%)"] = round(100*(b/a - 1), 1)
            rows.append(row); print(row, flush=True)
m.results_dir = os.path.join(m.here, "..", "results", "france"); m.write("vals_robustness.csv", rows)
