"""The dike model, in six steps.

  1. The equations of Eijgenraam et al. (2014)            same as in original/
  2. One area: its data, and 500 possible futures         added
  3. The best plan of one dike: dynamic programming       same method as homework 5
  4. A risk-averse planner (CVaR)                         added
  5. Several areas: one shared budget, fairness weights   added
  6. Compare the fairness rules                           added

Section 1 of dike_fairness.ipynb writes the simplest version of the DP line by line and compares it with the original model.
Here is the version used for all the areas: same equations, written with tables so that it runs fast.
Units: million euros, cm, years. t = 0 is today, and h = 0 is the dike of today."""
import functools
import math
import os
for variable in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
  os.environ.setdefault(variable, "1")          # one thread per process: the areas are solved in parallel
import numpy as np
import pandas as pd
from parallel import Solver

# one row per area; the sources of every number are in data/build/build_areas.py
HERE = os.path.dirname(os.path.abspath(__file__))
AREAS = pd.read_csv(os.path.join(HERE, "data", "areas.csv")).set_index("name")
# "NL" and "FR" are the two coasts, built with the same method; "paper" = the 21 rings of Eijgenraam et al. (2014)
GROUPS = {g: list(AREAS.index[AREAS["group"] == g]) for g in ("NL", "FR", "paper")}

T = 300                                         # number of years (stages of the DP)
CM = 2                                          # step between two heights (cm)
HEIGHTS = np.arange(0, 901, CM, dtype=float)    # possible heights of the dike (states of the DP)
N = 500                                         # number of futures
DELTA = {"NL": 0.0225, "FR": 0.032}             # official discount rate of each country
GROWTH = {"NL": 0.02, "FR": 0.016}              # growth of the losses (gamma)
LOAN = 30                                       # a raise is paid back over 30 years


######################## 1. The equations of Eijgenraam et al. (2014) ########################

def investmentCost(u, h0, c, b, lam):
  """I(h0, u): cost (M€) of raising by u cm a dike already raised by h0 cm."""
  return (c + b*u)*np.exp(lam*(h0 + u))

def floodProbability(t, h, P0, alpha, eta):
  """P(t, h): rises with the water (eta cm per year), falls with the height of the dike."""
  return P0*np.exp(alpha*(eta*t - h))

def expectedLoss(t, h, P0, V0, alpha, eta, zeta, rate):
  """Loss x flood probability, discounted, summed over year t. rate: growth of the losses - discount rate."""
  return P0*V0*np.exp((zeta - alpha)*h)*integral(alpha*eta + rate, t)

def integral(rate, t):
  """Integral of exp(rate s) between years t and t+1."""
  rate = np.where(np.abs(rate) < 1e-12, 1e-12, rate)
  return np.exp(rate*t)*np.expm1(rate)/rate


######################## 2. One area ########################

