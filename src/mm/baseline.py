"""Naive benchmark: fixed spread around the last mid, no skew, no toxicity
defence. Same hard inventory cap so the comparison is fair."""
from __future__ import annotations

import math

from .config import RiskLimits
from .ledger import Ledger
from .risk import RiskManager
from .types import Fill, Quote


class FixedSpreadAgent:
    name = "fixed-spread"

    def __init__(self, half_spread: int = 5, qty: int = 5,
                 limits: RiskLimits = RiskLimits(max_drawdown=float("inf"))) -> None:
        self.half_spread = half_spread
        self.qty = qty
        self.ledger = Ledger()
        self.risk = RiskManager(limits)

    @property
    def inventory(self) -> int:
        return self.ledger.inventory

    def on_market_data(self, t: int, mid: float) -> Quote | None:
        if not math.isfinite(mid) or mid <= 0:
            return None
        q = Quote(math.floor(mid) - self.half_spread, self.qty,
                  math.ceil(mid) + self.half_spread, self.qty)
        return self.risk.check(q, self.inventory, mid)

    def on_fill(self, fill: Fill) -> None:
        self.ledger.apply(fill)
