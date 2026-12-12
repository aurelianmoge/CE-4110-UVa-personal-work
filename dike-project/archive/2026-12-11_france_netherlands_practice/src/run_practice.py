"""Question 3: how far is each country's practice from the optimum, and would the other country's rules do better?

Every plan is applied to both coasts and scored the same way. Plans that need training (the optimum, the tuned
adaptive rule, the local planner) use futures 0-249; all numbers are on the other 250 futures.

  optimum                     risk-neutral DP over the training futures, all damages counted (national view)
  planning for the median     the optimum for the median future only (Eijgenraam et al. 2014)
  Dutch practice              rules.dutch_practice: legal standard 1/2000, reassessed every 12 years, 50-year horizon
  French practice             rules.french_practice: keep today's flood probability up to 2100 under the official
                              sea-level rise (France: +60 cm by 2100; Netherlands: each ring's Eijgenraam rise)
  French practice, ~1 m       the same with the national adaptation trajectory (TRACC, about 1 m in 100 years)
  French target, Dutch updating  today's flood probability as the target, but reassessed every 12 years from the
                              observed water levels as in Dutch practice (separates the target from the updating)
  local planner, weight w     the optimum when the local authority counts only a share of the damages, relative to
                              its share of the investment: w = (share of damages it bears) / (1 - State subsidy).
                              The State pays on average 41% of flood-programme (PAPI) actions; most private damages
                              are paid by the national natural-disaster insurance. w is not known: swept 0.1-0.5.
  local planner, tax cap      France only: the same, with investment limited to what the flood tax (GEMAPI, at most
                              40 EUR per inhabitant a year) and the State subsidy can fund (tax_budget), w = 1 and 0.5
  adaptive (control)          the updating rule with target, horizon and buffer tuned (direct policy search)

Outcomes per site: investment; total cost = investment + expected losses (national view, all damages);
CVaR 95% of the total cost; total cost of the next 100 years only (investment and losses before year 100, no
tail: the official discount rates leave the far future almost undiscounted in the Netherlands, 2.25% - 2% growth);
return period over the next 100 years; expected deaths per century (residents x 1%
mortality); share of futures that meet 1/2000 in every year of the next 100 years.

Run from dike-project/src: ../../venv/bin/python run_practice.py [--systems NL,FR] [--delta 0.04] [--fr-cost-factor 7]
Writes results/practice/[tag/]by_site.csv"""
import math
import os
import sys
import numpy as np
from scipy.optimize import differential_evolution
import model as m
import planners as p
import rules

TRAIN, TEST = np.arange(0, 250), np.arange(250, 500)
Q_TRAIN = np.zeros(m.N_FUTURES); Q_TRAIN[TRAIN] = 1/len(TRAIN)
LOCAL_WEIGHTS = (0.1, 0.25, 0.5)
SUBSIDY, TAX_CAP = 0.41, 40.0        # State share of flood-programme actions; GEMAPI tax cap, EUR per inhabitant a year


def tax_budget(site):
    """Present value of the investment the flood tax can fund: 40 EUR a year forever per inhabitant of the
    communes (the legal population; borrowing allowed), plus the State subsidy on top: / (1 - 0.41). M EUR.
    An upper bound: the same tax also funds the care of rivers and wetlands."""
    return TAX_CAP*site.payers/site.delta/1e6/(1 - SUBSIDY)


def within_budget(site, w, budget):
    """The local planner's best plan whose investment fits the budget: a price mu >= 1 on investment
    (Lagrange multiplier), found by bisection. Returns (plan, mu)."""
    plan = p.risk_neutral(site, w, q=Q_TRAIN)
    if m.investment(site, plan) <= budget: return plan, 1.0
    lo, hi = 1.0, 2.0
    while m.investment(site, best := p.risk_neutral(site, w, q=Q_TRAIN, mu=hi)) > budget: lo, hi = hi, 2*hi
    for _ in range(25):
        mid = math.sqrt(lo*hi)
        plan = p.risk_neutral(site, w, q=Q_TRAIN, mu=mid)
        if m.investment(site, plan) <= budget: hi, best = mid, plan
        else: lo = mid
    return best, hi