class Area():
  """One protected area: its parameters, its 500 futures, and the tables that the DP needs.

  Inputs:
    name: name of the area in areas.csv
    known_future: if True, only one future, the central one
    worst: futures to average over (None: all of them), used by the risk-averse planner
  Inputs that change one assumption (to test if the results hold):
    delta: discount rate (None: official rate of the country)
    slr: the speed of sea-level rise is multiplied by a factor between 1/slr and slr
    cost, flood_today: multiply the dike costs, and the flood probability today
    material: column of areas.csv with the material losses (material_french: French official damage curves)
    people: multiplies the value of deaths and distress (0: not counted)
    prices: "group" or "region": material losses follow the house prices, see priceRatio
    rates: use the discount rate and the growth of this country instead
    start: flood probability today, the same for all areas
    rise: rise of the water (cm per year), the same for all areas
    high_emissions: local rise of the sea with high emissions (IPCC scenario SSP5-8.5)
    decimation: raise (cm) that divides the flood probability by 10, the same for all areas
    errors: seed of random errors in the inputs of this area. Dike costs, losses and flood probability
            are multiplied by 1/2 to 2, alpha by 3/4 to 4/3"""

  def __init__(self, name, known_future=False, worst=None, delta=None, slr=2.0, cost=1.0,
               flood_today=1.0, material="material", people=1.0, prices=None, rates=None, start=None, decimation=None,
               rise=None, high_emissions=False, errors=None):
    self.name = name
    self.__dict__.update(AREAS.loc[name].to_dict())                # c, b, lam, alpha, eta, zeta, P0, flooded...
    self.delta = DELTA[rates or self.country] if delta is None else delta
    self.growth = GROWTH[rates or self.country]
    self.c = cost*self.c
    self.b = cost*self.b
    self.P0 = flood_today*(start or self.P0)
    self.eta = rise or (self.eta_high if high_emissions else self.eta)
    if decimation is not None: self.alpha = math.log(10)/decimation
    price = 1 if prices is None else priceRatio(prices)[name]
    self.V0 = price*AREAS.loc[name, material] + people*self.people
    if errors is not None: self.addErrors(errors)
    self.drawFutures(known_future, slr)
    self.used = np.arange(len(self.P0s)) if worst is None else np.asarray(worst)
    self.makeTables()

  def addErrors(self, seed):
    u = np.random.default_rng([seed, int(self.id)]).uniform(-1, 1, 4)
    self.c = self.c*2**u[0]
    self.b = self.b*2**u[0]
    self.V0 = self.V0*2**u[1]
    self.P0 = self.P0*2**u[2]
    self.alpha = self.alpha*(4/3)**u[3]

  def drawFutures(self, known_future, slr):
    """One value of P0, V0 and eta per future."""
    if known_future:
      self.P0s, self.V0s, self.etas = np.array([self.P0]), np.array([self.V0]), np.array([self.eta])
      return
    sea = np.random.default_rng(2026).uniform(-1, 1, N)           # there is one sea: same draws for every area
    own = np.random.default_rng([2026, int(self.id)])             # draws of this area only
    self.P0s = self.P0*2**own.uniform(-1, 1, N)
    self.V0s = self.V0*own.uniform(0.7, 1.3, N)
    self.etas = self.eta*slr**sea

  def yearlyRisk(self, t, h, futures):
    """Discounted expected loss during year t, and flood probability at the end of year t (at most 1).
    h: heights (columns). futures: indices of the futures (rows)."""
    P0, V0, eta = (x[futures][:, None] for x in (self.P0s, self.V0s, self.etas))
    rate = self.growth - self.delta
    loss = expectedLoss(t, h, P0, V0, self.alpha, eta, self.zeta, rate)
    certain_loss = V0*np.exp(self.zeta*h)*integral(np.full_like(eta, rate), t)      # if the probability reaches 1
    P = floodProbability(t + 1, h, P0, self.alpha, eta)
    return np.minimum(loss, certain_loss), np.minimum(P, 1.0)

  def lossAfterHorizon(self, h, futures):
    """Discounted losses after year T, if nothing changes any more."""
    P0, V0, eta = (x[futures][:, None] for x in (self.P0s, self.V0s, self.etas))
    P = np.minimum(floodProbability(T, h, P0, self.alpha, eta), 1.0)
    return P*V0*np.exp((self.growth - self.delta)*T + self.zeta*h)/self.delta

  def makeTables(self):
    """loss[t, h] and flood[t, h]: averages over the futures in year t at height h.
    cost[h0, h]: cost of going from height h0 to height h (infinite if h < h0)."""
    h = HEIGHTS[None, :]
    self.loss = np.empty([T, len(HEIGHTS)])
    self.flood = np.empty([T, len(HEIGHTS)])
    for t in range(T):
      loss, flood = self.yearlyRisk(t, h, self.used)
      self.loss[t] = loss.mean(axis=0)
      self.flood[t] = flood.mean(axis=0)
    self.loss_after = self.lossAfterHorizon(h, self.used).mean(axis=0)

    h0 = HEIGHTS[:, None]
    with np.errstate(over="ignore"):
      self.cost = np.where(h > h0, investmentCost(h - h0, h0, self.c, self.b, self.lam), np.inf)
    np.fill_diagonal(self.cost, 0)


######################## 3. The best plan of one dike ########################

