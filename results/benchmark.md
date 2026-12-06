| scenario | agent | mean PnL | win % | Sharpe | max DD | markout (ticks) | toxic fills % | max abs inv | p99 latency (us) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| calm | AS+toxicity | 170.47 | 100 | 25.64 | 1.12 | 7.41 | 0.0 | 15 | 17.1 |
| calm | fixed-spread | 170.40 | 100 | 6.37 | 14.16 | 4.75 | 0.0 | 40 | 7.4 |
| volatile | AS+toxicity | -4.79 | 20 | -0.55 | 13.06 | 0.49 | 5.9 | 9 | 16.2 |
| volatile | fixed-spread | -35.88 | 40 | -0.29 | 137.81 | 0.03 | 5.4 | 40 | 8.0 |
| toxic_flow | AS+toxicity | 149.76 | 100 | 22.82 | 1.13 | 6.26 | 1.9 | 11 | 19.6 |
| toxic_flow | fixed-spread | 142.02 | 100 | 3.97 | 23.52 | 3.88 | 2.8 | 40 | 8.2 |
| flash_jumps | AS+toxicity | -26.90 | 0 | -1.57 | 38.66 | -4.33 | 8.6 | 9 | 18.6 |
| flash_jumps | fixed-spread | -17.02 | 40 | -0.06 | 200.93 | 2.04 | 2.3 | 40 | 8.4 |
| trend_down | AS+toxicity | 138.65 | 100 | 20.50 | 1.62 | 6.22 | 0.9 | 12 | 16.5 |
| trend_down | fixed-spread | -546.98 | 0 | -10.35 | 563.53 | 3.85 | 1.2 | 40 | 5.4 |
| feed_glitch | AS+toxicity | 144.63 | 100 | 22.13 | 1.06 | 6.16 | 0.5 | 11 | 17.1 |
| feed_glitch | fixed-spread | 139.77 | 100 | 4.01 | 28.55 | 4.02 | 0.6 | 40 | 5.7 |
| thin_market | AS+toxicity | 24.15 | 100 | 5.41 | 2.14 | 6.10 | 4.4 | 10 | 15.4 |
| thin_market | fixed-spread | 21.40 | 90 | 0.62 | 35.26 | 3.49 | 7.2 | 40 | 5.2 |
| replay:sample_prices.csv | AS+toxicity | 106.05 | 100 | 8.45 | 7.66 | 3.45 | 3.2 | 14 | 15.9 |
| replay:sample_prices.csv | fixed-spread | 35.13 | 40 | 0.34 | 155.31 | 2.36 | 3.0 | 40 | 5.3 |

10 seeds per scenario, all invariants audited live (1,231,915 checks, 0 violations). Wall time: 10.8s
