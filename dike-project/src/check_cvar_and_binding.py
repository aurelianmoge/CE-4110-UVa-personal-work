"""Two checks on the risk x equity result (uses eijgenraam_uncertainty.py), with standards.

1. Stability of the risk-averse (CVaR 95%) benchmark: cvar_policy() is a local search started
   from the risk-neutral plan. Here it is restarted from other sets of "worst" SOWs (worst SOWs of the
   deterministic plan, highest water-level rise, random sets), for e=0 and e=1.2 gap x5.
   If the equity effect (change in investment by income group) is similar across starts, it is not an
   artefact of the starting point.
2. Ring by ring: how far the standard pushes each ring above its economic plan.
   economic plan = same planner, same weights, same worst-SOW set (for CVaR), but no standard.
   gap = investment with standard / economic investment - 1 (0: the standard does not bind).
Run from dike-project: ../venv/bin/python src/check_cvar_and_binding.py
Writes results/21rings/check_cvar_starts.csv and check_binding_by_ring.csv"""
import os
import numpy as np
import eijgenraam_uncertainty as u

m, rings, n_sows = u.m, u.rings, u.n_sows
m.enforce_standard = True
base = os.path.join(m.here, "..", "results", "21rings")
n_worst = max(1, int(round((1 - u.cvar_level)*n_sows)))
cases = (("e=0", 0.0, 1), ("e=1.2, gap x5", 1.2, 5))

def totals(policy, weights):
    inv, total = 0.0, np.zeros(n_sows)
    for r in rings:
        i, loss, _ = u.eval_sows(r, *policy[r]); inv += i; total += weights[r]*loss
    return inv, total

def worst_q(total):
    q = np.zeros(n_sows); q[np.argsort(total)[-n_worst:]] = 1/n_worst
    return q

def cvar_search(weights, q, iterations=30):
    """Same loop as cvar_policy(), from a given set of worst SOWs q (None: risk-neutral start).
    Returns objective, policy, and the worst-SOW set q the best policy was solved with."""
    best, seen = (np.inf, None, None), set()
    for _ in range(iterations):
        policy = {r: u.robust_policy(r, weights[r], q) for r in rings}
        inv, total = totals(policy, weights)
        objective = inv + u.cvar(total)
        if objective < best[0]: best = (objective, policy, q)
        worst = tuple(sorted(np.argsort(total)[-n_worst:]))
        if worst in seen: break
        seen.add(worst)
        q = worst_q(total)
    return best

def write_rows(name, rows):
    """m.write for rows with different columns (missing values left empty)."""
    keys = list(dict.fromkeys(k for r in rows for k in r))
    m.write(name, [{k: r.get(k, "") for k in keys} for r in rows])

if __name__ == "__main__":
    rng = np.random.default_rng(7)
    starts = {"risk-neutral plan (default)": None,
              "highest water-level rise": worst_q(u.f_eta),
              **{f"random set {i}": worst_q(rng.random(n_sows)) for i in range(1, 4)}}
    groups = {g: [r for r in rings if m.kinds[r]["income"] == g] for g in ("below average", "above average")}
    rows, found = [], {}
    for case, e, g in cases:
        weights = {r: m.equity_weight(r, e, g) for r in rings}
        w0 = {r: m.equity_weight(r, 0.0) for r in rings}
        det = {r: tuple(m.solve_dp(r, weights[r])[:2]) for r in rings}
        starts["worst SOWs of the deterministic plan"] = worst_q(totals(det, w0)[1])
        for start, q in starts.items():
            obj, policy, q_best = cvar_search(weights, q)
            found[(case, start)] = (policy, q_best)
            inv = {r: u.eval_sows(r, *policy[r])[0] for r in rings}
            rows.append(dict(case=case, start=start, objective=round(obj, 1), investment=round(sum(inv.values()), 1),
                             **{f"investment {gr}": round(sum(inv[r] for r in rs), 1) for gr, rs in groups.items()}))
            print(rows[-1], flush=True)
    # equity effect by start: change e=0 -> gap x5 within the same start
    for row in rows:
        if row["case"] == "e=0": continue
        ref = next(x for x in rows if x["case"] == "e=0" and x["start"] == row["start"])
        for gr in groups:
            row[f"change {gr} (%)"] = round(100*(row[f"investment {gr}"]/ref[f"investment {gr}"] - 1), 1)
    m.results_dir = base
    write_rows("check_cvar_starts.csv", rows)

    # 2. ring by ring, default start
    out = []
    for case, e, g in cases:
        weights = {r: m.equity_weight(r, e, g) for r in rings}
        plans = {"risk-neutral": ({r: u.robust_policy(r, weights[r]) for r in rings}, None),
                 "risk-averse": found[(case, "risk-neutral plan (default)")]}
        for planner, (policy, q) in plans.items():
            for r in rings:
                inv = u.eval_sows(r, *policy[r])[0]
                econ = u.eval_sows(r, *u.solve_dp_expected(r, weights[r], None, q)[:2])[0]
                out.append(dict(case=case, planner=planner, ring=r, name=m.ring_data[r]["name"], income=m.kinds[r]["income"],
                                weight=round(weights[r], 3), investment=round(inv, 1), economic_investment=round(econ, 1),
                                gap_pct=round(100*(inv/econ - 1), 1) if econ > 0 else None))
    for row in out:                               # equity response of each ring
        if row["case"] == "e=0": continue
        ref = next(x for x in out if x["case"] == "e=0" and x["planner"] == row["planner"] and x["ring"] == row["ring"])
        row["change_vs_e0"] = round(row["investment"] - ref["investment"], 1)
        row["gap_pct_at_e0"] = ref["gap_pct"]
    write_rows("check_binding_by_ring.csv", out)
    for planner in ("risk-neutral", "risk-averse"):
        sel = [x for x in out if x["case"] == "e=0" and x["planner"] == planner]
        gaps = [x["gap_pct"] for x in sel if x["gap_pct"] is not None]
        print(planner, "median gap above economic plan at e=0:", np.median(gaps), "%; rings with gap > 1%:", sum(x > 1 for x in gaps))
