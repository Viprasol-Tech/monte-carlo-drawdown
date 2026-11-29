"""Monte Carlo resampling of a trade list.

Part of monte-carlo-drawdown by Viprasol Tech Private Limited (https://viprasol.com).
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Literal

Mode = Literal["additive", "compound"]
Method = Literal["bootstrap", "shuffle"]

MODES: tuple[Mode, ...] = ("additive", "compound")
METHODS: tuple[Method, ...] = ("bootstrap", "shuffle")


@dataclass(frozen=True)
class PathStats:
    """Summary of one equity path."""

    final_equity: float
    max_drawdown: float  # fraction of the running peak, 0.0 to 1.0
    longest_losing_streak: int


@dataclass(frozen=True)
class SimulationResult:
    """Outcome of :func:`simulate`. The three distributions are sorted ascending."""

    n_trades: int
    horizon: int
    n_sims: int
    mode: Mode
    method: Method
    start_equity: float
    ruin_drawdown: float
    observed: PathStats
    max_drawdowns: tuple[float, ...]
    final_equities: tuple[float, ...]
    losing_streaks: tuple[int, ...]

    @property
    def risk_of_ruin(self) -> float:
        """Share of paths whose max drawdown reached ``ruin_drawdown``."""
        return _share(self.max_drawdowns, lambda d: d >= self.ruin_drawdown)

    @property
    def prob_loss(self) -> float:
        """Share of paths that ended below the starting equity."""
        return _share(self.final_equities, lambda e: e < self.start_equity)

    @property
    def observed_drawdown_luck(self) -> float:
        """Share of paths with a deeper drawdown than the original trade order."""
        return _share(self.max_drawdowns, lambda d: d > self.observed.max_drawdown)

    def drawdown_percentile(self, q: float) -> float:
        return percentile(self.max_drawdowns, q)

    def final_equity_percentile(self, q: float) -> float:
        return percentile(self.final_equities, q)

    def losing_streak_percentile(self, q: float) -> float:
        return percentile(self.losing_streaks, q)


def _share(values: Sequence[float], predicate: Callable[[float], bool]) -> float:
    return sum(1 for v in values if predicate(v)) / len(values)


def percentile(sorted_values: Sequence[float], q: float) -> float:
    """Linear-interpolated percentile (``q`` in 0..100) of an ascending sequence."""
    if not sorted_values:
        raise ValueError("percentile of an empty sequence")
    if not 0.0 <= q <= 100.0:
        raise ValueError("q must be between 0 and 100")
    pos = q / 100.0 * (len(sorted_values) - 1)
    lo = math.floor(pos)
    hi = min(lo + 1, len(sorted_values) - 1)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


def path_stats(pnls: Sequence[float], start_equity: float, mode: Mode = "additive") -> PathStats:
    """Walk one trade sequence and measure it.

    ``additive``: each value is profit/loss in account currency (fixed position size).
    ``compound``: each value is a fractional return (0.02 = +2%) applied to current equity.
    A path that reaches zero equity is bust: drawdown 1.0, final equity 0.0.
    """
    equity = peak = start_equity
    max_dd = 0.0
    streak = longest = 0
    for p in pnls:
        equity = equity + p if mode == "additive" else equity * (1.0 + p)
        if p < 0:
            streak += 1
            longest = max(longest, streak)
        else:
            streak = 0
        if equity <= 0.0:
            return PathStats(0.0, 1.0, longest)
        if equity > peak:
            peak = equity
        else:
            max_dd = max(max_dd, (peak - equity) / peak)
    return PathStats(equity, max_dd, longest)


def simulate(
    pnls: Sequence[float],
    *,
    start_equity: float = 10_000.0,
    n_sims: int = 5_000,
    mode: Mode = "additive",
    method: Method = "bootstrap",
    ruin_drawdown: float = 0.5,
    horizon: int | None = None,
    seed: int | None = None,
) -> SimulationResult:
    """Resample ``pnls`` ``n_sims`` times and collect drawdown, equity and streak stats.

    ``bootstrap`` draws trades with replacement (the future may repeat your worst trade).
    ``shuffle`` reorders the same trades (same total, different path).
    ``horizon`` is the number of trades per simulated path; bootstrap only.
    """
    trades = [float(p) for p in pnls]
    if not trades:
        raise ValueError("need at least one trade")
    if not all(math.isfinite(p) for p in trades):
        raise ValueError("trades must be finite numbers")
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    if method not in METHODS:
        raise ValueError(f"method must be one of {METHODS}")
    if not (math.isfinite(start_equity) and start_equity > 0):
        raise ValueError("start_equity must be positive")
    if n_sims < 1:
        raise ValueError("n_sims must be at least 1")
    if not 0.0 < ruin_drawdown <= 1.0:
        raise ValueError("ruin_drawdown must be in (0, 1]")
    if horizon is None:
        horizon = len(trades)
    elif method == "shuffle" and horizon != len(trades):
        raise ValueError("horizon only applies to the bootstrap method")
    elif horizon < 1:
        raise ValueError("horizon must be at least 1")

    rng = random.Random(seed)
    paths: list[PathStats] = []
    for _ in range(n_sims):
        if method == "bootstrap":
            sample = rng.choices(trades, k=horizon)
        else:
            sample = rng.sample(trades, k=len(trades))
        paths.append(path_stats(sample, start_equity, mode))

    return SimulationResult(
        n_trades=len(trades),
        horizon=horizon,
        n_sims=n_sims,
        mode=mode,
        method=method,
        start_equity=start_equity,
        ruin_drawdown=ruin_drawdown,
        observed=path_stats(trades, start_equity, mode),
        max_drawdowns=tuple(sorted(p.max_drawdown for p in paths)),
        final_equities=tuple(sorted(p.final_equity for p in paths)),
        losing_streaks=tuple(sorted(p.longest_losing_streak for p in paths)),
    )
