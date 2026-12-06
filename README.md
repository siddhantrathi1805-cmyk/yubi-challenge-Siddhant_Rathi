# Yubi Challenge — Problem 3: Adversarial Market-Making Agent

A market-making agent that quotes two-sided prices profitably while defending
against adverse selection (toxic, informed order flow) under hard risk limits.
Pure Python standard library at runtime; every run is audited for invariants.

## Run (one command)

```bash
make run          # = docker build -t yubi-mm . && docker run --rm yubi-mm
```

This builds the container, runs the full test suite (50 tests, ~1 s), then the
end-to-end benchmark on the sample evaluation data (~5 s). Total well under 3 minutes.

Without Docker (Python ≥ 3.11): `make local`

Options:
```bash
PYTHONPATH=src python -m mm --seeds 20 --steps 5000          # more seeds / longer runs
PYTHONPATH=src python -m mm --prices path/to/prices.csv      # replay any price path (CSV column: price)
PYTHONPATH=src python -m mm --scenarios path/to/scenarios.json   # new out-of-sample scenarios
```
Results are printed and written to `results/benchmark.md` and `results/benchmark.json`.

## Execution flow

```
           stale + noisy mid (t)
 Simulator ─────────────────────► MarketMakerAgent.on_market_data(t, mid)
    ▲                                 │ 1. FairValueEstimator  → fair value, σ (EWMA vol)
    │                                 │ 2. ToxicityMonitor     → markout-based toxicity score
    │                                 │ 3. strategy.build_quote → Avellaneda–Stoikov quote,
    │                                 │                           spread × toxicity multiplier
    │                                 │ 4. RiskManager.check   → hard limits (last gate)
    │          Quote / None  ◄────────┘
    │  true value moves; noise + informed takers hit the quote
    │          Fill(s) ──────────────► agent.on_fill → Ledger + ToxicityMonitor
    └── Auditor re-checks every quote, fill and step (independent of the agent)
```

## Repository layout

| Path | Purpose |
|---|---|
| `src/mm/agent.py` | Agent: wires estimator → strategy → risk gate; `on_market_data` / `on_fill` interface |
| `src/mm/strategy.py` | Avellaneda–Stoikov reservation price & spread, toxicity widening (pure functions) |
| `src/mm/toxicity.py` | Markout-based adverse-selection detector |
| `src/mm/fair_value.py` | Fair value + EWMA volatility |
| `src/mm/risk.py` | Hard limits: inventory cap, size cap, kill switch (reduce-only), bad-data guard |
| `src/mm/ledger.py` | Exact integer cash/inventory accounting |
| `src/mm/simulator.py` | Market with noise traders + informed (toxic) traders, jumps, trends, feed glitches |
| `src/mm/invariants.py` | Independent auditor run on every step |
| `src/mm/baseline.py` | Naive fixed-spread market maker for comparison |
| `src/mm/metrics.py`, `__main__.py` | Metrics (PnL, Sharpe, drawdown, markout, latency) and benchmark CLI |
| `data/` | Sample evaluation data: 7 scenarios + a regime-switching price path |
| `tests/` | Unit, edge-case, fuzz, adversarial and invariant tests |

## Plugging into a tournament / exchange API

The agent only needs two calls: `on_market_data(t, mid) -> Quote | None` and
`on_fill(fill)`. Prices are integer ticks. A tournament adapter converts the
exchange's messages into these calls; no strategy code changes.
