"""Risk manager: sizing math, per-trade cap, daily-loss and drawdown breakers, kill switch."""

from __future__ import annotations

import pandas as pd
import pytest

from trading_bot.risk import KillSwitch, RiskManager, TradeProposal
from trading_bot.risk.manager import KILL_SWITCH_ENV

from conftest import TEST_SYMBOL

T0 = pd.Timestamp("2024-01-01T06:00:00Z")  # 11:30 IST
EQUITY = 1_000_000.0


@pytest.fixture
def config(make_config):
    return make_config()


@pytest.fixture
def risk(config, monkeypatch):
    monkeypatch.delenv(KILL_SWITCH_ENV, raising=False)
    manager = RiskManager(config.risk, EQUITY)
    manager.update(EQUITY, T0)
    return manager


def proposal(quantity: float = 2000, entry: float = 100.0, stop: float | None = 95.0, side: int = 1):
    return TradeProposal(TEST_SYMBOL, side, quantity, entry, stop)


def test_position_size_risks_one_percent_of_equity(risk, config):
    # 1% of 1,000,000 = 10,000 risk; stop distance 5 -> 2,000 units (notional 200,000 <= equity).
    assert risk.size_position(EQUITY, 100.0, 95.0, config.spec(TEST_SYMBOL)) == 2000


def test_position_size_is_capped_by_leverage(risk, config):
    # Risk-based size would be 10,000 / 0.1 = 100,000 units = 10x equity; cap is 1x -> 10,000 units.
    assert risk.size_position(EQUITY, 100.0, 99.9, config.spec(TEST_SYMBOL)) == 10_000


def test_position_size_uses_contract_multiplier_and_lot_rounding(risk, config):
    # MCX GOLDM: 10,000 / (500 stop * 10 multiplier) = 2 lots; 10,000 / (700 * 10) = 1.43 -> 1 lot.
    spec = config.spec("MCX:GOLDM")
    assert risk.size_position(EQUITY, 72_000.0, 71_500.0, spec) == 2
    assert risk.size_position(EQUITY, 72_000.0, 71_300.0, spec) == 1


def test_position_size_zero_when_below_minimum_or_no_stop_distance(risk, config):
    spec = config.spec("MCX:GOLDM")
    assert risk.size_position(EQUITY, 72_000.0, 70_000.0, spec) == 0  # 0.5 lot
    assert risk.size_position(EQUITY, 72_000.0, 72_000.0, spec) == 0


def test_size_never_grows_after_losses(risk, config):
    """No martingale: lower equity can only produce a smaller or equal position."""
    spec = config.spec(TEST_SYMBOL)
    sizes = [risk.size_position(equity, 100.0, 95.0, spec) for equity in (1_000_000, 900_000, 800_000, 700_000)]
    assert sizes == sorted(sizes, reverse=True)
    assert sizes[-1] < sizes[0]


def test_approves_trade_within_limits(risk, config):
    decision = risk.pre_trade_check(proposal(), config.spec(TEST_SYMBOL), EQUITY, open_positions=0)
    assert decision.approved
    assert decision.reason == "within limits"


def test_rejects_trade_above_per_trade_risk_cap(risk, config):
    # 5,000 units * 5 stop distance = 25,000 = 2.5% of equity > 2% cap.
    decision = risk.pre_trade_check(proposal(quantity=5000), config.spec(TEST_SYMBOL), EQUITY, open_positions=0)
    assert not decision.approved
    assert "per-trade cap" in decision.reason


def test_rejects_missing_or_wrong_side_stop(risk, config):
    spec = config.spec(TEST_SYMBOL)
    assert "no stop-loss" in risk.pre_trade_check(proposal(stop=None), spec, EQUITY, 0).reason
    assert "wrong side" in risk.pre_trade_check(proposal(stop=105.0), spec, EQUITY, 0).reason


