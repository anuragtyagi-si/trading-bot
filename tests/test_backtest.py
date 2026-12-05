"""Backtester accounting against hand-computed values, and no-look-ahead guarantees."""

from __future__ import annotations

import math

import pandas as pd
import pytest

from trading_bot.backtest import Simulator, Trade, compute_metrics, run_backtest, walk_forward_splits
from trading_bot.backtest.feed import replay_feed
from trading_bot.config import ConfigError
from trading_bot.strategies import EmaTrendStrategy, Side, Signal

from conftest import TEST_SYMBOL, ScriptedStrategy, candles_from_rows

# (open, high, low, close). The strategy buys on candle 1 and exits on candle 3.
ROUND_TRIP = [
    (100, 100, 100, 100),  # 0
    (100, 100, 100, 100),  # 1: BUY signal, stop 95 -> size = 1% * 100,000 / 5 = 200 units
    (101, 103, 100, 102),  # 2: entry fills at the open, 101
    (102, 106, 101, 105),  # 3: FLAT signal
    (110, 111, 109, 110),  # 4: exit fills at the open, 110
    (110, 110, 110, 110),  # 5
]
BUY_THEN_EXIT = {2: Signal(Side.BUY, stop=95.0, reason="test entry"), 4: Signal(Side.FLAT, reason="test exit")}


def simulate(config, rows, script, symbol: str = TEST_SYMBOL, start: str = "2024-01-01T00:00:00Z"):
    candles = candles_from_rows(rows, start=start)
    strategy = ScriptedStrategy(script)
    simulator = Simulator(config, {symbol: strategy}, timeframe="1h")
    for event in replay_feed({symbol: candles}, config.backtest.history_window):
        simulator.on_candle(event.symbol, event.history)
    return simulator, strategy, candles


def test_round_trip_pnl_and_fees_match_hand_computation(make_config):
    simulator, _, _ = simulate(make_config(), ROUND_TRIP, BUY_THEN_EXIT)

    assert len(simulator.trades) == 1
    trade = simulator.trades[0]
    assert (trade.quantity, trade.entry_price, trade.exit_price) == (200, 101.0, 110.0)
    assert trade.gross_pnl == pytest.approx(1800.0)  # (110 - 101) * 200
    assert trade.fees == pytest.approx(20.2 + 22.0)  # 10 bps of 20,200 and of 22,000
    assert trade.net_pnl == pytest.approx(1757.8)
    assert simulator.equity == pytest.approx(101_757.8)

    # Equity after each candle close: flat, flat, entry fee + mark at 102, mark at 105, realised, flat.
    expected_curve = [100_000, 100_000, 100_179.8, 100_779.8, 101_757.8, 101_757.8]
    assert simulator.equity_curve()["equity"].tolist() == pytest.approx(expected_curve)


def test_slippage_is_adverse_and_rounded_to_tick(make_config):
    simulator, _, _ = simulate(make_config(backtest={"slippage_bps": 5}), ROUND_TRIP, BUY_THEN_EXIT)

    trade = simulator.trades[0]
    assert trade.entry_price == 101.06  # 101 * 1.0005 = 101.0505 -> rounded up to the 0.01 tick
    assert trade.exit_price == 109.94  # 110 * 0.9995 = 109.945 -> rounded down
    assert trade.gross_pnl == pytest.approx(1776.0)
    assert trade.fees == pytest.approx(200 * 101.06 * 0.001 + 200 * 109.94 * 0.001)
    assert trade.net_pnl == pytest.approx(1733.8)


def test_vda_tds_is_withheld_on_the_sell_leg(make_config):
    config = make_config(instruments={TEST_SYMBOL: {"tds_bps": 100}})
    simulator, _, _ = simulate(config, ROUND_TRIP, BUY_THEN_EXIT)

    buy, sell = simulator.fills
    assert buy.tds == 0.0
    assert sell.tds == pytest.approx(220.0)  # 1% of 200 * 110
    assert simulator.trades[0].net_pnl == pytest.approx(1757.8 - 220.0)
    assert simulator.equity == pytest.approx(101_537.8)


def test_stop_loss_fills_at_stop_or_at_gap_open(make_config):
    script = {2: Signal(Side.BUY, stop=95.0)}
    touched = ROUND_TRIP[:3] + [(99, 99, 94, 96), (96, 96, 96, 96)]
    simulator, _, candles = simulate(make_config(), touched, script)
    trade = simulator.trades[0]
    assert (trade.exit_price, trade.exit_reason, trade.exit_time) == (95.0, "stop-loss", candles["timestamp"][3])
    assert trade.net_pnl == pytest.approx(-1200.0 - 20.2 - 19.0)

    gapped = ROUND_TRIP[:3] + [(93, 94, 92, 93), (93, 93, 93, 93)]
    simulator, _, _ = simulate(make_config(), gapped, script)
    assert simulator.trades[0].exit_price == 93.0


