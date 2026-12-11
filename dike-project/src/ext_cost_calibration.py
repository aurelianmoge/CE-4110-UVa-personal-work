"""Extension 2b: calibrate the coastal dike costs on observed spending, then redo the budget cap with the real tax base.
Model costs (france_loire.fr_costs: Cerema cost per metre, 3.3 km of dike per commune) give an optimal plan of about
15 M EUR for Île de Ré. Observed: the Île de Ré flood programme (PAPI) has a budget of about 100 M EUR, 65 M EUR of
it done (Ré à la Hune). Calibration: one factor k on the fixed and variable costs (c, b) of every coastal site, such
that the re-optimized risk-neutral plan of Île de Ré spends 65 or 100 M EUR (not discounted) in its first 20 years.
Cross-check, printed: the same k for the three other Charente-Maritime sites, compared with the Département's Plan
Digues (about 230 M EUR in total).
Then the budget cap of ext_budget_cap.py with the whole communes as payers (close to the real tax base).
Run from dike-project: ../venv/bin/python src/ext_cost_calibration.py   Writes results/extensions/cost_calibration.csv"""
import math
from ext_common import u, m, pf_path, write
import france_coast as fc
from ext_budget_cap import capped_plan

RE = 911
base = {}

def set_k(k):
    for r in m.rings: m.data[r]["c"], m.data[r]["b"] = base[r][0]*k, base[r][1]*k

def spend(r, plan, years=20):
    Xs, Ts, d = plan[0], plan[1], m.data[r]
    t, h, out = 0, 0.0, 0.0
    for x, w in zip(Xs, Ts):
        t += w; h += x
        if t < years: out += (d["c"] + d["b"]*x)*math.exp(d["lam"]*h)
    return out

def k_for(target):
    lo, hi = 1.0, 2.0
    set_k(hi)
    while spend(RE, u.solve_dp_expected(RE, 1.0)[:2]) < target: lo, hi = hi, hi*2; set_k(hi)
    for _ in range(30):
        mid = (lo*hi)**0.5; set_k(mid)
        if spend(RE, u.solve_dp_expected(RE, 1.0)[:2]) < target: lo = mid
        else: hi = mid
    return hi

if __name__ == "__main__":
    fc.setup(False)
    base.update({r: (m.data[r]["c"], m.data[r]["b"]) for r in m.rings})
    payers = {r: float(fc.coast[n]["communes_population"]) for r, (n, _) in fc.sites.items()}
    rows = []
    for label, k in (("model costs", 1.0), ("calibrated: Ré spends 65 M EUR in 20 years", k_for(65)),
                     ("calibrated: Ré spends 100 M EUR in 20 years", k_for(100))):
        set_k(k)
        plans = {r: u.solve_dp_expected(r, 1.0)[:2] for r in m.rings}
        cm17 = sum(spend(r, plans[r]) for r in (912, 913, 914))
        print(f"{label}: k = {k:.2f}; Ré spends {spend(RE, plans[RE]):.0f} M EUR in 20 years; "
              f"La Rochelle + Oléron + Rochefort-Marennes-Royan spend {cm17:.0f} M EUR (Plan Digues: about 230)", flush=True)
        for r in m.rings:
            for b in (1000, 2000, 4000, None):
                plan, mu = capped_plan(r, None if b is None else b*payers[r]/1e6)
                rows.append(dict(costs=label, k=round(k, 2), site=m.ring_data[r]["name"], payers=round(payers[r]),
                                 spend_20y_uncapped_MEUR=round(spend(r, plans[r]), 1),
                                 needed_EUR_per_payer=round(1e6*u.eval_sows(r, *plans[r])[0]/payers[r]),
                                 budget_EUR_per_payer="none" if b is None else b, price_on_investment=round(mu, 2),
                                 return_period_next_100y=round(1/pf_path(r, *plan).mean())))
                print(rows[-1], flush=True)
    write("cost_calibration.csv", rows)
