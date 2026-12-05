"""Cost model, dual ledger, metrics dashboard, DSR / PBO, promotion gates and walk-forward stitching."""

from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np
import pandas as pd
import pytest

from trading_bot.backtest import BacktestResult, Simulator, compute_metrics
from trading_bot.backtest.feed import replay_feed
from trading_bot.backtest.validation import (
    TrialLog,
    data_fingerprint,
    deflated_sharpe_ratio,
    evaluate_gates,
    expected_max_sharpe,
    probability_of_backtest_overfitting,
    promoted,
    verdict,
)
from trading_bot.backtest.walk_forward import SweepResult, grid_neighbours, parameter_grid, run_sweep, walk_forward
from trading_bot.records import TradeLedger, schedule_vda_frame
from trading_bot.records.tax import financial_year
from trading_bot.strategies import Side, Signal

from conftest import TEST_SYMBOL, ScriptedStrategy, candles_from_rows
from test_backtest import BUY_THEN_EXIT, ROUND_TRIP, simulate

PERP = "BTC/USD:PERP"


# -- cost model and ledgers ---------------------------------------------------------------------


def test_gst_fee_override_and_cost_multiplier(make_config):
    config = make_config(
        backtest={"gst_pct_on_fees": 18, "cost_multiplier": 2},
        instruments={TEST_SYMBOL: {"fee_bps": 50}},
    )
    simulator, _, _ = simulate(config, ROUND_TRIP, BUY_THEN_EXIT)
    trade = simulator.trades[0]

    # 50 bps venue fee doubled to 100 bps: 1% of 20,200 and of 22,000; GST is 18% of the fee.
    assert trade.fees == pytest.approx(202.0 + 220.0)
    assert trade.gst == pytest.approx(0.18 * 422.0)
    assert trade.net_pnl == pytest.approx(1800.0 - 422.0 - 75.96)
    assert simulator.equity == pytest.approx(100_000 + trade.net_pnl)


def test_post_tax_ledger_taxes_winners_only_and_treats_tds_as_a_credit(make_config):
    config = make_config(instruments={TEST_SYMBOL: {"tds_bps": 100}})
    winner = simulate(config, ROUND_TRIP, BUY_THEN_EXIT)[0].trades[0]
    assert winner.estimated_tax == pytest.approx(0.312 * 1800.0)  # on the gross gain: fees are not deductible
    assert winner.net_pnl == pytest.approx(1800.0 - 42.2 - 220.0)  # Ledger A: 1% TDS of 22,000 withheld
    assert winner.post_tax_pnl == pytest.approx(1800.0 - 42.2 - 561.6)  # Ledger B: tax instead of TDS

    losing_rows = [*ROUND_TRIP[:4], (98, 98, 98, 98), (98, 98, 98, 98)]
    loser = simulate(config, losing_rows, BUY_THEN_EXIT)[0].trades[0]
    assert loser.gross_pnl == pytest.approx(-600.0)
    assert loser.estimated_tax == 0.0  # and the loss offsets nothing

    metrics = compute_metrics(pd.DataFrame({"timestamp": [], "equity": []}), [winner, loser], 100_000)
    assert metrics["estimated_tax"] == pytest.approx(561.6)
    assert metrics["post_tax_profit"] == pytest.approx(winner.post_tax_pnl + loser.post_tax_pnl)
    assert metrics["post_tax_profit_factor"] < metrics["profit_factor"] * 1.2


