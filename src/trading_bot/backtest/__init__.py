"""Event-driven backtesting: simulator, metrics and walk-forward helpers."""

from trading_bot.backtest.engine import BacktestResult, run_backtest
from trading_bot.backtest.metrics import compute_metrics
from trading_bot.backtest.models import Fill, Position, Trade
from trading_bot.backtest.simulator import Simulator
from trading_bot.backtest.walk_forward import WalkForwardWindow, walk_forward_splits

__all__ = [
    "BacktestResult",
    "Fill",
    "Position",
    "Simulator",
    "Trade",
    "WalkForwardWindow",
    "compute_metrics",
    "run_backtest",
    "walk_forward_splits",
]
