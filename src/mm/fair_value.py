"""Fair value and volatility estimation from the observed mid price."""
from __future__ import annotations

import math


class FairValueEstimator:
    """EWMA of the mid price plus EWMA volatility of mid-to-mid changes.

    alpha      -> how fast fair value follows the mid (higher = faster)
    vol_alpha  -> how fast the volatility estimate adapts
    """

    def __init__(self, alpha: float = 0.5, vol_alpha: float = 0.05,
                 init_sigma: float = 5.0) -> None:
        self.alpha = alpha
        self.vol_alpha = vol_alpha
        self.value: float | None = None
        self.var: float = init_sigma ** 2
        self._last_mid: float | None = None

    def update(self, mid: float) -> None:
        if self._last_mid is not None:
            change = mid - self._last_mid
            self.var = (1 - self.vol_alpha) * self.var + self.vol_alpha * change * change
        self._last_mid = mid
        self.value = mid if self.value is None else (1 - self.alpha) * self.value + self.alpha * mid

    @property
    def sigma(self) -> float:
        """Estimated std-dev of the mid change per step, in ticks."""
        return math.sqrt(self.var)
