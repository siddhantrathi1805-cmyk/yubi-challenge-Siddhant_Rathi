import math
import random

import pytest

from mm.config import RiskLimits
from mm.risk import RiskManager
from mm.types import Quote

L = RiskLimits(max_inventory=20, max_quote_qty=10, max_drawdown=1_000, max_half_spread=50)


def test_fuzz_risk_gate_invariants():
    """Throw 20k random (often garbage) quotes at the gate; output must always be safe."""
    rng = random.Random(42)
    for _ in range(20_000):
        rm = RiskManager(L)
        inv = rng.randint(-L.max_inventory, L.max_inventory)
        mid = rng.uniform(0.5, 20_000)
        raw = Quote(rng.randint(-500, 30_000), rng.randint(-50, 500),
                    rng.randint(-500, 30_000), rng.randint(-50, 500))
        q = rm.check(raw, inv, mid)
        if q is None:
            continue
        assert q.bid_px < q.ask_px
        assert 0 <= q.bid_qty <= L.max_quote_qty and 0 <= q.ask_qty <= L.max_quote_qty
        assert inv + q.bid_qty <= L.max_inventory
        assert inv - q.ask_qty >= -L.max_inventory
        assert q.bid_qty == 0 or q.bid_px > 0
        assert q.bid_px >= math.floor(mid - L.max_half_spread) or q.bid_qty == 0
        assert q.ask_px <= math.ceil(mid + L.max_half_spread)


@pytest.mark.parametrize("mid", [float("nan"), float("inf"), -float("inf"), 0.0, -5.0])
def test_invalid_market_data_gives_no_quote(mid):
    assert RiskManager(L).check(Quote(99, 1, 101, 1), 0, mid) is None


def test_kill_switch_is_permanent_and_reduce_only():
    rm = RiskManager(L)
    rm.update_equity(5_000)
    rm.update_equity(3_900)          # drawdown 1_100 > 1_000
    assert rm.halted
    rm.update_equity(50_000)         # recovery does NOT re-arm
    assert rm.halted
    q = rm.check(Quote(99, 10, 101, 10), inventory=4, mid=100)
    assert q.bid_qty == 0 and q.ask_qty == 4   # may only sell down to flat
    assert rm.check(Quote(99, 10, 101, 10), inventory=0, mid=100) is None


def test_crossed_quote_is_repaired():
    q = RiskManager(L).check(Quote(105, 1, 100, 1), 0, 102)
    assert q.bid_px < q.ask_px


def test_inventory_at_limit_blocks_that_side():
    rm = RiskManager(L)
    q = rm.check(Quote(99, 5, 101, 5), L.max_inventory, 100)
    assert q.bid_qty == 0 and q.ask_qty == 5
    q = rm.check(Quote(99, 5, 101, 5), -L.max_inventory, 100)
    assert q.ask_qty == 0 and q.bid_qty == 5
