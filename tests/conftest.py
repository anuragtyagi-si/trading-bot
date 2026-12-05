"""Shared fixtures: a config factory, candle builders and scripted strategies."""

from __future__ import annotations

import copy
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
import yaml

from trading_bot.config import Config, parse_config
from trading_bot.data.schema import normalize_ohlcv
from trading_bot.data.synthetic import generate_synthetic_ohlcv
from trading_bot.strategies.base import HOLD, Signal, Strategy

REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_SYMBOL = "TEST/INR"
LENIENT_RISK: dict[str, Any] = {
    "risk_per_trade_pct": 1.0,
    "max_risk_per_trade_pct": 2.0,
    "max_concurrent_positions": 3,
    "max_daily_loss_pct": 3.0,
    "max_weekly_loss_pct": 0,
    "max_drawdown_pct": 15.0,
    "stop_new_trades_drawdown_pct": 0,
    "drawdown_response": [],
    "max_aggregate_open_risk_pct": 0,
    "max_cluster_risk_pct": 0,
    "max_trades_per_day": 0,
    "max_trades_per_instrument_per_day": 0,
    "min_minutes_between_trades": 0,
    "cooldown_consecutive_losses": 0,
    "min_reward_to_risk": 0,
    "include_costs_in_risk": False,
    "kelly_fraction": 0,
    "max_leverage": 1.0,
}


def _deep_merge(base: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
    return base


@pytest.fixture(scope="session")
def default_raw_config() -> dict[str, Any]:
    with (REPO_ROOT / "config" / "default.yaml").open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


@pytest.fixture
def make_config(default_raw_config: dict[str, Any], tmp_path: Path) -> Callable[..., Config]:
    """Build a Config from config/default.yaml plus overrides and a simple test instrument.

    ``TEST/INR`` has a 0.01 tick, 1-unit lots, no TDS and trades 24x7. Fees default to
    10 bps with no GST and slippage to 0 for every instrument, and the risk section is replaced by
    ``LENIENT_RISK``, so expected values are easy to compute by hand. Tests of the
    shipped risk defaults read ``default_raw_config`` instead.
    """

    def factory(**overrides: Any) -> Config:
        raw = copy.deepcopy(default_raw_config)
        raw["account"]["starting_equity"] = 100_000
        raw["backtest"].update({"fee_bps": 10, "slippage_bps": 0, "gst_pct_on_fees": 0})
        raw["risk"] = {**LENIENT_RISK, "kill_switch_file": str(tmp_path / "KILL_SWITCH")}
        raw["strategy"] = "ema_trend"
        raw["validation"]["trial_log"] = str(tmp_path / "trial_log.csv")
        for instrument in raw["instruments"].values():
            instrument.pop("fee_bps", None)
            instrument.pop("slippage_bps", None)
        raw["instruments"][TEST_SYMBOL] = {
            "exchange": "coindcx",
            "asset_class": "crypto",
            "tax_regime": "vda",
            "quote_currency": "INR",
            "tick_size": 0.01,
            "qty_step": 1,
            "min_qty": 1,
        }
        return parse_config(_deep_merge(raw, overrides))

    return factory


def candles_from_rows(rows: list[tuple[float, float, float, float]], start: str = "2024-01-01T00:00:00Z",
                      freq: str = "1h") -> pd.DataFrame:
    """Build unified candles from ``(open, high, low, close)`` tuples."""
    stamps = pd.date_range(start, periods=len(rows), freq=freq)
    frame = pd.DataFrame(rows, columns=["open", "high", "low", "close"])
    frame.insert(0, "timestamp", stamps)
    frame["volume"] = 1.0
    return normalize_ohlcv(frame)


class ScriptedStrategy(Strategy):
    """Emits pre-defined signals keyed by the number of candles seen; records what it saw."""

    name = "scripted"

    def __init__(self, script: dict[int, Signal]) -> None:
        self.script = script
        self.seen: list[tuple[int, pd.Timestamp]] = []

    @property
    def warmup(self) -> int:
        return 1

    def on_candle(self, candles: pd.DataFrame) -> Signal:
        self.seen.append((len(candles), candles["timestamp"].iloc[-1]))
        return self.script.get(len(candles), HOLD)


@pytest.fixture(scope="session")
def synthetic_candles() -> pd.DataFrame:
    """Small deterministic synthetic dataset (600 hourly candles) for offline runs."""
    return generate_synthetic_ohlcv(periods=600, start_price=5_000_000, tick_size=0.1, cycle_periods=200, seed=7)
