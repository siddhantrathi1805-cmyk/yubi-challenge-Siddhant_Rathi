"""End-to-end invariant + adversarial tests. Every simulate() call is audited
on every step by mm.invariants.Auditor, so simply completing a run without
InvariantViolation proves the invariants held throughout."""
from dataclasses import replace

import pytest

from mm.agent import MarketMakerAgent
from mm.baseline import FixedSpreadAgent
from mm.config import AgentConfig, RiskLimits
from mm.invariants import InvariantViolation
from mm.metrics import max_drawdown
from mm.simulator import Scenario, simulate
from mm.types import Quote

CFG = AgentConfig()
STRESS = {
    "pure_toxic": Scenario(name="pure_toxic", steps=1500, p_noise=0.0, p_informed=1.0, informed_max_size=10),
    "huge_vol": Scenario(name="huge_vol", steps=1500, sigma=60.0, p_informed=0.5),
    "flash_crash": Scenario(name="flash_crash", steps=1500, jump_prob=0.02, jump_size=3_000.0, p_informed=0.5),
    "one_way_trend": Scenario(name="one_way_trend", steps=1500, drift=-5.0, p_informed=0.5),
    "feed_mostly_nan": Scenario(name="feed_mostly_nan", steps=1500, bad_data_prob=0.6),
    "no_liquidity": Scenario(name="no_liquidity", steps=500, p_noise=0.0, p_informed=0.0),
}


@pytest.mark.parametrize("name", list(STRESS))
@pytest.mark.parametrize("seed", [11, 12, 13])
def test_invariants_hold_under_stress(name, seed):
    agent = MarketMakerAgent(CFG)
    res = simulate(agent, STRESS[name], seed, CFG.limits)
    assert max(abs(q) for q in res.inventory) <= CFG.limits.max_inventory
    assert agent.ledger.reconcile()
    assert all(v > 0 for v in res.true_value)


def test_no_liquidity_means_no_fills_and_zero_pnl():
    agent = MarketMakerAgent(CFG)
    res = simulate(agent, STRESS["no_liquidity"], 1, CFG.limits)
    assert res.fills == [] and res.equity[-1] == 0


def test_kill_switch_fires_and_inventory_never_grows_after():
    cfg = replace(CFG, limits=replace(CFG.limits, max_drawdown=500.0))
    agent = MarketMakerAgent(cfg)
    res = simulate(agent, STRESS["flash_crash"], 3, cfg.limits)  # auditor checks reduce-only
    assert res.halted


def test_deterministic_replay():
    sc = Scenario(steps=800, p_informed=0.3)
    a = simulate(MarketMakerAgent(CFG), sc, 99, CFG.limits)
    b = simulate(MarketMakerAgent(CFG), sc, 99, CFG.limits)
    assert a.equity == b.equity and a.fills == b.fills


def test_replayed_price_path_runs():
    prices = [10_000.0 + (i % 50) * 3 - (i // 200) * 40 for i in range(1_000)]
    res = simulate(MarketMakerAgent(CFG), Scenario(name="replay"), 5, CFG.limits, prices)
    assert len(res.equity) == len(prices)


def test_toxicity_defence_beats_naive_quoting_on_drawdown():
    """Held-out seeds: our agent's drawdown under toxic flow must be far smaller."""
    sc = Scenario(steps=2000, sigma=3.0, p_informed=0.45, informed_max_size=8)
    base_limits = replace(CFG.limits, max_drawdown=float("inf"))
    for seed in range(500, 505):
        ours = simulate(MarketMakerAgent(CFG), sc, seed, CFG.limits)
        naive = simulate(FixedSpreadAgent(limits=base_limits), sc, seed, base_limits)
        assert max_drawdown(ours.equity) < max_drawdown(naive.equity)


class _BrokenAgent:
    """Deliberately violates invariants: proves the auditor is not a no-op."""
    name = "broken"

    def __init__(self, quote):
        from mm.ledger import Ledger
        self.ledger, self._quote = Ledger(), quote

    @property
    def inventory(self):
        return self.ledger.inventory

    def on_market_data(self, t, mid):
        return self._quote

    def on_fill(self, fill):
        self.ledger.apply(fill)


@pytest.mark.parametrize("bad_quote", [
    Quote(10_010, 1, 10_000, 1),   # crossed
    Quote(9_990, 999, 10_010, 1),  # oversize
    Quote(-5, 1, 10_010, 1),       # negative price
])
def test_auditor_catches_broken_agent(bad_quote):
    with pytest.raises(InvariantViolation):
        simulate(_BrokenAgent(bad_quote), Scenario(steps=50), 1, RiskLimits())
