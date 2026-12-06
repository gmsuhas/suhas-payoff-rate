"""Pins the public example from the article.

$400,000 at a fixed 6% with 25 years left and $1,000 a month extra. The
figures below were computed independently and checked to the cent; these
tests fail if the module drifts from them.
"""

import unittest

from src.payoff import (
    analyze,
    balance_at,
    extra_absorbed,
    future_value,
    inflation_cost,
    matched_rate,
    monthly_rate,
    payment,
    payoff_month,
    payoff_rate,
    real_rate,
)

BALANCE = 400_000
APR = 0.06
TERM = 300
EXTRA = 1_000


class PublicExample(unittest.TestCase):
    def test_payment(self):
        self.assertAlmostEqual(payment(BALANCE, APR, TERM), 2577.205606, places=4)

    def test_payoff_month(self):
        self.assertEqual(payoff_month(BALANCE, APR, TERM, EXTRA), 165)

    def test_balance_still_owed(self):
        self.assertAlmostEqual(balance_at(BALANCE, APR, TERM, 165), 252559.1964, places=2)

    def test_extra_absorbed_is_less_than_flat_deposits(self):
        # 164 full months, then a final month that needs 697.44 in total,
        # which is less than the contractual payment, so no extra lands
        absorbed = extra_absorbed(BALANCE, APR, TERM, EXTRA)
        self.assertAlmostEqual(absorbed, 164000.0, places=2)
        self.assertAlmostEqual(165_000 - absorbed, 1000.0, places=2)

    def test_flat_rate_is_below_the_loan_rate(self):
        rate = payoff_rate(BALANCE, APR, TERM, EXTRA)
        self.assertAlmostEqual(rate * 100, 5.8531, places=3)

    def test_matched_rate_is_just_under_the_loan_rate(self):
        # the loan absorbs 164,000, not 165,000: its last month needs 697.44,
        # below the contractual payment, so the final 1,000 never lands.
        # Grown at the loan's own rate that 164,000 finishes 1,879.77 ahead
        # of the balance, which pulls the tying return just under 6%.
        rate = matched_rate(BALANCE, APR, TERM, EXTRA)
        self.assertAlmostEqual(rate * 100, 5.9043, places=3)
        self.assertLess(rate, APR)

    def test_absorbed_dollars_finish_ahead_at_the_loan_rate(self):
        from src.payoff import schedule
        rows = schedule(BALANCE, APR, TERM, EXTRA)
        r = monthly_rate(APR)
        grown = 0.0
        for row in rows:
            grown = grown * (1 + r) + row["extra"]
        owed = balance_at(BALANCE, APR, TERM, len(rows))
        self.assertAlmostEqual(grown - owed, 1879.77, places=2)

    def test_tax_raises_the_flat_rate(self):
        taxed = payoff_rate(BALANCE, APR, TERM, EXTRA, tax=0.188)
        self.assertAlmostEqual(taxed * 100, 6.846, places=2)
        self.assertGreater(taxed, payoff_rate(BALANCE, APR, TERM, EXTRA))


class Inflation(unittest.TestCase):
    def test_cost_at_four_percent(self):
        cost = inflation_cost(BALANCE, APR, TERM, EXTRA, 0.04)
        self.assertAlmostEqual(cost["average_extra_balance"], 109622.99, places=0)
        self.assertAlmostEqual(cost["interest"], 90438.97, places=2)
        self.assertAlmostEqual(cost["erosion"], 59214.73, places=2)
        self.assertAlmostEqual(cost["net"], 31224.24, places=2)

    def test_erosion_is_the_only_inflation_effect(self):
        # net equals interest minus erosion exactly, so there is no second
        # inflation benefit to add on top of the real rate
        cost = inflation_cost(BALANCE, APR, TERM, EXTRA, 0.04)
        self.assertAlmostEqual(cost["net"], cost["interest"] - cost["erosion"], places=6)

    def test_zero_inflation_returns_nothing(self):
        cost = inflation_cost(BALANCE, APR, TERM, EXTRA, 0.0)
        self.assertAlmostEqual(cost["erosion"], 0.0, places=6)
        self.assertAlmostEqual(cost["net"], cost["interest"], places=6)

    def test_real_rate_tracks_inflation(self):
        at_zero = real_rate(APR, 0.0)
        at_four = real_rate(APR, 0.04)
        self.assertAlmostEqual(at_zero * 100, 6.1678, places=3)
        self.assertAlmostEqual(at_four * 100, 2.0844, places=3)
        self.assertLess(at_four, at_zero)

    def test_real_tying_returns_at_four_percent(self):
        untaxed = real_rate(matched_rate(BALANCE, APR, TERM, EXTRA), 0.04)
        taxed = real_rate(matched_rate(BALANCE, APR, TERM, EXTRA, tax=0.188), 0.04)
        self.assertAlmostEqual(untaxed * 100, 1.9873, places=3)
        self.assertAlmostEqual(taxed * 100, 3.0056, places=3)

    def test_discounted_balance_is_not_the_inflation_cost(self):
        owed = balance_at(BALANCE, APR, TERM, 165)
        discounted = owed / (1.04) ** (165 / 12)
        self.assertAlmostEqual(discounted, 147283.73, places=2)
        erosion = inflation_cost(BALANCE, APR, TERM, EXTRA, 0.04)["erosion"]
        self.assertGreater(owed - discounted, erosion)


class Guards(unittest.TestCase):
    def test_no_extra_runs_the_full_term(self):
        self.assertEqual(payoff_month(BALANCE, APR, TERM, 0), TERM)

    def test_zero_rate_loan(self):
        self.assertAlmostEqual(payment(12000, 0.0, 12), 1000.0, places=6)
        self.assertEqual(payoff_month(12000, 0.0, 12, 0), 12)

    def test_future_value_of_an_annuity(self):
        self.assertAlmostEqual(future_value(100, 0.0, 10), 1000.0, places=6)
        self.assertAlmostEqual(future_value(100, 0.01, 2), 201.0, places=6)

    def test_rejects_bad_inputs(self):
        with self.assertRaises(ValueError):
            payment(1000, 0.05, 0)
        with self.assertRaises(ValueError):
            payoff_rate(BALANCE, APR, TERM, EXTRA, tax=1.0)
        with self.assertRaises(ValueError):
            inflation_cost(BALANCE, APR, TERM, EXTRA, -0.01)

    def test_analyze_bundles_the_public_example(self):
        result = analyze(BALANCE, APR, TERM, EXTRA, inflation=0.04, tax=0.188)
        self.assertEqual(result["payoff_month"], 165)
        self.assertAlmostEqual(result["matched_rate"] * 100, 6.9032, places=3)
        self.assertAlmostEqual(result["inflation_cost"]["net"], 31224.24, places=2)


if __name__ == "__main__":
    unittest.main()
