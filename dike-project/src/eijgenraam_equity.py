"""Equity-weighted, multi-ring version of eijgenraam_mordm.py.

The model equations and ring parameters are unchanged: eijgenraam() and data come
from the working copy. New here: several rings, equity weights, ring "kinds", a shared
budget, the safety standard, and a dynamic program (DP) used as a benchmark for NSGAII.
Run from dike-project: ../venv/bin/python src/eijgenraam_equity.py [nfe] [--no-standard] [--rings 11,16,44]
"""
import csv
import math
import os
import random
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rhodium import *
from rhodium.optimization import _to_problem
from platypus import Solution, InjectedPopulation, EpsilonBoxArchive

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from eijgenraam_mordm_working import data, eijgenraam, evaluate_ring

def option(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default

##==============================================================================
## Rings: incomes, land use and kinds (built by data/build_ring_data.py)
##------------------------------------------------------------------------------
with open(os.path.join(here, "..", "data", "ring_data.csv")) as f:
    ring_data = {int(r["ring"]): r for r in csv.DictReader(f)}
rings = [int(r) for r in option("--rings").split(",")] if option("--rings") else sorted(r for r in ring_data if r in data)
national_income = 30.8                            # k€ per inhabitant, CBS 85318NED, Netherlands 2022
income = {r: float(ring_data[r]["income_keur"]) for r in rings}
# share of residential / commercial / industrial land (ha), used to split losses.
# ASSUMPTION: a flood costs the same per hectare of each of the three uses.
shares = {r: tuple(float(ring_data[r][k]) for k in ("share_res", "share_com", "share_ind")) for r in rings}
uses = ("residential", "commercial", "industrial")

# Kinds of rings (each ring belongs to one group of every dimension)
kinds = {r: {"income": "below average" if income[r] < national_income else "above average",
             "area": "urban" if float(ring_data[r]["density_per_km2"]) >= 1000 else "rural",
             "economy": "industrial" if shares[r][2] >= 0.30 else "mostly residential",
             "standard": "1/2000" if data[r]["max_Pf"] < 1/1500 else "1/1250"} for r in rings}

# Equity weight of a ring: only residential losses are weighted by income, w = (ybar/y)^epsilon.
# gap > 1 stretches the income gaps (stylized case); note it only multiplies epsilon.
def equity_weight(ring, epsilon, gap=1):
    w = (national_income / income[ring])**(epsilon*gap)
    return shares[ring][0]*w + (1 - shares[ring][0])

##==============================================================================
## Fast copy of eijgenraam() (same equations, vectorized flood probability);
## checked against the original at the start of the run
##------------------------------------------------------------------------------
T, delta, gamma, rho = 300, 0.04, 0.035, 0.015    # same values as the original script

def fast_eval(ring, Xs, Ts, **overrides):
    p = dict(data[ring]); p.update(overrides)
    times = [int(sum(Ts[:i+1])) for i in range(len(Ts)) if sum(Ts[:i+1]) < T]
    Xs = list(Xs[:len(times)])
    if not times: times, Xs = [0], [0]
    if times[0] > 0: times.insert(0, 0); Xs.insert(0, 0)
    S0, beta, theta = p["P0"]*p["V0"], p["alpha"]*p["eta"] + gamma - rho, p["alpha"] - p["zeta"]
    cum = np.concatenate([[0.0], np.cumsum(Xs)])  # cum[i] = height before raise i (Xs may be shorter than times)
    investment = sum(0 if x == 0 else (p["c"] + p["b"]*x)*math.exp(p["lam"]*(h + x))*math.exp(-delta*t)
                     for x, h, t in zip(Xs, cum, times))
    k = beta - delta
    losses = sum(math.exp(-theta*cum[i+1])*(math.exp(k*times[i+1]) - math.exp(k*times[i])) for i in range(len(Xs) - 1))
    if times[-1] < T: losses += math.exp(-theta*cum[-1])*(math.exp(k*T) - math.exp(k*times[-1]))
    losses = losses*S0/k + S0*math.exp(beta*T)*math.exp(-theta*cum[-1])*math.exp(-delta*T)/delta
    t = np.arange(T + 1)
    height = cum[np.minimum(np.searchsorted(times, t, side="right"), len(Xs))]
    pf = p["P0"]*np.exp(p["alpha"]*p["eta"]*t)*np.exp(-p["alpha"]*height)
    return (investment, losses, investment + losses, 1 - np.prod(1 - pf), pf.mean(), pf.max())

##==============================================================================
## Benchmark: dynamic programming for one ring (state = height, decision = raise)
##------------------------------------------------------------------------------
# Safety standard (Eijgenraam data, max_Pf): maximum yearly flood probability, in every year
enforce_standard = "--no-standard" not in sys.argv
dt, dh, hmax = 1, 2, 800                          # grid: years, cm, cm
heights = np.arange(0, hmax + dh, dh)

def standard(ring):
    return data[ring]["max_Pf"]*(1 + 1e-9)

def flood_probability(ring, t, h, **overrides):
    d = dict(data[ring]); d.update(overrides)
    return d["P0"]*np.exp(d["alpha"]*(d["eta"]*t - h))

def solve_dp(ring, w=1.0, mu=1.0, **overrides):
    """Minimize mu*investment + w*losses; returns the policy (Xs, waiting times Ts).
    overrides: parameter values replacing the ring's data (e.g. P0, eta)."""
    d = dict(data[ring]); d.update(overrides)
    beta, theta = d["alpha"]*d["eta"] + gamma - rho, d["alpha"] - d["zeta"]
    k, S0 = beta - delta, d["P0"]*d["V0"]
    damage = w*S0*np.exp(-theta*heights)          # multiplies the time part of the losses
    u = heights[None, :] - heights[:, None]       # row: height before, column: height after
    cost = np.where(u > 0, (d["c"] + d["b"]*u)*np.exp(d["lam"]*heights[None, :]), np.where(u == 0, 0.0, np.inf))
    value = damage*math.exp(k*T)/delta            # salvage term
    choice = []
    for t in range(T - dt, -1, -dt):
        after = damage*(math.exp(k*(t + dt)) - math.exp(k*t))/k + value
        if enforce_standard:                      # heights that break the standard are not allowed
            unsafe = flood_probability(ring, t, heights, **overrides) > standard(ring)
            if t == T - dt: unsafe |= flood_probability(ring, T, heights, **overrides) > standard(ring)
            after = np.where(unsafe, np.inf, after)
        total = mu*math.exp(-delta*t)*cost + after[None, :]
        choice.append(total.argmin(axis=1))
        value = total.min(axis=1)
    i, last, Xs, Ts = 0, 0, [], []
    for n, best in enumerate(reversed(choice)):
        j = best[i]
        if j > i:
            Xs.append(float(heights[j] - heights[i])); Ts.append(n*dt - last); last = n*dt
            i = j
    return Xs, Ts, value[0]

##==============================================================================
## Shared budget: frontier of each ring, then best combination under the budget
##------------------------------------------------------------------------------
def frontier(ring):
    # DP solutions for many weights, plus slightly lower/higher raises so that the
    # budget can be spent closely (yearly timing alone makes investment lumpy)
    policies = {((), (0,))}
    for w in np.exp(np.linspace(math.log(0.02), math.log(20), 120)):
        Xs, Ts, _ = solve_dp(ring, w)
        assert sum(Xs) < hmax
        for f in np.linspace(0.92, 1.08, 9):
            policies.add((tuple(round(x*f, 2) for x in Xs), tuple(Ts)))
    points = []
    for X, Ts in policies:
        out = fast_eval(ring, list(X), list(Ts))
        if not enforce_standard or out[5] <= standard(ring):
            points.append((list(X), list(Ts), out[0], out[1]))
    points.sort(key=lambda p: (p[2], p[3]))
    out = []
    for p in points:                              # keep the non-dominated ones
        if not out or p[3] < out[-1][3]: out.append(p)
    return out

def allocate(fronts, weights, budget, unit=0.1):
    """Minimize the weighted losses of all rings subject to total investment <= budget.
    Exact knapsack over the frontiers, with investments rounded up to `unit` M€.
    Returns None if no combination fits in the budget."""
    nb = int(budget/unit) + 1
    best, choices = np.zeros(nb), []
    for r in rings:
        new, choice = np.full(nb, np.inf), np.zeros(nb, dtype=int)
        for i, p in enumerate(fronts[r]):
            c = math.ceil(p[2]/unit - 1e-9)
            if c >= nb: continue
            v = best[:nb - c] + weights[r]*p[3]
            better = v < new[c:]
            new[c:][better] = v[better]; choice[c:][better] = i
        choices.append(choice); best = new
    if best[-1] == np.inf: return None
    chosen, b = {}, nb - 1
    for r, choice in reversed(list(zip(rings, choices))):
        i = choice[b]; chosen[r] = fronts[r][i]; b -= math.ceil(fronts[r][i][2]/unit - 1e-9)
    return chosen

##==============================================================================
## Create the multi-ring model in Rhodium: investment + one objective per community
##------------------------------------------------------------------------------
def eijgenraam_rings(**levers):
    total, loss_by_use, worst = 0.0, [0.0, 0.0, 0.0], 0.0
    for r in rings:
        out = fast_eval(r, list(levers["X%d" % r]), list(levers["T%d" % r]))
        total += out[0]
        for i in range(3): loss_by_use[i] += shares[r][i]*out[1]
        worst = max(worst, out[5]/data[r]["max_Pf"])   # > 1 if a standard is broken
    return (total, *loss_by_use, worst)

def run_nsga(nfe, seed, seeds=()):
    """NSGAII as in the original script. seeds: one (Xs, Ts) per ring, injected in the first population.
    Levers have length 6 as in the original, or more if a seed policy needs more raises."""
    length = max([6] + [len(Xs) for policy in seeds for Xs, Ts in policy])
    random.seed(seed)
    model = Model(eijgenraam_rings)
    model.parameters = [Parameter(f"{v}{r}") for r in rings for v in "XT"]
    model.responses = [Response("TotalInvestment", Response.MINIMIZE)] + \
                      [Response("Loss" + u.capitalize(), Response.MINIMIZE) for u in uses] + \
                      [Response("WorstStandardRatio", Response.INFO)]   # max over rings of max_pf / standard
    model.constraints = [Constraint("TotalInvestment <= 20000.0")]
    if enforce_standard:
        model.constraints += [Constraint("WorstStandardRatio <= 1.000000001")]
    model.levers = []
    for r in rings:
        model.levers += [RealLever("X%d" % r, 0, 500, length=length), RealLever("T%d" % r, 0, 300, length=length)]
    problem = _to_problem(model)[0]
    injected = []
    for policy in seeds:                          # lever order: X, T for each ring
        x = []
        for Xs, Ts in policy:
            x += pad(Xs, 0.0, length) + pad(Ts, 300.0, length)
        s = Solution(problem); s.variables[:] = x; injected.append(s)
    # archive: keeps every good solution found (the population alone loses some);
    # epsilons = resolution in M€ for investment and each community's losses
    archive = EpsilonBoxArchive([10.0, 5.0, 1.0, 5.0])
    return optimize(model, "NSGAII", nfe, population_size=200, generator=InjectedPopulation(injected), archive=archive)

def pad(values, fill, length):
    return [float(v) for v in values] + [fill]*(length - len(values))

##==============================================================================
## Run
##------------------------------------------------------------------------------
def describe(ring, Xs, Ts, inv, loss):
    out = fast_eval(ring, list(Xs), list(Ts))
    h, t0 = (Xs[0], Ts[0]) if Xs else (0, 0)
    pf = flood_probability(ring, t0, h)           # flood probability just after the first raise
    return dict(ring=ring, name=ring_data[ring]["name"], first_raise_cm=round(h), first_year=t0, n_raises=len(Xs),
                investment=round(inv, 1), loss=round(loss, 1), pf_after_first=f"1/{1/pf:,.0f}", max_pf=f"1/{1/out[5]:,.0f}")

def write(name, rows):
    with open(os.path.join(results_dir, name), "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)

if __name__ == "__main__":
    numbers = [a for a in sys.argv[1:] if a.isdigit()]
    nfe = int(numbers[0]) if numbers else 20000
    results_dir = os.path.join(here, "..", "results", f"{len(rings)}rings", "standard" if enforce_standard else "no_standard")
    os.makedirs(results_dir, exist_ok=True)
    print(len(rings), "rings; safety standard enforced:", enforce_standard)

    # 0. the fast copy gives the same numbers as the original eijgenraam()
    rng = np.random.default_rng(0)
    for _ in range(300):
        r = int(rng.choice(rings)); n = int(rng.integers(0, 7))
        Xs, Ts = list(rng.uniform(0, 200, n)), list(rng.uniform(0, 120, n))
        if rng.random() < 0.2: Xs = Xs[:int(rng.integers(0, n + 1))]   # also lists of different lengths
        assert np.allclose(fast_eval(r, Xs, Ts), evaluate_ring(r, list(Xs), list(Ts)), rtol=1e-9, atol=1e-12)

    # kinds of rings
    write("0_ring_kinds.csv", [dict(ring=r, name=ring_data[r]["name"], income_keur=income[r],
                                    density_per_km2=ring_data[r]["density_per_km2"], share_res=shares[r][0],
                                    share_ind=shares[r][2], **kinds[r]) for r in rings])

    # 1. unweighted optimum of each ring, from the DP
    base, rows = {}, []
    for r in rings:
        Xs, Ts, v = solve_dp(r)
        inv, loss = fast_eval(r, Xs, Ts)[:2]
        assert abs(v - inv - loss) < 1e-6*v      # DP and the original function agree
        base[r] = (inv, loss)
        rows.append(dict(**describe(r, Xs, Ts, inv, loss), **kinds[r]))
    write("1_unweighted_by_ring.csv", rows)

    # 2. weights, without a budget
    cases = [("e=0", 0, 1), ("e=1.2", 1.2, 1), ("e=2", 2, 1), ("e=1.2, gap x3", 1.2, 3), ("e=1.2, gap x5", 1.2, 5)]
    rows = []
    for name, e, g in cases:
        for r in rings:
            w = equity_weight(r, e, g)
            Xs, Ts, _ = solve_dp(r, w)
            inv, loss = fast_eval(r, Xs, Ts)[:2]
            rows.append(dict(case=name, weight=round(w, 3), **describe(r, Xs, Ts, inv, loss)))
    write("2_weights_no_budget.csv", rows)

    # 3. shared budget, as a share of the unweighted optimal investment of all rings.
    # With the standard, each ring must invest a minimum: budgets go from the optimum down
    # to 1/3 of the way to that minimum.
    fronts = {r: frontier(r) for r in rings}
    total = sum(v[0] for v in base.values())
    minimum = sum(fronts[r][0][2] for r in rings)
    print("optimal investment", round(total, 1), "minimum investment", round(minimum, 1))
    budgets = [1.0, (minimum + 2/3*(total - minimum))/total, (minimum + 1/3*(total - minimum))/total] \
              if enforce_standard else [1.0, 0.75, 0.5]
    alloc, community, by_kind = [], [], []
    for share_b in budgets:
        for name, e, g in cases:
            w = {r: equity_weight(r, e, g) for r in rings}
            chosen = allocate(fronts, w, share_b*total)
            for r in rings:
                alloc.append(dict(budget=f"{share_b:.0%}", case=name, weight=round(w[r], 3), **describe(r, *chosen[r])))
            row = dict(budget=f"{share_b:.0%}", case=name, total_investment=round(sum(p[2] for p in chosen.values()), 1),
                       total_loss=round(sum(p[3] for p in chosen.values()), 1))
            for i, u in enumerate(uses):
                row["loss_" + u] = round(sum(shares[r][i]*chosen[r][3] for r in rings), 1)
            community.append(row)
            for dim in kinds[rings[0]]:
                for group in sorted({kinds[r][dim] for r in rings}):
                    members = [r for r in rings if kinds[r][dim] == group]
                    by_kind.append(dict(budget=f"{share_b:.0%}", case=name, dimension=dim, group=group, n_rings=len(members),
                                        investment=round(sum(chosen[r][2] for r in members), 1),
                                        loss=round(sum(chosen[r][3] for r in members), 1)))
    write("3_budget_by_ring.csv", alloc)
    write("4_budget_by_community.csv", community)
    write("6_budget_by_kind.csv", by_kind)

    # 4. NSGAII (investment + 3 community losses) against the DP frontier, from a random start and from DP solutions
    front_dp, seeds = [], []
    for b in np.linspace(0.3, 1.6, 27)*total:
        c = allocate(fronts, {r: 1 for r in rings}, b)
        if c is None: continue
        front_dp.append((sum(p[2] for p in c.values()), sum(p[3] for p in c.values())))
        seeds.append([(c[r][0], c[r][1]) for r in rings])
    nsga, rows = {}, []
    for start, sd in (("random", ()), ("DP seeds", seeds)):
        ns = run_nsga(nfe, 1, sd)
        nsga[start] = np.array([[p["TotalInvestment"], sum(p["Loss" + u.capitalize()] for u in uses)] for p in ns]).reshape(-1, 2)
        rows += [dict(start=start, TotalInvestment=p["TotalInvestment"], **{"Loss" + u.capitalize(): p["Loss" + u.capitalize()] for u in uses})
                 for p in ns]
        best = nsga[start].sum(axis=1).min() if len(ns) else np.nan
        print(start, "NSGAII best total cost", round(best, 1), "DP", round(sum(sum(v) for v in base.values()), 1), "n", len(ns))
    if rows: write("5_nsga_policies.csv", rows)

    # figures
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for start, color in (("random", "#9c9c9c"), ("DP seeds", "#f47230")):
        if len(nsga[start]):
            ax.scatter(nsga[start][:, 0], nsga[start][:, 1], s=14, color=color, label=f"NSGAII, {start} start")
        else:
            ax.scatter([], [], s=14, color=color, label=f"NSGAII, {start} start: no feasible plan")
    ax.plot(*zip(*front_dp), color="#257de0", lw=2, label="DP benchmark")
    xs = [x for x, _ in front_dp] + [x for v in nsga.values() for x in v[:, 0]]
    ax.set(xlabel=f"Total discounted investment, {len(rings)} rings (M€)", ylabel=f"Total expected losses, {len(rings)} rings (M€, log)",
           yscale="log", xlim=(0.9*min(xs), min(max(xs), 3*total)*1.02))
    ax.legend(frameon=False); fig.tight_layout()
    fig.savefig(os.path.join(results_dir, "fig1_nsga_vs_dp.png"), dpi=200)

    # change in each ring's investment vs e=0, against its income
    shown = [("e=1.2", "#257de0", "o"), ("e=2", "#f47230", "s"), ("e=1.2, gap x5", "#00b894", "^")]
    fig, axs = plt.subplots(1, len(budgets), figsize=(11, 4), sharey=True)
    for ax, b in zip(axs, [f"{x:.0%}" for x in budgets]):
        base_b = {x["ring"]: x["investment"] for x in alloc if x["budget"] == b and x["case"] == "e=0"}
        for case, color, marker in shown:
            pts = [(income[x["ring"]], 100*(x["investment"]/base_b[x["ring"]] - 1)) for x in alloc
                   if x["budget"] == b and x["case"] == case and base_b[x["ring"]] > 1]
            ax.scatter(*zip(*pts), s=40, color=color, marker=marker, label=case, edgecolor="white", linewidth=0.5)
        ax.axhline(0, color="#cccccc", lw=1, zorder=0); ax.axvline(national_income, color="#cccccc", lw=1, ls="--", zorder=0)
        ax.set_title(f"Budget = {b} of the optimum", fontsize=11); ax.set_xlabel("Ring income (k€ per inhabitant)")
    axs[0].set_ylabel("Change in ring investment vs e=0 (%)")
    axs[0].legend(frameon=False, fontsize=9); fig.tight_layout()
    fig.savefig(os.path.join(results_dir, "fig2_reallocation.png"), dpi=200)
