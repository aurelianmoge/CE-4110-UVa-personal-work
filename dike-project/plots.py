"""The figures, one function per figure, in the order of the notebooks: 1 to 12 for dike_fairness.ipynb, A1 to A14 for
appendix.ipynb. They only draw: every number is computed in the notebooks. The header of a figure says what it shows (data,
assumption, choice, result or check) and the question it answers."""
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
NAME = {"NL": "Dutch coast (31 areas)", "FR": "French coast (71 areas)"}

plt.rcParams.update({"font.size": 12, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#e6e6e6", "axes.axisbelow": True, "legend.frameon": False})

# the three numbers of keyNumbers (dikes.py)
NUMBERS = {"minimum": "Cost of a 1/1000 minimum\n(% of total cost)",
           "income": "Largest effect of income weights\non the investment of an area (%)",
           "own": "Flood losses if no home pays more\nthan 200 € a year (x1 = best plans)"}

KIND = {"DATA": GREY, "ASSUMPTION": "#8e44ad", "CHOICE": "#00866b", "RESULT": "#222222", "CHECK": "#b7791f"}
HEADERS = {
  "01_tradeoff": ("RESULT", "How high should the first raise be?"),
  "02_reproduction": ("CHECK", "Do we find the same result as the original model?"),
  "03_three_planners": ("RESULT", "Does uncertainty change the plan?"),
  "04_areas": ("DATA", "Which places do we compare?"),
  "05_what_plans_achieve": ("RESULT", "What do the best plans change?"),
  "06_why_protected": ("RESULT", "What explains the protection of an area?"),
  "07_income_weights": ("RESULT", "Do income weights move money towards poorer areas?"),
  "08_rules_and_budget": ("RESULT", "What does each rule cost, with the same budget?"),
  "09_efficiency_and_fairness": ("RESULT", "How much does it cost to protect the worst-off better?"),
  "10_two_communities": ("RESULT", "One objective per community: what one gains, what the other loses"),
  "11_real_systems": ("RESULT", "Would the French and the Dutch payment rules work on both coasts?"),
  "12_assumptions": ("CHECK", "Do the results hold if one assumption changes?"),
  "A01_inputs": ("ASSUMPTION", "What differs between the two coasts?"),
  "A02_value_of_a_flood": ("CHOICE", "What do we count as a loss?"),
  "A03_official_optimum": ("CHECK", "Does our model agree with the official Dutch study?"),
  "A04_futures": ("ASSUMPTION", "How fast could the water rise?"),
  "A05_four_areas": ("RESULT", "What does a best plan look like?"),
  "A06_who_is_protected": ("RESULT", "What does each rule change, area by area?"),
  "A07_safer_than_today": ("RESULT", "Do the cheapest plans leave some areas less safe than today?"),
  "A08_house_prices": ("CHOICE", "What if losses followed house prices?"),
  "A09_second_homes": ("CHOICE", "Should second homes count?"),
  "A10_who_can_pay": ("RESULT", "What if every area pays for its own dike?"),
  "A11_same_conditions": ("RESULT", "Why do the two countries differ?"),
  "A12_random_errors": ("CHECK", "Do the results hold if the inputs are wrong in every area?"),
  "A13_exposure_map": ("DATA", "Who would be flooded without dikes?"),
  "A14_income_and_exposure": ("RESULT", "Are poorer neighbourhoods more exposed?")}
REPORT = ["01_tradeoff", "02_reproduction", "04_areas", "06_why_protected", "07_income_weights", "08_rules_and_budget",
          "09_efficiency_and_fairness", "10_two_communities", "11_real_systems"]

def save(fig, name):
  """Writes the figure in figures/, with its header. The figures of the report are also written in ../report/figures, without
  the header, because they have a caption there."""
  report = os.path.join(HERE, "..", "report", "figures")
  if name in REPORT and os.path.isdir(report):
    ending = ".png" if name == "04_areas" else ".pdf"              # the map has too many points for a pdf
    fig.savefig(os.path.join(report, name.split("_", 1)[1] + ending), dpi=300, bbox_inches="tight")
  kind, question = HEADERS[name]
  box = fig.get_tightbbox(fig.canvas.get_renderer())               # inches
  x, y = box.x0/fig.get_figwidth(), (box.y1 + 0.22)/fig.get_figheight()
  tag = fig.text(x, y, " " + kind + " ", color="white", fontsize=11, fontweight="bold", va="bottom",
                 bbox=dict(facecolor=KIND[kind], edgecolor="none", pad=3))
  end = tag.get_window_extent(fig.canvas.get_renderer()).x1/fig.bbox.width
  fig.text(end + 0.14/fig.get_figwidth(), y, question, fontsize=14, fontweight="bold", va="bottom")
  os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
  fig.savefig(os.path.join(HERE, "figures", name + ".png"), dpi=200, bbox_inches="tight")
  plt.show()

def logAxis(axis, ticks, labels=None):
  """Logarithmic axis with a few readable ticks. axis: ax.xaxis or ax.yaxis."""
  axis.axes.set(**{axis.axis_name + "scale": "log"})
  axis.set_ticks(ticks)
  axis.set_ticklabels(labels or ["{:,}".format(x) for x in ticks])
  axis.set_minor_locator(plt.NullLocator())

def drawPlaces(ax, places, size=1):
  """Grey dots where people live: the shape of the country."""
  ax.scatter(places["lon"], places["lat"], s=size, color=LIGHT, linewidth=0, rasterized=True)
  ax.set_aspect(1/math.cos(math.radians(places["lat"].mean())))
  ax.axis("off")

def drawCoast(ax):
  coast = pd.read_csv(os.path.join(HERE, "data", "french_coastline.csv"))
  for k, line in coast.groupby("line"):
    ax.plot(line["lon"], line["lat"], color=GREY, linewidth=0.6)

def strip(ax, values, label, ticks, names=None):
  """One dot per area, one line per country, on a logarithmic axis. The black line is the median."""
  for y, c in enumerate(("NL", "FR")):
    v = values[AREAS.loc[values.index, "group"] == c]
    shift = np.random.default_rng(0).uniform(-0.22, 0.22, len(v))
    ax.scatter(v, y + shift, color=COLOR[c], marker=MARKER[c], s=30, alpha=0.6, edgecolor="white", linewidth=0.5)
    ax.plot([v.median()]*2, [y - 0.34, y + 0.34], color="black", linewidth=2.5)
  logAxis(ax.xaxis, ticks, names)
  ax.set_yticks([0, 1])
  ax.set_yticklabels(["Dutch coast", "French coast"])
  ax.set_ylim(1.5, -0.5)
  ax.set_xlabel(label)

######################## Figures of dike_fairness.ipynb ########################

def tradeoff(raise_now, cost_now, cost_later):
  """Figure 1: the choice of the first raise. cost_later: floods and later raises, if the first raise is raise_now."""
  fig, ax = plt.subplots(figsize=[9, 4.8])
  total = cost_now + cost_later
  ax.plot(raise_now[1:], cost_later[1:], color=BLUE, linewidth=2, label="later: floods and next raises")
  ax.plot(raise_now[1:], cost_now[1:], color=ORANGE, linewidth=2, label="now: cost of the raise")
  ax.plot(raise_now[1:], total[1:], color="black", linewidth=2.5, label="total")
  ax.scatter(0, total[0], facecolor="white", edgecolor="black", s=90, zorder=3, clip_on=False)
  ax.annotate("wait: %.0f M€" % total[0], (0, total[0]), xytext=(6, 12), textcoords="offset points")
  best = np.argmin(total)
  ax.scatter(raise_now[best], total[best], color="black", s=90, zorder=3)
  ax.annotate("best: %d cm, %.0f M€" % (raise_now[best], total[best]), (raise_now[best], total[best]), xytext=(0, 14),
              textcoords="offset points", ha="center", fontweight="bold")
  ax.set_xlabel("Raise of the dike this year (cm)")
  ax.set_ylabel("Discounted cost (M€)")
  ax.set_ylim(0, 1000)
  ax.legend(loc="upper right")
  fig.tight_layout()
  save(fig, "01_tradeoff")

def reproduction(probabilities, standard, policies, front):
  """Figure 2. Left: flood probability of each year. probabilities: {plan: array}.
  Right: cost and highest flood probability of the plans of the Rhodium example (NSGA-II), and of the DP with stricter and
  stricter limits.
  policies, front: columns cost, probability."""
  fig, axes = plt.subplots(1, 2, figsize=[10.4, 3.8])
  for (label, P), color, style in zip(probabilities.items(), (GREY, ORANGE, BLUE), ("-", "-", "--")):
    axes[0].semilogy(2025 + np.arange(len(P)), P, color=color, linestyle=style, linewidth=2, label=label)
  axes[0].axhline(standard, color="black", linestyle=":", linewidth=2,
                  label="old legal standard (1/%d)" % round(1/standard))
  axes[0].set_xlabel("Year")
  axes[0].set_ylabel("Flood probability per year")
  axes[0].set_ylim(1e-6, 300)                                      # room for the legend
  axes[0].set_yticks([1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1])
  axes[0].yaxis.set_minor_locator(plt.NullLocator())
  axes[0].legend(loc="upper left", fontsize=11)
  axes[1].scatter(policies["cost"], policies["probability"], color=ORANGE, s=30, alpha=0.7,
                  label="Rhodium example (NSGA-II), 100 plans")
  axes[1].plot(front["cost"], front["probability"], color=BLUE, marker="o", linewidth=2,
               label="our DP, with a stricter and stricter limit")
  logAxis(axes[1].yaxis, [1/1000, 1/2000, 1/5000, 1/10000, 1/20000, 1/50000],
          ["1/1,000", "1/2,000", "1/5,000", "1/10,000", "1/20,000", "1/50,000"])
  axes[1].set_xlabel("Total cost (M€)")
  axes[1].set_ylabel("Highest flood probability")
  axes[1].set_xlim(500, 1100)
  axes[1].set_ylim(top=1/500)
  axes[1].legend(loc="upper right", fontsize=11)
  fig.tight_layout()
  save(fig, "02_reproduction")

def threePlanners(plans, costs):
  """Figure 3. Left: height of the dike. Right: distribution of the cost in the 500 futures.
  plans: {planner: height in each year}. costs: {planner: cost in each future}."""
  fig, axes = plt.subplots(1, 2, figsize=[13, 4.6])
  for (planner, plan), color in zip(plans.items(), (GREY, BLUE, ORANGE)):
    axes[0].step(2025 + np.arange(101), plan[:101], color=color, linewidth=2, where="post", label=planner)
    p = np.arange(1, len(costs[planner]) + 1)/(len(costs[planner]) + 1)
    axes[1].step(np.sort(costs[planner]), p, color=color, linewidth=2, label=planner)
  axes[0].set_xlabel("Year")
  axes[0].set_ylabel("Height built since today (cm)")
  axes[0].set_ylim(bottom=0)
  axes[0].legend(loc="upper left")
  axes[1].set_xlabel("Cost of the next 100 years, dikes and floods (M€)")
  axes[1].set_ylabel("Cumulative probability")
  fig.tight_layout()
  save(fig, "03_three_planners")

def areasMap(places):
  """Figure 4: where the areas are, and the income of the people who live there."""
  colors = LinearSegmentedColormap.from_list("income", [ORANGE, "#e3e3e3", BLUE])       # orange: poorer, blue: richer
  scale = Normalize(0.8, 1.2)
  fig, axes = plt.subplots(1, 2, figsize=[9.6, 5.1])

  drawPlaces(axes[0], places[places["country"] == "NL"], size=1.5)
  rings = pd.read_csv(os.path.join(HERE, "data", "dutch_rings.csv"))
  income = AREAS[AREAS["group"] == "NL"].groupby("ring")["income_ratio"].first()
  for (ring, part), line in rings[rings["ring"].isin(income.index)].groupby(["ring", "part"]):
    axes[0].fill(line["lon"], line["lat"], facecolor=colors(scale(income[ring])), edgecolor=GREY, linewidth=0.6)
  axes[0].set_title(NAME["NL"] + "\nin 21 dike rings")

  drawPlaces(axes[1], places[places["country"] == "FR"], size=0.4)
  drawCoast(axes[1])
  a = AREAS[AREAS["group"] == "FR"].sort_values("homes", ascending=False)            # small circles on top
  dots = axes[1].scatter(a["lon"], a["lat"], s=15 + a["homes"]/60, c=a["income_ratio"], cmap=colors, norm=scale,
                         edgecolor="white", linewidth=0.8, zorder=3)
  for name, shift, side in (("Dunkerque", (34, 8), "left"), ("Calais", (-24, 6), "right"),
                            ("Le Havre", (14, -13), "left"), ("Île de Ré", (-12, -4), "right")):
    axes[1].annotate(name, a.loc[name, ["lon", "lat"]], xytext=shift, textcoords="offset points", ha=side,
                     va="center", fontsize=10)
  axes[1].set_title(NAME["FR"] + "\ncircle = number of exposed homes")
  fig.colorbar(dots, ax=axes, orientation="horizontal", shrink=0.5, pad=0.03,
               label="Income of residents / national mean")
  save(fig, "04_areas")

def whatPlansAchieve(never, best):
  """Figure 5: the next 100 years if no dike is raised any more, and with the cheapest plans.
  never, best: {country: table with one row per area}."""
  fig, axes = plt.subplots(1, 3, figsize=[13, 4.2])
  x, countries = np.arange(len(best)), list(best)
  for ax, column, scale, label in ((axes[0], "people_flooded", 1e6,
                                    "Residents flooded in 100 years (millions,\neach flood counted)"),
                                   (axes[1], "losses_100y", 1e3, "Flood losses in 100 years\n(billion €)")):
    for tables, shift, color, name in ((never, -0.2, LIGHT, "dikes never raised"), (best, 0.2, BLUE, "cheapest plans")):
      bars = ax.bar(x + shift, [tables[c][column].sum()/scale for c in countries], 0.38, color=color, label=name)
      ax.bar_label(bars, fmt="{:,.2f}".format if column == "people_flooded" else "{:,.1f}".format, padding=3)
    ax.set_title(label, fontsize=12)
    ax.margins(y=0.15)
  bars = axes[2].bar(x, [best[c]["investment"].sum()/1e3 for c in countries], 0.45, color=BLUE)
  axes[2].bar_label(bars, fmt="%.1f", padding=3)
  axes[2].set_title("Price of the cheapest plans\n(billion €)", fontsize=12)
  axes[2].margins(0.3, 0.15)
  for ax in axes:
    ax.set_xticks(x)
    ax.set_xticklabels([NAME[c].split(" (")[0] for c in countries])
  fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2)
  fig.tight_layout(rect=(0, 0.08, 1, 1))
  save(fig, "05_what_plans_achieve")

def whyProtected(panels, correlations):
  """Figure 6: protection against three characteristics of the areas.
  panels: {country: (protection, {label: characteristic})}. correlations: {(country, label): (rho, p-value)}."""
  fig, axes = plt.subplots(2, 3, figsize=[11.2, 6.8], sharey=True, sharex="col")
  for row, (c, (protection, characteristics)) in zip(axes, panels.items()):
    for ax, (label, x) in zip(row, characteristics.items()):
      rho, p = correlations[(c, label)]
      ax.scatter(x, protection, color=COLOR[c], s=45, alpha=0.8)
      ax.set_yscale("log")
      if c == "FR": ax.set_xlabel(label)
      ax.set_title("rank correlation = %.2f (p %s)" % (rho, "< 0.001" if p < 0.001 else "= %.3f" % p if p < 0.01 else "= %.2f" % p),
                   fontsize=12)
    row[0].set_xscale("log")
    row[0].set_ylabel(NAME[c] + "\none flood every ... years")
  fig.tight_layout()
  save(fig, "06_why_protected")

def equityWeights(change):
  """Figure 7: change in investment when losses are weighted by income.
  change: {case: {country: (poorer areas, richer areas)}}, in %."""
  fig, axes = plt.subplots(1, len(change), figsize=[10.4, 3.4], sharey=True)
  for ax, (case, countries) in zip(axes, change.items()):
    for k, (group, color) in enumerate((("areas poorer than the national mean", GREEN),
                                        ("areas richer than the national mean", GREY))):
      bars = ax.bar(np.arange(len(countries)) + 0.38*(k - 0.5), [v[k] for v in countries.values()], 0.36, color=color,
                    label=group)
      ax.bar_label(bars, fmt="%+.1f%%", padding=3)
    ax.axhline(0, color=GREY, linewidth=1)
    ax.set_xticks(range(len(countries)))
    ax.set_xticklabels([NAME[c] for c in countries])
    ax.set_title(case)
    ax.margins(y=0.2)
  axes[0].set_ylabel("Change in investment (%)")
  fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2)
  fig.tight_layout(rect=(0, 0.08, 1, 1))
  save(fig, "07_income_weights")

