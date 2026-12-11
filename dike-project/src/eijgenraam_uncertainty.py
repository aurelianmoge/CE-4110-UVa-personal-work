"""Uncertainty and risk aversion in the equity-weighted multi-ring model (uses eijgenraam_equity.py).

States of the world (SOWs), sampled once (fixed seed):
  - eta (structural water-level rise): factor log-uniform in [0.5, 2], the SAME for all rings (common climate)
  - P0 (initial flood probability):    factor log-uniform in [0.5, 2], independent per ring (dike condition)
  - V0 (loss if flooded):              factor uniform in [0.7, 1.3], independent per ring (exposure)
Benchmark (risk-neutral planner): DP minimizing investment + expected weighted losses over the SOWs,
exact for the expectation; the 80% reliability rule is met by requiring the standard under a stressed
future (P0 and eta multiplied by a), with the smallest a that gives 80% reliability (bisection).
NSGAII (started from DP solutions): total investment, expected equity-weighted losses,
CVaR 95% of equity-weighted losses (mean of the worst 5% of SOWs).
Constraint (with --no-standard: none): in every ring, the safety standard holds in at least 80% of SOWs.
Run from dike-project: ../venv/bin/python src/eijgenraam_uncertainty.py [nfe] [epsilon] [gap] [n_seeds] [--no-standard]
"""
import math
import os
import random
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import eijgenraam_equity as m
from rhodium import Model, Parameter, Response, Constraint, RealLever, optimize
from rhodium.optimization import _to_problem
from platypus import Solution, InjectedPopulation, EpsilonBoxArchive

n_sows, cvar_level, reliability = 500, 0.95, 0.80
rings, data, T, delta = m.rings, m.data, m.T, m.delta

##==============================================================================
## States of the world
##------------------------------------------------------------------------------
rng = np.random.default_rng(2026)
loguniform = lambda size: np.exp(rng.uniform(math.log(0.5), math.log(2), size))
f_eta = loguniform(n_sows)                                  # shared by all rings
f_P0 = {r: loguniform(n_sows) for r in rings}
f_V0 = {r: rng.uniform(0.7, 1.3, n_sows) for r in rings}

##==============================================================================
## Vectorized evaluation of one ring over all SOWs (same equations as eijgenraam())
##------------------------------------------------------------------------------
def eval_sows(ring, Xs, Ts):
    """Returns investment (same in all SOWs), losses per SOW, max yearly flood probability per SOW."""
    d = data[ring]
    times = [int(sum(Ts[:i+1])) for i in range(len(Ts)) if sum(Ts[:i+1]) < T]
    Xs = list(Xs[:len(times)])
    if not times: times, Xs = [0], [0]
    if times[0] > 0: times.insert(0, 0); Xs.insert(0, 0)
    cum = np.concatenate([[0.0], np.cumsum(Xs)])
    investment = sum(0 if x == 0 else (d["c"] + d["b"]*x)*math.exp(d["lam"]*(h + x))*math.exp(-delta*t)
                     for x, h, t in zip(Xs, cum, times))
    P0, eta, V0 = d["P0"]*f_P0[ring], d["eta"]*f_eta, d["V0"]*f_V0[ring]
    S0, beta, theta = P0*V0, d["alpha"]*eta + m.gamma - m.rho, d["alpha"] - d["zeta"]
    k = beta - delta
    losses = np.zeros(n_sows)
    for i in range(len(Xs) - 1):
        losses += math.exp(-theta*cum[i+1])*(np.exp(k*times[i+1]) - np.exp(k*times[i]))
    if times[-1] < T: losses += math.exp(-theta*cum[-1])*(np.exp(k*T) - np.exp(k*times[-1]))
    losses = losses*S0/k + S0*np.exp(beta*T)*math.exp(-theta*cum[-1])*math.exp(-delta*T)/delta
    # flood probability rises between raises, so its maximum is at the end of a period
    ends, hs = [], []
    for i in range(len(times)):
        end = (times[i+1] - 1) if i + 1 < len(times) else T
        if end >= times[i]: ends.append(end); hs.append(cum[min(i + 1, len(Xs))])
    ends, hs = np.array(ends), np.array(hs)
    pf_max = (P0[:, None]*np.exp(d["alpha"]*(eta[:, None]*ends[None, :] - hs[None, :]))).max(axis=1)
    return investment, losses, pf_max

def cvar(x, level=cvar_level):
    worst = np.sort(x)[-max(1, int(round((1 - level)*len(x)))):]
    return worst.mean()

