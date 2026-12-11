"""Figures of the extension scripts (each figure is drawn only if its CSV exists).
  fig_routes_to_equity.png   ext_safety_floor.py + ext_people_objective.py
  fig_budget_cap.png         ext_budget_cap.py
  fig_budget_bases.png       ext_budget_cap.py (who pays)
  fig_cost_calibration.png   ext_cost_calibration.py
  fig_adaptive.png           ext_adaptive.py
Run from dike-project: ../venv/bin/python src/plot_extensions.py   Writes results/extensions/*.png"""
import csv
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

here = os.path.dirname(os.path.abspath(__file__))
res = os.path.join(here, "..", "results", "extensions")
read = lambda n: list(csv.DictReader(open(os.path.join(res, n)))) if os.path.exists(os.path.join(res, n)) else None
C = {"weights": "#1f7a6f", "floor": "#e09f3e", "people": "#8e44ad", "current": "#333333", "both": "#c0392b", "cost-benefit": "#333333"}

floor, people = read("safety_floor.csv"), read("people_objective.csv")
if floor and people:
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.6))
    cb = next(r for r in floor if r["regime"] == "cost-benefit")
    groups = {"weights: equity weights ε, gaps": [cb] + [r for r in floor if r["regime"] == "weights"],
              "floor: same maximum probability for all": [cb] + [r for r in floor if r["regime"] == "floor"],
              "people: price per person flooded": people}
    keys = (("risk_ratio_low_to_high", "Flood probability, low-income / high-income rings\n(population-weighted, next 100 years)", False),
            ("people_flooded_per_century", "Expected people flooded per century", True),
            ("worst_return_period", "Return period of the worst-protected ring (years)", True))
    for ax, (key, title, log) in zip(axs, keys):
        for (lab, rows), col in zip(groups.items(), (C["weights"], C["floor"], C["people"])):
            ax.plot([float(r["extra_cost_pct"]) for r in rows], [float(r[key]) for r in rows], "-o", color=col, ms=4.5, label=lab)
        for reg, mk in (("current", "s"), ("both", "D")):
            r = next(x for x in floor if x["regime"] == reg)
            ax.scatter(float(r["extra_cost_pct"]), float(r[key]), marker=mk, s=60, color=C[reg], zorder=4,
                       label="legal Dutch standards" if reg == "current" else "floor 1/1000 + weights")
        ax.set_xscale("symlog", linthresh=1); ax.set_xlim(-0.05, 80)
        if log: ax.set_yscale("log")
        ax.set_xlabel("Extra total cost vs pure cost-benefit analysis (%)"); ax.set_title(title, fontsize=10)
        ax.grid(color="#e5e5e5", lw=0.6)
    axs[0].legend(frameon=False, fontsize=8, loc="lower left")
    fig.suptitle("Netherlands, 21 rings: three routes to a fairer protection (risk-neutral planner, no legal standard)", fontsize=12)
    fig.tight_layout(); fig.savefig(os.path.join(res, "fig_routes_to_equity.png"), dpi=200); plt.close(fig)

