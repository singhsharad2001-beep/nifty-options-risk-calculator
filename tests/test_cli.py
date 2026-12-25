"""Tests for the command-line interface (exit codes and key output)."""

import contextlib
import io
import unittest

from nifty_risk.cli import main


def run_cli(argv: list[str]) -> tuple[int, str, str]:
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = main(argv)
    return code, stdout.getvalue(), stderr.getvalue()


class CliTests(unittest.TestCase):
    def test_size_command(self) -> None:
        code, out, _ = run_cli([
            "size", "--capital", "20000", "--risk-percent", "5",
            "--premium", "120", "--lot-size", "25", "--stop-loss", "40",
        ])
        self.assertEqual(code, 0)
        self.assertIn("Lots to buy:     1", out)
        self.assertIn("Max loss (stop): ₹1,000.00", out)

    def test_size_command_warns_when_no_lot_fits(self) -> None:
        code, out, _ = run_cli([
            "size", "--capital", "5000", "--risk-percent", "5",
            "--premium", "200", "--lot-size", "25", "--stop-loss", "100",
        ])
        self.assertEqual(code, 0)
        self.assertIn("Lots to buy: 0", out)

    def test_breakeven_command(self) -> None:
        code, out, _ = run_cli([
            "breakeven", "call", "--strike", "26000", "--premium", "120",
        ])
        self.assertEqual(code, 0)
        self.assertIn("Breakeven at expiry: 26120", out)

    def test_payoff_command(self) -> None:
        code, out, _ = run_cli([
            "payoff", "call", "--strike", "26000", "--premium", "120",
            "--quantity", "25", "--spots", "25800", "26400",
        ])
        self.assertEqual(code, 0)
        self.assertIn("-₹3,000.00", out)
        self.assertIn("₹7,000.00", out)

    def test_daily_limit_command_with_room_left(self) -> None:
        code, out, _ = run_cli([
            "daily-limit", "--daily-max-loss", "2000",
            "--losses-so-far", "1000", "--trades-taken", "1",
            "--per-trade-max-loss", "1000",
        ])
        self.assertEqual(code, 0)
        self.assertIn("Remaining today: ₹1,000.00", out)
        self.assertIn("1 more full-risk trade(s)", out)
        self.assertNotIn("STOP TRADING", out)

    def test_daily_limit_command_says_stop_when_hit(self) -> None:
        code, out, _ = run_cli([
            "daily-limit", "--daily-max-loss", "2000",
            "--losses-so-far", "2000", "--trades-taken", "2",
        ])
        self.assertEqual(code, 0)
        self.assertIn("STOP TRADING FOR TODAY", out)
        self.assertIn("Remaining today: ₹0.00", out)

    def test_daily_limit_command_warns_below_per_trade_cap(self) -> None:
        code, out, _ = run_cli([
            "daily-limit", "--daily-max-loss", "2000",
            "--losses-so-far", "1500", "--trades-taken", "2",
            "--per-trade-max-loss", "1000",
        ])
        self.assertEqual(code, 0)
        self.assertIn("Careful:", out)
        self.assertIn("Do not raise the daily limit.", out)

    def test_daily_limit_invalid_input_is_a_clean_error(self) -> None:
        code, _, err = run_cli([
            "daily-limit", "--daily-max-loss", "2000", "--losses-so-far", "-100",
        ])
        self.assertEqual(code, 2)
        self.assertIn("Error:", err)
        self.assertNotIn("Traceback", err)

    def test_invalid_input_is_a_clean_error_not_a_traceback(self) -> None:
        code, _, err = run_cli([
            "size", "--capital", "20000", "--risk-percent", "5",
            "--premium", "50", "--lot-size", "25", "--stop-loss", "60",
        ])
        self.assertEqual(code, 2)
        self.assertIn("Error:", err)
        self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()
