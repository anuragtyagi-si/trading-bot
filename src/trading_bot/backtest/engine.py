"""Backtest runner: replays stored candles through the simulator."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from trading_bot.backtest.feed import replay_feed
from trading_bot.backtest.metrics import compute_metrics
from trading_bot.backtest.models import Fill, Position, Trade
from trading_bot.backtest.simulator import FillListener, Simulator
from trading_bot.config.loader import Config
from trading_bot.strategies import build_strategy


@dataclass(frozen=True)
class BacktestResult:
    """Everything produced by a simulation run."""

    equity_curve: pd.DataFrame
    trades: list[Trade]
    fills: list[Fill]
    open_positions: list[Position]
    metrics: dict[str, float]
    currency: str


def build_simulator(
    config: Config,
    symbols: list[str],
    strategy_name: str | None = None,
    mode: str = "backtest",
    timeframe: str | None = None,
    fill_listeners: tuple[FillListener, ...] = (),
    params: dict[str, Any] | None = None,
) -> Simulator:
    """Create a simulator running one instance of the chosen strategy per symbol.

    ``params`` overrides individual configured strategy parameters (used by sweeps).
    """
    name = strategy_name or config.strategy
    strategies = {
        symbol: build_strategy(name, config.strategies, config.spec(symbol), overrides=params) for symbol in symbols
    }
    return Simulator(config, strategies, mode=mode, timeframe=timeframe, fill_listeners=fill_listeners)


def collect_result(simulator: Simulator) -> BacktestResult:
    """Snapshot a simulator's state into a :class:`BacktestResult`."""
    equity_curve = simulator.equity_curve()
    return BacktestResult(
        equity_curve=equity_curve,
        trades=list(simulator.trades),
        fills=list(simulator.fills),
        open_positions=list(simulator.positions.values()),
        metrics=compute_metrics(equity_curve, simulator.trades, simulator.starting_equity),
        currency=simulator.currency,
    )


def run_backtest(
    config: Config,
    data: dict[str, pd.DataFrame],
    strategy_name: str | None = None,
    timeframe: str | None = None,
    fill_listeners: tuple[FillListener, ...] = (),
    params: dict[str, Any] | None = None,
) -> BacktestResult:
    """Backtest ``strategy_name`` over ``data`` (symbol -> unified OHLCV candles).

    Positions still open at the end are left open and marked at the last close; they are
    reported in ``open_positions`` and are not counted as trades. ``params`` overrides
    individual strategy parameters.
    """
    simulator = build_simulator(config, list(data), strategy_name, "backtest", timeframe, fill_listeners, params)
    for event in replay_feed(data, config.backtest.history_window):
        simulator.on_candle(event.symbol, event.history)
    return collect_result(simulator)
