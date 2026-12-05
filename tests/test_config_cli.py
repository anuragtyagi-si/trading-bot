"""Config validation and end-to-end CLI runs on the bundled synthetic dataset (offline)."""

from __future__ import annotations

import copy
import re
from pathlib import Path

import pandas as pd
import pytest
import yaml

from trading_bot.cli import main
from trading_bot.config import ConfigError, load_config, parse_config
from trading_bot.records import TAX_LEDGER_COLUMNS

from conftest import REPO_ROOT


def test_default_config_loads_with_expected_safety_defaults():
    config = load_config(REPO_ROOT / "config" / "default.yaml")
    assert config.mode == "paper"
    assert config.live_trading.enabled is False
    assert {
        "BTC/INR", "ETH/INR", "BTC/USDT", "ETH/USDT", "BTC/USD:PERP", "ETH/USD:PERP", "XAUUSD", "MCX:GOLD", "MCX:GOLDM",
    } <= set(config.instruments)
    assert config.spec("BTC/INR").tds_bps == 100
    with pytest.raises(ConfigError, match="No contract spec"):
        config.spec("DOGE/INR")


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"mode": "yolo"}, "mode must be one of"),
        ({"risk": {"risk_per_trade_pct": 3.0}}, "risk_per_trade_pct <= max_risk_per_trade_pct"),
        ({"risk": {"max_risk_per_trade_pct": 3.0}}, "above 2% is refused"),
        ({"risk": {"kelly_fraction": 1.0}}, "kelly_fraction"),
        ({"risk": {"drawdown_response": [{"drawdown_pct": 3, "risk_multiplier": 2}]}}, "risk_multiplier <= 1"),
        ({"sweeps": {"nope": {"x": [1]}}}, "unconfigured strategies"),
        ({"instruments": {"BTC/INR": {"tax_regime": "exempt"}}}, "tax_regime"),
        ({"risk": {"martingale_multiplier": 2}}, "Unknown key"),
        ({"strategy": "nope"}, "has no entry under 'strategies'"),
        ({"backtest": {"fee_bps": -1}}, "must be >= 0"),
        ({"instruments": {"BTC/INR": {"session": "nyse"}}}, "is not defined under 'sessions'"),
        ({"live_trading": {"api_key": "abc123"}}, "inline secret"),
    ],
)
def test_invalid_config_is_rejected(make_config, overrides, message):
    with pytest.raises(ConfigError, match=message):
        make_config(**overrides)


def test_repository_contains_no_secrets_and_ignores_env_files():
    gitignore = (REPO_ROOT / ".gitignore").read_text().split()
    assert {".env", "data/cache/", "/logs/"} <= set(gitignore)
    example = (REPO_ROOT / ".env.example").read_text()
    values = re.findall(r"^[A-Z_]+=(.*)$", example, flags=re.MULTILINE)
    assert values and all(value in {"0", ""} or value.startswith("your-") for value in values)


@pytest.fixture
def cli_config(default_raw_config, tmp_path, monkeypatch) -> Path:
    """A config whose logs, reports, records and cache all live under tmp_path."""
    raw = copy.deepcopy(default_raw_config)
    raw["logging"]["file"] = str(tmp_path / "logs" / "bot.log")
    raw["reporting"]["output_dir"] = str(tmp_path / "reports")
    raw["records"]["output_dir"] = str(tmp_path / "records")
    raw["data"]["cache_dir"] = str(tmp_path / "cache")
    raw["risk"]["kill_switch_file"] = str(tmp_path / "KILL_SWITCH")
    raw["validation"]["trial_log"] = str(tmp_path / "trial_log.csv")
    parse_config(raw)
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(raw))
    monkeypatch.chdir(REPO_ROOT)
    for name in ("COINDCX_API_KEY", "COINDCX_API_SECRET", "TRADING_BOT_KILL"):
        monkeypatch.delenv(name, raising=False)
    return path


