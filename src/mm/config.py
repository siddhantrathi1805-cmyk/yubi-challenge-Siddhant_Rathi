"""All tunable parameters in one place (no magic numbers in the logic)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RiskLimits:
    max_inventory: int = 40          # hard cap on |position| in units
    max_quote_qty: int = 10          # hard cap on size per side
    max_drawdown: float = 60_000.0   # kill switch: equity drop from peak (ticks*units) = 600.00
    max_half_spread: float = 200.0   # never quote absurdly wide (ticks)


@dataclass(frozen=True)
class StrategyParams:
    # Avellaneda-Stoikov
    gamma: float = 0.05     # risk aversion: higher -> stronger inventory skew
    k: float = 0.10         # order-arrival decay: fill prob ~ exp(-k * distance)
    tau: float = 2.0        # risk horizon in steps
    min_half_spread: float = 1.0
    base_qty: int = 5
    # fair value
    fv_alpha: float = 1.0           # 1.0 = use latest mid (smoothing lagged in trends)
    vol_alpha: float = 0.05
    init_sigma: float = 5.0
    # toxicity defence
    markout_horizon: int = 5
    markout_window: int = 40
    tox_weight: float = 1.5         # spread multiplier = 1 + tox_weight * toxicity
    max_tox_multiplier: float = 4.0
    pause_toxicity: float = 2.0     # above this toxicity, stop quoting for a while
    pause_steps: int = 5


@dataclass(frozen=True)
class AgentConfig:
    strategy: StrategyParams = StrategyParams()
    limits: RiskLimits = RiskLimits()
