import math

import pytest

from mc_drawdown import path_stats, percentile, simulate


def test_path_stats_additive_tracks_peak_drawdown_and_streak() -> None:
    stats = path_stats([100, -50, -50, 200], 1000.0)

    assert stats.final_equity == 1200.0
    assert stats.max_drawdown == pytest.approx(100 / 1100)
    assert stats.longest_losing_streak == 2


def test_path_stats_compound_applies_fractional_returns() -> None:
    stats = path_stats([0.10, -0.50], 1000.0, "compound")

    assert stats.final_equity == pytest.approx(550.0)
    assert stats.max_drawdown == pytest.approx(0.5)


def test_path_stats_bust_account_is_full_drawdown_and_stops() -> None:
    stats = path_stats([-2000, 5000], 1000.0)

    assert stats.final_equity == 0.0
    assert stats.max_drawdown == 1.0


def test_percentile_interpolates_linearly() -> None:
    assert percentile([1.0, 2.0, 3.0, 4.0], 50) == pytest.approx(2.5)
    assert percentile([1.0, 2.0, 3.0, 4.0], 0) == 1.0
    assert percentile([1.0, 2.0, 3.0, 4.0], 100) == 4.0


def test_percentile_rejects_empty_and_out_of_range() -> None:
    with pytest.raises(ValueError):
        percentile([], 50)
    with pytest.raises(ValueError):
        percentile([1.0], 101)


def test_simulate_is_deterministic_for_a_seed() -> None:
    trades = [120, -80, 45, -60, 200, -100, 30]

    a = simulate(trades, n_sims=200, seed=1)
    b = simulate(trades, n_sims=200, seed=1)

    assert a == b
    assert a != simulate(trades, n_sims=200, seed=2)


def test_shuffle_keeps_the_final_equity_and_varies_the_drawdown() -> None:
    trades = [120, -80, 45, -60, 200, -100, 30, -40]

    result = simulate(trades, n_sims=300, method="shuffle", seed=3)

    assert all(math.isclose(e, 10_115.0) for e in result.final_equities)
    assert result.max_drawdowns[0] < result.max_drawdowns[-1]


def test_all_winners_never_draw_down() -> None:
    result = simulate([50, 75, 100], n_sims=100, seed=4)

    assert result.max_drawdowns[-1] == 0.0
    assert result.risk_of_ruin == 0.0
    assert result.prob_loss == 0.0
    assert result.losing_streaks[-1] == 0


def test_all_losers_are_always_ruined() -> None:
    result = simulate([-3000, -4000], start_equity=10_000, n_sims=100, horizon=4, seed=5)

    assert result.risk_of_ruin == 1.0
    assert result.prob_loss == 1.0


def test_observed_drawdown_luck_is_share_of_deeper_paths() -> None:
    # Best possible ordering: every loss comes before any win is at risk of a deeper dip.
    trades = [-10, 100, -10, 100, -10, 100]

    result = simulate(trades, n_sims=500, method="shuffle", seed=6)

    deeper = sum(d > result.observed.max_drawdown for d in result.max_drawdowns)
    assert result.observed_drawdown_luck == deeper / 500
    assert result.observed_drawdown_luck > 0.5


def test_bootstrap_risk_of_ruin_matches_closed_form() -> None:
    # One trade per path, ruin at 10% drawdown: ruined exactly when the -2000 is drawn (p = 1/4).
    result = simulate([-2000, 100, 100, 100], n_sims=20_000, horizon=1, ruin_drawdown=0.1, seed=7)

    assert result.risk_of_ruin == pytest.approx(0.25, abs=0.015)


def test_horizon_extends_bootstrap_paths() -> None:
    result = simulate([10, -10], n_sims=50, horizon=40, seed=8)

    assert result.horizon == 40
    assert result.n_trades == 2


@pytest.mark.parametrize(
    "kwargs",
    [
        {"pnls": []},
        {"pnls": [1.0, float("nan")]},
        {"pnls": [1.0], "start_equity": 0},
        {"pnls": [1.0], "n_sims": 0},
        {"pnls": [1.0], "ruin_drawdown": 0},
        {"pnls": [1.0], "ruin_drawdown": 1.5},
        {"pnls": [1.0], "horizon": 0},
        {"pnls": [1.0, 2.0], "method": "shuffle", "horizon": 5},
        {"pnls": [1.0], "mode": "bogus"},
        {"pnls": [1.0], "method": "bogus"},
    ],
)
def test_simulate_rejects_bad_input(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        simulate(**kwargs)  # type: ignore[arg-type]