budget = read("budget_cap.csv")
if budget:
    fig, axs = plt.subplots(1, 2, figsize=(13, 5.8), gridspec_kw=dict(width_ratios=(1.5, 1)))
    ax = axs[0]
    sites = list(dict.fromkeys(r["site"] for r in budget))
    cmap = {"French coast": plt.cm.Blues, "Loire": plt.cm.Oranges}
    count = {"French coast": 0, "Loire": 0}
    for s in sites:
        rows = [r for r in budget if r["site"] == s]
        sysn = rows[0]["system"]; count[sysn] += 1
        col = cmap[sysn](0.35 + 0.6*count[sysn]/(6 if sysn == "French coast" else 4))
        xs = [float(r["budget_EUR_per_inhabitant"]) if r["budget_EUR_per_inhabitant"] != "none" else 12000 for r in rows]
        ax.plot(xs, [float(r["return_period_next_100y"]) for r in rows], "-o", ms=4, color=col, label=f"{s} ({sysn})")
    for x, lab in ((1000, "40 €/yr tax"), (2000, "+ 50% subsidy")):
        ax.axvline(x, color="#999", lw=0.8, ls="--"); ax.text(x*1.05, 12, lab, fontsize=8, color="#666", rotation=90, va="bottom")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xticks([250, 500, 1000, 2000, 4000, 12000])
    ax.set_xticklabels(["250", "500", "1,000", "2,000", "4,000", "no cap"])
    ax.set_xlabel("Budget per permanent inhabitant (€, present value)"); ax.set_ylabel("Return period, mean over the next 100 years")
    ax.set_title("Protection reached under a per-inhabitant budget cap", fontsize=10)
    ax.grid(color="#e5e5e5", lw=0.6)
    fig.legend(*ax.get_legend_handles_labels(), frameon=False, fontsize=8, loc="lower center", ncol=5)
    ax = axs[1]
    need = [(s, next(r for r in budget if r["site"] == s)) for s in sites]
    need.sort(key=lambda x: float(x[1]["needed_EUR_per_inhabitant"]))
    ax.barh([s for s, _ in need], [float(r["needed_EUR_per_inhabitant"]) for _, r in need],
            color=["#3b7dd8" if r["system"] == "French coast" else "#e09f3e" for _, r in need])
    for i, (s, r) in enumerate(need):
        ax.text(float(r["needed_EUR_per_inhabitant"])*1.03, i, f"income ×{float(r['income_ratio']):.2f}", va="center", fontsize=7.5)
    ax.axvline(1000, color="#999", lw=0.8, ls="--"); ax.axvline(2000, color="#999", lw=0.8, ls="--")
    ax.set_xlim(0, 13500); ax.set_xlabel("Optimal investment, no cap (€ per inhabitant)")
    ax.set_title("What each site would need", fontsize=10)
    fig.suptitle("France: local funding per inhabitant leaves small coastal sites under-protected (risk-neutral, no standard)", fontsize=12)
    fig.tight_layout(rect=(0, 0.1, 1, 1)); fig.savefig(os.path.join(res, "fig_budget_cap.png"), dpi=200); plt.close(fig)

bases = read("budget_cap_bases.csv")
if bases:
    sites = list(dict.fromkeys(r["site"] for r in bases))
    names = (("residents", "flood-zone residents"), ("occupants", "+ second-home occupants"), ("communes", "whole communes (≈ real tax base)"))
    fig, axs = plt.subplots(1, 2, figsize=(14, 4.8))
    for ax, b in zip(axs, (1000, 2000)):
        for k, (basis, lab) in enumerate(names):
            ys = [float(next(r for r in bases if r["site"] == s and r["basis"] == basis and r["budget_EUR_per_inhabitant"] == str(b))["return_period_next_100y"]) for s in sites]
            ax.bar([i + (k - 1)*0.27 for i in range(len(sites))], ys, 0.27, color=("#c0392b", "#e09f3e", "#1f7a6f")[k], label=lab)
        free = [float(next(r for r in bases if r["site"] == s and r["budget_EUR_per_inhabitant"] == "none")["return_period_next_100y"]) for s in sites]
        ax.scatter(range(len(sites)), free, marker="_", s=500, color="#333", zorder=4, label="no cap")
        ax.axhline(100, color="#999", lw=0.8, ls="--"); ax.text(len(sites) - 0.5, 110, "today: 1/100", fontsize=8, color="#666", ha="right")
        ax.set_yscale("log"); ax.set_xticks(range(len(sites))); ax.set_xticklabels(sites, rotation=20, ha="right", fontsize=8.5)
        ax.set_title(f"Budget {b:,} € per payer", fontsize=10); ax.grid(axis="y", color="#e5e5e5", lw=0.6)
    axs[0].set_ylabel("Return period, mean over the next 100 years"); axs[0].legend(frameon=False, fontsize=8, loc="upper left")
    fig.suptitle("French coast: the cap binds only if the payers are the flood-zone residents (model costs, risk-neutral, no standard)", fontsize=12)
    fig.tight_layout(); fig.savefig(os.path.join(res, "fig_budget_bases.png"), dpi=200); plt.close(fig)