def findBestPlan(area, weight=1.0, price=1.0, minimum=None, loan=None):
  """Backward-moving DP: the cheapest way to raise one dike.

  Inputs:
    weight: multiplies the losses of this area (fairness weight)
    price: what one euro of dike counts for (more than 1 when the budget is tight)
    minimum: highest yearly flood probability allowed (None: no limit; "today": never higher than this year)
    loan: (most, first) if the area cannot pay more than most (M€ per year, growing with the economy). It can raise its dike
          in year first, and then every 30 years, when the loan is paid back (None: no limit)
  Output:
    plan: height of the dike in each year (array of length T)"""
  if minimum == "today": minimum = area.flood[0, 0]
  FutureCost = weight*area.loss_after
  policy = np.empty([T, len(HEIGHTS)], dtype=int)
  for t in range(T)[::-1]:
    # cost of being at each height this year, and from then on
    StayCost = weight*area.loss[t] + FutureCost
    if minimum is not None:
      StayCost = np.where(area.flood[t] > minimum, np.inf, StayCost)
    # cost of going from each height (row) to each height (column)
    RaiseCost = area.cost
    if loan is not None:
      most, first = loan
      can_borrow = t >= first and (t - first) % LOAN == 0
      limit = most*math.exp(area.growth*t) if can_borrow else 0
      RaiseCost = np.where(RaiseCost*loanRate(area) <= limit, RaiseCost, np.inf)
    # best height to go to, from each height
    TotalCost = price*math.exp(-area.delta*t)*RaiseCost + StayCost[None, :]
    policy[t] = np.argmin(TotalCost, axis=1)
    FutureCost = TotalCost[np.arange(len(HEIGHTS)), policy[t]]
  assert np.isfinite(FutureCost[0]), f"{area.name}: a minimum of {minimum} needs a higher dike than {HEIGHTS[-1]} cm"

  # follow the policy forward, from today's dike
  plan = np.empty(T)
  state = 0
  for t in range(T):
    state = policy[t, state]
    plan[t] = HEIGHTS[state]
  return plan

def raises(plan):
  """List of (year, raise in cm) of a plan."""
  u = np.diff(np.concatenate([[0], plan]))
  return [(int(t), float(u[t])) for t in np.nonzero(u)[0]]

def yearlyFlood(area, plan):
  """Flood probability of each year, average over the futures."""
  return area.flood[np.arange(T), (plan/CM).astype(int)]

def investment(area, plan):
  """Discounted cost of all the raises of a plan."""
  total = 0
  for t, u in raises(plan):
    total += investmentCost(u, plan[t] - u, area.c, area.b, area.lam)*math.exp(-area.delta*t)
  return total

def loanRate(area):
  """Yearly payment for a loan of 1 €, paid back over 30 years at the discount rate."""
  return area.delta/(1 - math.exp(-area.delta*LOAN))

def yearlyPayment(area, plan, years=100):
  """Highest yearly payment (M€) of the next 100 years, when every raise is paid back over 30 years at the discount rate.
  The payments of later years are divided by the growth of the economy, so they are comparable with incomes of today."""
  payment = np.zeros(T + LOAN)
  for t, u in raises(plan):
    payment[t:t+LOAN] += loanRate(area)*investmentCost(u, plan[t] - u, area.c, area.b, area.lam)
  return (payment[:years]*np.exp(-area.growth*np.arange(years))).max()


######################## 4. A risk-averse planner ########################

def lossesByFuture(area, plan, years=None):
  """Discounted losses in each future. years: count only the first years (None: everything)."""
  futures = np.arange(len(area.P0s))
  losses = np.zeros(len(futures))
  for t in range(years or T):
    losses += area.yearlyRisk(t, np.array([[plan[t]]]), futures)[0][:, 0]
  if years is None:
    losses += area.lossAfterHorizon(np.array([[plan[-1]]]), futures)[:, 0]
  return losses

def meanOfWorst(losses, share=0.05):
  """CVaR: mean of the worst 5% of the futures."""
  return np.sort(losses)[-round(share*len(losses)):].mean()