def rulesAndBudget(results):
  """Figure 8: losses and residents flooded under each rule, compared with the cheapest plans with the same budget.
  results: columns country, budget (%), rule, losses, flooded (%; nan: the budget is too small)."""
  fig, axes = plt.subplots(2, 2, figsize=[10.4, 5.3], sharey="row", sharex=True)
  colors = {"Income weights": BLUE, "Every home the same": ORANGE, "Minimum 1/1000": GREEN}
  for row, (column, label) in zip(axes, (("losses", "Flood losses\n(%, vs cheapest)"),
                                          ("flooded", "Residents flooded\n(%, vs cheapest)"))):
    for ax, (c, x) in zip(row, results.groupby("country", sort=False)):
      for k, (rule, color) in enumerate(colors.items()):
        y = x[x["rule"] == rule].sort_values("budget", ascending=False)
        place = np.arange(len(y)) + 0.26*(k - 1)
        bars = ax.bar(place, y[column].fillna(0), 0.23, color=color, label=rule)
        ax.bar_label(bars, ["" if np.isnan(v) else "%+.0f" % v for v in y[column]], fontsize=10, padding=2)
        for p, v in zip(place, y[column]):
          if np.isnan(v): ax.text(p, 0, " budget too small", color=color, rotation=90, ha="center", va="bottom",
                                  fontsize=9)
      ax.axhline(0, color=GREY, linewidth=1)
      ax.set_xticks(range(3))
      ax.set_xticklabels(["budget 100%", "75%", "50%"])
      ax.margins(y=0.18)
    row[0].set_ylabel(label)
  for ax, c in zip(axes[0], ("NL", "FR")): ax.set_title(NAME[c])
  fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="lower center", ncol=3)
  fig.tight_layout(rect=(0, 0.05, 1, 1))
  save(fig, "08_rules_and_budget")

