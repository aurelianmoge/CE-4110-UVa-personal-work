"""The dike model of the project: one protected area at a time, then several areas sharing one budget.

Eijgenraam et al. (2014). In year t, with the dike raised by h cm since today:
  flood probability    P = P0 exp(alpha (eta t - h))         rises with the water, falls with the dike
  loss if flooded      V = V0 exp(growth t + zeta h)         grows with the economy
  cost of a raise u    (c + b u) exp(lam (h + u))
All costs are discounted to today (delta). Horizon: 300 years, plus the losses after year 300.
Units: million euros, cm, years.

Uncertain future: 500 possible futures. Sea-level rise is multiplied by a factor between 0.5 and 2, the same for every
area (there is one sea); today's flood probability by 0.5 to 2 and the losses by 0.7 to 1.3, separately for each area.

The method is dynamic programming (DP), as in homeworks 5 and 7: state = height of the dike, stage = year,
decision = how much to raise it this year."""
import functools
import math
import os
from concurrent.futures import ProcessPoolExecutor
for v in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
  os.environ.setdefault(v, "1")                 # the areas are solved in parallel: one thread each
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
AREAS = pd.read_csv(os.path.join(HERE, "data", "areas.csv")).set_index("name")

T = 300                                         # years
HEIGHTS = np.arange(0, 901, 2.0)                # possible raises since today (cm): the states of the DP
N = 500                                         # number of futures

# each country's official discount rate, and growth of the losses
DELTA = {"NL": 0.0225, "FR": 0.032}
GROWTH = {"NL": 0.02, "FR": 0.016}


######################## One area ########################

class Area():
  """One protected area: its parameters, its 500 futures, and two tables computed once:
  loss[t, h] and flood[t, h] = expected loss and expected flood probability in year t if the dike is at height h."""

  def __init__(self, name, delta=None, slr=2.0, cost=1.0, known_future=False, worst=None):
    """delta: discount rate (None: official rate). slr: sea-level rise is multiplied by 1/slr to slr.
    cost: multiplies dike costs. known_future: only one future, the central one.
    worst: futures to average over (None: all), used for the risk-averse plan."""
    self.name = name
    self.__dict__.update(AREAS.loc[name].to_dict())
    self.delta = DELTA[self.country] if delta is None else delta
    self.growth = GROWTH[self.country]
    self.c, self.b = cost*self.c, cost*self.b

    if known_future:
      self.P0s, self.V0s, self.etas = np.array([self.P0]), np.array([self.V0]), np.array([self.eta])
    else:
      sea = np.random.default_rng(2026).uniform(-1, 1, N)         # the same draws for every area
      own = np.random.default_rng([2026, int(self.id)])           # this area's own draws
      self.P0s = self.P0*2**own.uniform(-1, 1, N)
      self.V0s = self.V0*own.uniform(0.7, 1.3, N)
      self.etas = self.eta*slr**sea
    self.use = np.arange(len(self.P0s)) if worst is None else np.asarray(worst)
    self.make_tables()

  def yearly(self, t, h, futures):
    """Discounted expected loss during year t and flood probability at the end of year t, for heights h
    (rows: futures, columns: heights). The probability cannot exceed 1."""
    P0, V0, eta = (x[futures][:, None] for x in (self.P0s, self.V0s, self.etas))
    rate = self.growth - self.delta
    loss = P0*V0*np.exp((self.zeta - self.alpha)*h)*integral(self.alpha*eta + rate, t)
    most = V0*np.exp(self.zeta*h)*integral(np.full_like(eta, rate), t)           # loss if a flood is certain
    flood = P0*np.exp(self.alpha*(eta*(t + 1) - h))
    return np.minimum(loss, most), np.minimum(flood, 1.0)

  def after_horizon(self, h, futures):
    """Discounted losses after year T, at the final flood probability and loss."""
    P0, V0, eta = (x[futures][:, None] for x in (self.P0s, self.V0s, self.etas))
    P = np.minimum(P0*np.exp(self.alpha*(eta*T - h)), 1.0)
    return P*V0*np.exp((self.growth - self.delta)*T + self.zeta*h)/self.delta

  def make_tables(self):
    h = HEIGHTS[None, :]
    self.loss = np.empty([T, len(HEIGHTS)])
    self.flood = np.empty([T, len(HEIGHTS)])
    for t in range(T):
      loss, flood = self.yearly(t, h, self.use)
      self.loss[t], self.flood[t] = loss.mean(axis=0), flood.mean(axis=0)
    self.end = self.after_horizon(h, self.use).mean(axis=0)
    u = HEIGHTS[None, :] - HEIGHTS[:, None]                       # row: height before, column: height after
    with np.errstate(over="ignore"):
      self.cost = np.where(u > 0, (self.c + self.b*u)*np.exp(self.lam*HEIGHTS[None, :]), np.where(u == 0, 0, np.inf))


def integral(rate, t):
  """Integral of exp(rate s) between years t and t+1."""
  rate = np.where(np.abs(rate) < 1e-12, 1e-12, rate)
  return np.exp(rate*t)*np.expm1(rate)/rate