cal = read("cost_calibration.csv")
if cal:
    labels = list(dict.fromkeys(r["costs"] for r in cal))
    sites = list(dict.fromkeys(r["site"] for r in cal))
    fig, axs = plt.subplots(1, len(labels), figsize=(17, 4.8), sharey=True)
    for ax, lab in zip(axs, labels):
        for k, (b, col) in enumerate((("1000", "#c0392b"), ("2000", "#e09f3e"), ("none", "#1f7a6f"))):
            ys = [float(next(r for r in cal if r["costs"] == lab and r["site"] == s and r["budget_EUR_per_payer"] == b)["return_period_next_100y"]) for s in sites]
            ax.bar([i + (k - 1)*0.27 for i in range(len(sites))], ys, 0.27, color=col,
                   label={"1000": "1,000 € per payer (40 €/yr tax)", "2000": "2,000 € (+ 50% subsidy)", "none": "no cap"}[b])
        ax.axhline(100, color="#999", lw=0.8, ls="--"); ax.text(-0.4, 108, "today: 1/100", fontsize=8, color="#666")
        k = next(r for r in cal if r["costs"] == lab)["k"]
        ax.set_title(f"{lab}\n(costs × {float(k):.1f})", fontsize=10)
        ax.set_yscale("log"); ax.set_xticks(range(len(sites))); ax.set_xticklabels(sites, rotation=25, ha="right", fontsize=8.5)
        ax.grid(axis="y", color="#e5e5e5", lw=0.6)
    axs[0].set_ylabel("Return period, mean over the next 100 years"); axs[1].legend(frameon=False, fontsize=8.5, loc="upper center", ncol=3)
    fig.suptitle("French coast, payers = whole communes (≈ real tax base): with realistic costs the cap binds on the sparse sites", fontsize=12)
    fig.tight_layout(); fig.savefig(os.path.join(res, "fig_cost_calibration.png"), dpi=200); plt.close(fig)

adapt = read("adaptive.csv")
if adapt:
    systems = list(dict.fromkeys(r["system"] for r in adapt))
    fig, axs = plt.subplots(1, 3, figsize=(16, 4.8))
    cols = dict(zip(systems, ("#1f7a6f", "#7cc5ba", "#e09f3e", "#8e44ad")))
    get = lambda s, plan, L: next(r for r in adapt if r["system"] == s and r["plan"] == plan and r["delay_years"] == L)
    for s in systems:
        rows = [r for r in adapt if r["system"] == s and r["plan"] == "adaptive"]
        Ls = [r["delay_years"] for r in rows]; x = [int(L) for L in Ls]
        axs[0].plot(x, [float(r["gain_vs_fixed_rn_pct"]) for r in rows], "-o", color=cols[s], label=f"{s} ({rows[0]['name']})")
        axs[1].plot(x, [100*(1 - float(get(s, "adaptive", L)["cvar95_cost_MEUR"])/float(get(s, "fixed, risk-neutral", L)["cvar95_cost_MEUR"])) for L in Ls],
                    "-o", color=cols[s])
        best = lambda L: min(float(get(s, p, L)["expected_cost_MEUR"]) for p in ("adaptive", "fixed, risk-neutral"))
        axs[2].plot(x, [100*(best(L)/best("0") - 1) for L in Ls], "-o", color=cols[s])
    for ax in axs[:2]: ax.axhline(0, color="#999", lw=0.8)
    axs[0].set_title("Adaptive rule: saving in expected total cost\nvs the best fixed plan, same delay (%)", fontsize=10)
    axs[1].set_title("Adaptive rule: saving in the cost of the worst 5% of futures\nvs the best fixed plan, same delay (%)", fontsize=10)
    axs[2].set_title("Cost of the delay itself: expected total cost of the\nbetter plan vs no delay (%)", fontsize=10)
    for ax in axs: ax.set_xlabel("Delay between decision and completed raise (years)"); ax.grid(color="#e5e5e5", lw=0.6)
    axs[0].legend(frameon=False, fontsize=8)
    fig.suptitle("Direct policy search (learning from observed water levels) and the cost of delays; 250 test futures", fontsize=12)
    fig.tight_layout(); fig.savefig(os.path.join(res, "fig_adaptive.png"), dpi=200); plt.close(fig)
