"""Loire vals: does the risk-averse planner shift more toward low-income vals once the standard binds strongly
for the risk-neutral planner (as with the Dutch standards)? Standards 1/1250, 1/5000, 1/20000.
Also measures how far the standard pushes each planner above its economic plan (same weights, same worst-SOW set).
Run from dike-project: ../venv/bin/python src/test_standard_strictness.py   Writes results/france/standard_strictness.csv"""
import os
import numpy as np
import france_vals as fv
u, m = fv.u, fv.u.m
rows = []
for T_std in (1250, 5000, 20000):
    fv.setup(True)
    for r in m.rings: m.data[r]["max_Pf"] = 1/T_std
    inv, gap = {}, {}
    for case, e, g in (("e=0", 0.0, 1), ("e=1.2, gap x5", 1.2, 5)):
        w = {r: m.equity_weight(r, e, g) for r in m.rings}
        rn = {r: u.robust_policy(r, w[r]) for r in m.rings}
        ra = u.cvar_policy(w)
        for planner, pol in (("risk-neutral", rn), ("risk-averse", ra)):
            for r in m.rings: inv[(case, planner, r)] = u.eval_sows(r, *pol[r])[0]
        if case == "e=0":                          # economic plans without the standard
            m.enforce_standard = False
            econ_rn = sum(u.eval_sows(r, *u.robust_policy(r, w[r]))[0] for r in m.rings)
            econ_ra = sum(u.eval_sows(r, *pol)[0] for r, pol in u.cvar_policy(w).items())
            m.enforce_standard = True
            gap["risk-neutral"] = 100*(sum(inv[("e=0", "risk-neutral", r)] for r in m.rings)/econ_rn - 1)
            gap["risk-averse"] = 100*(sum(inv[("e=0", "risk-averse", r)] for r in m.rings)/econ_ra - 1)
    for planner in ("risk-neutral", "risk-averse"):
        row = dict(standard=f"1/{T_std}", planner=planner, standard_pushes_investment_up_pct=round(gap[planner], 1))
        for grp in ("below average", "above average"):
            rs = [r for r in m.rings if m.kinds[r]["income"] == grp]
            a, b = (sum(inv[(c, planner, r)] for r in rs) for c in ("e=0", "e=1.2, gap x5"))
            row[f"equity change {grp} (%)"] = round(100*(b/a - 1), 1)
        rows.append(row); print(row, flush=True)
m.results_dir = os.path.join(m.here, "..", "results", "france"); m.write("standard_strictness.csv", rows)