def efficiencyAndFairness(front, rules):
  """Figure 9: what it costs to protect the least protected area better.
  front: columns country, minimum, cost (% more than the cheapest plans), worst (protection of the least protected area),
         person (EUR per resident flooding avoided). rules: columns country, rule, cost, worst."""
  fig, axes = plt.subplots(1, 2, figsize=[11.2, 4.4])
  markers = {"Cheapest overall": "o", "Income weights": "D", "Every home the same": "s", "Nobody worse than today": "*"}
  for c, x in front.groupby("country", sort=False):
    start = rules[(rules["country"] == c) & (rules["rule"] == "Cheapest overall")]
    axes[0].plot([*start["cost"], *x["cost"]], [*start["worst"], *x["worst"]], color=COLOR[c], linewidth=2,
                 label=NAME[c])
    axes[1].plot(x["minimum"], x["person"]/1000, color=COLOR[c], linewidth=2, marker=MARKER[c], label=NAME[c])
    for rule, y in rules[rules["country"] == c].set_index("rule").iterrows():
      axes[0].scatter(y["cost"], y["worst"], color=COLOR[c], marker=markers[rule],
                      s=220 if markers[rule] == "*" else 70,
                      edgecolor="white", zorder=3)
  handles = axes[0].get_legend_handles_labels()[0]
  handles += [plt.Line2D([], [], color=GREY, marker=m, linestyle="", markersize=13 if m == "*" else 8, label=rule)
              for rule, m in markers.items()]
  axes[0].legend(handles=handles, loc="lower right", fontsize=10)
  logAxis(axes[0].yaxis, [30, 100, 300, 1000, 3000, 10000, 30000])
  axes[0].set_xlabel("Extra total cost (%, vs cheapest plans)")
  axes[0].set_ylabel("Least protected area:\none flood every ... years")
  axes[0].set_title("Lines: a minimum for everyone, stricter and stricter", fontsize=12)
  ticks = [30, 100, 300, 1000, 3000, 10000, 30000]
  logAxis(axes[1].xaxis, ticks, ["1/%d" % x if x < 1000 else "1/%dk" % (x/1000) for x in ticks])
  logAxis(axes[1].yaxis, [25, 50, 100, 200, 300])
  axes[1].set_title("What each flooding avoided costs", fontsize=12)
  axes[1].set_xlabel("Minimum for everyone (k: thousand years)")
  axes[1].set_ylabel("Cost (thousand € per\nresident flooding avoided)")
  fig.tight_layout()
  save(fig, "09_efficiency_and_fairness")

