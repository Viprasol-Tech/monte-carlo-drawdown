"""``mcdd`` command line interface.

Part of monte-carlo-drawdown by Viprasol Tech Private Limited (https://viprasol.com).
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections.abc import Sequence
from pathlib import Path

from mc_drawdown import __version__
from mc_drawdown.sim import METHODS, MODES, SimulationResult, simulate

EXIT_BAD_INPUT = 2
DEMO_TRADES = 200
DEMO_WIN_RATE = 0.45
DEMO_WIN = 200.0
DEMO_LOSS = -100.0
DEMO_SEED = 7


def read_trades(path: Path, column: str) -> list[float]:
    """Read one numeric column from a CSV with a header row. Blank cells are skipped."""
    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        fields = reader.fieldnames or []
        if column not in fields:
            raise ValueError(f"column {column!r} not found; available: {', '.join(fields)}")
        trades: list[float] = []
        for line, row in enumerate(reader, start=2):
            cell = (row[column] or "").strip()
            if not cell:
                continue
            try:
                trades.append(float(cell))
            except ValueError:
                raise ValueError(f"line {line}: {cell!r} is not a number") from None
    return trades


def demo_trades() -> list[float]:
    """A fixed synthetic system: 45% winners at +2R, losers at -1R, R = 100."""
    rng = random.Random(DEMO_SEED)
    return [DEMO_WIN if rng.random() < DEMO_WIN_RATE else DEMO_LOSS for _ in range(DEMO_TRADES)]


def to_dict(r: SimulationResult) -> dict[str, object]:
    return {
        "n_trades": r.n_trades,
        "horizon": r.horizon,
        "n_sims": r.n_sims,
        "mode": r.mode,
        "method": r.method,
        "start_equity": r.start_equity,
        "ruin_drawdown": r.ruin_drawdown,
        "observed": {
            "final_equity": r.observed.final_equity,
            "max_drawdown": r.observed.max_drawdown,
            "longest_losing_streak": r.observed.longest_losing_streak,
        },
        "max_drawdown": {f"p{q}": r.drawdown_percentile(q) for q in (50, 75, 90, 95, 99)},
        "final_equity": {f"p{q}": r.final_equity_percentile(q) for q in (5, 25, 50, 75, 95)},
        "losing_streak": {f"p{q}": r.losing_streak_percentile(q) for q in (50, 95)},
        "observed_drawdown_luck": r.observed_drawdown_luck,
        "prob_loss": r.prob_loss,
        "risk_of_ruin": r.risk_of_ruin,
    }


def format_report(r: SimulationResult) -> str:
    dd, eq, ls = r.drawdown_percentile, r.final_equity_percentile, r.losing_streak_percentile
    obs = r.observed
    rows = [
        ("Trades", f"{r.n_trades}  ({r.mode}, {r.method}, {r.n_sims} paths of {r.horizon})"),
        (
            "Your backtest",
            f"final {obs.final_equity:,.2f} | max drawdown {obs.max_drawdown:.1%}"
            f" | losing streak {obs.longest_losing_streak}",
        ),
        (
            "Max drawdown",
            f"median {dd(50):.1%} | 90% {dd(90):.1%} | 95% {dd(95):.1%} | 99% {dd(99):.1%}",
        ),
        ("Deeper than yours", f"{r.observed_drawdown_luck:.1%} of paths"),
        ("Final equity", f"5% {eq(5):,.2f} | median {eq(50):,.2f} | 95% {eq(95):,.2f}"),
        ("Losing streak", f"median {ls(50):.0f} | 95% {ls(95):.0f}"),
        ("P(losing money)", f"{r.prob_loss:.1%}"),
        ("Risk of ruin", f"{r.risk_of_ruin:.1%}  (drawdown >= {r.ruin_drawdown:.0%})"),
    ]
    return "\n".join(f"{label:<19} {value}" for label, value in rows)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mcdd",
        description="Monte Carlo drawdown and risk of ruin from a list of trades.",
    )
    parser.add_argument("--version", action="version", version=f"mcdd {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    options = argparse.ArgumentParser(add_help=False)
    options.add_argument("--mode", choices=MODES, default="additive")
    options.add_argument("--method", choices=METHODS, default="bootstrap")
    options.add_argument("--start-equity", type=float, default=10_000.0)
    options.add_argument("--sims", type=int, default=5_000)
    options.add_argument("--ruin", type=float, default=0.5, help="ruin drawdown, 0.5 = 50%%")
    options.add_argument("--horizon", type=int, help="trades per path (bootstrap only)")
    options.add_argument("--seed", type=int)
    options.add_argument("--json", action="store_true", help="machine-readable output")

    run = sub.add_parser("run", parents=[options], help="analyse a CSV of trades")
    run.add_argument("csv", type=Path)
    run.add_argument("--column", default="pnl", help="column holding per-trade P&L")
    sub.add_parser("demo", parents=[options], help="run on a built-in synthetic system")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        trades = demo_trades() if args.command == "demo" else read_trades(args.csv, args.column)
        result = simulate(
            trades,
            start_equity=args.start_equity,
            n_sims=args.sims,
            mode=args.mode,
            method=args.method,
            ruin_drawdown=args.ruin,
            horizon=args.horizon,
            seed=DEMO_SEED if args.command == "demo" and args.seed is None else args.seed,
        )
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_BAD_INPUT
    print(json.dumps(to_dict(result), indent=2) if args.json else format_report(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
