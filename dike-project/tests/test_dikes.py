"""Checks of dikes.py. Run from dike-project: ../venv/bin/python -m unittest discover -s tests -v"""
import os
import sys
import unittest
import numpy as np
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(here, ".."), os.path.join(here, "..", "original")]
import dikes as d
from eijgenraam_reference import evaluate_ring

PAPER = d.GROUPS["paper"]                       # the rings of Eijgenraam et al. (2014)

def floodProbability(area, plan):
  """Yearly flood probability of a plan, average over the futures."""
  return area.flood[np.arange(d.T), (plan/d.CM).astype(int)]


class TestOneDike(unittest.TestCase):

  def test_same_costs_as_the_original_model(self):
    for name in PAPER:
      area = d.Area(name, delta=0.04, known_future=True)
      plan = d.findBestPlan(area)
      if floodProbability(area, plan).max() > 0.5: continue        # the original lets P exceed 1
      steps = d.raises(plan)
      waits = np.diff([0] + [t for t, u in steps])                 # the original takes waiting times, not years
      investment, losses = evaluate_ring(int(area.id), [u for t, u in steps], waits)[:2]
      np.testing.assert_allclose(d.investment(area, plan), investment, rtol=1e-8)
      np.testing.assert_allclose(d.lossesByFuture(area, plan)[0], losses, rtol=1e-8)

  def test_tables_agree_with_the_futures(self):
    area = d.Area("Île de Ré")
    plan = d.findBestPlan(area)
    states = (plan/d.CM).astype(int)
    from_tables = area.loss[np.arange(d.T), states].sum() + area.loss_after[states[-1]]
    self.assertAlmostEqual(from_tables, d.lossesByFuture(area, plan).mean(), places=8)

  def test_optimality_condition_of_the_paper(self):
    """At an optimal raise, the yearly expected loss just before minus just after = delta x cost of the raise.
    Not exactly, because the DP works with whole years and steps of 2 cm."""
    for name in ("Lopiker- en Krimpenerwaard", "Salland", "Eiland van Dordrecht"):
      area = d.Area(name, delta=0.04, known_future=True)
      plan = d.findBestPlan(area)
      t, u = d.raises(plan)[1]                                     # second raise: its date is free
      yearlyLoss = lambda h: (area.P0*np.exp(area.alpha*(area.eta*t - h))
                              *area.V0*np.exp(area.growth*t + area.zeta*h))
      cost = d.investmentCost(u, plan[t] - u, area.c, area.b, area.lam)
      ratio = (yearlyLoss(plan[t] - u) - yearlyLoss(plan[t]))/(area.delta*cost)
      self.assertAlmostEqual(ratio, 1, delta=0.06)

  def test_no_other_plan_is_cheaper(self):
    """Move one raise in time or in size, 40 times: the total cost never goes down."""
    rng = np.random.default_rng(1)
    area = d.Area("Donge")
    plan = d.findBestPlan(area)
    totalCost = lambda p: d.investment(area, p) + d.lossesByFuture(area, p).mean()
    best = totalCost(plan)
    for i in range(40):
      steps = dict(d.raises(plan))
      t = rng.choice(list(steps))
      u = steps.pop(t)
      new_t = int(np.clip(t + rng.integers(-15, 16), 0, d.T - 1))
      new_u = max(0, u + d.CM*rng.integers(-10, 11))
      steps[new_t] = steps.get(new_t, 0) + new_u
      other = np.zeros(d.T)
      for year, size in steps.items(): other[year:] += size
      self.assertGreaterEqual(totalCost(other), best - 1e-6)

  def test_minimum_is_respected(self):
    area = d.Area("Île de Ré")
    plan = d.findBestPlan(area, minimum=1/500)
    self.assertLessEqual(floodProbability(area, plan).max(), 1/500)


  def test_never_worse_than_today(self):
    area = d.Area("Vannes")
    P = floodProbability(area, d.findBestPlan(area, minimum="today"))
    self.assertLessEqual(P.max(), area.flood[0, 0])
    self.assertGreater(floodProbability(area, d.findBestPlan(area)).max(), area.flood[0, 0])

  def test_loans(self):
    """Paying back a raise of this year costs its price, in present value."""
    area = d.Area("Île de Ré")
    plan = np.full(d.T, 60.0)
    payment = d.yearlyPayment(area, plan)
    years = np.arange(d.LOAN)
    self.assertAlmostEqual((payment*np.exp(-area.delta*years)).sum()*(1 - np.exp(-area.delta))/area.delta,
                           d.investment(area, plan), places=8)


class TestSharedBudget(unittest.TestCase):
  names = ["Île de Ré", "La Rochelle", "Dunkerque"]

  def test_budget_is_respected_and_used(self):
    free = d.shareBudget(self.names)["investment"].sum()
    half = d.shareBudget(self.names, budget=0.5*free)["investment"].sum()
    self.assertLessEqual(half, 0.5*free*(1 + 1e-9))
    self.assertGreater(half, 0.47*free)
    more = d.shareBudget(self.names, budget=1.2*free, spend_all=True)["investment"].sum()
    self.assertGreater(more, 1.15*free)

  def test_nobody_pays_more_than_the_limit(self):
    best = d.shareBudget(self.names)
    limit = best["yearly_payment"]*[0.5, 2, 0.9]
    own = d.eachForItself(limit)
    self.assertTrue((own["yearly_payment"] <= limit*(1 + 1e-9)).all())
    self.assertEqual(own.loc["La Rochelle", "investment"], best.loc["La Rochelle", "investment"])    # it can pay: best plan
    self.assertGreater(own.loc["Île de Ré", "losses"], best.loc["Île de Ré", "losses"])

  def test_equal_weights_give_the_same_loss_per_home(self):
    a = d.AREAS.loc[d.GROUPS["FR"]]
    loss_per_home = d.equalWeights(d.GROUPS["FR"])*a["V0"]/a["homes_flooded"]
    np.testing.assert_allclose(loss_per_home, loss_per_home.iloc[0])

  def test_income_weights_do_not_change_the_value_of_a_life(self):
    a, w = d.AREAS.loc[self.names], d.incomeWeights(self.names)
    euro = (w*a["V0"] - a["people"])/a["material"]                # weight of the material losses alone
    second = a["second_home_share"]
    np.testing.assert_allclose(euro, (1 - second)*a["income_ratio"]**-1.2 + second)


if __name__ == "__main__":
  unittest.main()