def communities(front):
  """Figure 10: one objective per community. Residents flooded in the poorer and in the richer half of the residents, with the
  same budget, when the losses of the poorer half count more and more. front: columns country, weight, poorer, richer, losses."""
  fig, axes = plt.subplots(1, 2, figsize=[10.4, 4.2])
  for ax, (c, x) in zip(axes, front.groupby("country", sort=False)):
    ax.plot(x["richer"], x["poorer"], color=COLOR[c], marker=MARKER[c], linewidth=2)
    for k, y in x.iterrows():
      if y["weight"] in (1/16, 1/4, 1, 4, 16):
        label = {1/16: "1/16", 1/4: "1/4"}.get(y["weight"], "%g" % y["weight"])
        ax.annotate("x" + label, (y["richer"], y["poorer"]), xytext=(7, 5), textcoords="offset points", fontsize=11)
    y = x[x["weight"] == 1].iloc[0]
    ax.scatter(y["richer"], y["poorer"], color="black", s=110, zorder=4, label="cheapest overall")
    ax.set_title(NAME[c])
    ax.set_xlabel("Residents flooded in 100 years, richer half")
    ax.margins(0.12)
    for axis in (ax.xaxis, ax.yaxis): axis.set_major_formatter("{x:,.0f}")
    ax.locator_params(axis="x", nbins=5)
  axes[0].set_ylabel("Residents flooded in 100 years,\npoorer half")
  axes[0].legend(title="x2, x4...: weight given to\nthe losses of the poorer half")
  fig.tight_layout()
  save(fig, "10_two_communities")

