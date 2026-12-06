import random

import pytest

from mm.ledger import Ledger
from mm.types import Fill, Side


def test_exact_accounting_known_sequence():
    led = Ledger()
    led.apply(Fill(0, Side.BUY, 10_000, 3))   # pay 30_000
    led.apply(Fill(1, Side.SELL, 10_010, 2))  # receive 20_020
    assert led.inventory == 1
    assert led.cash == -30_000 + 20_020
    # round trip of 2 units earned exactly 10 ticks each
    assert led.equity(10_000) == -30_000 + 20_020 + 10_000 == 20


def test_reconcile_after_random_fills():
    rng = random.Random(7)
    led = Ledger()
    for t in range(5_000):
        led.apply(Fill(t, rng.choice([Side.BUY, Side.SELL]), rng.randint(1, 20_000), rng.randint(1, 9)))
    assert led.reconcile()


@pytest.mark.parametrize("qty,px", [(0, 100), (-1, 100), (1, 0), (1, -5)])
def test_rejects_invalid_fills(qty, px):
    with pytest.raises(ValueError):
        Ledger().apply(Fill(0, Side.BUY, px, qty))
