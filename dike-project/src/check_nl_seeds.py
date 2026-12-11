"""Does the main Dutch risk x equity result hold for other draws of the 500 futures?
For the original draw (seed 2026) and 4 new ones: equity shift of the below/above-average income rings
(e=0 -> e=1.2 gap x5) for the risk-neutral and risk-averse planners, with the actual standards and without.
Run from dike-project: ../venv/bin/python src/check_nl_seeds.py   Writes results/21rings/check_seeds.csv"""
import math
import os
import numpy as np
import eijgenraam_uncertainty as u
m = u.m
groups = {g: [r for r in m.rings if m.kinds[r]["income"] == g] for g in ("below average", "above average")}
rows = []
for seed in (2026, 11, 12, 13, 14):
    rng = np.random.default_rng(seed)
    lu = lambda size: np.exp(rng.uniform(math.log(0.5), math.log(2), size))
    u.f_eta = lu(u.n_sows); u.f_P0.update({r: lu(u.n_sows) for r in m.rings}); u.f_V0.update({r: rng.uniform(0.7, 1.3, u.n_sows) for r in m.rings})
    for std in (True, False):
        m.enforce_standard = std
        inv = {}
        for c, e, g in (("e=0", 0.0, 1), ("gap5", 1.2, 5)):
            w = {r: m.equity_weight(r, e, g) for r in m.rings}
            for p, pol in (("risk-neutral", {r: u.robust_policy(r, w[r]) for r in m.rings}), ("risk-averse", u.cvar_policy(w))):
                for r in m.rings: inv[(c, p, r)] = u.eval_sows(r, *pol[r])[0]
        row = dict(seed=seed, standards="actual standards" if std else "no standards")
        for p in ("risk-neutral", "risk-averse"):
            for gname, rs in groups.items():
                a, b = (sum(inv[(c, p, r)] for r in rs) for c in ("e=0", "gap5"))
                row[f"{p} shift {gname} (%)"] = round(100*(b/a - 1), 1)
        rows.append(row); print(row, flush=True)
m.results_dir = os.path.join(m.here, "..", "results", "21rings"); m.write("check_seeds.csv", rows)
