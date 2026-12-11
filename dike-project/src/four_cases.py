"""Four named cases, crossing two questions: is there a safety standard? is the water rising?
  A Dutch coast   standard, sea rising      Dutch rings with eta >= 0.6 cm/yr (coastal and tidal rings)
  B Dutch rivers  standard, slow rise       the other Dutch rings (eta 0.29-0.5 cm/yr)
  C French coast  no standard, sea rising   france_coast.py (6 sites)
  D Loire         no standard, no rise      france_vals.py (4 vals)
Per case: current flood return period (median over rings, 1/P0), cost of ignoring uncertainty (deterministic plan for the
median future vs risk-neutral plan, both over the 500 futures, flood probability capped at 1, e=0, no standard),
investment shift to the below-average income rings (e=1.2, gaps x5) without and with a standard (Dutch cases: actual
standards; French cases: Dutch-style 1/1250 Loire, 1/2000 coast), for the risk-neutral and risk-averse planners.
Equity shifts for the Dutch subsets come from the existing per-ring results (uncertainty_benchmarks_by_ring.csv);
the cost of ignoring uncertainty for the Dutch subsets is recomputed here per ring.
Run from dike-project: ../venv/bin/python src/four_cases.py   Writes results/four_cases.csv"""
import csv
import os
import numpy as np
import eijgenraam_uncertainty as u
from check_probability_cap import losses_capped
m = u.m
res = os.path.join(m.here, "..", "results")
read = lambda *p: list(csv.DictReader(open(os.path.join(res, *p))))
coast_nl = [r for r in m.rings if m.data[r]["eta"] >= 0.6]
river_nl = [r for r in m.rings if r not in coast_nl]

def ignore_cost(rings):
    det = {r: tuple(m.solve_dp(r, 1.0)[:2]) for r in rings}
    rn = {r: u.robust_policy(r, 1.0) for r in rings}
    tot = {k: sum(u.eval_sows(r, *pol[r])[0] + losses_capped(r, *pol[r]).mean() for r in rings) for k, pol in (("det", det), ("rn", rn))}
    return round(100*(tot["det"]/tot["rn"] - 1), 1)

def nl_shift(rings, standards, planner):
    inv = {(int(r["ring"]), r["case"]): float(r["investment"]) for r in read("21rings", "uncertainty_benchmarks_by_ring.csv")
           if r["standards"] == standards and r["planner"] == planner}
    low = [r for r in rings if m.kinds[r]["income"] == "below average"]
    a, b = sum(inv[(r, "e=0")] for r in low), sum(inv[(r, "e=1.2, gap x5")] for r in low)
    return round(100*(b/a - 1), 1), len(low)

rows = []
m.enforce_standard = False
for case, rings in (("A Dutch coast", coast_nl), ("B Dutch rivers", river_nl)):
    row = dict(case=case, rings=len(rings), standard="yes (legal standard per ring)",
               water_rise_cm_per_yr=f"{min(m.data[r]['eta'] for r in rings):.2f}-{max(m.data[r]['eta'] for r in rings):.2f}",
               median_return_period_now=round(float(np.median([1/m.data[r]["P0"] for r in rings]))),
               median_alpha_per_m=round(100*float(np.median([m.data[r]["alpha"] for r in rings])), 1),
               cost_of_ignoring_uncertainty_pct=ignore_cost(rings))
    for std, label in (("without standards", "no standard"), ("with standards", "with standard")):
        for p in ("risk-neutral", "risk-averse"):
            row[f"shift {label} {p} (%)"], row["below_average_rings"] = nl_shift(rings, std, p)
    rows.append(row); print(row, flush=True)

cap = {r["system"]: float(r["cost_of_ignoring_uncertainty_pct"]) for r in read("check_probability_cap.csv") if "capped" in r["evaluation"]}
import france_coast as fc
fc.setup(False)
coast = [r for r in read("france_coast", "sweep.csv")]
cs = lambda std, p: float(next(r for r in coast if r["standard"] == std and r["planner"] == p)["equity change below average (%)"])
rows.append(dict(case="C French coast", rings=len(fc.sites), standard="no (local choice)", water_rise_cm_per_yr="0.67",
                 median_return_period_now=100, median_alpha_per_m=round(100*float(np.median([a for _, a in fc.sites.values()])), 1),
                 cost_of_ignoring_uncertainty_pct=cap["French coast, base (+60 cm by 2100)"],
                 **{"shift no standard risk-neutral (%)": cs("none", "risk-neutral"), "shift no standard risk-averse (%)": cs("none", "risk-averse"),
                    "shift with standard risk-neutral (%)": cs("1/2000", "risk-neutral"), "shift with standard risk-averse (%)": cs("1/2000", "risk-averse")},
                 below_average_rings=sum(m.kinds[r]["income"] == "below average" for r in m.rings)))
import france_vals as fv
fv.setup(False)
lo = {(r["standards"], r["planner"]): float(r["change e=1.2, gap x5 (%)"]) for r in read("france", "vals_by_kind.csv") if r["group"] == "below average"}
rows.append(dict(case="D Loire", rings=len(fv.vals), standard="no (local choice)", water_rise_cm_per_yr="0",
                 median_return_period_now=round(float(np.median([T for _, T, _, _ in fv.vals.values()]))),
                 median_alpha_per_m=round(100*m.data[901]["alpha"], 1), cost_of_ignoring_uncertainty_pct=cap["Loire, 4 vals"],
                 **{"shift no standard risk-neutral (%)": lo[("no standard (French practice)", "risk-neutral")],
                    "shift no standard risk-averse (%)": lo[("no standard (French practice)", "risk-averse")],
                    "shift with standard risk-neutral (%)": lo[("Dutch-style 1/1250 standard", "risk-neutral")],
                    "shift with standard risk-averse (%)": lo[("Dutch-style 1/1250 standard", "risk-averse")]},
                 below_average_rings=2))
for r in rows[2:]: print(r)
m.results_dir = res; m.write("four_cases.csv", rows)
