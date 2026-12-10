"""Sweep of the safety standard's strictness: equity shift of each planner against how hard the standard binds.
  --country fr: Loire vals, uniform standard 1/T for T in a grid (and no standard)
  --country nl: 21 Dutch rings, each ring's own standard multiplied by a factor (and no standard)
Binding strength = investment of the risk-neutral plan with the standard / without it - 1 (e=0, same weights).
Equity shift = change in investment of the below/above-average income group, e=0 -> e=1.2 gap x5.
Run from dike-project: ../venv/bin/python src/sweep_standard.py --country fr   (then nl)
Writes results/sweep_standard_<country>.csv"""
import os
import sys
import numpy as np

country = sys.argv[sys.argv.index("--country") + 1] if "--country" in sys.argv else "fr"
if country == "fr":
    import france_vals as fv
    u = fv.u
    levels = [None, 500, 800, 1250, 1600, 2000, 2500, 3200, 4000, 5000, 7000, 10000, 20000]   # return period of the standard
else:
    import eijgenraam_uncertainty as u
    levels = [None, 8, 4, 2, 1.5, 1, 0.75, 0.5]                                     # factor on each ring's max_Pf
m = u.m
base_pf = {r: m.data[r]["max_Pf"] for r in m.rings} if country == "nl" else None

def set_level(level):
    if country == "fr":
        fv.setup(level is not None)
        if level is not None:
            for r in m.rings: m.data[r]["max_Pf"] = 1/level
    else:
        m.enforce_standard = level is not None
        for r in m.rings: m.data[r]["max_Pf"] = base_pf[r]*(level or 1)

def plans(w):
    return {"risk-neutral": {r: u.robust_policy(r, w[r]) for r in m.rings}, "risk-averse": u.cvar_policy(w)}

def total_inv(pol, rings):
    return sum(u.eval_sows(r, *pol[r])[0] for r in rings)

if __name__ == "__main__":
    groups = None
    set_level(None)
    w0 = {r: m.equity_weight(r, 0.0) for r in m.rings}
    econ = {p: total_inv(pol, m.rings) for p, pol in plans(w0).items()}   # economic plans (no standard)
    rows = []
    for level in levels:
        try:
            set_level(level)
            groups = {g: [r for r in m.rings if m.kinds[r]["income"] == g] for g in ("below average", "above average")}
            res = {c: plans({r: m.equity_weight(r, e, g) for r in m.rings}) for c, e, g in (("e=0", 0.0, 1), ("e=1.2, gap x5", 1.2, 5))}
        except AssertionError as err:
            print("level", level, "infeasible on the height grid:", err, flush=True); continue
        label = "none" if level is None else (f"1/{level}" if country == "fr" else f"x{level}")
        for planner in ("risk-neutral", "risk-averse"):
            row = dict(country=country, standard=label, planner=planner,
                       binding_rn_pct=round(100*(total_inv(res["e=0"]["risk-neutral"], m.rings)/econ["risk-neutral"] - 1), 1),
                       binding_own_pct=round(100*(total_inv(res["e=0"][planner], m.rings)/econ[planner] - 1), 1))
            for gr, rs in groups.items():
                a, b = (total_inv(res[c][planner], rs) for c in ("e=0", "e=1.2, gap x5"))
                row[f"equity change {gr} (%)"] = round(100*(b/a - 1), 1)
            rows.append(row); print(row, flush=True)
    m.results_dir = os.path.join(m.here, "..", "results")
    m.write(f"sweep_standard_{country}.csv", rows)
