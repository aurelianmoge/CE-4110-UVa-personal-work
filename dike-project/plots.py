"""The figures of the project, one function per figure. They only draw: every number is computed in the notebook.
Each figure is saved in figures/ with its number."""
import math
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from dikes import AREAS, HERE

BLUE, ORANGE, GREEN, GREY, LIGHT = "#257de0", "#f47230", "#00b894", "#666666", "#dddddd"
COLOR = {"NL": BLUE, "FR": ORANGE}
MARKER = {"NL": "o", "FR": "s"}
COUNTRY = {"NL": "Netherlands", "FR": "France"}
NAME = {"NL": "Netherlands (21 areas)", "FR": "French coast (71 areas)"}

plt.rcParams.update({"font.size": 12, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#e6e6e6", "axes.axisbelow": True, "legend.frameon": False})

def save(fig, name):
  os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
  fig.savefig(os.path.join(HERE, "figures", name + ".png"), dpi=200, bbox_inches="tight")
  plt.show()

def logAxis(axis, ticks, labels=None):
  """Logarithmic axis with a few readable ticks. axis: ax.xaxis or ax.yaxis."""
  axis.axes.set(**{axis.axis_name + "scale": "log"})
  axis.set_ticks(ticks)
  axis.set_ticklabels(labels or ["{:,}".format(x) for x in ticks])
  axis.set_minor_locator(plt.NullLocator())


######################## Maps ########################

def drawPlaces(ax, places, size=1):
  """Grey dots where people live: the shape of the country."""
  ax.scatter(places["lon"], places["lat"], s=size, color=LIGHT, linewidth=0, rasterized=True)
  ax.set_aspect(1/math.cos(math.radians(places["lat"].mean())))
  ax.axis("off")

def drawCoast(ax):
  coast = pd.read_csv(os.path.join(HERE, "data", "french_coastline.csv"))
  for k, line in coast.groupby("line"):
    ax.plot(line["lon"], line["lat"], color=GREY, linewidth=0.6)

def areasMap(places):
  """Figure 1: where the areas are, and the income of the people who live there."""
  colors = LinearSegmentedColormap.from_list("income", [ORANGE, "#e3e3e3", BLUE])       # orange: poorer, blue: richer
  scale = Normalize(0.8, 1.2)
  fig, axes = plt.subplots(1, 2, figsize=[12, 6.4])

  drawPlaces(axes[0], places[places["country"] == "NL"], size=1.5)
  rings = pd.read_csv(os.path.join(HERE, "data", "dutch_rings.csv"))
  for (name, part), line in rings.groupby(["name", "part"]):
    axes[0].fill(line["lon"], line["lat"], facecolor=colors(scale(AREAS.loc[name, "income_ratio"])),
                 edgecolor=GREY, linewidth=0.6)
  axes[0].set_title(NAME["NL"])

  drawPlaces(axes[1], places[places["country"] == "FR"], size=0.4)
  drawCoast(axes[1])
  a = AREAS[AREAS["country"] == "FR"].sort_values("homes", ascending=False)            # small circles on top
  dots = axes[1].scatter(a["lon"], a["lat"], s=15 + a["homes"]/60, c=a["income_ratio"], cmap=colors, norm=scale,
                         edgecolor="white", linewidth=0.8, zorder=3)
  for name, shift, side in (("Dunkerque", (34, 8), "left"), ("Calais", (-24, 6), "right"),
                            ("Le Havre", (14, -13), "left"), ("Île de Ré", (-12, -4), "right")):
    axes[1].annotate(name, a.loc[name, ["lon", "lat"]], xytext=shift, textcoords="offset points", ha=side,
                     va="center", fontsize=10)
  axes[1].set_title(NAME["FR"] + "\ncircle = number of exposed homes")
  fig.colorbar(dots, ax=axes, orientation="horizontal", shrink=0.5, pad=0.03,
               label="Income of residents / national mean")
  save(fig, "01_areas")

def exposureMap(places):
  """Figure 10: every neighbourhood that would be flooded without dikes, at the same scale in both countries."""
  fig, axes = plt.subplots(1, 2, figsize=[12, 8], gridspec_kw={"width_ratios": [1, 2.6], "wspace": 0.02})
  for ax, c in zip(axes, COUNTRY):
    x = places[places["country"] == c]
    drawPlaces(ax, x)
    for flood, color, label in (("river", GREEN, "through a river"), ("sea", BLUE, "to the sea")):
      y = x[x[flood] >= 0.1]                                       # at least 10% of the residents
      ax.scatter(y["lon"], y["lat"], s=3, color=color, linewidth=0, label=label, rasterized=True)
    share = lambda flood: 100*np.average(x[flood], weights=x["residents"])
    ax.set_title("%s\n%.0f%% of residents exposed\n(sea %.1f%%, river %.1f%%)"
                 % (COUNTRY[c], share("exposed"), share("sea"), share("river")), fontsize=12)
  drawCoast(axes[1])
  # same scale: one degree of latitude has the same length on both maps
  height = np.diff(axes[1].get_ylim())[0]
  middle = np.mean(axes[0].get_ylim())
  axes[0].set_ylim(middle - height/2, middle + height/2)
  fig.legend(*axes[1].get_legend_handles_labels(), loc="lower center", ncol=2, markerscale=5,
             title="Exposed if there were no dikes")
  save(fig, "10_exposure_map")


######################## One dike ########################

def oneDike(area, plan, costs):
  """Figure 2. Left: flood probability with and without the plan, in the central future.
  Right: distribution of the cost of three planners. costs: {planner: cost in each future}."""
  fig, axes = plt.subplots(1, 2, figsize=[13, 4.5])
  years = np.arange(150)
  P = lambda h: area.P0*np.exp(area.alpha*(area.eta*years - h))
  axes[0].semilogy(2025 + years, np.minimum(P(0), 1), color=GREY, linewidth=2, label="dike never raised")
  axes[0].step(2025 + years, P(plan[:150]), color=BLUE, linewidth=2, where="post", label="best plan")
  axes[0].axhline(area.legal_standard, color=ORANGE, linestyle="--", linewidth=2,
                  label="old legal standard (1/%d)" % round(1/area.legal_standard))
  axes[0].set_xlabel("Year")
  axes[0].set_ylabel("Flood probability per year")
  axes[0].set_title("Known future")
  axes[0].legend(loc="upper left")

  for (planner, cost), color in zip(costs.items(), (GREY, BLUE, ORANGE)):
    p = np.arange(1, len(cost) + 1)/(len(cost) + 1)
    axes[1].step(np.sort(cost), p, color=color, linewidth=2, label=planner)
  axes[1].set_xlabel("Cost of the next 100 years, dikes and floods (M€)")
  axes[1].set_ylabel("Cumulative probability")
  axes[1].set_title("500 possible futures")
  axes[1].legend(loc="lower right")
  fig.tight_layout()
  save(fig, "02_one_dike")


######################## Sharing a budget ########################

def whoIsProtected(rules, largest=21):
  """Figure 4: protection of each area under each rule. rules: {country: {rule: table of shareBudget}}."""
  fig, axes = plt.subplots(1, 2, figsize=[14, 7.5], gridspec_kw={"width_ratios": [1.25, 1]})
  style = ((GREY, "o"), (BLUE, "D"), (ORANGE, "s"), (GREEN, "^"))
  for ax, c in zip(axes, rules):
    cheapest = rules[c]["Cheapest overall"]["return_period"]
    shown = AREAS.loc[cheapest.index, "homes"].nlargest(largest).index
    order = cheapest[shown].sort_values().index
    for (rule, table), (color, marker) in zip(rules[c].items(), style):
      if table is None: continue                                   # the budget cannot pay for this minimum
      ax.scatter(table.loc[order, "return_period"], range(len(order)), color=color, marker=marker, s=70, alpha=0.85,
                 label=rule, zorder=3)
    logAxis(ax.xaxis, [100, 1000, 10000, 100000][:4 if c == "NL" else 3])
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([name[:28] for name in order])
    ax.set_xlabel("One flood every ... years")
    ax.set_title(NAME[c] if len(cheapest) == len(order) else NAME[c] + ": the %d largest" % largest)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.1), ncol=2, fontsize=11)
  fig.tight_layout()
  save(fig, "04_who_is_protected")

