"""Independent auditor. The simulator calls it on EVERY step, so each
benchmark run is also a live proof that the invariants hold. It does not
trust the agent's own risk layer: it re-checks everything from outside."""
from __future__ import annotations

from .config import RiskLimits
from .ledger import Ledger
from .types import Fill, Quote


class InvariantViolation(AssertionError):
    pass


class Auditor:
    def __init__(self, limits: RiskLimits) -> None:
        self.limits = limits
        self.checks = 0
        self._halted_inv: int | None = None  # |inventory| when kill switch fired

    def _fail(self, msg: str) -> None:
        raise InvariantViolation(msg)

    def check_quote(self, t: int, quote: Quote | None, inventory: int, halted: bool) -> None:
        self.checks += 1
        if quote is None:
            return
        L = self.limits
        if not quote.bid_px < quote.ask_px:
            self._fail(f"t={t}: crossed/locked quote {quote}")
        for qty in (quote.bid_qty, quote.ask_qty):
            if not (isinstance(qty, int) and 0 <= qty <= L.max_quote_qty):
                self._fail(f"t={t}: bad size {qty}")
        if quote.bid_qty > 0 and quote.bid_px <= 0:
            self._fail(f"t={t}: non-positive bid {quote.bid_px}")
        if inventory + quote.bid_qty > L.max_inventory or inventory - quote.ask_qty < -L.max_inventory:
            self._fail(f"t={t}: quote could breach inventory limit (q={inventory}, {quote})")
        if halted and (quote.bid_qty > max(0, -inventory) or quote.ask_qty > max(0, inventory)):
            self._fail(f"t={t}: risk-increasing quote after kill switch {quote}")

    def check_fill(self, t: int, fill: Fill, quote: Quote | None, remaining: int) -> None:
        self.checks += 1
        if quote is None:
            self._fail(f"t={t}: fill without a quote")
        if fill.qty <= 0 or fill.qty > remaining:
            self._fail(f"t={t}: double-fill / overfill {fill} (remaining {remaining})")
        expected_px = quote.bid_px if fill.side > 0 else quote.ask_px
        if fill.px != expected_px:
            self._fail(f"t={t}: fill at {fill.px} but quoted {expected_px}")

    def check_step(self, t: int, agent_ledger: Ledger, exch_ledger: Ledger, halted: bool) -> None:
        self.checks += 1
        q = agent_ledger.inventory
        if abs(q) > self.limits.max_inventory:
            self._fail(f"t={t}: inventory {q} exceeds limit")
        if (q, agent_ledger.cash) != (exch_ledger.inventory, exch_ledger.cash):
            self._fail(f"t={t}: agent book != exchange book")
        if halted:
            if self._halted_inv is not None and abs(q) > self._halted_inv:
                self._fail(f"t={t}: |inventory| grew after kill switch")
            self._halted_inv = abs(q)
