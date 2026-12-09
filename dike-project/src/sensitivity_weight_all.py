"""Sensitivity of the equity effect to which losses are weighted (uses eijgenraam_uncertainty.py).

Base rule (eijgenraam_equity.equity_weight): only residential losses get the income weight.
Variant: all losses of a ring get it, w = (ybar/y)^(epsilon*gap).
Only the DP benchmarks are recomputed (risk-neutral and risk-averse), with and without standards;
the base rule is recomputed too and checked against uncertainty_benchmarks_by_ring.csv.
Run from dike-project: ../venv/bin/python src/sensitivity_weight_all.py
Writes results/21rings/sensitivity_weight_all_by_kind.csv and fig_equity_by_income_weight_all.png"""
import csv
import os
import sys
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import eijgenraam_uncertainty as u

m, rings = u.m, u.rings
base = os.path.join(m.here, "..", "results", "21rings")
cases = (("e=0", 0.0, 1), ("e=1.2", 1.2, 1), ("e=1.2, gap x5", 1.2, 5))
planners = ("risk-neutral", "risk-averse")
rules = {"residential only": m.equity_weight,
         "all losses": lambda r, e, g=1: (m.national_income/m.income[r])**(e*g)}

def benchmarks(weights):
    return {"risk-neutral": {r: u.robust_policy(r, weights[r]) for r in rings},
            "risk-averse": u.cvar_policy(weights)}

if __name__ == "__main__":
    # with epsilon = 0 both rules give unit weights
    for r in rings:
        assert rules["residential only"](r, 0.0) == rules["all losses"](r, 0.0) == 1.0

    invest = {}                                   # (rule, standards, planner, case, ring) -> investment
    for std in (True, False):
        m.enforce_standard = std                  # read at call time by solve_dp and robust_policy
        std_name = "with standards" if std else "without standards"
        for rule, weight in rules.items():
            for case, e, g in cases:
                if rule == "all losses" and e == 0: continue   # same weights as the base rule
                t0 = time.time()
                w = {r: weight(r, e, g) for r in rings}
                for planner, policy in benchmarks(w).items():
                    for r in rings:
                        invest[(rule, std_name, planner, case, r)] = u.eval_sows(r, *policy[r])[0]
                print(std_name, rule, case, f"{time.time() - t0:.0f}s", flush=True)
            if rule == "all losses":
                for planner in planners:
                    for r in rings:
                        invest[(rule, std_name, planner, "e=0", r)] = invest[("residential only", std_name, planner, "e=0", r)]

    # check: the base rule reproduces the committed results
    worst = 0.0
    for row in csv.DictReader(open(os.path.join(base, "uncertainty_benchmarks_by_ring.csv"))):
        new = invest[("residential only", row["standards"], row["planner"], row["case"], int(row["ring"]))]
        worst = max(worst, abs(new - float(row["investment"])))
    print("largest difference with the committed base results:", round(worst, 2))
    assert worst < 0.11, "the base rule does not reproduce uncertainty_benchmarks_by_ring.csv"

    rows = []
    for rule in rules:
        for std_name in ("with standards", "without standards"):
            for planner in planners:
                for group in ("below average", "above average"):
                    members = [r for r in rings if m.kinds[r]["income"] == group]
                    v = {c: sum(invest[(rule, std_name, planner, c, r)] for r in members) for c, _, _ in cases}
                    rows.append(dict(weighted_losses=rule, standards=std_name, planner=planner, group=group, n_rings=len(members),
                                     **{f"investment {c}": round(v[c], 1) for c, _, _ in cases},
                                     **{f"change {c} (%)": round(100*(v[c]/v["e=0"] - 1), 1) for c, _, _ in cases[1:]}))
    with open(os.path.join(base, "sensitivity_weight_all_by_kind.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
    for r in rows: print(r)

    # figure: same layout as fig_equity_by_income.png, both weighting rules side by side
    value = {(r["weighted_losses"], r["standards"], r["planner"], r["group"], c): r[f"change {c} (%)"]
             for r in rows for c in ("e=1.2", "e=1.2, gap x5")}
    bars = (("residential only", "below average", "Below-average income, residential losses weighted", "#9dc8f7"),
            ("all losses", "below average", "Below-average income, all losses weighted", "#257de0"),
            ("residential only", "above average", "Above-average income, residential losses weighted", "#fbb58f"),
            ("all losses", "above average", "Above-average income, all losses weighted", "#f47230"))
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#9c9c9c", "xtick.color": "#555555", "ytick.color": "#555555"})
    fig, axes = plt.subplots(2, 2, figsize=(10, 7.5), sharey=True)
    lim = max(abs(v) for v in value.values())*1.25
    x, width = np.arange(len(planners)), 0.2
    for i, (case, case_label) in enumerate((("e=1.2", "Real incomes (ε = 1.2)"), ("e=1.2, gap x5", "Income gaps × 5 (stylized)"))):
        for j, std_name in enumerate(("with standards", "without standards")):
            ax = axes[i, j]
            for k, (rule, group, label, color) in enumerate(bars):
                v = [value[(rule, std_name, p, group, case)] for p in planners]
                pos = x + (k - 1.5)*(width + 0.015)
                ax.bar(pos, v, width, color=color, label=label, zorder=2)
                for xp, val in zip(pos, v):
                    ax.annotate(f"{val:+.1f}", (xp, val), xytext=(0, 3 if val >= 0 else -3), textcoords="offset points",
                                ha="center", va="bottom" if val >= 0 else "top", fontsize=8, color="#333333")
            ax.axhline(0, color="#555555", linewidth=0.8, zorder=3)
            ax.grid(axis="y", color="#e5e5e5", linewidth=0.6, zorder=0)
            ax.set_xticks(x, [p.capitalize() for p in planners]); ax.set_ylim(-lim, lim)
            for s in ("top", "right"): ax.spines[s].set_visible(False)
            ax.set_title(f"{case_label}, {std_name}", fontsize=10, color="#333333")
            if j == 0: ax.set_ylabel("Change in investment vs ε = 0 (%)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False, fontsize=9)
    fig.suptitle("Change in dike investment by ring income group: which losses are weighted\n"
                 "(DP benchmark plans over 500 states of the world)", fontsize=11)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(os.path.join(base, "fig_equity_by_income_weight_all.png"), dpi=200)
