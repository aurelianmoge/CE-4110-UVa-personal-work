"""Sensitivity of the uncertainty results to the discount rate (uses eijgenraam_uncertainty.py), with standards.
delta = 0.03, 0.04 (base), 0.05. For each: DP benchmarks (risk-neutral, risk-averse) for e=0 and e=1.2 gap x5;
totals over the SOWs, and the equity effect by income group (as in uncertainty_benchmarks_by_kind.csv).
Run from dike-project: ../venv/bin/python src/sensitivity_discount.py
Writes results/21rings/sensitivity_discount.csv"""
import os
import numpy as np
import eijgenraam_uncertainty as u

m, rings = u.m, u.rings
m.enforce_standard = True
cases = (("e=0", 0.0, 1), ("e=1.2, gap x5", 1.2, 5))
groups = {g: [r for r in rings if m.kinds[r]["income"] == g] for g in ("below average", "above average")}

if __name__ == "__main__":
    rows = []
    for delta in (0.03, 0.04, 0.05):
        m.delta = u.delta = delta                 # both modules read their own global at call time
        res = {}
        for case, e, g in cases:
            w = {r: m.equity_weight(r, e, g) for r in rings}
            det = {r: tuple(m.solve_dp(r, w[r])[:2]) for r in rings}
            plans = {"deterministic": det, "risk-neutral": {r: u.robust_policy(r, w[r]) for r in rings},
                     "risk-averse": u.cvar_policy(w)}
            for planner, pol in plans.items():
                inv, loss = {}, np.zeros(u.n_sows)
                for r in rings:
                    i, l, _ = u.eval_sows(r, *pol[r]); inv[r] = i; loss += l
                res[(case, planner)] = inv
                rows.append(dict(delta=delta, case=case, planner=planner, investment=round(sum(inv.values()), 1),
                                 expected_loss=round(loss.mean(), 1), cvar95_loss=round(u.cvar(loss), 1),
                                 total_cost=round(sum(inv.values()) + loss.mean(), 1)))
        for row in rows:
            if row["delta"] != delta or row["case"] == "e=0" or row["planner"] == "deterministic": continue
            for gr, rs in groups.items():
                a, b = (sum(res[(c, row["planner"])][r] for r in rs) for c in ("e=0", "e=1.2, gap x5"))
                row[f"equity change {gr} (%)"] = round(100*(b/a - 1), 1)
        print([r for r in rows if r["delta"] == delta], flush=True)
    m.results_dir = os.path.join(m.here, "..", "results", "21rings")
    keys = list(dict.fromkeys(k for r in rows for k in r))
    m.write("sensitivity_discount.csv", [{k: r.get(k, "") for k in keys} for r in rows])