def riskAversePlan(name, share=0.05, **options):
  """Plan that minimizes investment + CVaR. The DP is solved for the worst futures only; these futures change
  with the plan, so we repeat until they are the same as in an earlier round, and keep the best plan."""
  worst = np.arange(N)
  best_objective, best_plan, seen = np.inf, None, set()
  while tuple(worst) not in seen:
    seen.add(tuple(worst))
    area = Area(name, worst=worst, **options)
    plan = findBestPlan(area)
    losses = lossesByFuture(area, plan)
    objective = investment(area, plan) + meanOfWorst(losses, share)
    if objective < best_objective:
      best_objective, best_plan = objective, plan
    worst = np.sort(np.argsort(losses)[-round(share*N):])
  return best_plan


######################## 5. Several areas, one budget ########################

STEP = 1.02                                     # prices of a euro of dike that are tried: 1, 1.02, 1.02^2 ...

@functools.lru_cache(maxsize=100)               # 4 MB per area: keep only the last ones
def getArea(name, options):
  return Area(name, **dict(options))

def solveArea(job):
  """Best plan of one area, and its results. job = (name, weight, k, minimum, loan, options), with price = STEP^k."""
  name, weight, k, minimum, loan, options = job
  area = getArea(name, options)
  plan = findBestPlan(area, weight, STEP**k, minimum, loan)
  years = np.arange(T)
  states = (plan/CM).astype(int)
  loss = area.loss[years, states]
  P = area.flood[years, states]
  return {"area": name,
          "investment": investment(area, plan),
          "yearly_payment": yearlyPayment(area, plan),
          "losses": loss.sum() + area.loss_after[states[-1]],
          "losses_100y": loss[:100].sum(),
          "return_period": 1/P[:100].mean(),            # one flood every ... years, over the next 100 years
          "people_flooded": area.flooded*P[:100].sum()}      # residents, over the next 100 years

solver = Solver(solveArea, [os.path.join(HERE, f) for f in ("dikes.py", "data/areas.csv")],
                os.path.join(HERE, ".solved.pkl"))

def solveAreas(names, weights, ks, minimum, options):
  """Table with one row per area: the results of its best plan when the price of a euro of dike is STEP^k."""
  options = tuple(sorted(options.items()))
  return solver.solve([(n, round(float(w), 6), int(k), minimum, None, options) for n, w, k in zip(names, weights, ks)])

def shareBudget(names, budget=np.inf, weights=None, minimum=None, spend_all=False, **options):
  """Best plans of several areas that share one budget.

  The budget links the areas. We put the same price on every euro of dike, solve one DP per area, and raise the
  price until the total investment fits the budget: this price is the shadow price of the budget constraint.

  Inputs:
    names: areas that share the budget
    budget: M€ (infinite: no limit)
    weights: fairness weight of each area (None: 1 everywhere)
    minimum: highest yearly flood probability allowed anywhere (None: no limit)
    spend_all: if money is left, lower the price below 1 until it is spent, to compare rules fairly
    options: changed assumptions, see Area
  Output: table with one row per area, or None if the budget cannot pay for the minimum.
          Column price: the price of a euro of dike. Price - 1 = shadow price of the budget"""
  w = [1.0 if weights is None else weights[n] for n in names]
  table = lambda k: solveAreas(names, w, [k]*len(names), minimum, options).assign(price=STEP**k)
  fits = lambda k: table(k)["investment"].sum() <= budget*(1 + 1e-9)
  if fits(0) and not spend_all: return table(0)
  low, high = (-300, 0) if fits(0) else (0, 500)
  if not fits(high): return None
  # bisection: smallest price that fits the budget
  while high - low > 1:
    middle = (low + high)//2
    if fits(middle): high = middle
    else: low = middle
  return table(high)

def neverRaise(names):
  """What happens if nobody raises a dike any more: the same table, with a price so high that nothing is built."""
  return solveAreas(names, [1.0]*len(names), [2000]*len(names), None, {})