##==============================================================================
## Multi-ring model in Rhodium
##------------------------------------------------------------------------------
def make_model(weights, length):
    def model_function(**levers):
        inv, weighted, reliab = 0.0, np.zeros(n_sows), 1.0
        for r in rings:
            i, loss, pf = eval_sows(r, list(levers["X%d" % r]), list(levers["T%d" % r]))
            inv += i; weighted += weights[r]*loss
            reliab = min(reliab, np.mean(pf <= m.standard(r)))
        return (inv, weighted.mean(), cvar(weighted), reliab)
    model = Model(model_function)
    model.parameters = [Parameter(f"{v}{r}") for r in rings for v in "XT"]
    model.responses = [Response("TotalInvestment", Response.MINIMIZE), Response("ExpectedLoss", Response.MINIMIZE),
                       Response("CVaRLoss", Response.MINIMIZE), Response("WorstReliability", Response.INFO)]
    model.constraints = [Constraint("TotalInvestment <= 50000.0")]
    if m.enforce_standard:
        model.constraints += [Constraint(f"WorstReliability >= {reliability}")]
    model.levers = []
    for r in rings:
        model.levers += [RealLever("X%d" % r, 0, 500, length=length), RealLever("T%d" % r, 0, 300, length=length)]
    return model

def run(weights, nfe, seed, seed_policies):
    random.seed(seed)
    length = max([6] + [len(Xs) for policy in seed_policies for Xs, Ts in policy])
    model = make_model(weights, length)
    problem = _to_problem(model)[0]
    injected = []
    for policy in seed_policies:
        x = []
        for Xs, Ts in policy:
            x += m.pad(Xs, 0.0, length) + m.pad(Ts, 300.0, length)
        s = Solution(problem); s.variables[:] = x; injected.append(s)
    archive = EpsilonBoxArchive([10.0, 5.0, 10.0])
    return optimize(model, "NSGAII", nfe, population_size=200, generator=InjectedPopulation(injected), archive=archive)

##==============================================================================
## Benchmark: DP on the expected losses over all SOWs (risk-neutral planner)
##------------------------------------------------------------------------------
def solve_dp_expected(ring, w=1.0, stress=None, q=None, mu=1.0):
    """Minimize mu * investment + w * expected losses over the SOWs (exact on the grid).
    mu > 1: price on investment (Lagrange multiplier of a budget cap; mu = 1: no cap).
    stress: the standard must hold for P0 and eta multiplied by stress (None: no standard).
    q: probability of each SOW in the expectation (None: all equal)."""
    q = np.full(n_sows, 1/n_sows) if q is None else q
    d, heights = data[ring], m.heights
    P0, eta, V0 = d["P0"]*f_P0[ring], d["eta"]*f_eta, d["V0"]*f_V0[ring]
    S0, beta, theta = P0*V0, d["alpha"]*eta + m.gamma - m.rho, d["alpha"] - d["zeta"]
    k = beta - delta
    t = np.arange(T + 1)
    growth = (S0[:, None]*np.exp(np.outer(k, t))/k[:, None])            # SOW x time
    c = q @ (growth[:, 1:] - growth[:, :-1])                             # expected loss factor of year t
    salvage = (q @ (S0*np.exp(beta*T)))*math.exp(-delta*T)/delta
    damage = w*np.exp(-theta*heights)
    u = heights[None, :] - heights[:, None]
    cost = np.where(u > 0, (d["c"] + d["b"]*u)*np.exp(d["lam"]*heights[None, :]), np.where(u == 0, 0.0, np.inf))
    value = damage*salvage
    choice = []
    for t in range(T - 1, -1, -1):
        after = damage*c[t] + value
        if stress is not None:
            pf = lambda tt: d["P0"]*stress*np.exp(d["alpha"]*(d["eta"]*stress*tt - heights))
            unsafe = pf(t) > m.standard(ring)
            if t == T - 1: unsafe |= pf(T) > m.standard(ring)
            after = np.where(unsafe, np.inf, after)
        total = mu*math.exp(-delta*t)*cost + after[None, :]
        choice.append(total.argmin(axis=1)); value = total.min(axis=1)
    i, last, Xs, Ts = 0, 0, [], []
    for n, best in enumerate(reversed(choice)):
        j = best[i]
        if j > i:
            Xs.append(float(heights[j] - heights[i])); Ts.append(n - last); last = n; i = j
    return Xs, Ts, value[0]

