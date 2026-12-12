"""Checks of model.py and planners.py against the original Eijgenraam function.
Run from dike-project: ../venv/bin/python -m unittest discover -s tests -v"""
import os
import sys
import unittest
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import model as m
import planners as p
from eijgenraam_reference import evaluate_ring


def to_waiting_times(plan):
    Xs, Ts, last = [], [], 0
    for t, u in plan:
        Xs.append(u); Ts.append(t - last); last = t
    return Xs, Ts


class TestModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        saved = {k: dict(v) for k, v in m.ECONOMICS.items()}
        m.set_delta(0.04)                                  # the original model: delta 4%, damages grow 2%
        cls.sites = m.system("NL_ALL")
        m.ECONOMICS.update(saved)

    def test_captured_baseline_ring_15(self):
        expected = (157.10685084558918, 4830.969556395032, 4988.076407240621,
                    0.6584853616729589, 0.010528800278552205, 0.03957551978435073)
        for a, b in zip(evaluate_ring(15, [5, 4], [0, 50], T=100), expected):
            self.assertAlmostEqual(a, b, places=10)

    def test_same_as_original_in_every_future(self):
        rng = np.random.default_rng(0)
        for site in self.sites:
            years = sorted(set(rng.integers(0, 280, rng.integers(0, 6))))
            plan = [(int(t), float(rng.uniform(5, 150))) for t in years]
            inv, loss = m.investment(site, plan), m.losses(site, plan, cap=False)
            for s in range(0, m.N_FUTURES, 125):
                o = evaluate_ring(site.id, *to_waiting_times(plan), P0=site.P0s[s], eta=site.etas[s], V0=site.V0s[s])
                np.testing.assert_allclose([inv, loss[s]], o[:2], rtol=1e-9)

    def test_dp_value_is_the_cost_of_its_plan(self):
        for site in self.sites[:6]:
            for median in (True, False):
                plan, value = p.dp(site, median=median)
                if median:
                    o = evaluate_ring(site.id, *to_waiting_times(plan))
                    cost = o[0] + o[1]
                else:
                    cost = m.investment(site, plan) + m.losses(site, plan, cap=False).mean()
                self.assertAlmostEqual(value, cost, delta=1e-6*value)

    def test_cap_only_lowers_losses(self):
        site = self.sites[2]
        for plan in ([], [(0, 50.0)], [(10, 100.0), (120, 80.0)]):
            self.assertTrue(np.all(m.losses(site, plan) <= m.losses(site, plan, cap=False)*(1 + 1e-12)))

    def test_standard_met_in_80_percent_of_futures(self):
        site = self.sites[3]
        plan = p.risk_neutral(site, standard=1/2000)
        self.assertGreaterEqual(m.reliability(site, plan, 1/2000), p.RELIABILITY)


if __name__ == "__main__":
    unittest.main()