def test_perpetual_funding_is_charged_per_candle(make_config):
    config = make_config(account={"starting_equity": 1_000_000})
    rows = [(60_000, 60_000, 60_000, 60_000)] * 6
    candles = candles_from_rows(rows)
    candles["funding_rate"] = [0.0, 0.0, 0.08, 0.08, 0.0, 0.0]
    script = {2: Signal(Side.BUY, stop=59_000.0), 4: Signal(Side.FLAT)}
    simulator = Simulator(config, {PERP: ScriptedStrategy(script)}, timeframe="1h")
    for event in replay_feed({PERP: candles}, 500):
        simulator.on_candle(event.symbol, event.history)

    trade = simulator.trades[0]
    # 1% of 1,000,000 / (1,000 * 0.001 per contract) = 10,000 contracts = 10 BTC = 600,000 notional.
    assert trade.quantity == 10_000
    # Held over two candles at 0.08% per 8h: 600,000 * 0.0008 * (1h / 8h) * 2.
    assert trade.funding == pytest.approx(120.0)
    assert trade.net_pnl == pytest.approx(-trade.fees - 120.0)
    assert trade.estimated_tax == 0.0

    spec = config.spec(PERP)
    assert spec.is_perpetual and spec.is_vda and spec.tax_regime == "vda_assumed" and spec.tds_bps == 0
    schedule = schedule_vda_frame(simulator.trades, config)
    assert schedule["tax_treatment"].tolist() == ["vda_assumed"]
    assert schedule["funding_paid"].tolist() == pytest.approx([120.0])


def test_default_funding_rate_applies_without_a_funding_column_and_shorts_receive_it(make_config):
    config = make_config(account={"starting_equity": 1_000_000})
    rows = [(60_000, 60_000, 60_000, 60_000)] * 6
    script = {2: Signal(Side.SELL, stop=61_000.0), 4: Signal(Side.FLAT)}
    simulator, _, _ = simulate(config, rows, script, symbol=PERP)
    assert simulator.trades[0].funding == pytest.approx(-600_000 * 0.0001 / 8 * 2)  # 0.01% per 8h, received


def test_slippage_widens_after_a_high_range_candle(make_config):
    calm = [(100, 100.5, 99.5, 100)] * 52
    wild = (100, 104, 96, 100)  # range 8 vs median 1
    tail = [(100, 100.5, 99.5, 100)] * 3
    config = make_config(backtest={"slippage_bps": 10})

    stressed = simulate(config, [*calm, wild, *tail], {53: Signal(Side.BUY, stop=95.0)})[0]
    normal = simulate(config, [*calm, calm[0], *tail], {53: Signal(Side.BUY, stop=95.0)})[0]
    assert normal.fills[0].price == 100.1  # 10 bps
    assert stressed.fills[0].price == 100.5  # 5x after the wide candle
    assert stressed.fills[0].slippage == pytest.approx(0.5 * stressed.fills[0].quantity)


def test_exit_long_leaves_shorts_alone_and_time_stop_closes_at_the_next_open(make_config):
    rows = [(100, 100, 100, 100)] * 8
    config = make_config(instruments={TEST_SYMBOL: {"allow_short": True}})

    short_script = {2: Signal(Side.SELL, stop=105.0), 4: Signal(Side.EXIT_LONG), 6: Signal(Side.EXIT_SHORT, reason="done")}
    simulator, _, candles = simulate(config, rows, short_script)
    assert [trade.exit_time for trade in simulator.trades] == [candles["timestamp"][6]]

    timed = {2: Signal(Side.BUY, stop=95.0, max_bars=3)}
    simulator, _, candles = simulate(config, rows, timed)
    trade = simulator.trades[0]
    # Entry at candle 2; candles 2, 3 and 4 are held, so the exit is queued on 4 and fills at the open of 5.
    assert (trade.entry_time, trade.exit_time) == (candles["timestamp"][2], candles["timestamp"][5])
    assert trade.exit_reason == "time stop: 3 candles"


