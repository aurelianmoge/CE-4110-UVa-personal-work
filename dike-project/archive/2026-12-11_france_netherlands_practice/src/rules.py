"""Decision rules: how agencies actually decide, simulated year by year in each future.

The agency never sees the future's parameters, only water levels. Observation of year t: the year's highest water
level relative to today's dike crest, Z_t = ln(P0)/alpha + eta t + G/alpha, G a standard Gumbel draw, so that
P(Z_t > h) ~ P0 exp(alpha (eta t - h)) as in the model. 30 years are observed before t = 0.

Updating rule (levers: target, horizon, every, margin, buffer). Every `every` years: fit a straight line to all the
levels observed so far; trend = slope + `margin` standard errors (planning for a high estimate); project the location
of the yearly maximum to t + horizon; the height needed there for a yearly flood probability `target` is
    h_req = location(t + horizon) - ln(target) / alpha.
If the dike is lower, raise it to h_req + buffer (built the same year). This one family covers:
    Dutch practice    target = legal standard, horizon 50 years (dikes are reinforced for 50 years), every 12 years
                      (national safety assessment cycle), margin 1 standard error (plans with a high scenario)
    adaptive control  target, horizon and buffer tuned (direct policy search, Garner & Keller 2018), every year

Fixed rule (French practice): keep today's flood probability up to 2100 under the official sea-level assumption
(the coastal risk plans: +60 cm by 2100, 0.67 cm/yr), decided now and never updated with observations; the same is
repeated every 75 years. The same plan in every future.
"""
import math
import numpy as np
import model as m

PAST, EULER = 30, 0.5772


def observations(site):
    G = np.random.default_rng([2027, site.id]).gumbel(size=(m.N_FUTURES, PAST + m.T))
    t = np.arange(-PAST, m.T)
    return np.log(site.P0s)[:, None]/site.alpha + site.etas[:, None]*t[None, :] + G/site.alpha


def updating(site, idx, target, horizon, every=1, margin=0.0, buffer=0.0):
    """Returns (heights per future and year, discounted investment per future) for the futures idx."""
    Z = observations(site)[idx]
    n, a = len(Z), site.alpha
    x = np.arange(-PAST, m.T, dtype=float)[None, :]
    cum = lambda v: np.concatenate([np.zeros((n, 1)), np.cumsum(np.broadcast_to(v, Z.shape), axis=1)], axis=1)
    S1, Sx, Sxx, Sy, Sxy, Syy = cum(np.ones_like(x)), cum(x), cum(x*x), cum(Z), cum(x*Z), cum(Z*Z)
    h, H, inv = np.zeros(n), np.empty((n, m.T)), np.zeros(n)
    for t in range(m.T):
        if t % every == 0:
            k = PAST + t                                         # years observed: -PAST .. t-1
            N, sx, sxx, sy, sxy, syy = S1[:, k], Sx[:, k], Sxx[:, k], Sy[:, k], Sxy[:, k], Syy[:, k]
            vx = sxx - sx*sx/N
            slope = (sxy - sx*sy/N)/vx
            icpt = (sy - slope*sx)/N
            ssr = np.maximum(syy - icpt*sy - slope*sxy, 0.0)
            se = np.sqrt(ssr/(N - 2)/vx)
            trend = np.maximum(slope + margin*se, 0.0)
            level_now = icpt + slope*t                           # fitted level at year t (the line through the data)
            location = level_now + trend*horizon - EULER/a
            need = location - math.log(target)/a
            go = h < need
            if go.any():
                u = need[go] + buffer - h[go]
                inv[go] += (site.c + site.b*u)*np.exp(site.lam*(h[go] + u))*math.exp(-site.delta*t)
                h[go] += u
        H[:, t] = h
    return H, inv


def dutch_practice(site, idx, standard=1/2000, horizon=50, every=12, margin=1.0):
    return updating(site, idx, target=standard, horizon=horizon, every=every, margin=margin)


def french_practice(site, eta_official=None, until=75):
    """Fixed plan: raise now to keep today's flood probability up to `until` years ahead with the official rise,
    then again every `until` years (no observation used)."""
    eta = site.eta if eta_official is None else eta_official
    return [(t, eta*until) for t in range(0, m.T, until)]
