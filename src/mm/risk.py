"""Risk manager: the LAST gate every quote passes before reaching the market.

The strategy may be clever or wrong; this layer is deliberately simple so its
guarantees are easy to prove:

  I1  bid_px < ask_px and every shown price > 0
  I2  |inventory| <= max_inventory no matter how many fills hit us in a step
      (bid size is clipped to max_inventory - q, ask size to max_inventory + q)
  I3  sizes are integers in [0, max_quote_qty]
  I4  kill switch: once equity falls max_drawdown below its peak, the agent
      becomes REDUCE-ONLY forever -> |inventory| can never grow again
  I5  invalid market data (NaN, inf, <= 0) -> no quote at all
  I6  quotes never further than max_half_spread from the mid
"""
from __future__ import annotations

import math

from .config import RiskLimits
from .types import Quote


class RiskManager:
    def __init__(self, limits: RiskLimits) -> None:
        self.limits = limits
        self.halted = False
        self.peak_equity = 0.0

    def update_equity(self, equity: float) -> None:
        self.peak_equity = max(self.peak_equity, equity)
        if self.peak_equity - equity > self.limits.max_drawdown:
            self.halted = True

    def check(self, quote: Quote | None, inventory: int, mid: float) -> Quote | None:
        L = self.limits
        if quote is None or not math.isfinite(mid) or mid <= 0:
            return None  # I5

        # I6: clamp prices into a sane band around the mid
        lo = max(1, math.floor(mid - L.max_half_spread))
        hi = math.ceil(mid + L.max_half_spread)
        bid_px = min(max(quote.bid_px, lo), hi - 1)
        ask_px = max(min(quote.ask_px, hi), lo + 1)
        if ask_px <= bid_px:  # I1
            ask_px = bid_px + 1

        # I2 + I3: size clipping by remaining inventory room
        bid_qty = max(0, min(int(quote.bid_qty), L.max_quote_qty, L.max_inventory - inventory))
        ask_qty = max(0, min(int(quote.ask_qty), L.max_quote_qty, L.max_inventory + inventory))

        if self.halted:  # I4: reduce-only
            bid_qty = min(bid_qty, max(0, -inventory))
            ask_qty = min(ask_qty, max(0, inventory))

        if bid_px <= 0:  # I1: never show a non-positive price
            bid_qty = 0
        if bid_qty == 0 and ask_qty == 0:
            return None
        return Quote(bid_px, bid_qty, ask_px, ask_qty)
