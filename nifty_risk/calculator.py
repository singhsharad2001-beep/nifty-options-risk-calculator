"""Core calculations for the Nifty Options Risk Calculator.

Everything in this module is pure standard-library Python with no
dependencies, so the tool runs anywhere Python 3.10+ is installed.

The maths is deliberately simple and transparent. It covers the three
questions an index options *buyer* should answer before entering a trade:

1. How many lots can I buy without risking more than my plan allows?
2. Where does the underlying need to be at expiry for me to break even?
3. What do I make or lose at expiry at different spot prices?
4. Have I hit my daily loss limit, and should I stop trading today?
5. Is the reward at my target worth the risk at my stop?
"""

from __future__ import annotations

import math
from dataclasses import dataclass

__all__ = [
    "PositionSize",
    "PayoffRow",
    "DailyLimit",
    "RiskReward",
    "daily_limit",
    "risk_reward",
    "position_size",
    "breakeven",
    "payoff_at_expiry",
    "payoff_table",
    "default_spot_prices",
    "format_inr",
]

_OPTION_TYPES = ("call", "put")


@dataclass(frozen=True)
class PositionSize:
    """Result of a position-sizing calculation."""

    lots: int
    quantity: int
    risk_budget: float
    risk_per_lot: float
    max_loss: float
    premium_outlay: float


@dataclass(frozen=True)
class DailyLimit:
    """Result of a daily loss limit check."""

    daily_max_loss: float
    losses_so_far: float
    trades_taken: int
    remaining_budget: float
    percent_used: float
    limit_hit: bool
    over_by: float
    per_trade_max_loss: float | None
    full_risk_trades_left: int | None


@dataclass(frozen=True)
class RiskReward:
    """Result of a risk:reward check for a bought option."""

    entry_premium: float
    stop_loss_points: float
    target_premium: float
    risk_points: float
    reward_points: float
    ratio: float
    breakeven_win_rate_percent: float
    risk_per_lot: float | None
    reward_per_lot: float | None


@dataclass(frozen=True)
class PayoffRow:
    """Profit/loss at expiry for one spot price."""

    spot: float
    intrinsic_value: float
    pnl_per_share: float
    total_pnl: float


def _require_positive(name: str, value: float) -> None:
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a positive number, got {value!r}.")


def _require_non_negative(name: str, value: float) -> None:
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} cannot be negative, got {value!r}.")


def _normalise_option_type(option_type: str) -> str:
    normalised = option_type.strip().lower()
    if normalised in ("call", "ce"):
        return "call"
    if normalised in ("put", "pe"):
        return "put"
    raise ValueError(
        f"option_type must be 'call'/'CE' or 'put'/'PE', got {option_type!r}."
    )


