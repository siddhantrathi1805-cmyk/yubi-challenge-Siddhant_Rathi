# Problem 3 – Adversarial Market-Making Agent

**Candidate Name:** Siddhant Rathi
**Institution & Roll Identifier:** VIT-AP University, Amaravati, Andhra Pradesh | 23BCE8600
**GitHub Repository Link:** https://github.com/siddhantrathi1805-cmyk/yubi-challenge-Siddhant_Rathi
**Target Commit Hash:** See commit SHA submitted to campus coordinator

## 1. Problem Definition
A market maker quotes a bid and an ask and earns the spread. It loses through **adverse selection** (informed traders hit stale quotes before the price moves) and **inventory risk** (one-sided fills leave an exposed position). The goal is to stay profitable, detect toxic flow, and never breach risk limits.

## 2. Solution Approach with Use Case
1. Each step the agent receives a stale, noisy mid.
2. It estimates fair value and volatility σ.
3. It computes **markouts** of recent fills (did the price move against us?) to get a toxicity score.
4. It quotes with **Avellaneda–Stoikov**: skew against inventory, widen with σ, widen further with toxicity, and pause new risk if toxicity is extreme.
5. A **risk gate** enforces hard limits before anything is sent.

**Trade-offs:** a closed-form model instead of ML (explainable, nothing to overfit); integer-tick prices (exact accounting); a separate, simple risk layer that does not trust the strategy.

## 3. User Interface Design
CLI: `make run` prints a benchmark table and writes `results/benchmark.{md,json}`. Scenarios (JSON) and price paths (CSV) can be swapped without code changes.

## 4. System Architecture & Technical Approach
- Reservation price `r = s − q·γ·σ²·τ`; spread `γσ²τ + (2/γ)·ln(1+γ/k)`, multiplied by `min(4, 1 + 1.5·toxicity)`. The skew is capped at one half-spread, so we never quote through fair value.
- Toxicity = max(0, −mean markout of the last 40 fills)/σ, where markout = side × (mid₍t+5₎ − fill price).
- σ is an EWMA of squared mid changes and markouts sit in a bounded deque, so each decision is O(1).
- Simulator: true value = drift + Gaussian + jumps (or a replayed CSV). Noise traders accept prices within an exponential tolerance, matching A-S fill intensity exp(−kδ). Informed traders know the new value and hit only mispriced quotes.

## 5. Invariants, Concurrency & Edge Conditions
Enforced in `risk.py` and re-checked **every step** by an independent `Auditor`:
- bid < ask; prices > 0; sizes are integers in [0, 10]
- |inventory| ≤ 40 however many fills arrive
- drawdown > 600 ⇒ permanently reduce-only
- fills ≤ quoted size, at quoted price (no double-fill); agent book = exchange book; ledger reconciles exactly
- NaN/inf/≤0 data ⇒ no quote

The 50 tests include 20k garbage-quote fuzzing, plus stress runs: pure toxic flow, σ=60, 3000-tick crashes, one-way trends, a 60% NaN feed and zero liquidity. Deliberately broken agents prove the auditor works. Single-threaded, sequential processing: no races.

## 6. Empirical Benchmarks
Python 3.12–3.13, single core, 3000 steps, 10 **held-out** seeds (tuned on seeds 1–5, reported on 1001–1010). PnL is in currency units (tick = 0.01). Sharpe = mean/std of per-step PnL × √steps (episode, not annualised). Full results: `results/benchmark.md`.

| Scenario | Ours PnL / MaxDD | Fixed-spread PnL / MaxDD |
|---|---:|---:|
| toxic_flow | 149.8 / 1.1 | 142.0 / 23.5 |
| trend_down | 138.7 / 1.6 | −547.0 / 563.5 |
| replay CSV | 106.1 / 7.7 | 35.1 / 155.3 |
| volatile | −4.8 / 13.1 | −35.9 / 137.8 |
| flash_jumps | −26.9 / 38.7 | −17.0 / 200.9 |

Drawdown is 5–300× lower everywhere, and inventory peaks at ≤15 versus the baseline's 40. **Limitation:** with a one-step-stale feed, jumps get picked off before any detector can react; losses there are bounded, not avoided. Decision latency p99 ≈ 11–20 µs; 1.23M invariant checks, 0 violations.

## 7. Trade-Off Analysis & Scalability Limits
- The closed-form model is interpretable and fast, but `k` and `γ` are fixed, not learned online.
- **At 10× scale:** the single-threaded Python loop becomes the bottleneck, so shard instruments across processes and move the pure `build_quote` hot path to Rust/Cython. Seeds run serially, so parallelise them with `multiprocessing`. Replace in-memory O(steps) histories with streaming metrics. Feed a live venue through an async adapter using the same two-method interface.

## 8. AI Assistance Audit Log
Tools: Claude (Anthropic) for code and tests; all logic reviewed and tested.
- **Bug:** after a jump, σ spiked and the skew `q·γσ²τ` pushed the ask far *below* fair value; the risk clamp then sold ~200 ticks under value. Diagnosed from strongly negative markouts in `flash_jumps`. Fixed by capping the skew at one half-spread, plus a 5,000-case `bid ≤ fair ≤ ask` test.
- **Wrong assumption:** the kill-switch test assumed pure toxic flow causes losses. In fact the agent widened its spread, got no fills, and never halted. Switched to a flash-crash scenario.
- **Rejected feature:** an order-flow-imbalance signal lowered PnL in ablation (noise flow dominates), so it was removed.
