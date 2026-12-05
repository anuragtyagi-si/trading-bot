"""Shipped risk defaults (docs/research/risk-architecture-chatgpt.md, section 6) and the rules behind them."""

from __future__ import annotations

import copy

import pandas as pd
import pytest

from trading_bot.config import parse_config
from trading_bot.risk import RiskManager, TradeProposal
from trading_bot.risk.manager import KILL_SWITCH_ENV

SYMBOL = "BTC/INR"
T0 = pd.Timestamp("2024-01-01T06:00:00Z")  # Monday 11:30 IST
EQUITY = 1_000_000.0
HOUR = pd.Timedelta(hours=1)
DAY = pd.Timedelta(days=1)


@pytest.fixture
def make_default_config(default_raw_config, tmp_path):
    def factory(**risk_overrides):
        raw = copy.deepcopy(default_raw_config)
        raw["risk"]["kill_switch_file"] = str(tmp_path / "KILL_SWITCH")
        raw["risk"].update(risk_overrides)
        return parse_config(raw)

    return factory


@pytest.fixture
def config(make_default_config):
    return make_default_config()


@pytest.fixture
def risk(config, monkeypatch):
    monkeypatch.delenv(KILL_SWITCH_ENV, raising=False)
    manager = RiskManager(config.risk, EQUITY)
    manager.update(EQUITY, T0)
    return manager


def proposal(quantity: float = 0.05, entry: float = 5_000_000.0, stop: float = 4_900_000.0, target: float | None = None):
    """Default: 0.05 BTC with a 100,000 stop distance risks 5,000 = 0.5% of equity."""
    return TradeProposal(SYMBOL, 1, quantity, entry, stop, target)


def check(risk, config, trade=None, **kwargs):
    kwargs.setdefault("timestamp", T0)
    return risk.pre_trade_check(trade or proposal(), config.spec(SYMBOL), EQUITY, 0, **kwargs)


def test_shipped_defaults_match_the_risk_pack(config):
    risk = config.risk
    assert (risk.risk_per_trade_pct, risk.max_risk_per_trade_pct) == (0.5, 1.0)
    assert (risk.max_daily_loss_pct, risk.max_weekly_loss_pct) == (2.0, 4.0)
    assert [(step.drawdown_pct, step.risk_multiplier) for step in risk.drawdown_response] == [(3.0, 0.5), (5.0, 0.25)]
    assert (risk.stop_new_trades_drawdown_pct, risk.max_drawdown_pct) == (7.5, 10.0)
    assert (risk.max_aggregate_open_risk_pct, risk.max_cluster_risk_pct) == (1.5, 1.0)
    assert (risk.max_concurrent_positions, risk.max_trades_per_day, risk.max_trades_per_instrument_per_day) == (3, 5, 2)
    assert (risk.min_minutes_between_trades, risk.cooldown_consecutive_losses, risk.cooldown_minutes) == (30, 3, 120)
    assert (risk.min_reward_to_risk, risk.max_leverage, risk.kelly_fraction) == (1.5, 1.0, 0.25)
    assert config.spec("BTC/INR").risk_cluster == config.spec("ETH/USD:PERP").risk_cluster == "crypto"


def test_sizing_includes_round_trip_costs(risk, config):
    spec = config.spec(SYMBOL)
    # Budget 0.5% of 1,000,000 = 5,000. Stop distance 100,000 plus costs of 200 bps of 5,000,000 = 100,000.
    assert risk.size_position(EQUITY, 5_000_000.0, 4_900_000.0, spec, cost_bps=200) == 0.025
    assert risk.size_position(EQUITY, 5_000_000.0, 4_900_000.0, spec) == 0.05


def test_drawdown_ladder_cuts_size_then_stops_entries_then_halts(risk, config):
    spec = config.spec(SYMBOL)
    sizes = {}
    for drawdown in (0, 3, 5):
        risk.update(EQUITY * (1 - drawdown / 100), T0)
        sizes[drawdown] = risk.size_position(EQUITY, 5_000_000.0, 4_900_000.0, spec)
    assert sizes == {0: 0.05, 3: 0.025, 5: 0.0125}

    risk.update(EQUITY * 0.925, T0 + 10 * DAY)
    decision = check(risk, config, timestamp=T0 + 10 * DAY)
    assert not decision.approved and "no new positions" in decision.reason
    assert not risk.halted

    risk.update(EQUITY * 0.90, T0 + 20 * DAY)
    assert risk.halted and "max drawdown breached" in risk.halt_reason


def test_weekly_loss_limit_blocks_until_next_week(risk, config):
    equity = EQUITY
    for day in range(3):  # Monday-Wednesday, 1.5% a day: under the daily limit, over the weekly one
        risk.update(equity, T0 + day * DAY)
        equity *= 0.985
        risk.update(equity, T0 + day * DAY + HOUR)
    assert not risk.daily_limit_hit and risk.weekly_limit_hit
    thursday = T0 + 3 * DAY
    risk.update(equity, thursday)
    assert "weekly loss limit" in check(risk, config, timestamp=thursday).reason

    next_monday = T0 + 7 * DAY
    risk.update(equity, next_monday)
    assert not risk.weekly_limit_hit


