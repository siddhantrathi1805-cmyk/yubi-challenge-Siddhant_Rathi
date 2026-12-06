"""Quoting logic: Avellaneda-Stoikov + toxicity-aware spread widening.

Avellaneda & Stoikov (2008):
    reservation price  r = s - q * gamma * sigma^2 * tau
    optimal spread     d = gamma * sigma^2 * tau + (2 / gamma) * ln(1 + gamma / k)

s = fair value, q = inventory, sigma = volatility per step, tau = horizon.
Intuition:
  * long inventory (q > 0) -> r moves DOWN -> we sell more easily, buy less
  * higher volatility      -> wider spread (more risk per trade)
On top of A-S we multiply the spread by a toxicity factor: when recent fills
lose money (negative markouts), we quote wider to stop being picked off.
"""
from __future__ import annotations

import math

from .config import StrategyParams
from .types import Quote


def reservation_price(fair: float, inventory: int, sigma: float,
                      p: StrategyParams) -> float:
    return fair - inventory * p.gamma * sigma * sigma * p.tau


def as_half_spread(sigma: float, p: StrategyParams) -> float:
    total = p.gamma * sigma * sigma * p.tau + (2.0 / p.gamma) * math.log(1.0 + p.gamma / p.k)
    return max(p.min_half_spread, total / 2.0)


def toxicity_multiplier(toxicity: float, p: StrategyParams) -> float:
    return min(p.max_tox_multiplier, 1.0 + p.tox_weight * toxicity)


def build_quote(fair: float, inventory: int, sigma: float, toxicity: float,
                p: StrategyParams) -> Quote:
    """Pure function: same inputs -> same quote (easy to test & reason about)."""
    half = as_half_spread(sigma, p) * toxicity_multiplier(toxicity, p)
    r = reservation_price(fair, inventory, sigma, p)
    # Cap the inventory skew at one half-spread: the inventory-reducing side
    # may move to fair value but never THROUGH it (we never sell below / buy
    # above our own fair value just to dump inventory).
    r = min(max(r, fair - half), fair + half)
    bid = math.floor(r - half)
    ask = math.ceil(r + half)
    if ask <= bid:            # can only happen with degenerate params
        ask = bid + 1
    return Quote(bid_px=bid, bid_qty=p.base_qty, ask_px=ask, ask_qty=p.base_qty)
