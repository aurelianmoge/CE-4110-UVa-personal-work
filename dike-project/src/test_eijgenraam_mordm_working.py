import unittest

from eijgenraam_mordm_working import evaluate_ring, evaluate_rings


class TestEijgenraamWorkingCopy(unittest.TestCase):
    def test_ring_15_matches_captured_baseline(self):
        expected = (
            157.10685084558918,
            4830.969556395032,
            4988.076407240621,
            0.6584853616729589,
            0.010528800278552205,
            0.03957551978435073,
        )

        actual = evaluate_ring(15, [5, 4], [0, 50], T=100)

        for actual_value, expected_value in zip(actual, expected):
            self.assertAlmostEqual(actual_value, expected_value, places=10)

    def test_multi_ring_totals_equal_sum_of_ring_results(self):
        policies = {
            15: ([5, 4], [0, 50]),
            16: ([3], [10]),
        }

        results, totals = evaluate_rings(policies, T=100)

        self.assertEqual(set(results), set(policies))
        self.assertAlmostEqual(
            totals["TotalInvestment"],
            sum(result[0] for result in results.values()),
        )
        self.assertAlmostEqual(
            totals["TotalLoss"],
            sum(result[1] for result in results.values()),
        )
        self.assertAlmostEqual(
            totals["TotalCost"],
            sum(result[2] for result in results.values()),
        )
        self.assertNotIn("TotalFailureProb", totals)


if __name__ == "__main__":
    unittest.main()