def test_rejects_when_max_concurrent_positions_reached(risk, config):
    decision = risk.pre_trade_check(proposal(), config.spec(TEST_SYMBOL), EQUITY, open_positions=3)
    assert not decision.approved
    assert "max concurrent positions" in decision.reason


def test_rejects_short_on_spot_instrument(risk, config):
    decision = risk.pre_trade_check(proposal(stop=105.0, side=-1), config.spec(TEST_SYMBOL), EQUITY, 0)
    assert not decision.approved
    assert "short selling not allowed" in decision.reason


def test_daily_loss_breaker_blocks_entries_until_next_day(risk, config):
    spec = config.spec(TEST_SYMBOL)
    risk.update(971_000, T0 + pd.Timedelta(hours=1))  # -2.9%: still allowed
    assert risk.pre_trade_check(proposal(quantity=1000), spec, 971_000, 0).approved

    risk.update(970_000, T0 + pd.Timedelta(hours=2))  # -3.0%: limit hit
    assert risk.daily_limit_hit
    decision = risk.pre_trade_check(proposal(quantity=1000), spec, 970_000, 0)
    assert not decision.approved
    assert "daily loss limit" in decision.reason

    risk.update(990_000, T0 + pd.Timedelta(hours=3))  # recovery the same day does not re-arm
    assert not risk.pre_trade_check(proposal(quantity=1000), spec, 990_000, 0).approved

    risk.update(990_000, T0 + pd.Timedelta(days=1))  # next IST day
    assert risk.pre_trade_check(proposal(quantity=1000), spec, 990_000, 0).approved


def test_daily_loss_day_boundary_is_ist_midnight(risk):
    risk.update(965_000, pd.Timestamp("2024-01-01T18:00:00Z"))  # 23:30 IST, same day
    assert risk.daily_limit_hit
    risk.update(965_000, pd.Timestamp("2024-01-01T18:30:00Z"))  # 00:00 IST, new day
    assert not risk.daily_limit_hit


def test_drawdown_breaker_halts_trading_until_manual_reset(risk, config):
    spec = config.spec(TEST_SYMBOL)
    risk.update(1_100_000, T0 + pd.Timedelta(days=1))  # new peak
    risk.update(940_000, T0 + pd.Timedelta(days=30))  # -14.5% from peak
    assert not risk.halted

    risk.update(935_000, T0 + pd.Timedelta(days=31))  # exactly -15%
    assert risk.halted
    decision = risk.pre_trade_check(proposal(quantity=1000), spec, 935_000, 0)
    assert not decision.approved
    assert "max drawdown breached" in decision.reason

    risk.update(1_050_000, T0 + pd.Timedelta(days=40))  # recovery does not lift the halt
    assert risk.halted

    risk.reset_halt()
    assert risk.pre_trade_check(proposal(quantity=1000), spec, 1_050_000, 0).approved


def test_kill_switch_file_blocks_entries(risk, config, tmp_path):
    spec = config.spec(TEST_SYMBOL)
    assert risk.pre_trade_check(proposal(), spec, EQUITY, 0).approved
    (tmp_path / "KILL_SWITCH").touch()
    decision = risk.pre_trade_check(proposal(), spec, EQUITY, 0)
    assert not decision.approved
    assert decision.reason == "kill switch active"
    (tmp_path / "KILL_SWITCH").unlink()
    assert risk.pre_trade_check(proposal(), spec, EQUITY, 0).approved


def test_kill_switch_env_flag_and_in_process_flag(tmp_path, monkeypatch):
    switch = KillSwitch(tmp_path / "missing")
    monkeypatch.delenv(KILL_SWITCH_ENV, raising=False)
    assert not switch.is_active()
    monkeypatch.setenv(KILL_SWITCH_ENV, "1")
    assert switch.is_active()
    monkeypatch.setenv(KILL_SWITCH_ENV, "0")
    assert not switch.is_active()
    switch.engage()
    assert switch.is_active()
