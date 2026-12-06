"""Core value types shared by the agent, the risk layer and the simulator.

All prices are integer *ticks* (1 tick = 0.01 currency units by default).
Using integers keeps cash/inventory accounting exact: no float drift.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum


class Side(IntEnum):
    """Side from the MARKET MAKER's point of view."""

    BUY = 1    # we bought (a taker sold into our bid)
    SELL = -1  # we sold (a taker bought from our ask)


@dataclass(frozen=True)
class Quote:
    """A two-sided quote. A side with qty == 0 is simply not shown."""

    bid_px: int
    bid_qty: int
    ask_px: int
    ask_qty: int


@dataclass(frozen=True)
class Fill:
    """One execution against our quote."""

    t: int
    side: Side
    px: int
    qty: int
