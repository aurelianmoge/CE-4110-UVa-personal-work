"""Extension 2: a budget cap per inhabitant (French local funding: GEMAPI tax, at most 40 EUR per inhabitant
and per year; 40 EUR a year forever is worth 1,000 EUR today at 4%, about 2,000 EUR if State subsidies pay half).
Risk-neutral planner over the 500 futures, no standard, e=0. Each site may spend at most budget x permanent
population (present value); the cap is met with a price mu >= 1 on investment (Lagrange multiplier, bisection).
Systems: French coast (6 sites) and Loire (4 vals). Outcomes per site: investment, the investment the site would
choose without a cap (per inhabitant), mean yearly flood probability over the next 100 years (as a return period).
Who pays (French coast only, file budget_cap_bases.csv; the Loire data has no commune populations):
  residents   permanent residents of the flood zone (the base of budget_cap.csv)
  occupants   residents + second-home occupants (they also pay the GEMAPI tax, through the property tax)
  communes    all permanent residents of the site's communes, flooded or not (TRI commune layer); the tax is
              levied on the whole intercommunality, so this is closer to the real tax base (Île de Ré: 17,926,
              about the population of the Communauté de communes)
Run from dike-project: ../venv/bin/python src/ext_budget_cap.py
Writes results/extensions/budget_cap.csv and budget_cap_bases.csv"""
import csv
import os
import numpy as np
from ext_common import u, m, pf_path, write
import france_coast as fc
import france_vals as fv

BUDGETS = (250, 500, 1000, 2000, 4000, None)        # EUR per permanent inhabitant, present value; None: no cap

def capped_plan(r, cap):
    plan = u.solve_dp_expected(r, 1.0)[:2]
    if cap is None or u.eval_sows(r, *plan)[0] <= cap: return plan, 1.0
    lo, hi = 1.0, 2.0
    while u.eval_sows(r, *u.solve_dp_expected(r, 1.0, mu=hi)[:2])[0] > cap:
        lo, hi = hi, hi*2
        if hi > 1e7: return ([], []), np.inf       # cannot afford even the smallest raise
    for _ in range(25):
        mid = (lo*hi)**0.5
        if u.eval_sows(r, *u.solve_dp_expected(r, 1.0, mu=mid)[:2])[0] > cap: lo = mid
        else: hi = mid
    return u.solve_dp_expected(r, 1.0, mu=hi)[:2], hi

def run(system, setup, population, basis="residents"):
    setup(False)
    rows = []
    for r in m.rings:
        free = u.eval_sows(r, *u.solve_dp_expected(r, 1.0)[:2])[0]
        for b in BUDGETS:
            cap = None if b is None else b*population[r]/1e6
            plan, mu = capped_plan(r, cap)
            pf = pf_path(r, *plan)
            rows.append(dict(system=system, basis=basis, site=m.ring_data[r]["name"], payers=round(population[r]),
                             income_ratio=round(m.income[r]/m.national_income, 3),
                             needed_EUR_per_inhabitant=round(1e6*free/population[r]),
                             budget_EUR_per_inhabitant="none" if b is None else b, price_on_investment=round(mu, 2),
                             investment_MEUR=round(u.eval_sows(r, *plan)[0], 1),
                             return_period_now=round(1/m.data[r]["P0"]),
                             return_period_next_100y=round(1/pf.mean()), return_period_in_50y=round(1/pf[:, 50].mean()),
                             expected_loss_MEUR=round(u.eval_sows(r, *plan)[1].mean(), 1)))
            print(rows[-1], flush=True)
    return rows

if __name__ == "__main__":
    coast_pop = {r: float(fc.coast[name]["population"]) for r, (name, _) in fc.sites.items()}
    loire = {row["val"]: float(row["population"]) for row in csv.DictReader(open(os.path.join(m.here, "..", "data", "loire_vals.csv")))}
    vals_pop = {r: loire[v[0]] for r, v in fv.vals.items()}
    rows = run("French coast", fc.setup, coast_pop) + run("Loire", fv.setup, vals_pop)
    write("budget_cap.csv", rows)
    bases = {"residents": coast_pop,
             "occupants": {r: float(fc.coast[n]["population"])*(1 + float(fc.coast[n]["seasonal_per_permanent"])) for r, (n, _) in fc.sites.items()},
             "communes": {r: float(fc.coast[n]["communes_population"]) for r, (n, _) in fc.sites.items()}}
    write("budget_cap_bases.csv", [row for b, pop in bases.items() for row in run("French coast", fc.setup, pop, b)])