def findBestPlan(area, weight=1.0, price=1.0, minimum=None):
  """Backward-moving DP: the cheapest way to raise one dike.

  Inputs:
    weight: multiplies the losses of this area (fairness weight)
    price: what one euro of dike counts for (more than 1 when the budget is tight)
    minimum: highest yearly flood probability allowed (None: no limit)
  Output: height of the dike in each year (array of length T)"""
  FutureCost = weight*area.end
  policy = np.empty([T, len(HEIGHTS)], dtype=int)
  for t in range(T)[::-1]:
    # cost of being at each height this year, and from then on
    StayCost = weight*area.loss[t] + FutureCost
    if minimum is not None:
      StayCost = np.where(area.flood[t] > minimum, np.inf, StayCost)
    # best height to raise the dike to, from each current height
    TotalCost = price*math.exp(-area.delta*t)*area.cost + StayCost[None, :]
    policy[t] = np.argmin(TotalCost, axis=1)
    FutureCost = TotalCost[np.arange(len(HEIGHTS)), policy[t]]
  assert np.isfinite(FutureCost[0]), f"{area.name}: a minimum of {minimum} needs a dike higher than the grid"

  # follow the policy forward from today's dike
  path, h = np.empty(T, dtype=int), 0
  for t in range(T):
    h = policy[t, h]
    path[t] = h
  return HEIGHTS[path]


def raises(plan):
  """[(year, raise in cm)] of a plan."""
  u = np.diff(np.concatenate([[0], plan]))
  return [(int(t), float(u[t])) for t in np.nonzero(u)[0]]


def investment(area, plan):
  """Discounted cost of the raises."""
  return sum((area.c + area.b*u)*math.exp(area.lam*plan[t] - area.delta*t) for t, u in raises(plan))


def lossesByFuture(area, plan, years=None):
  """Discounted losses in each of the futures. years: only the first years (None: everything)."""
  everyone = np.arange(len(area.P0s))
  losses = sum(area.yearly(t, np.array([[plan[t]]]), everyone)[0][:, 0] for t in range(years or T))
  if years is None: losses = losses + area.after_horizon(np.array([[plan[-1]]]), everyone)[:, 0]
  return losses


def riskAversePlan(area, share=0.05, **options):
  """Minimizes investment + CVaR (mean loss of the worst 5% of futures): solve the DP for the worst futures only,
  see which futures are now the worst, and repeat until they no longer change. Keeps the best plan found."""
  worst, best, seen = np.arange(N), (np.inf, None), set()
  for i in range(30):
    plan = findBestPlan(Area(area.name, worst=worst, **options))
    losses = lossesByFuture(area, plan)
    worst = np.sort(np.argsort(losses)[-round(share*N):])
    objective = investment(area, plan) + losses[worst].mean()
    if objective < best[0]: best = (objective, plan)
    if tuple(worst) in seen: break
    seen.add(tuple(worst))
  return best[1]


######################## Several areas, one budget ########################

STEP = 1.02                                     # prices tried for a euro of dike: 1, 1.02, 1.02^2, ...

@functools.lru_cache(maxsize=None)
def getArea(name, settings):
  return Area(name, **dict(settings))

def solveArea(job):
  """Best plan and its results for one area. job = (name, weight, k, minimum, settings), price = STEP^k."""
  name, weight, k, minimum, settings = job
  area = getArea(name, settings)
  plan = findBestPlan(area, weight, STEP**k, minimum)
  t, h = np.arange(T), (plan/2).astype(int)
  P = area.flood[t, h]
  return dict(area=name, investment=investment(area, plan), losses=area.loss[t, h].sum() + area.end[h[-1]],
              losses_100y=area.loss[t, h][:100].sum(), return_period=1/P[:100].mean(),
              people_flooded=area.residents*P[:100].sum(), first_raise=plan[0], height_2100=plan[75])

solved = {}                                     # results already computed
workers = None

def solveAll(jobs):
  """solveArea for several jobs, in parallel, without computing anything twice."""
  global workers
  todo = [j for j in dict.fromkeys(jobs) if j not in solved]
  if len(todo) > 3:
    if workers is None: workers = ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 2))
    solved.update(zip(todo, workers.map(solveArea, todo, chunksize=1)))
  else:
    solved.update((j, solveArea(j)) for j in todo)
  return pd.DataFrame([solved[j] for j in jobs]).set_index("area")


def shareBudget(names, budget=np.inf, weights=None, minimum=None, spend_all=False, **options):
  """Best plans for several areas that share one budget.

  The budget links the areas: we put the same price on every euro of dike, solve one DP per area, and raise the price
  until the total investment fits the budget (the price is the shadow price of the budget constraint).
  spend_all: if money is left over, lower the price below 1 until the budget is used, to compare rules fairly.
  Returns a table with one row per area, or None if the budget cannot pay for the minimum."""
  weights = weights or {n: 1.0 for n in names}
  settings = tuple(sorted(options.items()))
  table = lambda k: solveAll([(n, round(float(weights[n]), 6), k, minimum, settings) for n in names])
  fits = lambda k: table(k)["investment"].sum() <= budget*(1 + 1e-9)
  if fits(0) and not spend_all: return table(0).assign(price=1.0)
  low, high = (-300, 0) if fits(0) else (0, 500)         # prices 0.003 to 1, or 1 to 20 000
  if not fits(high): return None
  while high - low > 1:
    middle = (low + high)//2
    if fits(middle): high = middle
    else: low = middle
  return table(high).assign(price=STEP**high)


######################## Fairness weights ########################

def incomeWeights(names, epsilon=1.2):
  """One euro lost counts more for a poorer household: (national income / local income)^epsilon (Kind et al. 2017).
  Applied to all the losses, which is the largest effect these weights can have. Owners of second homes live
  elsewhere and their income is unknown: weight 1."""
  a = AREAS.loc[names]
  w = a["income_ratio"]**(-epsilon)
  return dict((1 - a["second_home_share"])*w + a["second_home_share"])

def equalWeights(names, count="homes"):
  """Every home counts the same, whatever its value: the 'residence-equivalent losses' of Johnson and Geldner (2023).
  weight = average loss per home / loss per home of the area.
  count: "homes" (second homes included) or "residents" (only the people who live there all year)."""
  a = AREAS.loc[names]
  return dict(a[count]/a["V0"]*a["V0"].sum()/a[count].sum())
