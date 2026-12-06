"""Position & cash book-keeping with exact integer arithmetic."""
from __future__ import annotations

from .types import Fill


class Ledger:
    def __init__(self) -> None:
        self.cash: int = 0        # in ticks * units
        self.inventory: int = 0   # signed units (+ long, - short)
        self.fills: list[Fill] = []

    def apply(self, fill: Fill) -> None:
        if fill.qty <= 0:
            raise ValueError(f"fill qty must be positive, got {fill.qty}")
        if fill.px <= 0:
            raise ValueError(f"fill price must be positive, got {fill.px}")
        self.inventory += int(fill.side) * fill.qty
        self.cash -= int(fill.side) * fill.qty * fill.px
        self.fills.append(fill)

    def equity(self, mark: float) -> float:
        """Mark-to-market value of the book at price `mark` (ticks)."""
        return self.cash + self.inventory * mark

    def reconcile(self) -> bool:
        """Invariant: running totals == totals recomputed from the trade log."""
        inv = sum(int(f.side) * f.qty for f in self.fills)
        cash = -sum(int(f.side) * f.qty * f.px for f in self.fills)
        return inv == self.inventory and cash == self.cash
