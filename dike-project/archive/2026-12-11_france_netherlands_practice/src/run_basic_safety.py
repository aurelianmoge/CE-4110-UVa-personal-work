"""Question 2: a "basic safety" standard, as in Dutch law since 2017: nobody behind a dike should face a yearly
probability of dying in a flood above 1/100,000 (local individual risk, LIR).

From people to a flood probability: LIR = P_flood x mortality x (1 - share evacuated), so the safety floor is
    P_max = 1e-5 / (mortality x (1 - evacuated)).
No evacuation is counted (sea floods give little warning) [A]; the mortality of the people behind a dike if it fails is
not known per site, so it is swept, the same for all sites (stylized): 0.1%, 0.3%, 1%, 3% -> floors of 1/100, 1/300,
1/1000, 1/3000 per year. Xynthia (2010): 29 deaths in La Faute-sur-Mer.
Each floor is met in 80% of futures (as the legal standard), risk-neutral planner, losses not weighted.

Compared with: pure cost-benefit (no floor), equity weights (e=1.2, gaps x5, no floor), the Dutch legal standard
1/2000 (a counterfactual for France).
Outcomes per site: investment, return period over the next 100 years, expected deaths per century (residents x
mortality of 1% [A] x sum of the yearly flood probabilities), total cost (investment + expected losses).

Run from dike-project/src: ../../venv/bin/python run_basic_safety.py [--systems NL,FR,NL_ALL] [--delta 0.04] [--fr-cost-factor 7]
Writes results/basic_safety/[tag/]by_site.csv"""
import os
import sys
import model as m
import planners as p

LIR = 1e-5
MORTALITY = (0.001, 0.003, 0.01, 0.03)
DEATH_RATE = 0.01                                  # [A] for the expected deaths only

def regimes():
    yield "cost-benefit", None, (0.0, 1.0)
    for mort in MORTALITY:
        yield f"basic safety, mortality {100*mort:g}%", LIR/mort, (0.0, 1.0)
    yield "Dutch legal standard 1/2000", 1/2000, (0.0, 1.0)
    yield "equity weights e=1.2, gaps x5", None, (1.2, 5.0)

if __name__ == "__main__":
    systems, k, tag = m.options(sys.argv)
    rows = []
    for name in systems:
        sites = m.system(name, k)
        for regime, floor, (e, gap) in regimes():
            for s in sites:
                plan = p.risk_neutral(s, m.equity_weight(s, e, gap), floor)
                inv, loss = m.investment(s, plan), m.losses(s, plan).mean()
                rows.append(dict(system=name, regime=regime, floor="none" if floor is None else f"1/{round(1/floor)}",
                                 site=s.name, residents=round(s.residents), income_ratio=round(s.income_ratio, 3),
                                 return_period_now=round(1/s.P0), return_period_next_100y=round(m.return_period(s, plan)),
                                 deaths_per_century=round(s.residents*DEATH_RATE*m.flood_probability(s, plan, 100).sum(axis=1).mean(), 2),
                                 investment_MEUR=round(inv, 2), total_cost_MEUR=round(inv + loss, 2)))
            print(name, regime, flush=True)
    m.write(os.path.join(m.RESULTS, "basic_safety", tag, "by_site.csv"), rows)