def whyProtected(panels, correlations):
  """Figure 3: protection against three characteristics of the areas.
  panels: {country: (protection, {label: characteristic})}. correlations: {(country, label): (rho, p-value)}."""
  fig, axes = plt.subplots(2, 3, figsize=[14, 8.5], sharey="row")
  for row, (c, (protection, characteristics)) in zip(axes, panels.items()):
    for ax, (label, x) in zip(row, characteristics.items()):
      rho, p = correlations[(c, label)]
      ax.scatter(x, protection, color=COLOR[c], s=45, alpha=0.8)
      ax.set_yscale("log")
      ax.set_xlabel(label)
      ax.set_title("rank correlation = %.2f (p %s)" % (rho, "< 0.001" if p < 0.001 else "= %.2f" % p), fontsize=12)
    row[0].set_xscale("log")
    row[0].set_ylabel(NAME[c] + "\none flood every ... years")
  fig.tight_layout()
  save(fig, "03_why_protected")

def housePrices(change, correlations):
  """Figure 5. Left: how protection changes when losses follow house prices.
  change: columns country, price (house price / mean), protection (with prices / without).
  Right: rank correlation of protection with income. correlations: {case: {country: value}}."""
  fig, axes = plt.subplots(1, 2, figsize=[13, 5], gridspec_kw={"width_ratios": [1.3, 1]})
  for c, x in change.groupby("country", sort=False):
    axes[0].scatter(x["price"], x["protection"], color=COLOR[c], marker=MARKER[c], s=50, alpha=0.8, label=NAME[c])
  for name, shift, side in (("Île de Ré", (-9, 4), "right"), ("Calais", (-9, -5), "right")):
    axes[0].annotate(name, change.loc[name, ["price", "protection"]], xytext=shift, textcoords="offset points", ha=side)
  axes[0].axhline(1, color=GREY, linewidth=1)
  axes[0].axvline(1, color=GREY, linewidth=1)
  logAxis(axes[0].xaxis, [0.5, 0.75, 1, 1.5, 2])
  logAxis(axes[0].yaxis, [0.5, 1, 2, 3], ["x0.5", "x1", "x2", "x3"])
  axes[0].set_xlabel("House price / mean of the country")
  axes[0].set_ylabel("Protection with market prices\n/ with the same value for all homes")
  axes[0].legend(loc="upper left")

  for y, (case, values) in enumerate(correlations.items()):
    for c, rho in values.items():
      axes[1].scatter(rho, y, color=COLOR[c], marker=MARKER[c], s=80, zorder=3)
  axes[1].axvline(0, color=GREY, linewidth=1)
  axes[1].set_yticks(range(len(correlations)))
  axes[1].set_yticklabels(correlations)
  axes[1].set_ylim(len(correlations) - 0.5, -0.5)
  axes[1].set_xlim(-0.7, 0.3)
  axes[1].set_xlabel("Rank correlation of protection with income\n(negative: poorer areas are better protected)")
  fig.tight_layout()
  save(fig, "05_house_prices")

