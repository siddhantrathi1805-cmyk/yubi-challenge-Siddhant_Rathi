from mm.toxicity import ToxicityMonitor
from mm.types import Fill, Side


def test_adverse_markout_raises_toxicity():
    m = ToxicityMonitor(horizon=3)
    m.on_fill(Fill(0, Side.BUY, 10_000, 1))  # we bought...
    m.on_mid(3, 9_990.0)                      # ...and price fell 10 ticks
    assert m.avg_markout == -10
    assert m.score(scale=5.0) == 2.0


def test_favourable_markout_is_not_toxic():
    m = ToxicityMonitor(horizon=3)
    m.on_fill(Fill(0, Side.SELL, 10_010, 1))  # we sold high, price came back
    m.on_mid(3, 10_000.0)
    assert m.avg_markout == 10
    assert m.score(scale=5.0) == 0.0


def test_markout_waits_for_horizon():
    m = ToxicityMonitor(horizon=5)
    m.on_fill(Fill(0, Side.BUY, 10_000, 1))
    m.on_mid(4, 9_000.0)
    assert m.avg_markout == 0.0  # not measured yet
    m.on_mid(5, 9_000.0)
    assert m.avg_markout == -1_000