def test_target_fills_at_limit_and_stop_wins_when_both_trade(make_config):
    script = {2: Signal(Side.BUY, stop=95.0, target=108.0)}
    rows = ROUND_TRIP[:3] + [(102, 109, 101, 107), (107, 107, 107, 107)]
    simulator, _, _ = simulate(make_config(backtest={"slippage_bps": 5}), rows, script)
    assert (simulator.trades[0].exit_price, simulator.trades[0].exit_reason) == (108.0, "target")

    both = ROUND_TRIP[:3] + [(102, 109, 94, 107), (107, 107, 107, 107)]
    simulator, _, _ = simulate(make_config(), both, script)
    assert simulator.trades[0].exit_reason == "stop-loss"


def test_trailing_stop_ratchets_on_closed_candles_only(make_config):
    script = {2: Signal(Side.BUY, stop=95.0, trail_distance=4.0)}
    rows = ROUND_TRIP[:3] + [
        (102, 110, 101, 109),  # close 109 -> stop moves to 105 for the NEXT candle; low 101 does not exit
        (109, 109, 104, 108),  # low 104 <= 105 -> stopped at 105
        (108, 108, 108, 108),
    ]
    simulator, _, candles = simulate(make_config(), rows, script)
    trade = simulator.trades[0]
    assert (trade.exit_price, trade.exit_time) == (105.0, candles["timestamp"][4])


def test_entry_is_cancelled_when_open_gaps_through_stop(make_config):
    rows = ROUND_TRIP[:2] + [(94, 95, 93, 94), (94, 94, 94, 94)]
    simulator, _, _ = simulate(make_config(), rows, {2: Signal(Side.BUY, stop=95.0)})
    assert simulator.fills == []


def test_sell_signal_closes_long_but_never_shorts_spot(make_config):
    script = {2: Signal(Side.BUY, stop=95.0), 4: Signal(Side.SELL, stop=120.0)}
    simulator, _, _ = simulate(make_config(), ROUND_TRIP, script)
    assert [fill.side for fill in simulator.fills] == ["BUY", "SELL"]
    assert simulator.positions == {}


def test_short_round_trip_on_futures_uses_contract_multiplier(make_config):
    config = make_config(account={"starting_equity": 1_000_000})
    rows = [
        (72_000, 72_000, 72_000, 72_000),
        (72_000, 72_000, 72_000, 72_000),  # SELL signal, stop 72,500 -> 10,000 / (500 * 10) = 2 lots
        (71_900, 71_950, 71_700, 71_800),  # short entry at 71,900
        (71_800, 71_800, 71_500, 71_600),  # FLAT signal
        (71_400, 71_400, 71_400, 71_400),  # cover at 71,400
    ]
    script = {2: Signal(Side.SELL, stop=72_500.0), 4: Signal(Side.FLAT)}
    simulator, _, _ = simulate(config, rows, script, symbol="MCX:GOLDM", start="2024-01-01T04:30:00Z")
    trade = simulator.trades[0]
    assert (trade.side, trade.quantity) == ("SHORT", 2)
    assert trade.gross_pnl == pytest.approx(500 * 2 * 10)
    assert trade.fees == pytest.approx((71_900 + 71_400) * 2 * 10 * 0.001)
    assert trade.tds == 0.0


# -- no look-ahead -------------------------------------------------------------------------


def test_strategy_only_sees_closed_candles_and_fills_at_next_open(make_config):
    simulator, strategy, candles = simulate(make_config(), ROUND_TRIP, BUY_THEN_EXIT)

    # On call t the strategy saw exactly candles 0..t, the newest being candle t.
    assert strategy.seen == [(index + 1, candles["timestamp"][index]) for index in range(len(candles))]

    entry, exit_ = simulator.fills
    # Signal on candle 1 -> filled on candle 2 at candle 2's open, not candle 1's close.
    assert entry.timestamp == candles["timestamp"][2]
    assert entry.price == candles["open"][2] != candles["close"][1]
    # Signal on candle 3 -> filled on candle 4 at candle 4's open.
    assert exit_.timestamp == candles["timestamp"][4]
    assert exit_.price == candles["open"][4]


def test_signal_on_final_candle_never_fills(make_config):
    simulator, _, _ = simulate(make_config(), ROUND_TRIP[:2], {2: Signal(Side.BUY, stop=95.0)})
    assert simulator.fills == []
    assert len(simulator.pending_orders(TEST_SYMBOL)) == 1


def test_changing_future_candles_does_not_change_past_decisions(make_config, synthetic_candles):
    config = make_config(strategies={"ema_trend": {"fast_period": 5, "slow_period": 20}})
    cutoff = 400
    altered = synthetic_candles.copy()
    altered.loc[cutoff:, ["open", "high", "low", "close"]] *= 3.0

    original = run_backtest(config, {"BTC/INR": synthetic_candles}, "ema_trend", "1h")
    changed = run_backtest(config, {"BTC/INR": altered}, "ema_trend", "1h")

    boundary = synthetic_candles["timestamp"][cutoff]
    fills_before = [fill for fill in original.fills if fill.timestamp < boundary]
    assert len(fills_before) >= 2
    assert fills_before == [fill for fill in changed.fills if fill.timestamp < boundary]
    assert original.equity_curve["equity"][:cutoff].tolist() == changed.equity_curve["equity"][:cutoff].tolist()


