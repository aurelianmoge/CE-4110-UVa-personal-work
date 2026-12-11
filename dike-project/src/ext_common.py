"""Shared helpers for the extension scripts (ext_*.py).
pf_path: yearly flood probability of a plan in every future (SOW x year), capped at 1.
people_flooded: expected number of people flooded over the first `years` years (not discounted).
total_cost: investment + expected losses (capped evaluator), unweighted, over the 500 futures."""
import os
import numpy as np
import eijgenraam_uncertainty as u
from check_probability_cap import losses_capped
m = u.m
res = os.path.join(m.here, "..", "results", "extensions")
os.makedirs(res, exist_ok=True)

def heights_by_year(Xs, Ts, years):
    times = [int(sum(Ts[:i+1])) for i in range(len(Ts)) if sum(Ts[:i+1]) < u.T]
    Xs = list(Xs[:len(times)])
    if not times: times, Xs = [0], [0]
    if times[0] > 0: times.insert(0, 0); Xs.insert(0, 0)
    cum = np.concatenate([[0.0], np.cumsum(Xs)])
    return cum[np.searchsorted(times, np.arange(years), side="right")]

def pf_path(ring, Xs, Ts, years=100):
    d = u.data[ring]
    h = heights_by_year(Xs, Ts, years)
    P0, eta = d["P0"]*u.f_P0[ring], d["eta"]*u.f_eta
    t = np.arange(years)
    return np.minimum(P0[:, None]*np.exp(d["alpha"]*(eta[:, None]*t[None, :] - h[None, :])), 1.0)

def people_flooded(ring, Xs, Ts, population, years=100):
    return pf_path(ring, Xs, Ts, years).sum(axis=1).mean()*population

def total_cost(policy, rings):
    return sum(u.eval_sows(r, *policy[r])[0] + losses_capped(r, *policy[r]).mean() for r in rings)

def write(name, rows):
    m.results_dir = res; m.write(name, rows)
