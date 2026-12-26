"""Command-line interface for the Nifty Options Risk Calculator.

Examples:
    python3 -m nifty_risk size --capital 20000 --risk-percent 5 \
        --premium 120 --lot-size 25 --stop-loss 40

    python3 -m nifty_risk breakeven call --strike 26000 --premium 120

    python3 -m nifty_risk payoff call --strike 26000 --premium 120 \
        --quantity 25 --step 200

    python3 -m nifty_risk daily-limit --daily-max-loss 2000 \
        --losses-so-far 1000 --trades-taken 1 --per-trade-max-loss 1000

    python3 -m nifty_risk risk-reward --premium 120 --stop-loss 40 \
        --target 200 --lot-size 25
"""

from __future__ import annotations

import argparse
import sys

from .calculator import (
    breakeven,
    daily_limit,
    default_spot_prices,
    format_inr,
    payoff_table,
    position_size,
    risk_reward,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nifty-risk",
        description=(
            "Position sizing, daily loss limit, risk:reward, breakeven and expiry payoff for buyers of "
            "Indian index options (Nifty, Bank Nifty, ...). "
            "Educational tool only — not financial advice."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    size = subparsers.add_parser(
        "size", help="How many lots fit your risk budget?"
    )
    size.add_argument("--capital", type=float, required=True,
                      help="Total trading capital in rupees, e.g. 20000")
    size.add_argument("--risk-percent", type=float, required=True,
                      help="Percent of capital you may lose on this trade, e.g. 5")
    size.add_argument("--premium", type=float, required=True,
                      help="Option premium per share in rupees, e.g. 120")
    size.add_argument("--lot-size", type=int, required=True,
                      help="Shares per lot (check the current lot size with your broker)")
    size.add_argument("--stop-loss", type=float, required=True,
                      help="Premium points you will allow against you before exiting, e.g. 40")

    be = subparsers.add_parser(
        "breakeven", help="Spot price at expiry where a bought option breaks even"
    )
    be.add_argument("option_type", choices=["call", "put", "CE", "PE"],
                    help="call/CE or put/PE")
    be.add_argument("--strike", type=float, required=True, help="Strike price")
    be.add_argument("--premium", type=float, required=True,
                    help="Premium paid per share in rupees")

    payoff = subparsers.add_parser(
        "payoff", help="Profit/loss at expiry across spot prices"
    )
    payoff.add_argument("option_type", choices=["call", "put", "CE", "PE"],
                        help="call/CE or put/PE")
    payoff.add_argument("--strike", type=float, required=True, help="Strike price")
    payoff.add_argument("--premium", type=float, required=True,
                        help="Premium paid per share in rupees")
    payoff.add_argument("--quantity", type=int, default=1,
                        help="Total shares held (lots x lot size). Default: 1")
    payoff.add_argument("--step", type=float, default=100,
                        help="Gap between spot prices in the table. Default: 100")
    payoff.add_argument("--spots", type=float, nargs="+", metavar="SPOT",
                        help="Your own spot prices instead of the default range")

    daily = subparsers.add_parser(
        "daily-limit", help="Have you hit today's loss limit? Should you stop?"
    )
    daily.add_argument("--daily-max-loss", type=float, required=True,
                       help="Most you may lose today in rupees, e.g. 2000")
    daily.add_argument("--losses-so-far", type=float, default=0,
                       help="Realised losses so far today in rupees. Default: 0")
    daily.add_argument("--trades-taken", type=int, default=0,
                       help="Trades already taken today. Default: 0")
    daily.add_argument("--per-trade-max-loss", type=float, default=None,
                       help="Optional per-trade risk cap in rupees, e.g. 1000")

    rr = subparsers.add_parser(
        "risk-reward", help="Is the reward at your target worth the risk at your stop?"
    )
    rr.add_argument("--premium", type=float, required=True,
                    help="Entry premium per share in rupees, e.g. 120")
    rr.add_argument("--stop-loss", type=float, required=True,
                    help="Premium points you will allow against you, e.g. 40")
    rr.add_argument("--target", type=float, required=True,
                    help="Target premium per share in rupees, e.g. 200")
    rr.add_argument("--lot-size", type=int, default=None,
                    help="Optional shares per lot, to see rupee risk/reward per lot")

    return parser


def _run_size(args: argparse.Namespace) -> int:
    result = position_size(
        capital=args.capital,
        risk_percent=args.risk_percent,
        premium=args.premium,
        lot_size=args.lot_size,
        stop_loss_points=args.stop_loss,
    )
    print(f"Risk budget ({args.risk_percent:g}% of {format_inr(args.capital)}): "
          f"{format_inr(result.risk_budget)}")
    print(f"Risk per lot ({args.stop_loss:g} points x {args.lot_size}): "
          f"{format_inr(result.risk_per_lot)}")
    print()
    if result.lots == 0:
        print("Lots to buy: 0")
        print("Even 1 lot risks more than your budget. "
              "Skip this trade, or use a smaller stop-loss / cheaper premium.")
        return 0
    print(f"Lots to buy:     {result.lots}")
    print(f"Quantity:        {result.quantity} shares")
    print(f"Premium outlay:  {format_inr(result.premium_outlay)}")
    print(f"Max loss (stop): {format_inr(result.max_loss)}")
    print()
    print("Remember: if the option goes to zero you lose the full premium "
          f"outlay of {format_inr(result.premium_outlay)}. "
          "The stop-loss only protects you if you actually exit.")
    return 0


def _run_breakeven(args: argparse.Namespace) -> int:
    kind = "call" if args.option_type.lower() in ("call", "ce") else "put"
    level = breakeven(kind, strike=args.strike, premium=args.premium)
    sign = "+" if kind == "call" else "-"
    direction = "above" if kind == "call" else "below"
    print(f"Bought {kind}: strike {args.strike:g} {sign} premium {args.premium:g}")
    print(f"Breakeven at expiry: {level:g}")
    print(f"The underlying must close {direction} {level:g} at expiry "
          "for this trade to make money (before charges).")
    return 0


def _run_payoff(args: argparse.Namespace) -> int:
    kind = "call" if args.option_type.lower() in ("call", "ce") else "put"
    spots = args.spots if args.spots else default_spot_prices(args.strike, step=args.step)
    rows = payoff_table(
        kind,
        strike=args.strike,
        premium=args.premium,
        spots=spots,
        quantity=args.quantity,
    )
    level = breakeven(kind, strike=args.strike, premium=args.premium)
    print(f"Bought {kind}: strike {args.strike:g}, premium {args.premium:g}, "
          f"quantity {args.quantity}, breakeven {level:g}")
    print()
    print(f"{'Spot at expiry':>14}  {'Option value':>12}  {'P/L per share':>13}  {'Total P/L':>14}")
    print("-" * 59)
    for row in rows:
        print(f"{row.spot:>14g}  {row.intrinsic_value:>12g}  "
              f"{row.pnl_per_share:>13g}  {format_inr(row.total_pnl):>14}")
    print()
    print("Before brokerage, taxes and other charges.")
    return 0


def _run_daily_limit(args: argparse.Namespace) -> int:
    result = daily_limit(
        daily_max_loss=args.daily_max_loss,
        losses_so_far=args.losses_so_far,
        trades_taken=args.trades_taken,
        per_trade_max_loss=args.per_trade_max_loss,
    )
    print(f"Daily max loss:  {format_inr(result.daily_max_loss)}")
    print(f"Losses so far:   {format_inr(result.losses_so_far)} "
          f"({result.percent_used:g}% of the limit, "
          f"{result.trades_taken} trade(s) taken)")
    print(f"Remaining today: {format_inr(result.remaining_budget)}")
    print()
    if result.limit_hit:
        print("STOP TRADING FOR TODAY. Your daily loss limit is hit"
              + (f" and passed by {format_inr(result.over_by)}" if result.over_by else "")
              + ".")
        print("Close the terminal. No revenge trade, no averaging down — "
              "protect tomorrow's capital.")
        return 0
    if result.per_trade_max_loss is not None:
        if result.full_risk_trades_left == 0:
            print(f"Careful: only {format_inr(result.remaining_budget)} of risk "
                  f"budget is left, less than your per-trade cap of "
                  f"{format_inr(result.per_trade_max_loss)}.")
            print("Either risk at most the remaining amount on one last "
                  "trade, or stop here. Do not raise the daily limit.")
            return 0
        print(f"You have room for {result.full_risk_trades_left} more "
              f"full-risk trade(s) at {format_inr(result.per_trade_max_loss)} "
              "max loss each.")
    print("You may continue, but the next trade must risk at most "
          f"{format_inr(result.remaining_budget)} — and less if your "
          "per-trade cap is smaller.")
    return 0


def _run_risk_reward(args: argparse.Namespace) -> int:
    result = risk_reward(
        entry_premium=args.premium,
        stop_loss_points=args.stop_loss,
        target_premium=args.target,
        lot_size=args.lot_size,
    )
    print(f"Entry premium: {result.entry_premium:g}  "
          f"Stop: {result.entry_premium - result.stop_loss_points:g}  "
          f"Target: {result.target_premium:g}")
    print(f"Risk:   {result.risk_points:g} points"
          + (f" ({format_inr(result.risk_per_lot)} per lot)" if result.risk_per_lot else ""))
    print(f"Reward: {result.reward_points:g} points"
          + (f" ({format_inr(result.reward_per_lot)} per lot)" if result.reward_per_lot else ""))
    print()
    print(f"Risk:reward = 1:{result.ratio:g}")
    print(f"Your target must hit about {result.breakeven_win_rate_percent:.0f}% of the "
          "time just to break even (before charges).")
    if result.ratio < 1:
        print("Careful: you are risking more than you stand to make. "
              "Most option buyers need the opposite.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "size":
            return _run_size(args)
        if args.command == "breakeven":
            return _run_breakeven(args)
        if args.command == "payoff":
            return _run_payoff(args)
        if args.command == "daily-limit":
            return _run_daily_limit(args)
        if args.command == "risk-reward":
            return _run_risk_reward(args)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    parser.print_help()  # pragma: no cover - argparse enforces a subcommand
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
