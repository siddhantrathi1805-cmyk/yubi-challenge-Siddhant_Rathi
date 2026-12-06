import random

from mm.config import StrategyParams
from mm.strategy import as_half_spread, build_quote, toxicity_multiplier

P = StrategyParams()


def test_flat_inventory_quotes_are_centred():
    q = build_quote(10_000.0, 0, 3.0, 0.0, P)
    assert abs((10_000 - q.bid_px) - (q.ask_px - 10_000)) <= 1


def test_long_inventory_lowers_quotes_short_raises():
    flat = build_quote(10_000.0, 0, 3.0, 0.0, P)
    long_ = build_quote(10_000.0, 10, 3.0, 0.0, P)
    short = build_quote(10_000.0, -10, 3.0, 0.0, P)
    assert long_.bid_px < flat.bid_px and long_.ask_px < flat.ask_px
    assert short.bid_px > flat.bid_px and short.ask_px > flat.ask_px


def test_never_quotes_through_fair_value():
    rng = random.Random(1)
    for _ in range(5_000):
        fair = rng.uniform(50, 50_000)
        q = build_quote(fair, rng.randint(-1_000, 1_000), rng.uniform(0.1, 80),
                        rng.uniform(0, 10), P)
        assert q.bid_px <= fair <= q.ask_px
        assert q.bid_px < q.ask_px


def test_spread_widens_with_volatility():
    assert as_half_spread(10.0, P) > as_half_spread(2.0, P)


def test_spread_widens_with_toxicity_and_is_capped():
    assert toxicity_multiplier(0.0, P) == 1.0
    assert toxicity_multiplier(0.5, P) > 1.0
    assert toxicity_multiplier(1e9, P) == P.max_tox_multiplier
    calm = build_quote(10_000.0, 0, 3.0, 0.0, P)
    toxic = build_quote(10_000.0, 0, 3.0, 1.0, P)
    assert toxic.ask_px - toxic.bid_px > calm.ask_px - calm.bid_px