def priceOfMinimum(price):
  """Figure 6: cost and effect of a minimum protection for everyone. price: columns country, minimum, cost, flooded."""
  fig, axes = plt.subplots(1, 2, figsize=[13, 4.8])
  for ax, column, label in zip(axes, ("cost", "flooded"),
                               ("Extra total cost (%)", "Change in residents flooded in 100 years (%)")):
    for c, x in price.groupby("country", sort=False):
      ax.plot(x["minimum"], x[column], color=COLOR[c], marker=MARKER[c], linewidth=2, label=NAME[c])
    ticks = [100, 300, 1000, 3000, 10000, 30000]
    logAxis(ax.xaxis, ticks, ["1/{:,}".format(x) for x in ticks])
    ax.set_xlabel("Minimum protection for everyone (yearly flood probability)")
    ax.set_ylabel(label)
  axes[0].legend(loc="upper left")
  fig.tight_layout()
  save(fig, "06_price_of_a_minimum")

def secondHomes(every_home, only_residents, largest=25):
  """Figure 7: protection of the French areas if second homes count or not."""
  a = AREAS.loc[every_home.index].nlargest(largest, "homes").sort_values("second_home_share")
  y = range(len(a))
  fig, ax = plt.subplots(figsize=[9, 7.5])
  ax.hlines(y, every_home[a.index], only_residents[a.index], color="#bbbbbb", linewidth=2, zorder=1)
  ax.scatter(every_home[a.index], y, color=BLUE, s=60, zorder=3, label="Every home counts")
  ax.scatter(only_residents[a.index], y, color=ORANGE, marker="s", s=55, zorder=3, label="Only permanent residents count")
  logAxis(ax.xaxis, [100, 1000, 10000])
  ax.set_yticks(y)
  ax.set_yticklabels(["%s (%.0f%%)" % (name, 100*s) for name, s in a["second_home_share"].items()], fontsize=10)
  ax.set_xlabel("One flood every ... years")
  ax.set_title("The %d largest French areas (share of second homes)" % largest)
  ax.legend(loc="upper center", bbox_to_anchor=(0.4, -0.1), ncol=2)
  save(fig, "07_second_homes")


######################## Who pays ########################

def whoPays(who):
  """Figure 8: flood losses with a shared fund or with each area for itself.
  who: columns country, contribution, case, losses (1 = best plans)."""
  fig, axes = plt.subplots(1, 2, figsize=[13, 4.8], sharey=True)
  for ax, c in zip(axes, COUNTRY):
    for (case, x), color, marker in zip(who[who["country"] == c].groupby("case", sort=False), (BLUE, ORANGE), ("o", "s")):
      ax.plot(x["contribution"], x["losses"], color=color, marker=marker, linewidth=2, label=case)
    logAxis(ax.yaxis, [1, 3, 10, 30, 100], ["x1", "x3", "x10", "x30", "x100"])
    ax.set_title(NAME[c])
    ax.set_xlabel("Contribution per home (100% = enough in a shared fund)")
  axes[0].set_ylabel("Flood losses of the next 100 years\n(x1 = best plans)")
  axes[1].legend(loc="upper right")
  fig.tight_layout()
  save(fig, "08_who_pays")

