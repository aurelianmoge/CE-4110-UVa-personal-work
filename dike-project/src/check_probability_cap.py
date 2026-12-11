"""The Eijgenraam loss term has no upper bound on the yearly flood probability P(t) = P0 exp(alpha (eta t - h)).
With fast sea-level rise and a plan that stops raising, P(t) passes 1 and the discounted losses become absurd
(france_coast_variants.py: +120 cm by 2100 gave a "cost of ignoring uncertainty" of about 2 million %).
Here the losses are re-evaluated with P capped at 1 (at most one flood per year), integrated numerically
(step 0.1 yr, same loss rate and tail as eval_sows: S(t) = min(P, 1) V0 exp((gamma - rho) t + zeta h)).
Check: without the cap the numerical losses match the analytic eval_sows.
Then the cost of ignoring uncertainty (deterministic plan for the median future vs risk-neutral plan, both evaluated
over the 500 futures, e=0, no standard) is recomputed with and without the cap for the three systems.
Run from dike-project: ../venv/bin/python src/check_probability_cap.py   Writes results/check_probability_cap.csv"""
import math
import os
import numpy as np
import eijgenraam_uncertainty as u
m = u.m
DT = 0.1

def losses_capped(ring, Xs, Ts, cap=True):
    d = u.data[ring]
    times = [int(sum(Ts[:i+1])) for i in range(len(Ts)) if sum(Ts[:i+1]) < u.T]
    Xs = list(Xs[:len(times)])
    if not times: times, Xs = [0], [0]
    if times[0] > 0: times.insert(0, 0); Xs.insert(0, 0)
    cum = np.concatenate([[0.0], np.cumsum(Xs)])
    t = np.arange(0, u.T, DT) + DT/2
    h = cum[np.searchsorted(times, t, side="right")]                  # height in force at time t
    P0, eta, V0 = d["P0"]*u.f_P0[ring], d["eta"]*u.f_eta, d["V0"]*u.f_V0[ring]
    P = P0[:, None]*np.exp(d["alpha"]*(eta[:, None]*t[None, :] - h[None, :]))
    if cap: P = np.minimum(P, 1.0)
    V = V0[:, None]*np.exp((m.gamma - m.rho)*t[None, :] + d["zeta"]*h[None, :])
    loss = (P*V*np.exp(-u.delta*t)[None, :]).sum(axis=1)*DT
    PT = P0*np.exp(d["alpha"]*(eta*u.T - cum[-1]))
    if cap: PT = np.minimum(PT, 1.0)
    return loss + PT*V0*math.exp((m.gamma - m.rho)*u.T + d["zeta"]*cum[-1])*math.exp(-u.delta*u.T)/u.delta

def cost_of_ignoring(label, rings):
    out = []
    det = {r: tuple(m.solve_dp(r, 1.0)[:2]) for r in rings}
    rn = {r: u.robust_policy(r, 1.0) for r in rings}
    for cap in (None, False, True):
        tot = {}
        for name, pol in (("deterministic", det), ("risk-neutral", rn)):
            inv = sum(u.eval_sows(r, *pol[r])[0] for r in rings)
            if cap is None: loss = sum(u.eval_sows(r, *pol[r])[1] for r in rings)
            else: loss = sum(losses_capped(r, *pol[r], cap) for r in rings)
            tot[name] = inv + loss.mean()
        out.append(dict(system=label, evaluation={None: "analytic (eval_sows)", False: "numerical, no cap", True: "numerical, P capped at 1"}[cap],
                        total_cost_deterministic=round(tot["deterministic"], 1), total_cost_risk_neutral=round(tot["risk-neutral"], 1),
                        cost_of_ignoring_uncertainty_pct=round(100*(tot["deterministic"]/tot["risk-neutral"] - 1), 1)))
        print(out[-1], flush=True)
    return out

if __name__ == "__main__":
    rows = []
    m.enforce_standard = False
    rows += cost_of_ignoring("Netherlands, 21 rings", list(m.rings))
    import france_vals as fv
    fv.setup(False); rows += cost_of_ignoring("Loire, 4 vals", list(m.rings))
    import france_coast as fc
    fc.setup(False); rows += cost_of_ignoring("French coast, base (+60 cm by 2100)", list(m.rings))
    fc.setup(False, eta=1.33); rows += cost_of_ignoring("French coast, +120 cm by 2100", list(m.rings))
    m.results_dir = os.path.join(m.here, "..", "results"); m.write("check_probability_cap.csv", rows)
