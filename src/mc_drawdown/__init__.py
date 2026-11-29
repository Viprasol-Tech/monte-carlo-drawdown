"""Monte Carlo drawdown and risk-of-ruin analysis for a list of trades.

Part of monte-carlo-drawdown by Viprasol Tech Private Limited (https://viprasol.com).
"""

from mc_drawdown.sim import (
    Method,
    Mode,
    PathStats,
    SimulationResult,
    path_stats,
    percentile,
    simulate,
)

__version__ = "0.1.0"

__all__ = [
    "Method",
    "Mode",
    "PathStats",
    "SimulationResult",
    "__version__",
    "path_stats",
    "percentile",
    "simulate",
]
