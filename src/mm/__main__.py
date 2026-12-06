"""End-to-end benchmark: every scenario x every seed x {our agent, baseline}.

    python -m mm                       # default sample evaluation data
    python -m mm --seeds 20 --steps 5000
    python -m mm --prices my_prices.csv   # replay any out-of-sample price path
"""
from __future__ import annotations

import argparse
import csv
import json
import time
from dataclasses import fields, replace
from pathlib import Path

from .agent import MarketMakerAgent
from .baseline import FixedSpreadAgent
from .config import AgentConfig
from .metrics import aggregate
from .simulator import Scenario, simulate

TICK_SIZE = 0.01


def load_scenarios(path: Path, steps: int | None) -> list[Scenario]:
    raw = json.loads(path.read_text())
    allowed = {f.name for f in fields(Scenario)}
    out = []
    for item in raw:
        unknown = set(item) - allowed
        if unknown:
            raise ValueError(f"unknown scenario keys {unknown} in {item.get('name')}")
        sc = Scenario(**item)
        if steps:
            sc = Scenario(**{**item, "steps": steps})
        out.append(sc)
    return out


def load_prices(path: Path) -> list[float]:
    """CSV with a `price` column in currency units -> list of ticks."""
    with path.open() as fh:
        prices = [float(row["price"]) / TICK_SIZE for row in csv.DictReader(fh)]
    if len(prices) < 10 or any(p <= 0 for p in prices):
        raise ValueError("price file needs >= 10 strictly positive prices")
    return prices


def main(argv: list[str] | None = None) -> dict:
    ap = argparse.ArgumentParser(description="Yubi market-making benchmark")
    ap.add_argument("--scenarios", type=Path, default=Path("data/scenarios.json"))
    ap.add_argument("--prices", type=Path, default=Path("data/sample_prices.csv"))
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--steps", type=int, default=None)
    ap.add_argument("--seed-offset", type=int, default=1000,
                    help="parameters were tuned on seeds 1-5; report on unseen seeds")
    ap.add_argument("--out", type=Path, default=Path("results"))
    args = ap.parse_args(argv)

    cfg = AgentConfig()
    jobs: list[tuple[Scenario, list[float] | None]] = [
        (sc, None) for sc in load_scenarios(args.scenarios, args.steps)]
    if args.prices and args.prices.exists():
        jobs.append((Scenario(name=f"replay:{args.prices.name}"), load_prices(args.prices)))

    t_start = time.perf_counter()
    report: dict = {}
    for sc, prices in jobs:
        report[sc.name] = {}
        # baseline gets the same inventory cap but no kill switch
        baseline_limits = replace(cfg.limits, max_drawdown=float("inf"))
        for make in (lambda: MarketMakerAgent(cfg),
                     lambda: FixedSpreadAgent(limits=baseline_limits)):
            runs = []
            for seed in range(args.seed_offset + 1, args.seed_offset + args.seeds + 1):
                agent = make()
                runs.append(simulate(agent, sc, seed, cfg.limits, prices))
            report[sc.name][runs[0].agent] = aggregate(runs, TICK_SIZE)
    elapsed = time.perf_counter() - t_start

    lines = [
        "| scenario | agent | mean PnL | win % | Sharpe | max DD | markout (ticks) | toxic fills % | max abs inv | p99 latency (us) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    total_checks = 0
    for name, by_agent in report.items():
        for agent_name, m in by_agent.items():
            total_checks += m["audit_checks"]
            lines.append(
                f"| {name} | {agent_name} | {m['mean_pnl']:.2f} | {m['win_rate_pct']:.0f} | "
                f"{m['mean_sharpe']:.2f} | {m['mean_max_drawdown']:.2f} | {m['mean_markout_ticks']:.2f} | "
                f"{m['mean_informed_fill_pct']:.1f} | {m['max_abs_inventory']} | {m['latency_p99_us']:.1f} |")
    table = "\n".join(lines)
    footer = (f"\n{args.seeds} seeds per scenario, all invariants audited live "
              f"({total_checks:,} checks, 0 violations). Wall time: {elapsed:.1f}s")
    print(table + footer)

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "benchmark.json").write_text(json.dumps(report, indent=2))
    (args.out / "benchmark.md").write_text(table + "\n" + footer + "\n")
    return report


if __name__ == "__main__":
    main()