def robust_policy(ring, w=1.0, q=None):
    """Benchmark policy of one ring: cheapest stress level that meets the 80% reliability rule."""
    if not m.enforce_standard:
        return solve_dp_expected(ring, w, q=q)[:2]
    def reliab(a):
        Xs, Ts, _ = solve_dp_expected(ring, w, a, q)
        return np.mean(eval_sows(ring, Xs, Ts)[2] <= m.standard(ring)), (Xs, Ts)
    lo, hi = 0.25, 2.0                            # 2 = the largest factor sampled: the standard holds in every SOW
    r_lo, p_lo = reliab(lo)
    if r_lo >= reliability: return p_lo
    r_hi, p_hi = reliab(hi)
    assert r_hi >= reliability, (ring, r_hi)
    for _ in range(12):
        mid = math.sqrt(lo*hi)
        r, p = reliab(mid)
        if r >= reliability: hi, p_hi = mid, p
        else: lo = mid
    return p_hi

def cvar_policy(weights, iterations=30):
    """Risk-averse benchmark: minimize investment + CVaR 95% of the total weighted losses.
    CVaR = expected loss over the worst 5% of SOWs. With that set of SOWs fixed, the problem
    splits into one DP per ring; so: solve, find the new worst SOWs, solve again, until the set
    no longer changes (a local optimum, not guaranteed global). Keeps the best plan found."""
    n_worst = max(1, int(round((1 - cvar_level)*n_sows)))
    q, best, seen = None, (np.inf, None), set()
    for it in range(iterations):
        policy = {r: robust_policy(r, weights[r], q) for r in rings}
        inv, total = 0.0, np.zeros(n_sows)
        for r in rings:
            i, loss, _ = eval_sows(r, *policy[r]); inv += i; total += weights[r]*loss
        objective = inv + cvar(total)
        if objective < best[0]: best = (objective, policy)
        worst = tuple(sorted(np.argsort(total)[-n_worst:]))
        if worst in seen: break
        seen.add(worst)
        q = np.zeros(n_sows); q[list(worst)] = 1/n_worst
    print("CVaR benchmark: iterations", it + 1, "objective", round(best[0], 1), flush=True)
    return best[1]

def summarize(policy, weights):
    """policy: {ring: (Xs, Ts)} -> totals over the SOWs, and per-ring rows."""
    inv, weighted, unweighted, rows = 0.0, np.zeros(n_sows), np.zeros(n_sows), []
    for r in rings:
        i, loss, pf = eval_sows(r, *policy[r])
        inv += i; weighted += weights[r]*loss; unweighted += loss
        rows.append(dict(ring=r, name=m.ring_data[r]["name"], weight=round(weights[r], 3), investment=round(i, 1),
                         expected_loss=round(loss.mean(), 1), cvar95_loss=round(cvar(loss), 1),
                         reliability=round(np.mean(pf <= m.standard(r)), 3), **m.kinds[r]))
    total = dict(investment=round(inv, 1), expected_weighted_loss=round(weighted.mean(), 1), cvar95_weighted_loss=round(cvar(weighted), 1),
                 total_cost=round(inv + weighted.mean(), 1), expected_loss=round(unweighted.mean(), 1),
                 worst_ring_reliability=min(x["reliability"] for x in rows))
    return total, rows

