"""Planners: dynamic programs (DP) on a grid of heights, one site at a time.

  deterministic   plans for the median future only (all factors = 1), as Eijgenraam et al. (2014)
  risk_neutral    minimizes the expected total cost over the 500 futures (exact for the expectation)
  risk_averse     minimizes investment + CVaR 95% of the system's weighted losses (mean of the worst 5% of futures)

State = height already built (0 to 8 m, 2 cm steps), decision each year = how much to raise.
Weights w multiply the losses (equity weights). mu > 1 is a price on investment (Lagrange multiplier of a budget cap).

Standards and safety floors: a maximum yearly flood probability, met in at least 80% of futures (the reliability rule
of Garner & Keller 2018). The DP requires it in a stressed future (P0 and eta multiplied by a), with the smallest a
that gives 80% reliability (bisection).
"""
import math
import numpy as np
import model as m

DH, HMAX = 2, 800
GRID = np.arange(0, HMAX + DH, DH, dtype=float)
RELIABILITY = 0.80


def _cost(site):
    if not hasattr(site, "_cost"):
        u = GRID[None, :] - GRID[:, None]                     # row: height before, column: height after
        site._cost = np.where(u > 0, (site.c + site.b*u)*np.exp(site.lam*GRID[None, :]), np.where(u == 0, 0.0, np.inf))
    return site._cost


def _integral(rate, t):
    """int_t^{t+1} exp(rate s) ds, rate: futures, t: years -> futures x years."""
    rate = np.asarray(rate, dtype=float)[:, None]
    small = np.abs(rate) < 1e-12
    safe = np.where(small, 1.0, rate)
    return np.where(small, np.exp(rate*t), (np.exp(safe*(t + 1)) - np.exp(safe*t))/safe)


def dp(site, w=1.0, q=None, median=False, standard=None, stress=1.0, mu=1.0):
    """Returns (plan, value). q: probability of each future (None: all equal). median: plan for the median future."""
    if median:
        P0s, etas, V0s, q = np.array([site.P0]), np.array([site.eta]), np.array([site.V0]), np.array([1.0])
    else:
        P0s, etas, V0s = site.P0s, site.etas, site.V0s
        q = np.full(len(P0s), 1/len(P0s)) if q is None else q
    a, z, g, d = site.alpha, site.zeta, site.growth, site.delta
    S = P0s*V0s
    yearly = q @ (S[:, None]*_integral(a*etas + g - d, np.arange(m.T)[None, :]))      # expected loss factor per year
    salvage = (q @ (S*np.exp((a*etas + g)*m.T)))*math.exp(-d*m.T)/d
    damage = w*np.exp((z - a)*GRID)
    cost = _cost(site)
    value = damage*salvage
    choice = np.empty((m.T, len(GRID)), dtype=np.int32)
    for t in range(m.T - 1, -1, -1):
        after = damage*yearly[t] + value
        if standard is not None:
            pf = site.P0*stress*np.exp(a*(site.eta*stress*(t + 1) - GRID))
            after = np.where(pf > standard*(1 + 1e-9), np.inf, after)
        total = mu*math.exp(-d*t)*cost + after[None, :]
        choice[t] = total.argmin(axis=1)
        value = total[np.arange(len(GRID)), choice[t]]
    assert np.isfinite(value[0]), f"{site.name}: standard {standard} cannot be met below {HMAX} cm"
    plan, i = [], 0
    for t in range(m.T):
        j = choice[t][i]
        if j > i:
            plan.append((t, float(GRID[j] - GRID[i]))); i = j
    return plan, value[0]


def deterministic(site, w=1.0, standard=None, mu=1.0):
    return dp(site, w, median=True, standard=standard, mu=mu)[0]


def risk_neutral(site, w=1.0, standard=None, q=None, mu=1.0):
    if standard is None:
        return dp(site, w, q=q, mu=mu)[0]
    def attempt(a):
        plan = dp(site, w, q=q, standard=standard, stress=a, mu=mu)[0]
        return m.reliability(site, plan, standard), plan
    lo, hi = 0.25, 2.0                     # 2 = the largest factor drawn: the standard then holds in every future
    r, plan = attempt(lo)
    if r >= RELIABILITY: return plan
    r, best = attempt(hi)
    assert r >= RELIABILITY, (site.name, r)
    for _ in range(12):
        mid = math.sqrt(lo*hi)
        r, plan = attempt(mid)
        if r >= RELIABILITY: hi, best = mid, plan
        else: lo = mid
    return best


def risk_averse(sites, weights, standards=None, iterations=30):
    """Minimizes investment + CVaR 95% of the total weighted losses of the system. With the set of worst futures
    fixed, the problem splits into one DP per site (expectation over that set); so: solve, find the new worst
    futures, solve again, until the set repeats. A local optimum; keeps the best plan found."""
    standards = standards or {s.id: None for s in sites}
    n_worst = max(1, int(round(0.05*m.N_FUTURES)))
    q, best, seen = None, (np.inf, None), set()
    for _ in range(iterations):
        plans = {s.id: risk_neutral(s, weights[s.id], standards[s.id], q) for s in sites}
        total = sum(weights[s.id]*m.losses(s, plans[s.id]) for s in sites)
        objective = sum(m.investment(s, plans[s.id]) for s in sites) + m.cvar(total)
        if objective < best[0]: best = (objective, plans)
        worst = tuple(sorted(np.argsort(total)[-n_worst:]))
        if worst in seen: break
        seen.add(worst)
        q = np.zeros(m.N_FUTURES); q[list(worst)] = 1/n_worst
    return best[1]


def plan_all(planner, sites, weights=None, standards=None):
    """{site id: plan} for one planner over a system."""
    weights = weights or {s.id: 1.0 for s in sites}
    standards = standards or {s.id: None for s in sites}
    if planner == "risk-averse":
        return risk_averse(sites, weights, standards)
    f = {"deterministic": deterministic, "risk-neutral": risk_neutral}[planner]
    return {s.id: f(s, weights[s.id], standards[s.id]) for s in sites}