def test_backtest_cli_runs_end_to_end_offline(cli_config, tmp_path, capsys):
    args = ["--config", str(cli_config), "backtest", "--symbol", "BTC/INR", "--sample", "--strategy", "ema_trend"]
    exit_code = main(args)
    output = capsys.readouterr().out

    assert exit_code == 0
    for label in ("Total return %", "Sharpe ratio", "Sortino ratio", "Max drawdown %", "Profit factor", "Win rate %",
                  "Closed trades", "Expectancy per trade", "Ledger B: post-tax profit factor", "PROMOTION GATES",
                  "Deflated Sharpe ratio (1 logged trial)", "FLAGGED, not promoted"):
        assert label in output
    run_dir = next(path for path in (tmp_path / "reports").iterdir() if path.is_dir())
    assert {path.name for path in run_dir.iterdir()} == {
        "report.md", "trades.csv", "equity_curve.csv", "metrics.csv", "gates.csv",
    }
    report = (run_dir / "report.md").read_text()
    assert "## Metrics" in report and "## Promotion gates" in report
    assert len(pd.read_csv(run_dir / "trades.csv")) > 0

    records_dir = next((tmp_path / "records").iterdir())
    assert list(pd.read_csv(records_dir / "tax_ledger.csv").columns) == TAX_LEDGER_COLUMNS
    assert (records_dir / "schedule_vda.csv").is_file()
    assert (tmp_path / "logs" / "bot.log").read_text().count('"event": "fill"') > 0

    assert main(["--config", str(cli_config), "report", "--run-dir", str(run_dir)]) == 0
    assert "Total return %" in capsys.readouterr().out


def test_backtest_cli_supports_mcx_gold_rsi_and_walk_forward(cli_config, capsys):
    base = ["--config", str(cli_config), "backtest", "--sample"]
    assert main([*base, "--symbol", "MCX:GOLDM", "--strategy", "rsi_mean_reversion"]) == 0
    assert "BACKTEST METRICS (rsi_mean_reversion, INR)" in capsys.readouterr().out

    args = [*base, "--symbol", "BTC/USDT", "--strategy", "ema_trend", "--walk-forward", "800", "400", "--embargo", "5"]
    assert main(args) == 0
    output = capsys.readouterr().out
    assert "WALK-FORWARD (ema_trend, 2 folds, 1 parameter set(s))" in output
    assert "STITCHED OUT-OF-SAMPLE METRICS (USDT)" in output
    assert "NOT RUN Probability of backtest overfitting" in output  # a single parameter set cannot be ranked


def test_paper_trade_cli_starts_in_paper_mode_without_keys(cli_config, capsys):
    args = ["--config", str(cli_config), "paper-trade", "--symbol", "BTC/INR", "--symbol", "ETH/INR", "--sample",
            "--strategy", "ema_trend", "--max-candles", "1200"]
    assert main(args) == 0
    output = capsys.readouterr().out
    assert "PAPER MODE" in output and "no API keys used" in output
    assert "PAPER METRICS" in output


def test_cli_reports_errors_cleanly(cli_config, capsys):
    base = ["--config", str(cli_config)]
    assert main([*base, "backtest", "--symbol", "BTC/INR"]) == 2  # nothing cached
    assert "Run 'fetch-data', pass --csv, or use --sample" in capsys.readouterr().err

    assert main([*base, "backtest", "--symbol", "BTC/INR", "--symbol", "BTC/USDT", "--sample"]) == 2
    assert "share a quote currency" in capsys.readouterr().err

    assert main([*base, "live-trade"]) == 2
    assert "Live trading is disabled" in capsys.readouterr().err


def test_cli_help_lists_all_commands(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["--help"])
    assert exit_info.value.code == 0
    output = capsys.readouterr().out
    for command in ("fetch-data", "backtest", "paper-trade", "report", "live-trade"):
        assert command in output