def test_financial_year_and_ledger_timestamps(make_config):
    assert financial_year(pd.Timestamp("2026-03-31T18:29:00Z")) == "2025-26"  # 23:59 IST on 31 March
    assert financial_year(pd.Timestamp("2026-03-31T18:30:00Z")) == "2026-27"  # 00:00 IST on 1 April

    config = make_config(backtest={"gst_pct_on_fees": 18})
    ledger = TradeLedger(config)
    simulator = Simulator(config, {TEST_SYMBOL: ScriptedStrategy(BUY_THEN_EXIT)}, timeframe="1h", fill_listeners=(ledger.record,))
    for event in replay_feed({TEST_SYMBOL: candles_from_rows(ROUND_TRIP)}, 500):
        simulator.on_candle(event.symbol, event.history)
    buy = ledger.records[0]
    assert (buy.timestamp_ist, buy.timestamp_utc) == ("2024-01-01 07:30:00+0530", "2024-01-01 02:00:00+0000")
    assert (buy.financial_year, buy.tax_regime) == ("2023-24", "vda")
    assert buy.gst_amount == pytest.approx(0.18 * 20.2)
    assert buy.net_value == pytest.approx(20_200 + 20.2 * 1.18)


# -- metrics --------------------------------------------------------------------------------------


def test_trade_metrics_in_r_multiples(make_config):
    simulator, _, _ = simulate(make_config(), ROUND_TRIP, BUY_THEN_EXIT)
    trade = simulator.trades[0]
    assert trade.initial_risk == pytest.approx((101 - 95) * 200)
    assert trade.r_multiple == pytest.approx(1757.8 / 1200)

    metrics = compute_metrics(simulator.equity_curve(), simulator.trades, 100_000)
    assert metrics["expectancy_r"] == pytest.approx(1757.8 / 1200)
    assert metrics["avg_holding_days"] == pytest.approx(2 / 24)
    assert metrics["cost_drag_pct"] == pytest.approx(100 * 42.2 / 1800)
    assert metrics["profit_ex_top_trades"] == 0.0
    assert (metrics["t_stat"], metrics["payoff_ratio"]) == (0.0, 0.0)  # undefined with one trade


def test_equity_metrics_sortino_calmar_and_drawdown_duration():
    stamps = pd.date_range("2024-01-01", periods=6, freq="1D", tz="UTC")
    curve = pd.DataFrame({"timestamp": stamps, "equity": [100.0, 110.0, 99.0, 104.5, 108.0, 121.0]})
    metrics = compute_metrics(curve, [], 100.0)

    returns = np.array([0.10, -0.10, 99 / 99 * 104.5 / 99 - 1, 108 / 104.5 - 1, 121 / 108 - 1])
    downside = math.sqrt((np.minimum(returns, 0) ** 2).mean())
    assert metrics["sortino_ratio"] == pytest.approx(returns.mean() / downside * math.sqrt(365.25))
    assert metrics["max_drawdown_pct"] == pytest.approx(10.0)
    assert metrics["max_drawdown_days"] == 3.0  # under the 110 peak from day 1 until day 5
    assert metrics["annual_return_pct"] == pytest.approx(100 * (1.21 ** (365.25 / 5) - 1))
    assert metrics["calmar_ratio"] == pytest.approx(metrics["annual_return_pct"] / 10.0)


# -- DSR / PBO / gates ------------------------------------------------------------------------------


def test_deflated_sharpe_falls_as_the_trial_count_rises():
    returns = np.random.default_rng(0).normal(0.001, 0.01, 1000)
    sharpe = returns.mean() / returns.std(ddof=1)
    centred = (returns - returns.mean()) / returns.std()
    skew, kurtosis = (centred**3).mean(), (centred**4).mean()
    single = deflated_sharpe_ratio(returns)
    # One trial: the probabilistic Sharpe ratio against zero.
    z_score = sharpe * math.sqrt(999) / math.sqrt(1 - skew * sharpe + (kurtosis - 1) / 4 * sharpe**2)
    assert single == pytest.approx(NormalDist().cdf(z_score)) and single > 0.9
    assert expected_max_sharpe(0.0, 100) == 0.0 and expected_max_sharpe(0.01, 1) == 0.0
    # Expected best of 100 unskilled trials whose Sharpes have a 0.1 standard deviation: about 2.5 sigma.
    assert expected_max_sharpe(0.01, 100) == pytest.approx(0.2531, abs=1e-3)
    deflated = deflated_sharpe_ratio(returns, n_trials=100, trial_variance=0.01)
    assert deflated < 0.05 < single
    assert deflated_sharpe_ratio(np.zeros(100)) == 0.0
    assert deflated_sharpe_ratio(-returns) < 0.1


