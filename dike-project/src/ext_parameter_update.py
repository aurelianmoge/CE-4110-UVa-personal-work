"""Extension 6: the four cases with updated economic parameters (one recalibration, not a sensitivity study).
  original  (all):         discount rate delta = 4%, growth of damages gamma - rho = 2%
  updated Netherlands:     delta = 2.25%, the Dutch standard rate for cost-benefit analysis (Werkgroep discontovoet
                           2020: -1% risk-free + 3.25% risk premium, adopted by the cabinet on 10 Nov 2020); growth 2% kept
  updated France:          delta = 3.2%, growth of damages 1.6% (note on the discount rate for flood-prevention
                           programmes (PAPI), 17 Sept 2025: rho = 1.2% + beta x 2% with beta = 1; damages grow 1.6%/yr);
                           Loire, Val d'Orléans: P0 = 1/75 (authorized protection level of the 2019 prefectoral order)
Per case, as in four_cases.py: cost of ignoring uncertainty, equity shift (investment of the below-average income
rings, e=0 -> e=1.2 gap x5) without and with a standard, risk-neutral and risk-averse planners; plus total investment and
the mean yearly flood probability over the next 100 years (as a return period), e=0, risk-neutral, no standard.
Run from dike-project: ../venv/bin/python src/ext_parameter_update.py   Writes results/extensions/parameter_update.csv"""
import numpy as np
from ext_common import u, m, pf_path, total_cost, write
from check_probability_cap import losses_capped
import france_coast as fc
import france_vals as fv

PARAMS = {"original": dict(delta=0.04, rho=0.015),
          "updated NL": dict(delta=0.0225, rho=0.015),
          "updated FR": dict(delta=0.032, rho=0.019)}
legal = {r: m.data[r]["max_Pf"] for r in m.rings}

def set_params(p):
    m.delta = u.delta = p["delta"]; m.rho = p["rho"]

def ignore_cost(rings):
    m.enforce_standard = False
    det = {r: tuple(m.solve_dp(r, 1.0)[:2]) for r in rings}
    rn = {r: u.robust_policy(r, 1.0) for r in rings}
    return round(100*(total_cost(det, rings)/total_cost(rn, rings) - 1), 1), rn

def plans(standard_on, set_standard):
    out = {}
    for case, e, g in (("e=0", 0.0, 1), ("gap5", 1.2, 5)):
        set_standard(standard_on)
        w = {r: m.equity_weight(r, e, g) for r in m.rings}
        out[(case, "risk-neutral")] = {r: u.robust_policy(r, w[r]) for r in m.rings}
        out[(case, "risk-averse")] = u.cvar_policy(w)
    return out

def shift(p, planner, rings):
    low = [r for r in rings if m.kinds[r]["income"] == "below average"]
    a, b = (sum(u.eval_sows(r, *p[(c, planner)][r])[0] for r in low) for c in ("e=0", "gap5"))
    return round(100*(b/a - 1), 1)

def case_rows(label, subsets, set_standard):
    rows = []
    res = {s: plans(s, set_standard) for s in (False, True)}
    for case, rings in subsets:
        ic, rn = ignore_cost(rings)
        row = dict(parameters=label, case=case, delta=m.delta, growth=round(m.gamma - m.rho, 4),
                   investment_MEUR=round(sum(u.eval_sows(r, *rn[r])[0] for r in rings)),
                   median_return_period_next_100y=round(float(np.median([1/pf_path(r, *rn[r]).mean() for r in rings]))),
                   max_final_height_cm=round(max(sum(rn[r][0]) for r in rings)),
                   cost_of_ignoring_uncertainty_pct=ic)
        for s, name in ((False, "no standard"), (True, "with standard")):
            for planner in ("risk-neutral", "risk-averse"):
                row[f"shift {name} {planner} (%)"] = shift(res[s], planner, rings)
        rows.append(row); print(row, flush=True)
    return rows

def nl_standard(on):
    m.enforce_standard = on
    for r in m.rings: m.data[r]["max_Pf"] = legal[r]

if __name__ == "__main__":
    nl = list(m.rings)
    A = [r for r in nl if m.data[r]["eta"] >= 0.6]; B = [r for r in nl if r not in A]
    rows = []
    for label in ("original", "updated NL"):
        set_params(PARAMS[label]); rows += case_rows(label, (("A Dutch coast", A), ("B Dutch rivers", B)), nl_standard)
    for label in ("original", "updated FR"):
        set_params(PARAMS[label])
        fc.setup(False); rows += case_rows(label, (("C French coast", list(m.rings)),), lambda on: fc.setup(on))
        def loire(on):
            fv.setup(on)
            if on:
                for r in m.rings: m.data[r]["max_Pf"] = 1/1250
            if label != "original":
                for r, v in fv.vals.items():
                    if v[0] == "Orléans": m.data[r]["P0"] = 1/75
        loire(False); rows += case_rows(label, (("D Loire", list(m.rings)),), loire)
    write("parameter_update.csv", rows)