def score(site, plan, inv):
    """plan: a plan or heights per test future; inv: investment (number or per test future)."""
    total = inv + m.losses(site, plan, idx=TEST)
    total100 = m.investment_paths(site, plan, len(TEST), 100) + m.losses(site, plan, idx=TEST, years=100)
    pf100 = m.flood_probability(site, plan, 100, cap=False, idx=TEST)
    return dict(investment_MEUR=round(float(np.mean(inv)), 2), total_cost_MEUR=round(total.mean(), 2),
                cvar95_total_cost_MEUR=round(m.cvar(total), 2), total_cost_100y_MEUR=round(total100.mean(), 2),
                return_period_next_100y=round(m.return_period(site, plan, idx=TEST)),
                deaths_per_century=round(m.deaths_per_century(site, plan, idx=TEST), 3),
                meets_1_2000_next_100y=round(float(np.mean(pf100.max(axis=1) <= 1/2000)), 3))


def tuned_adaptive(site):
    cost = lambda v: np.mean((lambda H, inv: inv + m.losses(site, H, idx=TRAIN))(
        *rules.updating(site, TRAIN, target=10**v[0], horizon=v[1], buffer=v[2])))
    best = differential_evolution(cost, [(-5, -1.5), (0, 100), (0, 200)], seed=7, maxiter=25, popsize=8,
                                  tol=1e-6, polish=False)
    return best.x


def plans(site):
    """Yields (plan name, levers, plan or heights, investment)."""
    opt = p.risk_neutral(site, q=Q_TRAIN)
    yield "optimum", "", opt, m.investment(site, opt)
    med = p.deterministic(site)
    yield "planning for the median", "", med, m.investment(site, med)
    H, inv = rules.dutch_practice(site, TEST)
    yield "Dutch practice", "1/2000, every 12 yr, 50 yr ahead", H, inv
    fr = rules.french_practice(site, 0.67 if site.country == "FR" else None)
    yield "French practice", "today's level to 2100, official rise", fr, m.investment(site, fr)
    H, inv = rules.updating(site, TEST, target=site.P0, horizon=50, every=12, margin=1.0)
    yield "French target, Dutch updating", "today's level, every 12 yr, 50 yr ahead", H, inv
    if site.country == "FR":
        tracc = rules.french_practice(site, 1.0)
        yield "French practice, ~1 m", "today's level to 2100, 1 cm/yr", tracc, m.investment(site, tracc)
    for w in LOCAL_WEIGHTS:
        loc = p.risk_neutral(site, w, q=Q_TRAIN)
        yield f"local planner, w={w:g}", f"w={w:g}", loc, m.investment(site, loc)
    if site.country == "FR":
        budget = tax_budget(site)
        for w in (1.0, 0.5):
            plan, mu = within_budget(site, w, budget)
            yield f"local planner, w={w:g}, tax cap", f"budget {budget:.0f} M EUR, price on investment {mu:.2f}", \
                plan, m.investment(site, plan)
    v = tuned_adaptive(site)
    H, inv = rules.updating(site, TEST, target=10**v[0], horizon=v[1], buffer=v[2])
    yield "adaptive (control)", f"target 1/{10**-v[0]:.0f}, {v[1]:.0f} yr ahead, buffer {v[2]:.0f} cm", H, inv


if __name__ == "__main__":
    systems, k, tag = m.options(sys.argv)
    rows = []
    for name in systems:
        for site in m.system(name, k):
            for plan_name, levers, plan, inv in plans(site):
                rows.append(dict(system=name, site=site.name, residents=round(site.residents),
                                 income_ratio=round(site.income_ratio, 3), return_period_now=round(1/site.P0),
                                 plan=plan_name, levers=levers, **score(site, plan, inv)))
            print(name, site.name, flush=True)
    m.write(os.path.join(m.RESULTS, "practice", tag, "by_site.csv"), rows)
