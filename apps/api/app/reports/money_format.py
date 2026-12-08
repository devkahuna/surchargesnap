"""Integer-cents formatting for reports. Money stays integer end to end; no floats are involved."""
from __future__ import annotations

from decimal import Decimal


def cents_to_usd(cents: int, signed: bool = False) -> str:
    if isinstance(cents, bool) or not isinstance(cents, int):
        raise TypeError(f"money must be integer cents, got {type(cents).__name__}")
    sign = "-" if cents < 0 else ("+" if signed and cents > 0 else "")
    dollars, rem = divmod(abs(cents), 100)
    return f"{sign}${dollars:,}.{rem:02d}"


def cents_to_decimal(cents: int) -> Decimal:
    """Exact dollars for spreadsheets. Decimal keeps two places without float rounding."""
    if isinstance(cents, bool) or not isinstance(cents, int):
        raise TypeError(f"money must be integer cents, got {type(cents).__name__}")
    return Decimal(cents) / Decimal(100)
