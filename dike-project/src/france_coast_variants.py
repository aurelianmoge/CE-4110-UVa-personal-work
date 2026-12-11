"""Robustness of the French coastal results to the assumed inputs of france_coast.py.
For each variant, no standard and a Dutch-style 1/2000 standard: total investment, cost of ignoring uncertainty
(deterministic plan evaluated over the futures vs risk-neutral), share of futures in which each site meets 1/2000,
and the equity shift (change in investment of below/above-average sites, e=0 -> e=1.2 gap x5) per planner.
Run from dike-project: ../venv/bin/python src/france_coast_variants.py   Writes results/france_coast/variants.csv"""
import ast
import os
import sys
import numpy as np
import france_coast as fc
u, m = fc.u, fc.m
variants = {
    "base": {},
    "residents only (no second homes)": dict(second_homes=False),
    "safety now 1/50": dict(P0=1/50),
    "safety now 1/300": dict(P0=1/300),
    "alpha x0.7": dict(alpha_x=0.7),
    "sea-level rise 0.33 cm/yr (+30 cm by 2100)": dict(eta=0.33),
    "sea-level rise 1.33 cm/yr (+120 cm by 2100)": dict(eta=1.33),
    "dike height 3 m": dict(H0=3.0),
    "dike height 7 m": dict(H0=7.0),
}
# --resume LOG: reuse the rows already printed in a log of an interrupted run
rows = []
if "--resume" in sys.argv:
    rows = [ast.literal_eval(l) for l in open(sys.argv[sys.argv.index("--resume") + 1]) if l.startswith("{'variant'")]
done = {(r["variant"], r["standards"]) for r in rows}
for name, kw in variants.items():
    for std in (False, True):
        if (name, "1/2000 standard" if std else "no standard") in done: continue
        fc.setup(std, **kw)
        try:
            plans = fc.run((fc.EQ[0], fc.EQ[2]))
        except AssertionError as err:              # standard cannot be met within the height grid in 80% of futures
            rows.append(dict(variant=name, standards="1/2000 standard" if std else "no standard",
                             investment_rn=f"infeasible: 1/2000 not reachable in 80% of futures (ring {err.args[0][0]})"))
            print(rows[-1], flush=True); continue
        w0 = {r: 1.0 for r in m.rings}
        tot = {p: u.summarize(plans[("e=0", p)], w0)[0] for p in ("deterministic", "risk-neutral", "risk-averse")}
        rel = {x["name"]: x["reliability"] for x in u.summarize(plans[("e=0", "risk-neutral")], w0)[1]}
        row = dict(variant=name, standards="1/2000 standard" if std else "no standard",
                   investment_rn=tot["risk-neutral"]["investment"], total_cost_rn=tot["risk-neutral"]["total_cost"],
                   cost_of_ignoring_uncertainty_pct=round(100*(tot["deterministic"]["total_cost"]/tot["risk-neutral"]["total_cost"] - 1), 1))
        for p in ("risk-neutral", "risk-averse"):
            row[f"shift below average {p} (%)"] = fc.shift(plans, p)
            row[f"shift above average {p} (%)"] = fc.shift(plans, p, "above average")
        row.update({f"meets 1/2000: {k}": v for k, v in rel.items()})
        rows.append(row); print(row, flush=True)
m.results_dir = os.path.join(m.here, "..", "results", "france_coast"); os.makedirs(m.results_dir, exist_ok=True)
m.write("variants.csv", [{k: r.get(k, "") for k in dict.fromkeys(k for x in rows for k in x)} for r in rows])
