"""Event-driven backtesting: simulator, metrics, walk-forward validation and promotion gates."""

from trading_bot.backtest.engine import BacktestResult, run_backtest
from trading_bot.backtest.metrics import compute_metrics
from trading_bot.backtest.models import Fill, Position, Trade
from trading_bot.backtest.simulator import Simulator
from trading_bot.backtest.validation import (
    GateResult,
    TrialLog,
    deflated_sharpe_ratio,
    evaluate_gates,
    probability_of_backtest_overfitting,
)
from trading_bot.backtest.walk_forward import WalkForwardWindow, run_sweep, walk_forward, walk_forward_splits

__all__ = [
    "BacktestResult",
    "Fill",
    "GateResult",
    "Position",
    "Simulator",
    "Trade",
    "TrialLog",
    "WalkForwardWindow",
    "compute_metrics",
    "deflated_sharpe_ratio",
    "evaluate_gates",
    "probability_of_backtest_overfitting",
    "run_backtest",
    "run_sweep",
    "walk_forward",
    "walk_forward_splits",
]
