"""Nifty Options Risk Calculator.

Position sizing, breakeven and expiry payoff for buyers of Indian
index options. Standard library only.
"""

from .calculator import (
    PayoffRow,
    PositionSize,
    breakeven,
    default_spot_prices,
    format_inr,
    payoff_at_expiry,
    payoff_table,
    position_size,
)

__version__ = "0.1.0"

__all__ = [
    "PayoffRow",
    "PositionSize",
    "breakeven",
    "default_spot_prices",
    "format_inr",
    "payoff_at_expiry",
    "payoff_table",
    "position_size",
    "__version__",
]
