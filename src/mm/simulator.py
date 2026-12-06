"""Discrete-time market simulator with adversarial (informed) traders.

Each step t:
  1. The agent sees a STALE, NOISY mid  (true value of step t-1 + noise).
  2. The hidden true value moves: drift + Gaussian diffusion + rare jumps
     (or comes from a replayed price file).
  3. Takers arrive in random order and trade against our quote:
       * noise traders  - random side; accept our price only if it is within
         an exponentially distributed tolerance of true value, so
         P(fill) ~ exp(-k * distance) exactly as Avellaneda-Stoikov assume.
       * informed traders - know the NEW true value; they trade only when our
         stale quote is mispriced by >= `informed_edge` ticks. This is the
         toxic flow / adverse selection we must survive.
  4. Every fill is applied to an exchange-side ledger and sent to the agent.
     The Auditor checks invariants on every quote, fill and step.
"""
from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass, field

from .config import RiskLimits
from .invariants import Auditor
from .ledger import Ledger
from .types import Fill, Side


@dataclass(frozen=True)
class Scenario:
    name: str = "calm"
    steps: int = 3000
    start_price: float = 10_000.0   # ticks (= 100.00)
    sigma: float = 3.0              # true-value std-dev per step (ticks)
    drift: float = 0.0              # ticks per step (trend)
    jump_prob: float = 0.0
    jump_size: float = 0.0          # ticks, sign random
    obs_noise: float = 1.0          # noise on the mid the agent sees
    noise_arrivals: int = 3
    p_noise: float = 0.5
    noise_tolerance: float = 6.0    # mean extra ticks a noise trader will pay
    noise_max_size: int = 3
    p_informed: float = 0.1
    informed_edge: float = 1.0
    informed_max_size: int = 5
    bad_data_prob: float = 0.0      # probability the feed sends NaN


@dataclass
class SimResult:
    scenario: str
    agent: str
    seed: int
    equity: list[float] = field(default_factory=list)      # ticks, marked at true value
    inventory: list[int] = field(default_factory=list)
    true_value: list[float] = field(default_factory=list)
    fills: list[Fill] = field(default_factory=list)
    informed_flags: list[bool] = field(default_factory=list)
    latencies_ns: list[int] = field(default_factory=list)
    quoted_steps: int = 0
    halted: bool = False
    audit_checks: int = 0


def simulate(agent, sc: Scenario, seed: int, limits: RiskLimits,
             prices: list[float] | None = None) -> SimResult:
    rng = random.Random(seed)
    auditor = Auditor(limits)
    exch = Ledger()
    res = SimResult(sc.name, agent.name, seed)
    steps = len(prices) if prices is not None else sc.steps
    v = prices[0] if prices is not None else sc.start_price
    prev_v = v

    for t in range(steps):
        # 1. agent decides on stale + noisy information
        mid = prev_v + rng.gauss(0.0, sc.obs_noise)
        if rng.random() < sc.bad_data_prob:
            mid = float("nan")
        t0 = time.perf_counter_ns()
        quote = agent.on_market_data(t, mid)
        res.latencies_ns.append(time.perf_counter_ns() - t0)
        halted = getattr(getattr(agent, "risk", None), "halted", False)
        auditor.check_quote(t, quote, agent.inventory, halted)
        if quote is not None:
            res.quoted_steps += 1

        # 2. hidden true value evolves
        if prices is not None:
            v = prices[t]
        else:
            v += sc.drift + rng.gauss(0.0, sc.sigma)
            if rng.random() < sc.jump_prob:
                v += sc.jump_size * (1 if rng.random() < 0.5 else -1)
            v = max(v, 1.0)

        # 3. takers arrive (random order -> quote size is shared fairly)
        takers: list[tuple[bool, int, int]] = []  # (informed, direction, size)
        for _ in range(sc.noise_arrivals):
            if rng.random() < sc.p_noise:
                takers.append((False, rng.choice((1, -1)), rng.randint(1, sc.noise_max_size)))
        if rng.random() < sc.p_informed:
            takers.append((True, 0, sc.informed_max_size))
        rng.shuffle(takers)

        rem_bid = quote.bid_qty if quote else 0
        rem_ask = quote.ask_qty if quote else 0
        for informed, direction, size in takers:
            if quote is None:
                break
            if informed:  # trade only if our quote is mispriced vs true value
                if v - quote.ask_px >= sc.informed_edge:
                    direction = 1
                elif quote.bid_px - v >= sc.informed_edge:
                    direction = -1
                else:
                    continue
            else:
                tol = rng.expovariate(1.0 / sc.noise_tolerance)
                if direction == 1 and quote.ask_px > v + tol:
                    continue
                if direction == -1 and quote.bid_px < v - tol:
                    continue

            if direction == 1:          # taker buys -> we SELL at ask
                qty = min(size, rem_ask)
                fill = Fill(t, Side.SELL, quote.ask_px, qty)
                remaining = rem_ask
                rem_ask -= qty
            else:                       # taker sells -> we BUY at bid
                qty = min(size, rem_bid)
                fill = Fill(t, Side.BUY, quote.bid_px, qty)
                remaining = rem_bid
                rem_bid -= qty
            if qty <= 0:
                continue
            auditor.check_fill(t, fill, quote, remaining)
            exch.apply(fill)
            agent.on_fill(fill)
            res.fills.append(fill)
            res.informed_flags.append(informed)

        # 4. bookkeeping + per-step audit
        auditor.check_step(t, agent.ledger, exch, halted)
        res.equity.append(exch.equity(v))
        res.inventory.append(exch.inventory)
        res.true_value.append(v)
        prev_v = v

    res.halted = getattr(getattr(agent, "risk", None), "halted", False)
    res.audit_checks = auditor.checks
    if not math.isfinite(res.equity[-1]):
        raise RuntimeError("non-finite equity")
    return res
