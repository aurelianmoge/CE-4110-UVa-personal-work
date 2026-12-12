"""Checks of dikes.py. Run from dike-project: ../venv/bin/python -m unittest discover -s tests -v"""
import os, sys, unittest
import numpy as np
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(here, ".."), os.path.join(here, "..", "original")]
import dikes as d
from eijgenraam_reference import evaluate_ring

DUTCH = list(d.AREAS.index[d.AREAS.country == "NL"])

def original(area, plan, s):
  """The original Rhodium function on the same plan and the same future s (it takes waiting times, not years)."""
  steps, last, Xs, Ts = d.raises(plan), 0, [], []
  for t, u in steps: Xs.append(u); Ts.append(t - last); last = t
  return evaluate_ring(int(area.id), Xs, Ts, delta=area.delta, P0=area.P0s[s], V0=area.V0s[s], eta=area.etas[s])


class TestDikes(unittest.TestCase):

  def test_same_costs_as_the_original_model(self):
    for name in DUTCH:
      area = d.Area(name, delta=0.04, known_future=True)
      plan = d.findBestPlan(area)
      if area.flood[np.arange(d.T), (plan/2).astype(int)].max() < 0.5:       # P never reaches its limit of 1
        inv, loss = original(area, plan, 0)[:2]
        np.testing.assert_allclose([d.investment(area, plan), d.lossesByFuture(area, plan)[0]], [inv, loss], rtol=1e-8)

  def test_tables_agree_with_the_futures(self):
    area = d.Area("Île de Ré")
    plan = d.findBestPlan(area)
    h = (plan/2).astype(int)
    self.assertAlmostEqual(area.loss[np.arange(d.T), h].sum() + area.end[h[-1]],
                           d.lossesByFuture(area, plan).mean(), places=8)

  def test_optimality_condition_of_the_paper(self):
    """Appendix of the paper: at an optimal upgrade, the yearly expected loss just before minus just after
    = discount rate x cost of the upgrade."""
    for name in ("Lopiker- en Krimpenerwaard", "Salland", "Eiland van Dordrecht"):
      area = d.Area(name, delta=0.04, known_future=True)
      plan = d.findBestPlan(area)
      t, u = d.raises(plan)[1]                                               # second raise: the timing is free
      yearly = lambda h: area.P0*area.V0*np.exp((area.alpha*area.eta + area.growth)*t - (area.alpha - area.zeta)*h)
      cost = (area.c + area.b*u)*np.exp(area.lam*plan[t])
      self.assertAlmostEqual((yearly(plan[t] - u) - yearly(plan[t]))/(area.delta*cost), 1, delta=0.06)

  def test_no_other_plan_is_cheaper(self):
    rng = np.random.default_rng(1)
    area = d.Area("Donge")
    plan = d.findBestPlan(area)
    total = lambda p: d.investment(area, p) + d.lossesByFuture(area, p).mean()
    best = total(plan)
    for i in range(40):                                                      # move one raise in time or size
      steps = dict(d.raises(plan)); t = rng.choice(list(steps)); u = steps.pop(t)
      t2, u2 = int(np.clip(t + rng.integers(-15, 16), 0, 299)), max(0, u + 2*rng.integers(-10, 11))
      steps[t2] = steps.get(t2, 0) + u2
      other = np.zeros(d.T)
      for s, v in steps.items(): other[s:] += v
      self.assertGreaterEqual(total(other), best - 1e-6)

  def test_budget_and_minimum_are_respected(self):
    names = ["Île de Ré", "La Rochelle", "Dunkerque"]
    free = d.shareBudget(names)
    half = d.shareBudget(names, budget=0.5*free.investment.sum())
    self.assertLessEqual(half.investment.sum(), 0.5*free.investment.sum()*(1 + 1e-9))
    self.assertGreater(half.investment.sum(), 0.47*free.investment.sum())    # and nearly all of it is used
    more = d.shareBudget(names, budget=1.2*free.investment.sum(), spend_all=True)
    self.assertGreater(more.investment.sum(), 1.15*free.investment.sum())
    area = d.Area("Île de Ré")
    plan = d.findBestPlan(area, minimum=1/500)
    self.assertLessEqual(area.flood[np.arange(d.T), (plan/2).astype(int)].max(), 1/500)


if __name__ == "__main__":
  unittest.main()
