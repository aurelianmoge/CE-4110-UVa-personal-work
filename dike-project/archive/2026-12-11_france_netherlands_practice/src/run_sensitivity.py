"""Which assumptions change the conclusions? One change at a time, the core comparison of run_practice.py is redone:
the optimum, Dutch practice, French practice and the adaptive rule, on both coasts, scored on the same test futures.

Changes tested (everything else at its base value):
  French inputs without a good source: today's flood probability (1/100 -> 1/50, 1/200), damages per occupant
    (x0.5, x2), dike costs (x3, x7)
  shared assumptions: the spread of sea-level rise across futures (base: factor 0.5-2 on the official rise; narrow
    0.75-1.5, wide 0.33-3), the discount rate (4% in both countries)
  my description of Dutch practice: no safety margin on the trend, 30 or 100 years ahead instead of 50

Run from dike-project/src: ../../venv/bin/python run_sensitivity.py   (about 5 minutes, variants run in parallel)
Writes results/sensitivity/practice.csv"""
import math
import os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import model as m
import planners as p
import rules
import run_practice as rp

VARIANTS = [
    ("base", {}),
    ("French flood probability today 1/50", dict(fr_P0=2.0)),
    ("French flood probability today 1/200", dict(fr_P0=0.5)),
    ("French damages x0.5", dict(fr_V0=0.5)),
    ("French damages x2", dict(fr_V0=2.0)),
    ("French dike costs x3", dict(fr_cost=3.0)),
    ("French dike costs x7", dict(fr_cost=7.0)),
    ("sea-level rise spread narrow (x0.75-1.5)", dict(spread=(0.75, 1.5))),
    ("sea-level rise spread wide (x0.33-3)", dict(spread=(1/3, 3.0))),
    ("discount rate 4% in both countries", dict(delta=0.04)),
    ("Dutch practice without safety margin", dict(margin=0.0)),
    ("Dutch practice 30 years ahead", dict(horizon=30)),
    ("Dutch practice 100 years ahead", dict(horizon=100)),
]


def adjust(site, v):
    if site.country == "FR":
        k = v.get("fr_P0", 1.0); site.P0 *= k; site.P0s = site.P0s*k
        k = v.get("fr_V0", 1.0); site.V0 *= k; site.V0s = site.V0s*k
    if "spread" in v:                     # same draws, rescaled to the new range (log-uniform)
        lo, hi = v["spread"]
        U = np.log(m.F_ETA/0.5)/math.log(4.0)
        site.etas = site.eta*lo*(hi/lo)**U


def run(variant):
    label, v = variant
    if "delta" in v: m.set_delta(v["delta"])
    rows = []
    for name in ("NL", "FR"):
        for s in m.system(name, v.get("fr_cost", 1.0)):
            adjust(s, v)
            opt = p.risk_neutral(s, q=rp.Q_TRAIN)
            H, inv = rules.dutch_practice(s, rp.TEST, horizon=v.get("horizon", 50), margin=v.get("margin", 1.0))
            fr = rules.french_practice(s, 0.67 if s.country == "FR" else None)
            x = rp.tuned_adaptive(s)
            Ha, inva = rules.updating(s, rp.TEST, target=10**x[0], horizon=x[1], buffer=x[2])
            for plan_name, plan, i in (("optimum", opt, m.investment(s, opt)), ("Dutch practice", H, inv),
                                       ("French practice", fr, m.investment(s, fr)), ("adaptive rule", Ha, inva)):
                rows.append(dict(variant=label, system=name, site=s.name, plan=plan_name, **rp.score(s, plan, i)))
    print("done:", label, flush=True)
    return rows


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=7) as pool:
        rows = [r for out in pool.map(run, VARIANTS) for r in out]
    m.write(os.path.join(m.RESULTS, "sensitivity", "practice_by_site.csv"), rows)
    # one line per variant, system and plan: cost of the next 100 years vs the optimum, deaths per century
    import pandas as pd
    d = pd.DataFrame(rows)
    g = d.groupby(["variant", "system", "plan"], sort=False)[["total_cost_100y_MEUR", "deaths_per_century"]].sum()
    opt = g.xs("optimum", level="plan")["total_cost_100y_MEUR"]
    g["extra_cost_100y_pct"] = [round(100*(c/opt[(a, b)] - 1), 1) for (a, b, _), c in g.total_cost_100y_MEUR.items()]
    g["deaths_per_century"] = g.deaths_per_century.round(1)
    m.write(os.path.join(m.RESULTS, "sensitivity", "practice.csv"),
            g.reset_index()[["variant", "system", "plan", "extra_cost_100y_pct", "deaths_per_century"]].to_dict("records"))
