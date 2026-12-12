"""All figures, drawn from the CSVs in results/ (no model run). Writes results/figures/*.png.
Run from dike-project/src: ../../venv/bin/python figures.py"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import model as m

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"       # categorical slots 1-3 (validated all-pairs)
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
OUT = os.path.join(m.RESULTS, "figures")
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.titlesize": 10.5, "axes.titlecolor": INK, "legend.frameon": False})
SHORT = {"Lopiker- en Krimpenerwaard": "Lopik-Krimpen", "Alblasserwaard en de Vijfheerenlanden": "Alblasserwaard",
         "Eiland van Dordrecht": "Dordrecht", "Rochefort-Marennes-Royan": "Rochefort-Royan",
         "Baie de l'Aiguillon": "Aiguillon", "Betuwe, Tieler- en Culemborgerwaarden": "Betuwe",
         "Arnhemse- en Velpsebroek": "Arnhem", "Land van Maas en Waal": "Maas en Waal"}
short = lambda s: SHORT.get(s, s)
# label offsets (points) where names would collide; default (6, -10)
OFFSET = {"Lopiker- en Krimpenerwaard": (8, 4), "Alblasserwaard en de Vijfheerenlanden": (-12, -14),
          "Land van Altena": (6, -14), "Donge": (8, 2), "Dunkerque": (-62, -4), "Baie de l'Aiguillon": (8, -10),
          "La Rochelle": (-58, -12), "Île de Ré": (6, 4), "Eiland van Dordrecht": (8, 2)}
EQ_OFFSET = {"Donge": (6, 6), "Alblasserwaard en de Vijfheerenlanden": (-20, 10), "Land van Altena": (8, -12),
             "Eiland van Dordrecht": (8, -4), "Dunkerque": (6, 6), "Baie de l'Aiguillon": (6, 6), "Île d'Oléron": (6, -12)}


def read(*parts):
    path = os.path.join(m.RESULTS, *parts)
    return pd.read_csv(path) if os.path.exists(path) else None


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(os.path.join(OUT, name), dpi=200, bbox_inches="tight"); plt.close(fig)
    print("wrote results/figures/" + name)


def basic_safety_by_site():
    """Each site: protection under cost-benefit (hollow) and with the basic-safety floor 1/1000 (filled)."""
    base, k7 = read("basic_safety", "by_site.csv"), read("basic_safety", "frcost7", "by_site.csv")
    panels = [("Netherlands: 6 delta rings", base, "NL"), ("France: 6 coastal sites, Cerema costs", base, "FR"),
              ("France: costs x7 (Île de Ré's observed spending)", k7, "FR"), ("Netherlands: all 21 rings (check)", base, "NL_ALL")]
    panels = [p for p in panels if p[1] is not None and (p[1].system == p[2]).any()]
    floor = "basic safety, mortality 1%"
    fig, axs = plt.subplots(1, len(panels), figsize=(4.2*len(panels), 4.2), sharey=True)
    for ax, (title, d, sysname) in zip(np.atleast_1d(axs), panels):
        d = d[d.system == sysname]
        a = d[d.regime == "cost-benefit"].set_index("site"); b = d[d.regime == floor].set_index("site")
        size = 20 + 180*np.sqrt(a.residents/d.residents.max())
        for s in a.index:
            x, y0, y1 = a.income_ratio[s], a.return_period_next_100y[s], b.return_period_next_100y[s]
            if y1 > 1.02*y0: ax.annotate("", (x, y1), (x, y0), arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=1.2))
        ax.scatter(a.income_ratio, a.return_period_next_100y, s=size, facecolor="white", edgecolor=INK2, lw=1.2,
                   zorder=3, label="cost-benefit")
        ax.scatter(b.income_ratio, b.return_period_next_100y, s=size, color=BLUE, edgecolor="white", lw=1, zorder=4,
                   label="with basic safety (floor 1/1000)")
        if len(a) <= 8:
            for s in a.index:
                ax.annotate(short(s), (a.income_ratio[s], a.return_period_next_100y[s]), xytext=OFFSET.get(s, (6, -10)),
                            textcoords="offset points", fontsize=8, color=INK2)
        ax.axhline(1000, color=GRID, lw=1, ls="--", zorder=0); ax.axvline(1, color=GRID, lw=1, zorder=0)
        ax.set(yscale="log", title=title, xlabel="Income of residents / national mean")
        ax.grid(axis="y", color=GRID, lw=0.6)
    np.atleast_1d(axs)[0].set_ylabel("Return period of a flood, next 100 years (yr, log)")
    np.atleast_1d(axs)[0].legend(loc="upper left", fontsize=8.5)
    fig.suptitle("A basic-safety floor lifts the sites that cost-benefit protects least, whatever their income"
                 "  (marker area ~ residents)", color=INK, fontsize=11)
    save(fig, "basic_safety_by_site.png")


def basic_safety_cost_of_lives():
    """System level: extra total cost against deaths avoided, for each floor."""
    series = [("Netherlands, 6 delta rings", read("basic_safety", "by_site.csv"), "NL", BLUE),
              ("France, Cerema costs", read("basic_safety", "by_site.csv"), "FR", ORANGE),
              ("France, costs x7", read("basic_safety", "frcost7", "by_site.csv"), "FR", AQUA)]
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for label, d, sysname, color in series:
        if d is None: continue
        g = d[d.system == sysname].groupby("regime", sort=False)[["total_cost_MEUR", "deaths_per_century"]].sum()
        base = g.loc["cost-benefit"]
        rows = [r for r in g.index if r.startswith("basic safety")]
        x = 100*(g.loc[rows, "total_cost_MEUR"]/base.total_cost_MEUR - 1)
        y = 100*(1 - g.loc[rows, "deaths_per_century"]/base.deaths_per_century)
        ax.plot([0, *x], [0, *y], color=color, lw=2, marker="o", ms=6, markeredgecolor="white", label=label)
    ax.set(xlabel="Extra total cost vs cost-benefit (%)", ylabel="Expected deaths avoided (%)",
           title="Basic safety: floors 1/100, 1/300, 1/1000, 1/3000 (mortality 0.1% to 3%)")
    ax.grid(color=GRID, lw=0.6); ax.legend(fontsize=8.5, loc="lower right")
    save(fig, "basic_safety_cost_of_lives.png")


def equity_shift():
    d = read("equity", "by_site.csv")
    if d is None: return
    d = d[d.case == "e=1.2, gaps x5"]
    systems = [s for s in ("NL", "FR") if (d.system == s).any()]
    fig, axs = plt.subplots(2, len(systems), figsize=(5*len(systems), 7), sharey=True, squeeze=False)
    for j, sysname in enumerate(systems):
        for i, planner in enumerate(("risk-neutral", "risk-averse")):
            ax = axs[i, j]
            for std, color, off in (("none", BLUE, -0.004), ("1/2000", ORANGE, 0.004)):
                x = d[(d.system == sysname) & (d.planner == planner) & (d.standard == std)]
                ax.scatter(x.income_ratio + off, x.change_from_e0_pct, s=60, color=color, edgecolor="white", zorder=3,
                           label="no standard" if std == "none" else "standard 1/2000")
                if std == "none":
                    cluster = {"Alblasserwaard en de Vijfheerenlanden", "Eiland van Dordrecht", "Donge", "Land van Altena"}
                    if sysname == "NL":
                        ax.annotate("Alblasserwaard, Dordrecht,\nDonge, Land van Altena", (0.955, 2.3), xytext=(30, 0),
                                    textcoords="offset points", fontsize=7.5, color=INK2, va="center")
                    for _, r in x[~x.site.isin(cluster)].iterrows():
                        ax.annotate(short(r.site), (r.income_ratio, r.change_from_e0_pct), xytext=EQ_OFFSET.get(r.site, (6, 4)),
                                    textcoords="offset points", fontsize=7.5, color=INK2)
            ax.axhline(0, color=GRID, lw=1, zorder=0); ax.axvline(1, color=GRID, lw=1, zorder=0)
            ax.set_title(f"{'Netherlands' if sysname == 'NL' else 'France'}, {planner} planner")
            ax.grid(axis="y", color=GRID, lw=0.6)
            if i == 1: ax.set_xlabel("Income of residents / national mean")
            if j == 0: ax.set_ylabel("Change in investment vs no weights (%)")
    axs[0, 0].legend(fontsize=8.5)
    fig.suptitle("Equity weights (e = 1.2, income gaps x5) move little money, and less under a standard",
                 color=INK, fontsize=11)
    fig.tight_layout()
    save(fig, "equity_shift.png")


def practice_vs_optimum(tag="", name="practice_vs_optimum.png", note=""):
    """Each plan: extra cost of the next 100 years vs the optimum, against expected deaths per century."""
    panels = [("Netherlands: 6 delta rings", read("practice", tag, "by_site.csv"), "NL"),
              ("France: Cerema costs", read("practice", tag, "by_site.csv"), "FR")]
    if not tag: panels.append(("France: costs x7", read("practice", "frcost7", "by_site.csv"), "FR"))
    panels = [x for x in panels if x[1] is not None]
    style = {"optimum": (INK2, "D", "optimum"), "adaptive (control)": (INK2, "s", "adaptive rule (control)"),
             "planning for the median": (INK2, "v", "planning for the median"),
             "Dutch practice": (BLUE, "o", "Dutch practice"), "French practice": (ORANGE, "o", "French practice (+60 cm)"),
             "French practice, ~1 m": (ORANGE, "^", "French practice, ~1 m"),
             "French target, Dutch updating": (ORANGE, "s", "French target, Dutch updating"),
             "local planner, w=1, tax cap": (AQUA, "P", "local planner, all damages, flood-tax budget")}
    fig, axs = plt.subplots(1, len(panels), figsize=(5.2*len(panels), 4.6), sharey=True)
    for ax, (title, d, sysname) in zip(np.atleast_1d(axs), panels):
        g = d[d.system == sysname].groupby("plan", sort=False)[["total_cost_100y_MEUR", "deaths_per_century"]].sum()
        x = 100*(g.total_cost_100y_MEUR/g.loc["optimum", "total_cost_100y_MEUR"] - 1); y = g.deaths_per_century
        local = [pl for pl in g.index if pl.startswith("local planner") and "tax cap" not in pl]
        ax.plot(x[local], y[local], color=AQUA, lw=2, marker="o", ms=7, markeredgecolor="white", zorder=3)
        for pl in local:
            ax.annotate(pl.replace("local planner, ", "local "), (x[pl], y[pl]), xytext=(6, -12), textcoords="offset points",
                        fontsize=8, color=INK2)
        for pl, (color, marker, label) in style.items():
            if pl in g.index:
                ax.scatter(x[pl], y[pl], s=75, color=color, marker=marker, edgecolor="white", zorder=4, label=label)
        ax.axvline(0, color=GRID, lw=1, zorder=0)
        ax.set(yscale="log", title=title, xlabel="Extra cost of the next 100 years vs the optimum (%)")
        ax.grid(color=GRID, lw=0.6)
    np.atleast_1d(axs)[0].set_ylabel("Expected deaths per century (log)")
    a0 = np.atleast_1d(axs)[0]
    a0.plot([], [], color=AQUA, lw=2, marker="o", label="local planner counting a share w of damages")
    found = {}
    for ax in np.atleast_1d(axs):
        for h, l in zip(*ax.get_legend_handles_labels()): found.setdefault(l, h)
    labels, handles = list(found), list(found.values())
    fig.legend(handles, labels, loc="upper center", ncol=4, fontsize=8.5, bbox_to_anchor=(0.5, 0.0))
    fig.suptitle("Each country's practice against the optimum, on the same futures" + note, color=INK, fontsize=11)
    fig.tight_layout()
    save(fig, name)


if __name__ == "__main__":
    basic_safety_by_site()
    basic_safety_cost_of_lives()
    equity_shift()
    practice_vs_optimum()
    practice_vs_optimum("delta0.04", "practice_vs_optimum_delta4.png", " (discount rate 4% in both countries)")
