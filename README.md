<div align="center">

<img src="docs/assets/logo.png" alt="Viprasol Tech logo" width="120" />

# monte-carlo-drawdown

**Your backtest shows one drawdown. How bad could it really get?**

_Built and maintained by [Viprasol Tech](https://viprasol.com) — Fintech Experts. Full-Stack Builders._

[![CI](https://img.shields.io/github/actions/workflow/status/Viprasol-Tech/monte-carlo-drawdown/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/Viprasol-Tech/monte-carlo-drawdown/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-black?style=flat-square)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue?style=flat-square)](https://www.python.org/)
[![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen?style=flat-square)](pyproject.toml)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-261230?style=flat-square)](https://github.com/astral-sh/ruff)
[![Telegram](https://img.shields.io/badge/Telegram-help-26A5E4?style=flat-square)](https://t.me/viprasol_help)

</div>

---

A backtest gives you one equity curve: the trades in the order they happened to arrive. The same trades in a different order give a different drawdown, and the next 200 trades will not arrive in the same order. `monte-carlo-drawdown` resamples your trade list thousands of times and reports the range of drawdowns, losing streaks and final equity you should expect, plus the chance of hitting a drawdown you cannot survive.

It is a small, typed Python library and an `mcdd` CLI with **zero dependencies**.

> ## ⚠️ Disclaimer
> This software is for **educational and research purposes only** and is **not financial advice**. Resampling assumes your trades are independent and that future trades look like past ones; real markets have regimes and serial correlation, so real drawdowns can be worse. Use at your own risk. Viprasol Tech is not affiliated with any third party referenced here.

## ✨ Features

- 🎲 **Bootstrap resampling:** draw trades with replacement, so a path can contain your worst trade twice.
- 🔀 **Shuffle resampling:** same trades, new order. The total stays fixed and only the path changes.
- 📉 **Max drawdown distribution:** median, 90th, 95th and 99th percentile, as a fraction of peak equity.
- 💀 **Risk of ruin:** share of paths that reach a drawdown you choose (`--ruin 0.3` for 30%).
- 🍀 **Was your backtest lucky?** The share of paths with a deeper drawdown than your original order.
- 🧊 **Losing streaks:** how long a run of losers to expect, not just the one you saw.
- 💰 **Two sizing modes:** `additive` for P&L in currency at fixed size, `compound` for fractional returns.
- ⏩ **`--horizon`:** project further than your sample, for example the next 500 trades.
- 📄 **CSV in, report out:** pick the P&L column with `--column`; other columns are ignored.
- 🧾 **`--json` output** for CI gates and notebooks, and `--seed` for repeatable runs.
- 🔒 Typed (`mypy --strict`), tested, with zero runtime dependencies.

## 🚀 Quickstart

```bash
git clone https://github.com/Viprasol-Tech/monte-carlo-drawdown.git
cd monte-carlo-drawdown
pip install -e .

mcdd demo                                  # built-in system: 45% winners at +2R
mcdd run examples/trades.csv --seed 1      # the same 200 trades from a CSV
```

`mcdd run examples/trades.csv --seed 1` on a 10,000 account:

```text
Trades              200  (additive, bootstrap, 5000 paths of 200)
Your backtest       final 20,300.00 | max drawdown 8.6% | losing streak 8
Max drawdown        median 5.3% | 90% 8.2% | 95% 9.5% | 99% 12.0%
Deeper than yours   8.1% of paths
Final equity        5% 16,700.00 | median 20,300.00 | 95% 23,900.00
Losing streak       median 7 | 95% 10
P(losing money)     0.0%
Risk of ruin        0.0%  (drawdown >= 50%)
```

Now trade the same system at the same size on a 2,000 account, over the next 500 trades, with a 30% drawdown limit:

```bash
mcdd run examples/trades.csv --start-equity 2000 --horizon 500 --ruin 0.3 --seed 1
```

```text
Trades              200  (additive, bootstrap, 5000 paths of 500)
Your backtest       final 12,300.00 | max drawdown 20.3% | losing streak 8
Max drawdown        median 16.7% | 90% 30.0% | 95% 35.0% | 99% 50.0%
Deeper than yours   31.9% of paths
Final equity        5% 22,200.00 | median 27,900.00 | 95% 33,300.00
Losing streak       median 8 | 95% 11
P(losing money)     0.0%
Risk of ruin        10.7%  (drawdown >= 30%)
```

A profitable system, and still about one path in ten breaks the 30% limit. The backtest alone showed 20.3%.

## 📥 Input format

A CSV with a header row and one row per closed trade. Only the P&L column is read.

```csv
date,symbol,pnl
2026-01-05,EURUSD,200.00
2026-01-06,EURUSD,-100.00
```

| Flag | Default | Meaning |
|---|---|---|
| `--column` | `pnl` | Column holding per-trade P&L |
| `--mode` | `additive` | `additive`: P&L in currency. `compound`: fractional return (`0.02` = +2%) |
| `--method` | `bootstrap` | `bootstrap` (with replacement) or `shuffle` (reorder only) |
| `--start-equity` | `10000` | Starting account size |
| `--sims` | `5000` | Number of simulated paths |
| `--ruin` | `0.5` | Drawdown that counts as ruin, as a fraction of peak |
| `--horizon` | number of trades | Trades per path (bootstrap only) |
| `--seed` | random | Fix for repeatable output |
| `--json` | off | Machine-readable output |

The exit code is `0` on success and `2` on bad input.

## 🐍 Library usage

```python
from mc_drawdown import simulate

result = simulate(
    [120.0, -80.0, 45.0, -60.0, 200.0, -100.0],
    start_equity=5_000,
    n_sims=10_000,
    ruin_drawdown=0.25,
    seed=42,
)

print(result.drawdown_percentile(95))  # 95th percentile max drawdown, e.g. 0.07
print(result.risk_of_ruin)  # share of paths with drawdown >= 25%
print(result.observed.max_drawdown)  # drawdown of the original order
print(result.observed_drawdown_luck)  # share of paths deeper than that
```

## 🧠 How it works

| Step | Detail |
|---|---|
| Resample | `bootstrap`: `horizon` draws with replacement. `shuffle`: a random permutation. |
| Walk the path | `additive`: equity += pnl. `compound`: equity ×= (1 + r). |
| Drawdown | (running peak − equity) / running peak; the path's maximum is kept. |
| Bust | Equity at or below zero ends the path with a 100% drawdown. |
| Ruin | A path is ruined when its maximum drawdown reaches `--ruin`. |
| Percentiles | Linear interpolation over the sorted results of all paths. |

Which method to use: `shuffle` answers "was the order of my trades lucky?". `bootstrap` answers "what could the next N trades look like?" and is the default.

## 🗺️ Roadmap

- [x] Bootstrap and shuffle resampling, additive and compound modes
- [x] Drawdown, equity and losing-streak distributions, risk of ruin, CLI, JSON
- [ ] Block bootstrap to keep serial correlation between trades
- [ ] Profit-target pass odds for prop-firm challenges
- [ ] Position-size sweep: largest size that keeps risk of ruin under a limit
- [ ] Equity-curve fan chart export

## 🤝 Contributing

PRs are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). Run `ruff check . && ruff format --check . && mypy src && pytest` before you open one.

## 📬 Contact — Viprasol Tech Private Limited

- 🌐 Website: [viprasol.com](https://viprasol.com)
- ✉️ Email: [support@viprasol.com](mailto:support@viprasol.com)
- 💬 Telegram: [t.me/viprasol_help](https://t.me/viprasol_help) · 📱 WhatsApp: +91 96336 52112
- 🐙 GitHub: [@Viprasol-Tech](https://github.com/Viprasol-Tech) · 💼 [LinkedIn](https://www.linkedin.com/in/viprasol/) · 𝕏 [@viprasol](https://twitter.com/viprasol)

> *Viprasol Tech builds fintech software, algorithmic trading systems, MT4/MT5 bots, AI voice agents, and B2B SaaS. Need a custom build? [Get in touch](mailto:support@viprasol.com).*

## License

[MIT](LICENSE) © 2025 Viprasol Tech Private Limited