##==============================================================================
## Run
##------------------------------------------------------------------------------
if __name__ == "__main__":
    numbers = [a for a in sys.argv[1:] if a.replace(".", "").isdigit()]
    nfe = int(numbers[0]) if numbers else 20000
    epsilon = float(numbers[1]) if len(numbers) > 1 else 0.0
    gap = float(numbers[2]) if len(numbers) > 2 else 1.0
    n_seeds = int(numbers[3]) if len(numbers) > 3 else 3
    name = f"e={epsilon:g}" + (f", gap x{gap:g}" if gap != 1 else "")
    m.results_dir = os.path.join(m.here, "..", "results", f"{len(rings)}rings", "uncertainty" + ("" if m.enforce_standard else "_no_standard"))
    os.makedirs(m.results_dir, exist_ok=True)
    weights = {r: m.equity_weight(r, epsilon, gap) for r in rings}
    tag = name.replace("=", "").replace(", ", "_").replace(" ", "")
    print(len(rings), "rings,", name, ", standard:", m.enforce_standard, ", SOWs:", n_sows, flush=True)

    # 0. checks: the vectorized evaluation equals the original eijgenraam() in each SOW,
    # and the expected-loss DP value equals the evaluated policy
    for r in rings[:5]:
        Xs, Ts = m.solve_dp(r)[:2]
        inv, loss, pf = eval_sows(r, Xs, Ts)
        for s in range(0, n_sows, 97):
            o = m.evaluate_ring(r, list(Xs), list(Ts), P0=data[r]["P0"]*f_P0[r][s], eta=data[r]["eta"]*f_eta[s], V0=data[r]["V0"]*f_V0[r][s])
            assert np.allclose([inv, loss[s], pf[s]], [o[0], o[1], o[5]], rtol=1e-9)
        Xs, Ts, v = solve_dp_expected(r, weights[r], 1.5)
        inv, loss, _ = eval_sows(r, Xs, Ts)
        assert abs(v - inv - weights[r]*loss.mean()) < 1e-6*v

    rows, by_ring = [], []
    def record(label, policy, seed=""):
        total, per_ring = summarize(policy, weights)
        rows.append(dict(case=name, policy=label, seed=seed, **total))
        by_ring.extend(dict(case=name, policy=label, seed=seed, **x) for x in per_ring)
        print(rows[-1], flush=True)

    # 1. reference: the deterministic optimum (no uncertainty), evaluated over the SOWs
    record("deterministic optimum", {r: tuple(m.solve_dp(r, weights[r])[:2]) for r in rings})

    # 2. benchmark: risk-neutral optimum under uncertainty (DP on expected losses)
    bench = {r: robust_policy(r, weights[r]) for r in rings}
    record("risk-neutral, DP benchmark", bench)

    # 2b. risk-averse benchmark: DP iterated on the worst 5% of SOWs
    bench_cvar = cvar_policy(weights)
    record("risk-averse (CVaR 95%), DP benchmark", bench_cvar)

    # 3. NSGAII started from DP solutions (benchmark for several weights on losses, and stressed
    # deterministic DPs), for several random seeds; picks the risk-neutral and risk-averse plans
    seed_policies = [[robust_policy(r, mult*weights[r]) for r in rings] for mult in (0.3, 0.5, 2, 3, 5, 10)] + [list(bench.values()), list(bench_cvar.values())]
    for s in (1.25, 1.5, 2.0):
        for w in (0.3, 1, 3):
            seed_policies.append([tuple(m.solve_dp(r, w*weights[r], P0=data[r]["P0"]*s, eta=data[r]["eta"]*s)[:2]) for r in rings])
    all_pts = []
    for seed in range(1, n_seeds + 1):
        ns = run(weights, nfe, seed, seed_policies)
        pts = np.array([[p["TotalInvestment"], p["ExpectedLoss"], p["CVaRLoss"]] for p in ns]).reshape(-1, 3)
        all_pts.append(pts)
        for label, col in (("risk-neutral, NSGAII", 1), ("risk-averse (CVaR 95%), NSGAII", 2)):
            p = ns[int(np.argmin(pts[:, 0] + pts[:, col]))]
            record(label, {r: (list(p["X%d" % r]), list(p["T%d" % r])) for r in rings}, seed)
    m.write(f"summary_{tag}.csv", rows)
    m.write(f"by_ring_{tag}.csv", by_ring)

    # figure: the trade-offs between investment, expected loss and CVaR (all seeds)
    pts = np.vstack(all_pts)
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
    sc = axs[0].scatter(pts[:, 0], pts[:, 1], c=pts[:, 2], s=14, cmap="viridis")
    axs[0].set(xlabel="Total discounted investment (M€)", ylabel="Expected weighted losses (M€, log)", yscale="log")
    fig.colorbar(sc, ax=axs[0], label="CVaR 95% of weighted losses (M€)")
    axs[1].scatter(pts[:, 1], pts[:, 2], s=14, color="#257de0", label="NSGAII plans")
    axs[1].set(xlabel="Expected weighted losses (M€, log)", ylabel="CVaR 95% (M€, log)", xscale="log", yscale="log")
    for label, marker in (("deterministic optimum", "x"), ("risk-neutral, DP benchmark", "D"), ("risk-averse (CVaR 95%), DP benchmark", "P"),
                          ("risk-averse (CVaR 95%), NSGAII", "s")):
        sel = [x for x in rows if x["policy"] == label]
        axs[1].scatter([x["expected_weighted_loss"] for x in sel], [x["cvar95_weighted_loss"] for x in sel], marker=marker, s=60,
                       color="#00b894" if "DP" in label else "#f47230", label=label)
    axs[1].legend(frameon=False, fontsize=9)
    fig.suptitle(f"{len(rings)} rings under uncertainty, {name}", fontsize=11); fig.tight_layout()
    fig.savefig(os.path.join(m.results_dir, f"fig_uncertainty_{tag}.png"), dpi=200)
