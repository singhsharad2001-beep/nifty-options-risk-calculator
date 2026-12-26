"""Tests for nifty_risk.calculator. Run: python3 -m unittest discover -s tests -v"""

import unittest

from nifty_risk.calculator import (
    breakeven,
    daily_limit,
    default_spot_prices,
    format_inr,
    payoff_at_expiry,
    payoff_table,
    position_size,
    risk_reward,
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


class DailyLimitTests(unittest.TestCase):
    def test_half_the_daily_limit_used(self) -> None:
        # ₹2,000 daily cap, ₹1,000 lost in 1 trade, ₹1,000 per-trade cap.
        result = daily_limit(
            daily_max_loss=2000, losses_so_far=1000,
            trades_taken=1, per_trade_max_loss=1000,
        )
        self.assertFalse(result.limit_hit)
        self.assertEqual(result.remaining_budget, 1000)
        self.assertEqual(result.percent_used, 50)
        self.assertEqual(result.full_risk_trades_left, 1)
        self.assertEqual(result.over_by, 0)

    def test_limit_hit_exactly(self) -> None:
        result = daily_limit(
            daily_max_loss=2000, losses_so_far=2000,
            trades_taken=2, per_trade_max_loss=1000,
        )
        self.assertTrue(result.limit_hit)
        self.assertEqual(result.remaining_budget, 0)
        self.assertEqual(result.full_risk_trades_left, 0)
        self.assertEqual(result.over_by, 0)

    def test_limit_passed_reports_over_by(self) -> None:
        result = daily_limit(daily_max_loss=2000, losses_so_far=2600, trades_taken=3)
        self.assertTrue(result.limit_hit)
        self.assertEqual(result.remaining_budget, 0)
        self.assertEqual(result.over_by, 600)
        self.assertEqual(result.percent_used, 130)

    def test_fresh_day_has_full_budget(self) -> None:
        result = daily_limit(daily_max_loss=2000, per_trade_max_loss=1000)
        self.assertFalse(result.limit_hit)
        self.assertEqual(result.remaining_budget, 2000)
        self.assertEqual(result.percent_used, 0)
        self.assertEqual(result.full_risk_trades_left, 2)

    def test_remaining_below_per_trade_cap(self) -> None:
        result = daily_limit(
            daily_max_loss=2000, losses_so_far=1500,
            trades_taken=2, per_trade_max_loss=1000,
        )
        self.assertFalse(result.limit_hit)
        self.assertEqual(result.remaining_budget, 500)
        self.assertEqual(result.full_risk_trades_left, 0)

    def test_per_trade_cap_is_optional(self) -> None:
        result = daily_limit(daily_max_loss=2000, losses_so_far=500, trades_taken=1)
        self.assertIsNone(result.per_trade_max_loss)
        self.assertIsNone(result.full_risk_trades_left)
        self.assertEqual(result.remaining_budget, 1500)

    def test_rejects_invalid_inputs(self) -> None:
        bad_calls = [
            dict(daily_max_loss=0),
            dict(daily_max_loss=-2000),
            dict(daily_max_loss=2000, losses_so_far=-100),
            dict(daily_max_loss=2000, trades_taken=-1),
            dict(daily_max_loss=2000, trades_taken=1.5),
            dict(daily_max_loss=2000, per_trade_max_loss=0),
        ]
        for kwargs in bad_calls:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                daily_limit(**kwargs)


class RiskRewardTests(unittest.TestCase):
    def test_one_to_two_ratio(self) -> None:
        # Buy 120, stop 40 points, target 200: risk 40, reward 80 -> 1:2.
        result = risk_reward(entry_premium=120, stop_loss_points=40,
                             target_premium=200, lot_size=25)
        self.assertEqual(result.risk_points, 40)
        self.assertEqual(result.reward_points, 80)
        self.assertEqual(result.ratio, 2)
        self.assertAlmostEqual(result.breakeven_win_rate_percent, 33.333, places=2)
        self.assertEqual(result.risk_per_lot, 1000)
        self.assertEqual(result.reward_per_lot, 2000)

    def test_lot_size_is_optional(self) -> None:
        result = risk_reward(entry_premium=120, stop_loss_points=40,
                             target_premium=160)
        self.assertEqual(result.ratio, 1)
        self.assertEqual(result.breakeven_win_rate_percent, 50)
        self.assertIsNone(result.risk_per_lot)

    def test_rejects_target_at_or_below_entry(self) -> None:
        for target in (120, 100):
            with self.subTest(target=target), self.assertRaises(ValueError):
                risk_reward(entry_premium=120, stop_loss_points=40,
                            target_premium=target)

    def test_rejects_stop_larger_than_premium(self) -> None:
        with self.assertRaises(ValueError):
            risk_reward(entry_premium=50, stop_loss_points=60,
                        target_premium=100)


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