def test_pbo_is_low_for_a_real_edge_and_near_half_for_noise():
    rng = np.random.default_rng(1)
    noise = pd.DataFrame(rng.normal(0, 0.01, (800, 20)))
    assert 0.3 < probability_of_backtest_overfitting(noise, blocks=8) < 0.8

    edge = noise.copy()
    edge[0] += 0.005  # one configuration is genuinely better everywhere
    assert probability_of_backtest_overfitting(edge, blocks=8) == 0.0

    assert math.isnan(probability_of_backtest_overfitting(noise[[0]], blocks=8))
    assert math.isnan(probability_of_backtest_overfitting(noise.iloc[:10], blocks=8))


GOOD_METRICS = {
    "sharpe_ratio": 1.1,
    "max_drawdown_pct": 12.0,
    "trade_count": 260.0,
    "t_stat": 3.4,
    "post_tax_profit_factor": 1.4,
    "profit_ex_top_trades": 5_000.0,
    "cost_drag_pct": 20.0,
}


def test_gates_promote_only_when_every_gate_is_evaluated_and_passes(make_config):
    thresholds = make_config().validation
    full = {"out_of_sample": True, "pbo": 0.1, "wfe": 0.7, "positive_neighbour_share": 0.75}

    gates = evaluate_gates(GOOD_METRICS, thresholds, dsr=0.97, n_trials=6, **full)
    assert promoted(gates) and verdict(gates).startswith("PASSED all gates")
    assert len(gates) == 11

    in_sample_only = evaluate_gates(GOOD_METRICS, thresholds, dsr=0.97, n_trials=1, out_of_sample=False)
    assert not promoted(in_sample_only)
    assert verdict(in_sample_only) == "FLAGGED, not promoted: 0 gate(s) failed, 4 not run"

    for change in (
        {"dsr": 0.94},
        {"pbo": 0.25},
        {"wfe": 0.4},
        {"metrics": {**GOOD_METRICS, "sharpe_ratio": 0.5}},
        {"metrics": {**GOOD_METRICS, "max_drawdown_pct": 21.0}},
        {"metrics": {**GOOD_METRICS, "trade_count": 100.0}},
        {"metrics": {**GOOD_METRICS, "post_tax_profit_factor": 1.2}},
        {"metrics": {**GOOD_METRICS, "profit_ex_top_trades": -1.0}},
        {"positive_neighbour_share": 0.25},
    ):
        arguments = {"metrics": GOOD_METRICS, "dsr": 0.97, **full, **change}
        failed = evaluate_gates(arguments.pop("metrics"), thresholds, n_trials=6, **arguments)
        assert not promoted(failed) and "1 gate(s) failed" in verdict(failed), change


def test_trial_log_counts_distinct_configurations_per_research_question(tmp_path):
    log = TrialLog(tmp_path / "research" / "trials.csv")
    returns = pd.Series([0.01, -0.005, 0.02, 0.0])
    key = ("tsmom_trend", ["BTC/INR"], "1h", "BTC/INR:4:x")
    assert log.stats(*key) == (0, 0.0)

    log.record(*key, {"lookback": 20}, returns)
    log.record(*key, {"lookback": 20}, returns)  # identical configuration on identical data: logged once
    log.record(*key, {"lookback": 40}, returns * 2 - 0.01)
    log.record("donchian_breakout", ["BTC/INR"], "1h", "BTC/INR:4:x", {}, returns)
    count, variance = log.stats(*key)
    assert count == 2 and variance > 0
    assert log.stats("donchian_breakout", ["BTC/INR"], "1h", "BTC/INR:4:x") == (1, 0.0)

    candles = candles_from_rows(ROUND_TRIP)
    assert data_fingerprint({"A": candles}) == "A:6:202401010000-202401010500"