def realSystems(tax, limit=40):
  """Figure 11: local tax that each area needs for its best plan, under three payment rules.
  tax: {country: {rule: € per inhabitant per year, one value per area}}."""
  fig, axes = plt.subplots(1, 2, figsize=[10.4, 3.5], sharey=True, sharex=True)
  for ax, (c, rules) in zip(axes, tax.items()):
    for y, (rule, v) in enumerate(rules.items()):
      v = v.clip(lower=0.1)                                        # areas that need no raise for 100 years: on the left edge
      shift = np.random.default_rng(0).uniform(-0.2, 0.2, len(v))
      above = (v > limit).values
      ax.scatter(v[~above], (y + shift)[~above], color=COLOR[c], marker=MARKER[c], s=35, alpha=0.6, edgecolor="white",
                 linewidth=0.5)
      ax.scatter(v[above], (y + shift)[above], color="#d63031", marker="X", s=60)
      ax.text(5000, y, "%d of %d\nabove" % (above.sum(), len(v)), ha="right", va="center", fontsize=10,
              color="#d63031" if above.any() else GREY)
    ax.axvline(limit, color=GREY, linestyle="--", linewidth=1.5)
    ax.set_title(NAME[c])
    ax.set_xlabel("Local tax needed (€ per inhabitant per year)")
  logAxis(axes[0].xaxis, [0.1, 1, 10, 40, 100, 1000], ["0", "1", "10", "40", "100", "1,000"])
  axes[0].set_xlim(0.07, 6000)
  axes[0].set_yticks(range(len(rules)))
  axes[0].set_yticklabels(rules)
  axes[0].set_ylim(len(rules) - 0.5, -0.6)
  axes[0].text(34, 0.5, "legal limit\nin France", color=GREY, fontsize=10, ha="right", va="center")
  fig.tight_layout()
  save(fig, "11_real_systems")

def assumptions(checks):
  """Figure 12: the three key numbers under each assumption. checks: columns (country, number)."""
  fig, axes = plt.subplots(1, 3, figsize=[14, 5.5], sharey=True)
  for ax, (number, label) in zip(axes, NUMBERS.items()):
    for c, shift in (("NL", -0.13), ("FR", 0.13)):
      x = checks[(c, number)]
      ax.axvline(x.iloc[0], color=COLOR[c], linewidth=1, linestyle=":")
      ax.scatter(x, np.arange(len(x)) + shift, color=COLOR[c], marker=MARKER[c], s=50, zorder=3, label=NAME[c])
    ax.set_xlabel(label)
  axes[0].set_xscale("symlog", linthresh=1)
  axes[0].set_xticks([0, 1, 10, 100])
  axes[0].set_xticklabels(["0", "1", "10", "100"])
  axes[1].set_xlim(left=0)
  axes[0].set_yticks(range(len(checks)))
  axes[0].set_yticklabels(checks.index, fontsize=10)
  axes[0].invert_yaxis()
  axes[2].set_xlim(0.9, 70)
  logAxis(axes[2].xaxis, [1, 2, 5, 10, 20, 50], ["x1", "x2", "x5", "x10", "x20", "x50"])
  fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2)
  fig.tight_layout(rect=(0, 0.06, 1, 1))
  save(fig, "12_assumptions")

######################## Figures of appendix.ipynb ########################

