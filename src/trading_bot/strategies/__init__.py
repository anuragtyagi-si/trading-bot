"""Strategy interface and the starter strategies."""

from typing import Any

from trading_bot.strategies.base import Side, Signal, Strategy
from trading_bot.strategies.ema_trend import EmaTrendStrategy
from trading_bot.strategies.rsi_mean_reversion import RsiMeanReversionStrategy

STRATEGIES: dict[str, type[Strategy]] = {
    EmaTrendStrategy.name: EmaTrendStrategy,
    RsiMeanReversionStrategy.name: RsiMeanReversionStrategy,
}


def build_strategy(name: str, params: dict[str, Any]) -> Strategy:
    """Instantiate the strategy registered as ``name`` with config-supplied ``params``."""
    try:
        strategy_cls = STRATEGIES[name]
    except KeyError as exc:
        raise ValueError(f"Unknown strategy '{name}'. Available: {', '.join(sorted(STRATEGIES))}") from exc
    return strategy_cls(**params)


__all__ = [
    "STRATEGIES",
    "EmaTrendStrategy",
    "RsiMeanReversionStrategy",
    "Side",
    "Signal",
    "Strategy",
    "build_strategy",
]
