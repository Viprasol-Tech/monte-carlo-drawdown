import json
from pathlib import Path

import pytest

from mc_drawdown.cli import demo_trades, main, read_trades


def write_csv(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "trades.csv"
    path.write_text(text, encoding="utf-8")
    return path


def test_read_trades_picks_column_and_skips_blank_cells(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "date,pnl\n2026-01-02,120.5\n2026-01-03,\n2026-01-04,-80\n")

    assert read_trades(path, "pnl") == [120.5, -80.0]


def test_read_trades_reports_missing_column(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "date,profit\n2026-01-02,1\n")

    with pytest.raises(ValueError, match="available: date, profit"):
        read_trades(path, "pnl")


def test_read_trades_reports_the_bad_line(tmp_path: Path) -> None:
    path = write_csv(tmp_path, "pnl\n10\nabc\n")

    with pytest.raises(ValueError, match="line 3"):
        read_trades(path, "pnl")


def test_run_prints_json_report(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = write_csv(tmp_path, "profit\n100\n-50\n75\n-25\n")

    code = main(["run", str(path), "--column", "profit", "--sims", "200", "--seed", "1", "--json"])

    report = json.loads(capsys.readouterr().out)
    assert code == 0
    assert report["n_trades"] == 4
    assert report["observed"]["final_equity"] == 10_100.0
    assert 0.0 <= report["max_drawdown"]["p50"] <= report["max_drawdown"]["p99"] <= 1.0
    assert 0.0 <= report["risk_of_ruin"] <= 1.0


def test_run_prints_text_report(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = write_csv(tmp_path, "pnl\n100\n-50\n75\n-25\n")

    code = main(["run", str(path), "--sims", "100", "--seed", "1"])

    out = capsys.readouterr().out
    assert code == 0
    assert "Max drawdown" in out
    assert "Risk of ruin" in out


def test_bad_input_exits_2_with_message(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["run", str(tmp_path / "missing.csv")]) == 2
    assert "error:" in capsys.readouterr().err

    path = write_csv(tmp_path, "pnl\n10\n")
    assert main(["run", str(path), "--ruin", "2"]) == 2


def test_demo_is_reproducible(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["demo", "--sims", "200"]) == 0
    first = capsys.readouterr().out
    assert main(["demo", "--sims", "200"]) == 0

    assert first == capsys.readouterr().out
    assert len(demo_trades()) == 200
