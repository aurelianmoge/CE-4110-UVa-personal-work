"""Is the jumpiness of the Loire curves (fig_standard_sweep.png) noise from the state-of-the-world draws?
Reruns the equity shift for 5 independent draws of the Loire SOWs (flood probability and damage factors), at a loose,
the Dutch-style and a binding standard. Equity shift = change in investment of the below-average vals, e=0 -> e=1.2 gap x5.
Run from dike-project: ../venv/bin/python src/france_seed_check.py   Writes results/france/seed_check.csv"""
import os
import france_vals as fv
u, m = fv.u, fv.u.m
rows = []
for seed in (901, 1, 2, 3, 4):
    for T in (None, 1250, 2500):
        fv.setup(T is not None, seed)
        if T: [m.data[r].update(max_Pf=1/T) for r in m.rings]
        inv = {}
        for c, e, g in (("e=0", 0.0, 1), ("gap5", 1.2, 5)):
            w = {r: m.equity_weight(r, e, g) for r in m.rings}
            for p, pol in (("risk-neutral", {r: u.robust_policy(r, w[r]) for r in m.rings}), ("risk-averse", u.cvar_policy(w))):
                for r in m.rings: inv[(c, p, r)] = u.eval_sows(r, *pol[r])[0]
        rs = [r for r in m.rings if m.kinds[r]["income"] == "below average"]
        row = dict(seed=seed, standard=f"1/{T}" if T else "none")
        for p in ("risk-neutral", "risk-averse"):
            a, b = (sum(inv[(c, p, r)] for r in rs) for c in ("e=0", "gap5"))
            row[f"{p} equity change below average (%)"] = round(100*(b/a - 1), 1)
        rows.append(row); print(row, flush=True)
m.results_dir = os.path.join(m.here, "..", "results", "france"); m.write("seed_check.csv", rows)