def inputs(a):
  """Figure A1: the inputs that differ between the two coasts. a: rows of areas.csv. Black line: median."""
  fig, axes = plt.subplots(2, 2, figsize=[13, 5.6], sharey=True)
  strip(axes[0, 0], 1/a["P0"], "Flood probability today", [100, 1000, 10000], ["1/100", "1/1,000", "1/10,000"])
  strip(axes[0, 1], math.log(10)/a["alpha"], "Raise that divides the flood probability by 10 (cm)", [30, 50, 100, 200])
  strip(axes[1, 0], 1e6/a["homes_per_euro"]/1000,
        "Cost of dividing the probability by 10 (thousand € per flooded home)",
        [1, 3, 10, 30, 100, 300])
  strip(axes[1, 1], 1000*a["V0"]/a["flooded"], "Loss in a flood (thousand € per flooded resident)",
        [50, 100, 200, 500, 1000])
  fig.tight_layout()
  save(fig, "A01_inputs")

def valueOfAFlood(parts):
  """Figure A2. Left: loss per flooded resident. parts: {component: {country: thousand €}}. Middle and right: how the damage
  of a home and the number of deaths grow with the depth of the water (official Dutch method, used in both countries)."""
  fig, axes = plt.subplots(1, 3, figsize=[15, 4.8], gridspec_kw={"width_ratios": [1.15, 1, 1]})
  left = {"NL": 0, "FR": 0}
  for (part, values), color in zip(parts.items(), ("#1c5cab", "#86b6ef", "#f7b48f", ORANGE)):
    for y, c in enumerate(("NL", "FR")):
      axes[0].barh(y, values[c], left=left[c], height=0.55, color=color, edgecolor="white", linewidth=2,
                   label=part if y == 0 else None)
      axes[0].text(left[c] + values[c]/2, y, "%.0f" % values[c], ha="center", va="center", fontsize=11,
                   color="white" if color == "#1c5cab" else "black")
      left[c] += values[c]
  axes[0].set_yticks([0, 1])
  axes[0].set_yticklabels(["Dutch\ncoast", "French\ncoast"])
  axes[0].set_ylim(1.6, -0.5)
  axes[0].set_xlabel("Thousand € per flooded resident")

  curves = pd.read_csv(os.path.join(HERE, "data", "depth_curves.csv"))
  x = np.linspace(0, 5, 200)
  damage = lambda floor, curve: np.interp(x, curves["depth"], curve(floor))
  axes[1].plot(x, damage(100, lambda m2: curves["building"]*m2 + 70*curves["contents"]), color="#1c5cab", linewidth=2.5,
               label="Dutch official method (used)")
  axes[1].plot(x, damage(100, lambda m2: curves["french_house"]*m2/1000), color=GREY, linewidth=2, linestyle="--",
               label="French official method (tested)")
  axes[1].set_xlabel("Depth of the water (m)")
  axes[1].set_ylabel("Damage of a 100 m² house (thousand €)")
  axes[1].set_ylim(0, 215)
  axes[1].legend(loc="upper left", fontsize=10)
  depth = np.maximum(x, 0.01)
  death = [0.5*(1 + math.erf((math.log(h) - 7.60)/2.75/math.sqrt(2))) for h in depth]
  axes[2].plot(x, 100*np.array(death), color=ORANGE, linewidth=2.5)
  axes[2].set_xlabel("Depth of the water (m)")
  axes[2].set_ylabel("Deaths (% of the residents still there)")
  fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=4, fontsize=11)
  fig.tight_layout(rect=(0, 0.07, 1, 1))
  save(fig, "A02_value_of_a_flood")

def officialOptimum(ours, official):
  """Figure A3: best protection of each Dutch area, our model against the official study."""
  fig, ax = plt.subplots(figsize=[6.5, 5.6])
  ax.scatter(official, ours, color=BLUE, s=50, alpha=0.8)
  ticks = [300, 1000, 3000, 10000]
  ax.plot([180, 20000], [180, 20000], color=GREY, linewidth=1.5)
  ax.text(230, 205, "same result", color=GREY, rotation=41, fontsize=10)
  for axis, label in ((ax.xaxis, "Official study"), (ax.yaxis, "Our model")):
    logAxis(axis, ticks, ["1/{:,}".format(x) for x in ticks])
    axis.set_label_text(label + ": best flood probability")
  ax.set_xlim(180, 20000)
  ax.set_ylim(180, 20000)
  save(fig, "A03_official_optimum")

def futures(rise, central):
  """Figure A4: the 500 futures of the water level. rise: cm per year in each future, and in the central one."""
  fig, axes = plt.subplots(1, 2, figsize=[13, 4.6], gridspec_kw={"width_ratios": [1.5, 1]})
  years = np.arange(2025, 2126)
  axes[0].plot(years, np.outer(years - 2025, rise[:150]), color=BLUE, linewidth=0.5, alpha=0.25)
  axes[0].plot(years, (years - 2025)*central, color="black", linewidth=2.5,
               label="central future: %.2f cm per year" % central)
  axes[0].plot([], [], color=BLUE, linewidth=1, label="other possible futures (150 of the 500)")
  axes[0].set_xlabel("Year")
  axes[0].set_ylabel("Rise of the water since today (cm)")
  axes[0].legend(loc="upper left")
  axes[1].hist(75*rise, bins=20, color=BLUE, edgecolor="white")
  axes[1].axvline(75*central, color="black", linewidth=2.5)
  axes[1].set_xlabel("Rise between today and 2100 (cm)")
  axes[1].set_ylabel("Number of futures")
  fig.tight_layout()
  save(fig, "A04_futures")