# -- walk-forward -----------------------------------------------------------------------------------


def test_parameter_grid_and_neighbours():
    grid = {"lookback": [20, 40, 60], "stop": [2.0, 3.0]}
    combos = parameter_grid(grid)
    assert len(combos) == 6 and combos[0] == {"lookback": 20, "stop": 2.0} and combos[3] == {"lookback": 40, "stop": 3.0}
    assert parameter_grid({}) == [{}]
    neighbours = grid_neighbours(grid)
    assert sorted(neighbours[0]) == [1, 2]  # (20, 2.0) -> (20, 3.0) and (40, 2.0)
    assert sorted(neighbours[3]) == [1, 2, 5]
    assert grid_neighbours({}) == [[]]


def synthetic_sweep() -> SweepResult:
    """Two parameter sets over 60 candles: set 0 earns early, set 1 earns late."""
    stamps = pd.date_range("2024-01-01", periods=60, freq="1h", tz="UTC")
    wiggle = np.tile([0.001, -0.001], 30)
    early = np.where(np.arange(60) < 30, 0.004, -0.002) + wiggle
    late = np.where(np.arange(60) < 30, -0.002, 0.004) + wiggle
    returns = pd.DataFrame({0: early, 1: late}, index=stamps)
    grid = {"lookback": [20, 40]}
    no_trades = BacktestResult(pd.DataFrame(), [], [], [], {}, "INR")
    return SweepResult(grid, parameter_grid(grid), [no_trades, no_trades], returns)


def test_walk_forward_selects_in_sample_and_stitches_out_of_sample_only():
    sweep = synthetic_sweep()
    report = walk_forward(sweep, 100_000, train_size=20, test_size=10)

    assert [fold.choice for fold in report.folds] == [0, 0, 0, 1]  # the choice lags the regime change
    assert [fold.params for fold in report.folds] == [{"lookback": 20}, {"lookback": 20}, {"lookback": 20}, {"lookback": 40}]
    assert len(report.equity_curve) == 40  # candles 20-59 only: no in-sample candle is ever reported
    assert report.equity_curve["timestamp"].iloc[0] == sweep.returns.index[20]

    expected = pd.concat([sweep.returns[0].iloc[20:50], sweep.returns[1].iloc[50:60]])
    assert report.equity_curve["equity"].iloc[-1] == pytest.approx(100_000 * (1 + expected).prod())
    assert report.folds[1].out_of_sample_return_pct < 0 < report.folds[1].in_sample_return_pct
    assert report.efficiency < 0.5  # out-of-sample far worse than in-sample

    with pytest.raises(ValueError, match="Not enough candles"):
        walk_forward(sweep, 100_000, train_size=50, test_size=20)


def test_run_sweep_backtests_every_combination(make_config, synthetic_candles):
    config = make_config(account={"starting_equity": 10_000_000})
    grid = {"fast_period": [5, 10], "atr_stop_mult": [2.0, 3.0]}
    sweep = run_sweep(config, {"BTC/INR": synthetic_candles}, "ema_trend", "1h", grid)

    assert len(sweep.params) == len(sweep.results) == 4
    assert sweep.returns.shape == (len(synthetic_candles) - 1, 4)
    assert len({tuple(result.metrics.values()) for result in sweep.results}) > 1  # parameters change outcomes
    share = sweep.positive_neighbour_share()
    assert share is not None and 0 <= share <= 1

    report = walk_forward(sweep, config.account.starting_equity, train_size=300, test_size=100)
    assert len(report.folds) == 2
    chosen = sweep.results[report.folds[0].choice]
    in_window = [trade for trade in chosen.trades if report.folds[0].test_start <= trade.entry_time <= report.folds[0].test_end]
    assert all(trade in report.trades for trade in in_window)