def test_ema_strategy_output_ignores_future_rows(synthetic_candles):
    strategy = EmaTrendStrategy(fast_period=5, slow_period=20)
    for end in range(30, 200):
        altered = synthetic_candles.copy()
        altered.loc[end:, ["open", "high", "low", "close"]] *= 2.0
        assert strategy.on_candle(synthetic_candles.iloc[:end]) == strategy.on_candle(altered.iloc[:end])


# -- risk integration, metrics, walk-forward -----------------------------------------------


def test_risk_rejection_prevents_entry(make_config, tmp_path):
    (tmp_path / "KILL_SWITCH").touch()
    simulator, _, _ = simulate(make_config(), ROUND_TRIP, BUY_THEN_EXIT)
    assert simulator.fills == []
    assert simulator.equity == 100_000


def test_drawdown_halt_flattens_and_blocks_new_entries(make_config):
    config = make_config(risk={"max_drawdown_pct": 1.0, "max_daily_loss_pct": 50})
    rows = ROUND_TRIP[:3] + [
        (102, 102, 96, 96),  # mark-to-market loss of ~1.02% -> halt, flatten queued
        (96, 96, 96, 96),  # flattened at the open
        (96, 96, 96, 96),  # BUY signal -> rejected
        (96, 96, 96, 96),
    ]
    script = {2: Signal(Side.BUY, stop=95.0), 6: Signal(Side.BUY, stop=90.0)}
    simulator, _, candles = simulate(config, rows, script)

    assert simulator.risk.halted
    assert len(simulator.fills) == 2
    assert simulator.trades[0].exit_time == candles["timestamp"][4]
    assert simulator.trades[0].exit_reason.startswith("risk halt")
    assert simulator.positions == {}


def test_mixed_quote_currencies_are_refused(make_config):
    strategies = {"BTC/INR": ScriptedStrategy({}), "BTC/USDT": ScriptedStrategy({})}
    with pytest.raises(ConfigError, match="share a quote currency"):
        Simulator(make_config(), strategies)


def make_trade(net: float) -> Trade:
    stamp = pd.Timestamp("2024-01-01T00:00:00Z")
    return Trade(TEST_SYMBOL, "LONG", 1, stamp, 100.0, stamp, 100.0 + net, net, 0.0, 0.0, net, "test", "scripted")


def test_metrics_match_hand_computation():
    curve = pd.DataFrame(
        {
            "timestamp": pd.date_range("2024-01-01", periods=5, freq="D", tz="UTC"),
            "equity": [100_000.0, 110_000.0, 99_000.0, 104_500.0, 120_000.0],
        }
    )
    trades = [make_trade(10_000), make_trade(-11_000), make_trade(5_500), make_trade(15_500)]
    metrics = compute_metrics(curve, trades, 100_000.0)

    assert metrics["total_return_pct"] == pytest.approx(20.0)
    assert metrics["max_drawdown_pct"] == pytest.approx(10.0)  # 110,000 -> 99,000
    assert metrics["profit_factor"] == pytest.approx(31_000 / 11_000)
    assert metrics["win_rate_pct"] == pytest.approx(75.0)
    assert metrics["trade_count"] == 4
    assert metrics["expectancy"] == pytest.approx(5_000.0)

    returns = curve["equity"].pct_change().dropna()
    periods_per_year = 4 * 365.25 / 4  # four daily returns over four days
    assert metrics["sharpe_ratio"] == pytest.approx(returns.mean() / returns.std() * math.sqrt(periods_per_year))


def test_metrics_with_no_trades_are_zero_not_nan():
    curve = pd.DataFrame({"timestamp": pd.date_range("2024-01-01", periods=3, freq="h", tz="UTC"), "equity": [1e5] * 3})
    metrics = compute_metrics(curve, [], 1e5)
    assert (metrics["trade_count"], metrics["profit_factor"], metrics["sharpe_ratio"]) == (0, 0.0, 0.0)
    assert metrics["max_drawdown_pct"] == 0.0


def test_walk_forward_windows_are_contiguous_and_never_overlap_train_with_test(synthetic_candles):
    rows = len(synthetic_candles)
    windows = walk_forward_splits(rows, train_size=200, test_size=100)

    assert len(windows) == 4  # (600 - 200) / 100
    for number, window in enumerate(windows):
        assert window.train == (100 * number, 200 + 100 * number)
        assert window.test == (200 + 100 * number, 300 + 100 * number)
    assert walk_forward_splits(rows, 500, 200) == []
    with pytest.raises(ValueError):
        walk_forward_splits(rows, 0, 10)

    anchored = walk_forward_splits(rows, 200, 100, anchored=True, embargo=10)
    assert [window.train for window in anchored] == [(0, 200), (0, 300), (0, 400)]
    assert all(window.test[0] - window.train[1] == 10 for window in anchored)