def fewAreas(plans):
  """Figure A5: height of the dike and flood probability in a few areas. plans: {area: (country, height, probability)}."""
  fig, axes = plt.subplots(1, 2, figsize=[13, 4.8])
  years = 2025 + np.arange(100)
  styles = {}
  for name, (c, height, P) in plans.items():
    style = styles[c] = "--" if c in styles else "-"
    axes[0].step(years, height[:100], where="post", color=COLOR[c], linestyle=style, linewidth=2, label=name)
    axes[1].plot(years, 1/P[:100], color=COLOR[c], linestyle=style, linewidth=2, label=name)
  axes[0].set_ylabel("Height built since today (cm)")
  axes[1].set_ylabel("One flood every ... years")
  logAxis(axes[1].yaxis, [100, 1000, 10000, 100000, 1000000])
  for ax in axes: ax.set_xlabel("Year")
  axes[0].legend(loc="upper left")
  fig.tight_layout()
  save(fig, "A05_four_areas")

def whoIsProtected(rules, shown=21):
  """Figure A6: protection of each area under each rule, for areas spread from the least to the most protected.
  rules: {country: {rule: table of shareBudget}}."""
  fig, axes = plt.subplots(1, 2, figsize=[14, 7.5])
  style = ((GREY, "o"), (BLUE, "D"), (ORANGE, "s"), (GREEN, "^"))
  for ax, c in zip(axes, rules):
    cheapest = rules[c]["Cheapest overall"]["return_period"].sort_values()
    order = cheapest.index[np.linspace(0, len(cheapest) - 1, shown).round().astype(int)]
    for (rule, table), (color, marker) in zip(rules[c].items(), style):
      if table is None: continue                                   # the budget cannot pay for this minimum
      ax.scatter(table.loc[order, "return_period"], range(len(order)), color=color, marker=marker, s=70, alpha=0.85,
                 label=rule, zorder=3)
    logAxis(ax.xaxis, [10, 100, 1000, 10000, 100000])
    ax.set_xlim(8, 300000)                                         # same scale in both countries
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([name[:28] for name in order])
    ax.set_xlabel("One flood every ... years")
    ax.set_title(NAME[c] + ": %d areas,\nfrom the least to the most protected" % shown)
  fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=4, fontsize=11)
  fig.tight_layout(rect=(0, 0.04, 1, 1))
  save(fig, "A06_who_is_protected")

def saferThanToday(x):
  """Figure A7: flood probability today and with the cheapest plans.
  x: columns country, today, plan (one flood every ... years)."""
  fig, axes = plt.subplots(1, 2, figsize=[13, 5.2], sharey=True)
  for ax, (c, y) in zip(axes, x.groupby("country", sort=False)):
    y = y.sort_values("plan")
    place = 100*(np.arange(len(y)) + 0.5)/len(y)
    worse = (y["plan"] < y["today"]).values
    ax.vlines(place, y["today"], y["plan"], color="#cccccc", linewidth=1.5, zorder=1)
    ax.scatter(place, y["today"], color="black", marker="_", s=70, linewidth=2, zorder=3, label="today")
    ax.scatter(place[~worse], y["plan"][~worse], color=GREEN, s=45, zorder=3, label="next 100 years, safer")
    ax.scatter(place[worse], y["plan"][worse], color="#d63031", marker="v", s=55, zorder=3,
               label="next 100 years, less safe")
    ax.set_title("%s: %d less safe" % (NAME[c], worse.sum()))
    ax.set_xlabel("Areas, from the least to the most protected (%)")
    logAxis(ax.yaxis, [100, 1000, 10000, 100000])
  axes[0].set_ylim(40, 200000)
  axes[0].set_ylabel("One flood every ... years")
  axes[0].legend(loc="upper left")
  fig.tight_layout()
  save(fig, "A07_safer_than_today")

def housePrices(change, correlations):
  """Figure A8. Left: how protection changes when losses follow house prices.
  change: columns country, price (house price / mean), protection (with prices / without).
  Right: rank correlation of protection with income. correlations: {case: {country: value}}."""
  fig, axes = plt.subplots(1, 2, figsize=[13, 5], gridspec_kw={"width_ratios": [1.3, 1]})
  for c, x in change.groupby("country", sort=False):
    axes[0].scatter(x["price"], x["protection"], color=COLOR[c], marker=MARKER[c], s=50, alpha=0.8, label=NAME[c])
  for name, shift, side in (("Île de Ré", (-9, 4), "right"), ("Calais", (9, -5), "left")):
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
  axes[1].set_xlim(-0.7, 0.5)
  axes[1].set_xlabel("Rank correlation of protection with income\n"
                     "(negative: poorer areas are better protected,\npositive: richer areas are)")
  fig.tight_layout()
  save(fig, "A08_house_prices")