def frenchTax(need, limit=40):
  """Figure 9: tax needed by each French area (€ per inhabitant per year), against the legal limit."""
  a = AREAS.loc[need.index]
  fig, ax = plt.subplots(figsize=[8, 5.5])
  ax.scatter(a["second_home_share"], need, color=BLUE, s=20 + a["homes"]/60, alpha=0.75, edgecolor="white")
  ax.axhline(limit, color=GREY, linestyle="--", linewidth=1.5)
  ax.text(0, limit + 1.5, "legal limit of the tax", color=GREY, fontsize=11)
  for name in need.index[need > limit]:
    shift, side = ((8, -11), "left") if need[name] < limit + 2 else ((-17, 3), "right")      # close to the line: name under it
    ax.annotate(name, (a.loc[name, "second_home_share"], need[name]), xytext=shift, textcoords="offset points",
                ha=side, va="center", fontsize=10)
  ax.set_xlabel("Share of second homes (circle = number of exposed homes)")
  ax.set_ylabel("Tax needed for the best plan\n(€ per inhabitant per year)")
  save(fig, "09_french_tax")


######################## Income and exposure, assumptions ########################

def incomeAndExposure(fifths, gaps):
  """Figure 11. Left: exposure of each income group compared with its country. fifths: one column per country.
  Right: income of exposed neighbourhoods compared with the others. gaps: columns country, comparison, gap, low, high."""
  fig, axes = plt.subplots(1, 2, figsize=[13, 5], gridspec_kw={"width_ratios": [1, 1.25]})
  for c, shift in (("NL", -0.2), ("FR", 0.2)):
    bars = axes[0].bar(fifths.index + shift, fifths[c], 0.36, color=COLOR[c], label=COUNTRY[c])
    axes[0].bar_label(bars, fmt="%+.0f%%", fontsize=10, padding=2)
  axes[0].axhline(0, color=GREY, linewidth=1)
  axes[0].set_xticks(range(5))
  axes[0].set_xticklabels(["poorest\nfifth", "2", "3", "4", "richest\nfifth"])
  axes[0].set_ylim(-32, 42)
  axes[0].set_ylabel("Exposed residents, compared with\nthe average of the country (%)")
  axes[0].legend(loc="upper left", ncol=2)

  for c, shift in (("NL", -0.12), ("FR", 0.12)):
    g = gaps[gaps["country"] == c]
    axes[1].errorbar(g["gap"], np.arange(len(g)) + shift, xerr=[g["gap"] - g["low"], g["high"] - g["gap"]],
                     fmt=MARKER[c], color=COLOR[c], capsize=3, linewidth=2)
  axes[1].axvline(0, color=GREY, linewidth=1)
  axes[1].set_yticks(range(3))
  axes[1].set_yticklabels(["Whole country", "Same municipality", "Same municipality,\nwithout the 10\nmost influential"])
  axes[1].invert_yaxis()
  axes[1].set_xlabel("Income of exposed neighbourhoods vs the others (%)")
  fig.tight_layout()
  save(fig, "11_income_and_exposure")

def assumptions(checks):
  """Figure 12: the three key numbers under each assumption. checks: columns (country, number)."""
  fig, axes = plt.subplots(1, 3, figsize=[14, 5], sharey=True)
  labels = {"minimum": "Cost of a 1/1000 minimum\n(% of total cost)",
            "income": "Largest effect of income weights\non the investment of an area (%)",
            "own": "Flood losses if each area pays for itself\n(times those of the shared fund)"}
  for ax, (number, label) in zip(axes, labels.items()):
    for c, shift in (("NL", -0.13), ("FR", 0.13)):
      x = checks[(c, number)]
      ax.axvline(x.iloc[0], color=COLOR[c], linewidth=1, linestyle=":")
      ax.scatter(x, np.arange(len(x)) + shift, color=COLOR[c], marker=MARKER[c], s=50, zorder=3, label=NAME[c])
    ax.set_xlabel(label)
  logAxis(axes[0].xaxis, [0.3, 1, 3, 10, 30, 100])
  axes[1].set_xlim(left=0)
  logAxis(axes[2].xaxis, [3, 10, 30])
  axes[0].set_yticks(range(len(checks)))
  axes[0].set_yticklabels(checks.index, fontsize=10)
  axes[0].invert_yaxis()
  fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=2)
  fig.tight_layout(rect=(0, 0, 1, 0.93))
  save(fig, "12_assumptions")
