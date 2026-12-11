"""Extension 3: protect people, not only euros (Johnson & Geldner 2023: wealth-agnostic metric), 21 Dutch rings.
Second objective: expected number of people flooded. Traced as a trade-off curve with a price lambda per person
flooded (M EUR), added to the loss if flooded: V0 -> V0 + lambda x population (so the price grows with the economy and
with the dike height like the losses, as a value of statistical life grows with income).
lambda = 0.067 M EUR is one example: a statistical life of 6.7 M EUR x 1% of the people flooded dying [A].
Each lambda gives one point of the Pareto front (total cost in euros, people flooded); the equity-weight route of
ext_safety_floor.py is the comparison (same outcomes). Risk-neutral planner, no standard.
Run from dike-project: ../venv/bin/python src/ext_people_objective.py   Writes results/extensions/people_objective.csv"""
from ext_common import u, m, total_cost, write
import ext_safety_floor as sf

rings = sf.rings
V0 = {r: m.data[r]["V0"] for r in rings}

if __name__ == "__main__":
    m.enforce_standard = False
    rows, base = [], None
    for lam in (0.0, 0.003, 0.01, 0.03, 0.067, 0.1, 0.3, 1.0):
        for r in rings: m.data[r]["V0"] = V0[r] + lam*sf.pop[r]
        policy = {r: u.robust_policy(r, 1.0) for r in rings}
        for r in rings: m.data[r]["V0"] = V0[r]
        if base is None: base = total_cost(policy, rings)
        row = sf.describe("people", f"lambda={lam} M EUR per person flooded", 0.0, 1, None, policy, base)
        row["lambda_MEUR_per_person"] = lam
        rows.append(row); print(row, flush=True)
    write("people_objective.csv", rows)
