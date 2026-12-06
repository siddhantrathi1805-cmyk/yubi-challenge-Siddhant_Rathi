"""The market-making agent: wires estimator -> strategy -> risk gate.

Interface (kept tiny so it can be adapted to any exchange / tournament API):
    quote = agent.on_market_data(t, mid)   # called once per step
    agent.on_fill(fill)                    # called for every execution
"""
from __future__ import annotations

import math

from .config import AgentConfig
from .fair_value import FairValueEstimator
from .ledger import Ledger
from .risk import RiskManager
from .strategy import build_quote
from .toxicity import ToxicityMonitor
from .types import Fill, Quote


class MarketMakerAgent:
    name = "AS+toxicity"

    def __init__(self, cfg: AgentConfig = AgentConfig()) -> None:
        p = cfg.strategy
        self.p = p
        self.ledger = Ledger()
        self.fv = FairValueEstimator(p.fv_alpha, p.vol_alpha, p.init_sigma)
        self.tox = ToxicityMonitor(p.markout_horizon, p.markout_window)
        self.risk = RiskManager(cfg.limits)
        self.paused_until = -1

    @property
    def inventory(self) -> int:
        return self.ledger.inventory

    def on_market_data(self, t: int, mid: float) -> Quote | None:
        # Bad data never reaches the estimators (would poison fair value).
        if not math.isfinite(mid) or mid <= 0:
            return None
        self.fv.update(mid)
        self.tox.on_mid(t, mid)
        self.risk.update_equity(self.ledger.equity(self.fv.value))

        sigma = self.fv.sigma
        half_scale = max(1.0, sigma)
        toxicity = self.tox.score(half_scale)

        # Circuit breaker: flow is extremely toxic -> stop adding risk briefly.
        if toxicity > self.p.pause_toxicity:
            self.paused_until = t + self.p.pause_steps

        q = build_quote(self.fv.value, self.inventory, sigma, toxicity, self.p)
        if t < self.paused_until:  # reduce-only while paused
            inv = self.inventory
            q = Quote(q.bid_px, min(q.bid_qty, max(0, -inv)),
                      q.ask_px, min(q.ask_qty, max(0, inv)))
        return self.risk.check(q, self.inventory, mid)

    def on_fill(self, fill: Fill) -> None:
        self.ledger.apply(fill)
        self.tox.on_fill(fill)
