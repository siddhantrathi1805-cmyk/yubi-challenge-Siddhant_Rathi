"""Toxic-flow detection.

Signal (computed only from data the agent can really see):

Markout: after each fill, wait `horizon` steps and measure how the mid
moved relative to our fill price, from our side:
     markout = side * (mid_later - fill_px)
Positive = we earned the spread. Negative = we were picked off by someone
who knew more (adverse selection). The rolling average of recent markouts,
in units of volatility, is our toxicity score.
"""
from __future__ import annotations

from collections import deque

from .types import Fill


class ToxicityMonitor:
    def __init__(self, horizon: int = 5, window: int = 40) -> None:
        self.horizon = horizon
        self._pending: deque[Fill] = deque()
        self._markouts: deque[float] = deque(maxlen=window)

    def on_fill(self, fill: Fill) -> None:
        self._pending.append(fill)

    def on_mid(self, t: int, mid: float) -> None:
        while self._pending and self._pending[0].t + self.horizon <= t:
            f = self._pending.popleft()
            self._markouts.append(int(f.side) * (mid - f.px))

    @property
    def avg_markout(self) -> float:
        return sum(self._markouts) / len(self._markouts) if self._markouts else 0.0

    def score(self, scale: float) -> float:
        """Toxicity >= 0: average adverse markout measured in units of `scale`."""
        if scale <= 0:
            return 0.0
        return max(0.0, -self.avg_markout) / scale
