"""Question 1: do equity weights move protection toward lower-income sites, and what do standards and risk
aversion do to that shift?

Equity weight of a site: the residents' housing losses x (national income / local income)^(epsilon x gap)
(model.equity_weight). Cases: e=0 (pure cost-benefit), e=1.2 (real incomes), e=1.2 gap x5 (income gaps stretched
five times, a stylized stronger inequality).
Standards: none, or a maximum yearly flood probability of 1/2000 met in 80% of futures (Dutch legal standard of these
rings; for France a Dutch-style counterfactual). Planners: risk-neutral and risk-averse (CVaR 95%).
Outcomes per site: investment, its change from e=0, return period over the next 100 years, and how hard the standard
binds (investment with the standard / without it - 1, same planner and weights).

Run from dike-project/src: ../../venv/bin/python run_equity.py [--systems NL,FR] [--delta 0.04] [--fr-cost-factor 7]
Writes results/equity/[tag/]by_site.csv"""
import os
import sys
import model as m
import planners as p

CASES = (("e=0", 0.0, 1.0), ("e=1.2", 1.2, 1.0), ("e=1.2, gaps x5", 1.2, 5.0))
STANDARD = 1/2000

if __name__ == "__main__":
    systems, k, tag = m.options(sys.argv)
    rows = []
    for name in systems:
        sites = m.system(name, k)
        for std in (None, STANDARD):
            standards = {s.id: std for s in sites}
            for case, e, gap in CASES:
                weights = {s.id: m.equity_weight(s, e, gap) for s in sites}
                for planner in ("risk-neutral", "risk-averse"):
                    plans = p.plan_all(planner, sites, weights, standards)
                    for s in sites:
                        rows.append(dict(system=name, standard="none" if std is None else f"1/{round(1/std)}",
                                         case=case, planner=planner, site=s.name, residents=round(s.residents),
                                         income_ratio=round(s.income_ratio, 3), weight=round(weights[s.id], 3),
                                         investment_MEUR=round(m.investment(s, plans[s.id]), 2),
                                         return_period_next_100y=round(m.return_period(s, plans[s.id])),
                                         expected_loss_MEUR=round(m.losses(s, plans[s.id]).mean(), 2)))
                    print(name, std, case, planner, flush=True)
    # change from e=0 and binding strength, per site
    key = lambda r: (r["system"], r["standard"], r["planner"], r["site"])
    base = {key(r): r["investment_MEUR"] for r in rows if r["case"] == "e=0"}
    free = {(r["system"], r["case"], r["planner"], r["site"]): r["investment_MEUR"] for r in rows if r["standard"] == "none"}
    for r in rows:
        b = base[key(r)]
        r["change_from_e0_pct"] = round(100*(r["investment_MEUR"]/b - 1), 1) if b > 0 else ""
        f = free[(r["system"], r["case"], r["planner"], r["site"])]
        r["standard_binding_pct"] = round(100*(r["investment_MEUR"]/f - 1), 1) if f > 0 else ""
    m.write(os.path.join(m.RESULTS, "equity", tag, "by_site.csv"), rows)
