"""Performance metrics for one run and aggregated across seeds."""
from __future__ import annotations

import math
import statistics as st

from .simulator import SimResult


def _percentile(xs: list[float], p: float) -> float:
    if not xs:
        return 0.0
    s = sorted(xs)
    i = min(len(s) - 1, max(0, math.ceil(p / 100 * len(s)) - 1))
    return s[i]


def max_drawdown(equity: list[float]) -> float:
    peak, mdd = 0.0, 0.0
    for e in equity:
        peak = max(peak, e)
        mdd = max(mdd, peak - e)
    return mdd


def run_metrics(r: SimResult, tick_size: float, horizon: int = 5) -> dict:
    """Markouts here use the TRUE value (the evaluator's view), not the agent's."""
    eq = r.equity
    steps = len(eq)
    diffs = [b - a for a, b in zip([0.0] + eq[:-1], eq)]
    sd = st.pstdev(diffs) if len(diffs) > 1 else 0.0
    sharpe = (st.fmean(diffs) / sd * math.sqrt(steps)) if sd > 0 else 0.0
    marks = [int(f.side) * (r.true_value[f.t + horizon] - f.px)
             for f in r.fills if f.t + horizon < steps]
    n_inf = sum(r.informed_flags)
    return {
        "pnl": eq[-1] * tick_size,
        "sharpe": sharpe,
        "max_drawdown": max_drawdown(eq) * tick_size,
        "fills": len(r.fills),
        "informed_fill_pct": 100.0 * n_inf / len(r.fills) if r.fills else 0.0,
        "avg_markout_ticks": st.fmean(marks) if marks else 0.0,
        "max_abs_inventory": max((abs(q) for q in r.inventory), default=0),
        "uptime_pct": 100.0 * r.quoted_steps / steps,
        "halted": r.halted,
        "audit_checks": r.audit_checks,
    }


def aggregate(runs: list[SimResult], tick_size: float) -> dict:
    ms = [run_metrics(r, tick_size) for r in runs]
    pnls = [m["pnl"] for m in ms]
    lat_us = [ns / 1000 for r in runs for ns in r.latencies_ns]
    return {
        "runs": len(ms),
        "mean_pnl": st.fmean(pnls),
        "std_pnl": st.pstdev(pnls),
        "win_rate_pct": 100.0 * sum(p > 0 for p in pnls) / len(pnls),
        "mean_sharpe": st.fmean(m["sharpe"] for m in ms),
        "mean_max_drawdown": st.fmean(m["max_drawdown"] for m in ms),
        "mean_markout_ticks": st.fmean(m["avg_markout_ticks"] for m in ms),
        "mean_informed_fill_pct": st.fmean(m["informed_fill_pct"] for m in ms),
        "mean_fills": st.fmean(m["fills"] for m in ms),
        "max_abs_inventory": max(m["max_abs_inventory"] for m in ms),
        "halted_runs": sum(m["halted"] for m in ms),
        "audit_checks": sum(m["audit_checks"] for m in ms),
        "latency_p50_us": _percentile(lat_us, 50),
        "latency_p99_us": _percentile(lat_us, 99),
    }
