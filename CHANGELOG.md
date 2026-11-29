# Changelog

All notable changes to this project are documented here. Format based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning follows
[SemVer](https://semver.org/).

## [0.1.0] - 2026-11-29

### Added
- `simulate()`: bootstrap and shuffle resampling of a trade list, in additive
  (fixed size) or compound (fractional return) mode.
- Max drawdown, final equity and losing-streak distributions, risk of ruin,
  probability of loss, and how the original trade order compares.
- `mcdd run` and `mcdd demo` CLI with text and JSON output.
- Example dataset `examples/trades.csv`.