def eachForItself(limit, **options):
  """Every area pays for its own dike, with 30-year loans, and its yearly payment cannot exceed a limit.
  An area that can afford its best plan builds it. The others raise their dike when the previous loan is paid back, by what
  they can afford: we try a first raise now, in 10 or in 20 years, and keep the cheapest plan.
  limit: M€ per year of each area (series). Output: table with one row per area."""
  best = solveAreas(list(limit.index), [1.0]*len(limit), [0]*len(limit), None, options)
  poor = [n for n in limit.index if best.loc[n, "yearly_payment"] > limit[n]*(1 + 1e-9)]
  if not poor: return best
  jobs = [(n, 1.0, 0, None, (float(limit[n]), first),
           tuple(sorted(options.items()))) for n in poor for first in (0, 10, 20)]
  tried = solver.solve(jobs)
  for n in poor:
    plans = tried.loc[n]
    best.loc[n] = plans.iloc[(plans["investment"] + plans["losses"]).values.argmin()]
  return best


# fairness weights, and house prices

def incomeWeights(names, epsilon=1.2, gaps=1):
  """A euro lost counts more for a poorer household: (national income / local income)^epsilon (Kind et al. 2017).
  Owners of second homes live elsewhere and their income is unknown: weight 1. Only the material losses are weighted:
  the value of a life is already the same everywhere, for the rich and for the poor.
  gaps: multiplies the income gaps between the areas (1: real incomes)."""
  a = AREAS.loc[names]
  second = a["second_home_share"]
  income = 1 + gaps*(a["income_ratio"] - 1)
  euro = (1 - second)*income**(-epsilon) + second
  return (euro*a["material"] + a["people"])/a["V0"]

def equalWeights(names, count="homes_flooded"):
  """Every flooded home counts the same, whatever is lost in it (Johnson and Geldner 2023):
  weight = average loss per home / loss per home of the area.
  count: "homes_flooded" (second homes included) or "flooded" (only the people who live there all year)."""
  a = AREAS.loc[names]
  return (a["V0"].sum()/a[count].sum())/(a["V0"]/a[count])

def priceRatio(scale):
  """House price of each area / mean of the areas of the same group or region (mean of the homes flooded).
  scale: "group" or "region" (the Dutch areas are all in one region)."""
  keys = [AREAS["group"], AREAS[scale]]
  value = (AREAS["price"]*AREAS["homes_flooded"]).groupby(keys).transform("sum")
  homes = AREAS["homes_flooded"].groupby(keys).transform("sum")
  return AREAS["price"]/(value/homes)


######################## 6. Compare the fairness rules ########################

MINIMUM = 1/1000                                # highest yearly flood probability of the rule "minimum for everyone"

def totalCost(table):
  """Dikes + floods (M€), all areas together."""
  return table["investment"].sum() + table["losses"].sum()

def compareRules(names, budget):
  """The same budget shared with four rules. Output: {rule: table, or None if the budget is too small}"""
  return {"Cheapest overall": shareBudget(names, budget, spend_all=True),
          "Income weights": shareBudget(names, budget, incomeWeights(names), spend_all=True),
          "Every home the same": shareBudget(names, budget, equalWeights(names), spend_all=True),
          "Minimum 1/1000": shareBudget(names, budget, minimum=MINIMUM, spend_all=True)}

def keyNumbers(names, **options):
  """Three numbers that sum up the results, to see if they hold when an assumption changes (options: see Area).
    minimum: what a minimum for everyone adds to the total cost (%)
    income: largest change of investment in one area because of the income weights (%)
    own: losses if every area pays for itself, at most 200 € per home and per year (1 = losses of the best plans)"""
  best = shareBudget(names, **options)
  minimum = shareBudget(names, minimum=MINIMUM, **options)
  weighted = shareBudget(names, weights=incomeWeights(names), **options)
  own = eachForItself(200*AREAS.loc[names, "homes"]/1e6, **options)
  return {"minimum": 100*(totalCost(minimum)/totalCost(best) - 1),
          "income": 100*(weighted["investment"]/best["investment"] - 1).abs().max(),
          "own": own["losses_100y"].sum()/best["losses_100y"].sum()}