def secondHomes(every_home, only_residents, largest=25):
  """Figure A9: protection of the French areas if second homes count or not."""
  a = AREAS.loc[every_home.index].nlargest(largest, "homes").sort_values("second_home_share")
  y = range(len(a))
  fig, ax = plt.subplots(figsize=[9, 7.5])
  ax.hlines(y, every_home[a.index], only_residents[a.index], color="#bbbbbb", linewidth=2, zorder=1)
  ax.scatter(every_home[a.index], y, color=BLUE, s=60, zorder=3, label="Every home counts")
  ax.scatter(only_residents[a.index], y, color=ORANGE, marker="s", s=55, zorder=3,
             label="Only permanent residents count")
  logAxis(ax.xaxis, [100, 1000, 10000])
  ax.set_yticks(y)
  ax.set_yticklabels(["%s (%.0f%%)" % (name, 100*s) for name, s in a["second_home_share"].items()], fontsize=10)
  ax.set_xlabel("One flood every ... years")
  ax.set_title("The %d largest French areas (share of second homes)" % largest)
  ax.legend(loc="upper center", bbox_to_anchor=(0.4, -0.1), ncol=2)
  save(fig, "A09_second_homes")

def whoPays(who):
  """Figure A10: every area pays for its own dike, up to a limit per home.
  who: columns country, limit (€ per home per year), losses (1 = best plans), areas (% that can afford their best plan)."""
  fig, axes = plt.subplots(1, 2, figsize=[13, 4.8])
  for c, x in who.groupby("country", sort=False):
    axes[0].plot(x["limit"], x["areas"], color=COLOR[c], marker=MARKER[c], linewidth=2, label=NAME[c])
    axes[1].plot(x["limit"], x["losses"], color=COLOR[c], marker=MARKER[c], linewidth=2, label=NAME[c])
  for ax in axes:
    logAxis(ax.xaxis, [50, 100, 200, 500, 1000, 2000, 5000])
    ax.set_xlabel("Most that a home can pay (€ per year)")
  axes[0].set_ylabel("Areas that can pay for their best plan (%)")
  axes[0].set_ylim(0, 103)
  logAxis(axes[1].yaxis, [1, 2, 5, 10, 20], ["x1", "x2", "x5", "x10", "x20"])
  axes[1].set_ylabel("Flood losses of the next 100 years\n(x1 = the money can move between areas)")
  axes[0].legend(loc="lower right")
  fig.tight_layout()
  save(fig, "A10_who_can_pay")

def sameConditions(steps):
  """Figure A11: the two countries when we remove their differences one after the other. steps: columns (country, number)."""
  fig, axes = plt.subplots(1, 3, figsize=[14, 4], sharey=True)
  for ax, (number, label) in zip(axes, NUMBERS.items()):
    for c in ("NL", "FR"):
      ax.plot(steps[(c, number)], range(len(steps)), color=COLOR[c], marker=MARKER[c], markersize=9, linewidth=1.5,
              label=NAME[c])
    ax.set_xlabel(label)
    if number == "own":
      ax.set_xlim(0.9, 25)
      logAxis(ax.xaxis, [1, 2, 5, 10, 20], ["x1", "x2", "x5", "x10", "x20"])
    else: ax.set_xlim(left=0)
  axes[0].set_yticks(range(len(steps)))
  axes[0].set_yticklabels(steps.index)
  axes[0].invert_yaxis()
  fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2)
  fig.tight_layout(rect=(0, 0.08, 1, 1))
  save(fig, "A11_same_conditions")

def randomErrors(draws):
  """Figure A12: the results with our inputs (first row of draws) and with 10 random sets of errors.
  draws: columns (country, result)."""
  results = list(dict.fromkeys(result for c, result in draws.columns))
  fig, axes = plt.subplots(1, len(results), figsize=[14, 3.2], sharey=True)
  for ax, result in zip(axes, results):
    for y, c in enumerate(("NL", "FR")):
      v = draws[(c, result)].astype(float)
      ax.plot([v.iloc[1:].min(), v.iloc[1:].max()], [y, y], color=COLOR[c], linewidth=8, alpha=0.2,
              solid_capstyle="round")
      ax.scatter(v.iloc[1:], [y]*(len(v) - 1), color=COLOR[c], marker=MARKER[c], s=40, alpha=0.7)
      ax.scatter(v.iloc[0], y, color="black", marker="|", s=420, linewidth=3, zorder=3)
    if "Correlation" in result: ax.axvline(0, color=GREY, linewidth=1)
    else:
      ax.set_xlim(0.9, 40)
      logAxis(ax.xaxis, [1, 2, 5, 10, 20], ["x1", "x2", "x5", "x10", "x20"])
    ax.set_xlabel(result)
  axes[0].set_yticks([0, 1])
  axes[0].set_yticklabels(["Dutch coast", "French coast"])
  axes[0].set_ylim(1.5, -0.5)
  fig.tight_layout()
  save(fig, "A12_random_errors")

def exposureMap(places):
  """Figure A13: every neighbourhood that would be flooded without dikes, at the same scale in both countries."""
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
  save(fig, "A13_exposure_map")

def incomeAndExposure(fifths, gaps):
  """Figure A14. Left: exposure of each income group compared with its country. fifths: one column per country.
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
  axes[1].set_yticklabels(["Whole country", "Same municipality",
                           "Same municipality,\nwithout the 10\nmost influential"])
  axes[1].invert_yaxis()
  axes[1].set_xlabel("Income of exposed neighbourhoods vs the others (%)")
  fig.tight_layout()
  save(fig, "A14_income_and_exposure")