def position_size(
    *,
    capital: float,
    risk_percent: float,
    premium: float,
    lot_size: int,
    stop_loss_points: float,
) -> PositionSize:
    """Work out how many lots to buy for a fixed risk budget.

    Args:
        capital: Total trading capital in rupees.
        risk_percent: Percentage of capital you are willing to lose on
            this one trade (for example ``5`` means 5%).
        premium: Option premium per share, in rupees.
        lot_size: Shares per lot. Lot sizes change from time to time,
            so always enter the current lot size shown by your broker.
        stop_loss_points: How many premium points you will allow the
            option to fall before exiting (for example, buy at 120,
            exit at 80 -> stop_loss_points is 40).

    Returns:
        A :class:`PositionSize`. ``lots`` may be 0, which means even a
        single lot risks more than the budget allows.

    Raises:
        ValueError: If any input is not positive, ``risk_percent`` is
            above 100, or the stop-loss is larger than the premium
            (a bought option can never lose more than its premium).
    """
    _require_positive("capital", capital)
    _require_positive("risk_percent", risk_percent)
    if risk_percent > 100:
        raise ValueError(f"risk_percent cannot be above 100, got {risk_percent!r}.")
    _require_positive("premium", premium)
    if not isinstance(lot_size, int) or lot_size <= 0:
        raise ValueError(f"lot_size must be a positive whole number, got {lot_size!r}.")
    _require_positive("stop_loss_points", stop_loss_points)
    if stop_loss_points > premium:
        raise ValueError(
            "stop_loss_points cannot be larger than the premium: a bought "
            "option can lose at most the premium you paid for it."
        )

    risk_budget = capital * risk_percent / 100
    risk_per_lot = stop_loss_points * lot_size
    lots = int(risk_budget // risk_per_lot)
    quantity = lots * lot_size

    return PositionSize(
        lots=lots,
        quantity=quantity,
        risk_budget=risk_budget,
        risk_per_lot=risk_per_lot,
        max_loss=lots * risk_per_lot,
        premium_outlay=quantity * premium,
    )


def daily_limit(
    *,
    daily_max_loss: float,
    losses_so_far: float = 0,
    trades_taken: int = 0,
    per_trade_max_loss: float | None = None,
) -> DailyLimit:
    """Check today's losses against a daily loss limit.

    A daily loss limit is a hard stop: once losses for the day reach
    it, trading stops for the day. No revenge trade, no averaging
    down to "win it back" — that is how a bad day becomes a blow-up.

    Args:
        daily_max_loss: The most you allow yourself to lose today,
            in rupees (for example ``2000``).
        losses_so_far: Realised losses so far today, in rupees.
            Count losses only; if you are net profitable, pass ``0``
            (or your net loss if the day is red overall).
        trades_taken: Number of trades already taken today.
        per_trade_max_loss: Optional per-trade risk cap in rupees.
            When given, the result also says how many more full-risk
            trades fit inside the remaining daily budget.

    Returns:
        A :class:`DailyLimit`. ``limit_hit`` is True when losses have
        reached or passed the daily maximum; ``remaining_budget`` is
        then 0 and ``over_by`` says by how much the limit was passed.

    Raises:
        ValueError: If the daily maximum or per-trade cap is not
            positive, losses are negative, or trades_taken is not a
            non-negative whole number.
    """
    _require_positive("daily_max_loss", daily_max_loss)
    _require_non_negative("losses_so_far", losses_so_far)
    if not isinstance(trades_taken, int) or isinstance(trades_taken, bool) or trades_taken < 0:
        raise ValueError(
            f"trades_taken must be a non-negative whole number, got {trades_taken!r}."
        )
    if per_trade_max_loss is not None:
        _require_positive("per_trade_max_loss", per_trade_max_loss)

    remaining = max(daily_max_loss - losses_so_far, 0.0)
    limit_hit = losses_so_far >= daily_max_loss
    full_risk_left = None
    if per_trade_max_loss is not None:
        full_risk_left = int(remaining // per_trade_max_loss)

    return DailyLimit(
        daily_max_loss=daily_max_loss,
        losses_so_far=losses_so_far,
        trades_taken=trades_taken,
        remaining_budget=remaining,
        percent_used=losses_so_far / daily_max_loss * 100,
        limit_hit=limit_hit,
        over_by=max(losses_so_far - daily_max_loss, 0.0),
        per_trade_max_loss=per_trade_max_loss,
        full_risk_trades_left=full_risk_left,
    )


def risk_reward(
    *,
    entry_premium: float,
    stop_loss_points: float,
    target_premium: float,
    lot_size: int | None = None,
) -> RiskReward:
    """Compare reward at a target premium with risk at the stop.

    Example: buy at 120, stop 40 points below (exit at 80), target
    premium 200. Risk is 40 points, reward is 80 points, so the
    risk:reward is 1:2 — the target must be hit 1 time in 3 just to
    break even (before charges).

    Raises:
        ValueError: If inputs are not positive, the stop is larger
            than the premium, or the target is not above the entry.
    """
    _require_positive("entry_premium", entry_premium)
    _require_positive("stop_loss_points", stop_loss_points)
    _require_positive("target_premium", target_premium)
    if stop_loss_points > entry_premium:
        raise ValueError(
            "stop_loss_points cannot be larger than the entry premium: "
            "a bought option can lose at most the premium you paid."
        )
    if target_premium <= entry_premium:
        raise ValueError(
            "target_premium must be above entry_premium: a target at or "
            "below your entry price is not a reward."
        )
    if lot_size is not None and (not isinstance(lot_size, int) or lot_size <= 0):
        raise ValueError(f"lot_size must be a positive whole number, got {lot_size!r}.")

    risk_points = stop_loss_points
    reward_points = target_premium - entry_premium
    ratio = reward_points / risk_points
    return RiskReward(
        entry_premium=entry_premium,
        stop_loss_points=stop_loss_points,
        target_premium=target_premium,
        risk_points=risk_points,
        reward_points=reward_points,
        ratio=ratio,
        breakeven_win_rate_percent=100 / (1 + ratio),
        risk_per_lot=risk_points * lot_size if lot_size else None,
        reward_per_lot=reward_points * lot_size if lot_size else None,
    )


def breakeven(option_type: str, *, strike: float, premium: float) -> float:
    """Spot price at expiry where a bought option breaks even.

    For a bought call: ``strike + premium``.
    For a bought put: ``strike - premium``.
    """
    kind = _normalise_option_type(option_type)
    _require_positive("strike", strike)
    _require_positive("premium", premium)
    if kind == "call":
        return strike + premium
    return strike - premium


def payoff_at_expiry(
    option_type: str,
    *,
    strike: float,
    premium: float,
    spot: float,
    quantity: int = 1,
) -> PayoffRow:
    """Profit/loss at expiry for a bought call or put at one spot price.

    The option is worth its intrinsic value at expiry; subtract the
    premium paid to get the profit/loss per share.
    """
    kind = _normalise_option_type(option_type)
    _require_positive("strike", strike)
    _require_positive("premium", premium)
    _require_positive("spot", spot)
    if not isinstance(quantity, int) or quantity <= 0:
        raise ValueError(f"quantity must be a positive whole number, got {quantity!r}.")

    if kind == "call":
        intrinsic = max(spot - strike, 0.0)
    else:
        intrinsic = max(strike - spot, 0.0)

    pnl_per_share = intrinsic - premium
    return PayoffRow(
        spot=spot,
        intrinsic_value=intrinsic,
        pnl_per_share=pnl_per_share,
        total_pnl=pnl_per_share * quantity,
    )


def payoff_table(
    option_type: str,
    *,
    strike: float,
    premium: float,
    spots: list[float],
    quantity: int = 1,
) -> list[PayoffRow]:
    """Payoff rows for several spot prices, in the order given."""
    if not spots:
        raise ValueError("spots must contain at least one price.")
    return [
        payoff_at_expiry(
            option_type, strike=strike, premium=premium, spot=spot, quantity=quantity
        )
        for spot in spots
    ]


def default_spot_prices(strike: float, *, step: float = 100, count: int = 4) -> list[float]:
    """Spot prices around the strike, for a quick payoff table.

    Returns ``2 * count + 1`` prices from ``strike - count*step`` to
    ``strike + count*step``.
    """
    _require_positive("strike", strike)
    _require_positive("step", step)
    if count <= 0:
        raise ValueError(f"count must be positive, got {count!r}.")
    return [strike + offset * step for offset in range(-count, count + 1)]


def format_inr(amount: float) -> str:
    """Format rupees with Indian digit grouping, e.g. ``₹1,00,000.00``."""
    sign = "-" if amount < 0 else ""
    whole, _, fraction = f"{abs(amount):.2f}".partition(".")

    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups: list[str] = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join([*groups, tail])

    return f"{sign}₹{whole}.{fraction}"
