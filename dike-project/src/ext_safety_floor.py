"""Extension 1: two routes to equity on the 21 Dutch rings, risk-neutral planner over the 500 futures.
  weights: no standard, equity weights (epsilon, gap) on residential losses (this project's approach)
  floor:   no weights, the same maximum yearly flood probability for every ring ("basic safety", as the Dutch
           local individual risk norm of 1/100,000 since 2017 and Ciullo et al. 2020's constrained cost-benefit analysis);
           met with the 80% reliability rule
  both:    floor 1/1000 and weights
  current: the legal standards per ring (1/2000 or 1/1250), no weights
Outcomes: total cost (investment + expected losses, unweighted, flood probability capped at 1) compared with pure
cost-benefit analysis; mean yearly flood probability over the next 100 years per ring, population-weighted per
income group; the worst ring; expected people flooded per century (population behind each ring, constant).
Run from dike-project: ../venv/bin/python src/ext_safety_floor.py   Writes results/extensions/safety_floor.csv"""
import numpy as np
from ext_common import u, m, pf_path, total_cost, write

rings = list(m.rings)
pop = {r: float(m.ring_data[r]["population"]) for r in rings}
legal = {r: m.data[r]["max_Pf"] for r in rings}
low = [r for r in rings if m.kinds[r]["income"] == "below average"]
high = [r for r in rings if r not in low]

def plan(epsilon, gap, floor):
    m.enforce_standard = floor is not None
    for r in rings: m.data[r]["max_Pf"] = legal[r] if floor == "legal" else (floor or 1.0)
    return {r: u.robust_policy(r, m.equity_weight(r, epsilon, gap)) for r in rings}

def describe(regime, label, epsilon, gap, floor, policy, base):
    pf = {r: pf_path(r, *policy[r]).mean() for r in rings}          # mean over futures and the next 100 years
    group = lambda rs: sum(pop[r]*pf[r] for r in rs)/sum(pop[r] for r in rs)
    cost = total_cost(policy, rings)
    worst = max(rings, key=lambda r: pf[r])
    return dict(regime=regime, label=label, epsilon=epsilon, gap=gap,
                floor="none" if floor is None else ("legal" if floor == "legal" else f"1/{round(1/floor)}"),
                total_cost_MEUR=round(cost), extra_cost_pct=round(100*(cost/base - 1), 2),
                investment_MEUR=round(sum(u.eval_sows(r, *policy[r])[0] for r in rings)),
                return_period_low_income=round(1/group(low)), return_period_high_income=round(1/group(high)),
                risk_ratio_low_to_high=round(group(low)/group(high), 2),
                worst_ring=m.ring_data[worst]["name"], worst_return_period=round(1/pf[worst]),
                people_flooded_per_century=round(sum(pop[r]*pf[r]*100 for r in rings)))

if __name__ == "__main__":
    configs = [("cost-benefit", "e=0", 0.0, 1, None)]
    configs += [("weights", f"e={e}, gap x{g}", e, g, None) for e, g in ((0.6, 1), (1.2, 1), (1.2, 2), (1.2, 3), (1.2, 5), (2.0, 5))]
    configs += [("floor", f"floor 1/{T}", 0.0, 1, 1/T) for T in (250, 500, 1000, 2000, 4000, 8000)]
    configs += [("both", "floor 1/1000 + e=1.2, gap x5", 1.2, 5, 1/1000), ("current", "legal standards", 0.0, 1, "legal")]
    rows, base = [], None
    for regime, label, e, g, floor in configs:
        try:
            policy = plan(e, g, floor)
        except AssertionError as err:
            print(label, "infeasible:", err, flush=True); continue
        if base is None: base = total_cost(policy, rings)
        rows.append(describe(regime, label, e, g, floor, policy, base)); print(rows[-1], flush=True)
    write("safety_floor.csv", rows)
