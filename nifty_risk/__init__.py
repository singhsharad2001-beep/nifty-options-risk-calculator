"""Nifty Options Risk Calculator.

Position sizing, daily loss limit, breakeven and expiry payoff for
buyers of Indian index options. Standard library only.
"""

from .calculator import (
    DailyLimit,
    PayoffRow,
    PositionSize,
    breakeven,
    daily_limit,
    default_spot_prices,
    format_inr,
    payoff_at_expiry,
    payoff_table,
    position_size,
)

__version__ = "1.1.0"

__all__ = [
    "DailyLimit",
    "PayoffRow",
    "PositionSize",
    "breakeven",
    "daily_limit",
    "default_spot_prices",
    "format_inr",
    "payoff_at_expiry",
    "payoff_table",
    "position_size",
    "__version__",
]