def test_aggregate_and_cluster_open_risk_limits(risk, config):
    assert check(risk, config).approved
    # 0.5% new + 0.6% already open in the crypto cluster > 1.0% cluster cap.
    cluster = check(risk, config, open_risk=6_000, cluster_risk=6_000)
    assert not cluster.approved and "'crypto' cluster risk 1.10%" in cluster.reason
    # 0.5% new + 1.1% open elsewhere > 1.5% aggregate cap.
    aggregate = check(risk, config, open_risk=11_000, cluster_risk=0)
    assert not aggregate.approved and "aggregate open risk 1.60%" in aggregate.reason


def test_reward_to_risk_floor_applies_to_fixed_targets(risk, config):
    poor = check(risk, config, proposal(target=5_100_000.0))  # 1.0 R
    assert not poor.approved and "reward-to-risk 1.00 below minimum 1.5" in poor.reason
    assert check(risk, config, proposal(target=5_150_000.0)).approved


def test_overtrading_rules(risk, config):
    risk.record_entry(SYMBOL, T0)
    too_soon = check(risk, config, timestamp=T0 + pd.Timedelta(minutes=10))
    assert not too_soon.approved and "since the last entry" in too_soon.reason

    risk.record_entry(SYMBOL, T0 + HOUR)
    per_instrument = check(risk, config, timestamp=T0 + 3 * HOUR)
    assert not per_instrument.approved and "max trades per instrument per day (2)" in per_instrument.reason

    for hour in range(2, 5):
        risk.record_entry("ETH/INR", T0 + hour * HOUR)
    other = risk.pre_trade_check(
        TradeProposal("XAUUSD", 1, 1.0, 2000.0, 1990.0), config.spec("XAUUSD"), EQUITY, 0, timestamp=T0 + 8 * HOUR
    )
    assert not other.approved and "max trades per day (5)" in other.reason

    risk.update(EQUITY, T0 + DAY)  # counters reset on the next IST day
    assert check(risk, config, timestamp=T0 + DAY).approved


def test_cooldown_after_three_consecutive_losses(risk, config):
    for number in range(3):
        risk.record_trade(-100.0, 5_000.0, T0 + number * HOUR)
    last_loss = T0 + 2 * HOUR
    blocked = check(risk, config, timestamp=last_loss + pd.Timedelta(minutes=119))
    assert not blocked.approved and "cooldown after consecutive losses" in blocked.reason
    assert check(risk, config, timestamp=last_loss + pd.Timedelta(minutes=120)).approved


def test_a_win_resets_the_loss_streak(risk, config):
    for pnl in (-100.0, -100.0, 50.0, -100.0):
        risk.record_trade(pnl, 5_000.0, T0)
    assert check(risk, config, timestamp=T0 + HOUR).approved


def record_trades(risk, wins: int, losses: int, win_r: float) -> None:
    for _ in range(wins):
        risk.record_trade(win_r * 5_000.0, 5_000.0, T0)
    for _ in range(losses):
        risk.record_trade(-5_000.0, 5_000.0, T0)


def test_fractional_kelly_is_a_ceiling_only(make_default_config):
    config = make_default_config(cooldown_consecutive_losses=0)
    spec = config.spec(SYMBOL)

    untested = RiskManager(config.risk, EQUITY)
    record_trades(untested, wins=10, losses=10, win_r=2.0)
    assert untested.kelly_cap_pct() is None  # fewer than kelly_min_trades

    strong = RiskManager(config.risk, EQUITY)
    record_trades(strong, wins=20, losses=20, win_r=2.0)  # f* = 0.5 - 0.5 / 2 = 0.25 -> cap 6.25%
    assert strong.kelly_cap_pct() == pytest.approx(6.25)
    assert strong.risk_budget_pct() == 0.5  # never raises risk above the configured budget

    thin = RiskManager(config.risk, EQUITY)
    record_trades(thin, wins=16, losses=24, win_r=1.55)  # f* = 0.4 - 0.6 / 1.55 = 0.0129 -> cap 0.32%
    assert thin.risk_budget_pct() == pytest.approx(25 * (0.4 - 0.6 / 1.55))
    assert thin.size_position(EQUITY, 5_000_000.0, 4_900_000.0, spec) == 0.03225

    no_edge = RiskManager(config.risk, EQUITY)
    no_edge.update(EQUITY, T0)
    record_trades(no_edge, wins=12, losses=28, win_r=1.0)
    assert no_edge.kelly_cap_pct() == 0
    decision = no_edge.pre_trade_check(proposal(), spec, EQUITY, 0, timestamp=T0)
    assert not decision.approved and "Kelly" in decision.reason
