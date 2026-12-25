"""Tests for nifty_risk.calculator. Run: python3 -m unittest discover -s tests -v"""

import unittest

from nifty_risk.calculator import (
    breakeven,
    default_spot_prices,
    format_inr,
    payoff_at_expiry,
    payoff_table,
    position_size,
)


class PositionSizeTests(unittest.TestCase):
    def test_one_lot_fits_risk_budget_exactly(self) -> None:
        # ₹20,000 capital, 5% risk = ₹1,000 budget.
        # 40-point stop x 25 lot size = ₹1,000 risk per lot -> exactly 1 lot.
        result = position_size(
            capital=20000, risk_percent=5, premium=120,
            lot_size=25, stop_loss_points=40,
        )
        self.assertEqual(result.lots, 1)
        self.assertEqual(result.quantity, 25)
        self.assertEqual(result.risk_budget, 1000)
        self.assertEqual(result.max_loss, 1000)
        self.assertEqual(result.premium_outlay, 3000)

    def test_rounds_down_to_whole_lots(self) -> None:
        # ₹1,00,000 capital, 2% risk = ₹2,000 budget.
        # 30-point stop x 25 = ₹750 per lot -> 2 lots (₹1,500), not 2.66.
        result = position_size(
            capital=100000, risk_percent=2, premium=90,
            lot_size=25, stop_loss_points=30,
        )
        self.assertEqual(result.lots, 2)
        self.assertEqual(result.quantity, 50)
        self.assertEqual(result.max_loss, 1500)
        self.assertLessEqual(result.max_loss, result.risk_budget)

    def test_zero_lots_when_one_lot_is_too_big(self) -> None:
        result = position_size(
            capital=5000, risk_percent=5, premium=200,
            lot_size=25, stop_loss_points=100,
        )
        self.assertEqual(result.lots, 0)
        self.assertEqual(result.quantity, 0)
        self.assertEqual(result.max_loss, 0)
        self.assertEqual(result.premium_outlay, 0)

    def test_stop_loss_cannot_exceed_premium(self) -> None:
        with self.assertRaises(ValueError):
            position_size(
                capital=20000, risk_percent=5, premium=50,
                lot_size=25, stop_loss_points=60,
            )

    def test_rejects_non_positive_inputs(self) -> None:
        base = dict(capital=20000, risk_percent=5, premium=120,
                    lot_size=25, stop_loss_points=40)
        for field in base:
            bad = {**base, field: 0}
            with self.subTest(field=field), self.assertRaises(ValueError):
                position_size(**bad)

    def test_rejects_risk_percent_above_100(self) -> None:
        with self.assertRaises(ValueError):
            position_size(
                capital=20000, risk_percent=150, premium=120,
                lot_size=25, stop_loss_points=40,
            )


class BreakevenTests(unittest.TestCase):
    def test_call_breakeven_is_strike_plus_premium(self) -> None:
        self.assertEqual(breakeven("call", strike=26000, premium=120), 26120)

    def test_put_breakeven_is_strike_minus_premium(self) -> None:
        self.assertEqual(breakeven("put", strike=26000, premium=120), 25880)

    def test_accepts_ce_pe_aliases_and_case(self) -> None:
        self.assertEqual(breakeven("CE", strike=26000, premium=120), 26120)
        self.assertEqual(breakeven(" pe ", strike=26000, premium=120), 25880)

    def test_rejects_unknown_option_type(self) -> None:
        with self.assertRaises(ValueError):
            breakeven("future", strike=26000, premium=120)


class PayoffTests(unittest.TestCase):
    def test_call_expires_worthless_below_strike(self) -> None:
        row = payoff_at_expiry("call", strike=26000, premium=120,
                               spot=25800, quantity=25)
        self.assertEqual(row.intrinsic_value, 0)
        self.assertEqual(row.pnl_per_share, -120)
        self.assertEqual(row.total_pnl, -3000)

    def test_call_profits_above_breakeven(self) -> None:
        row = payoff_at_expiry("call", strike=26000, premium=120,
                               spot=26400, quantity=25)
        self.assertEqual(row.intrinsic_value, 400)
        self.assertEqual(row.pnl_per_share, 280)
        self.assertEqual(row.total_pnl, 7000)

    def test_call_at_breakeven_is_zero(self) -> None:
        row = payoff_at_expiry("call", strike=26000, premium=120, spot=26120)
        self.assertEqual(row.pnl_per_share, 0)

    def test_put_profits_below_breakeven(self) -> None:
        row = payoff_at_expiry("put", strike=26000, premium=120,
                               spot=25600, quantity=25)
        self.assertEqual(row.intrinsic_value, 400)
        self.assertEqual(row.total_pnl, 7000)

    def test_put_expires_worthless_above_strike(self) -> None:
        row = payoff_at_expiry("put", strike=26000, premium=120, spot=26200)
        self.assertEqual(row.pnl_per_share, -120)

    def test_payoff_table_preserves_order(self) -> None:
        rows = payoff_table("call", strike=26000, premium=120,
                            spots=[26400, 25800], quantity=25)
        self.assertEqual([row.spot for row in rows], [26400, 25800])
        self.assertEqual([row.total_pnl for row in rows], [7000, -3000])

    def test_payoff_table_rejects_empty_spots(self) -> None:
        with self.assertRaises(ValueError):
            payoff_table("call", strike=26000, premium=120, spots=[])


class HelperTests(unittest.TestCase):
    def test_default_spot_prices_are_centred_on_strike(self) -> None:
        self.assertEqual(
            default_spot_prices(26000, step=200, count=2),
            [25600, 25800, 26000, 26200, 26400],
        )

    def test_format_inr_uses_indian_grouping(self) -> None:
        self.assertEqual(format_inr(1000), "₹1,000.00")
        self.assertEqual(format_inr(100000), "₹1,00,000.00")
        self.assertEqual(format_inr(12345678.5), "₹1,23,45,678.50")
        self.assertEqual(format_inr(-3000), "-₹3,000.00")
        self.assertEqual(format_inr(0), "₹0.00")


if __name__ == "__main__":
    unittest.main()
