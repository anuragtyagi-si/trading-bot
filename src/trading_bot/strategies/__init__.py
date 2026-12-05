"""Strategy interface, the research starter set (S1-S4) and the reference EMA/RSI strategies."""

from typing import Any

from trading_bot.instruments.specs import ContractSpec
from trading_bot.strategies.base import Side, Signal, Strategy
from trading_bot.strategies.donchian_breakout import DonchianBreakoutStrategy
from trading_bot.strategies.ema_trend import EmaTrendStrategy
from trading_bot.strategies.guarded_trend import GuardedTrendStrategy
from trading_bot.strategies.range_mean_reversion import RangeMeanReversionStrategy
from trading_bot.strategies.regime import Regime, RegimeFilter
from trading_bot.strategies.rsi_mean_reversion import RsiMeanReversionStrategy
from trading_bot.strategies.tsmom_trend import TsmomTrendStrategy

SIMPLE_STRATEGIES: dict[str, type[Strategy]] = {
    TsmomTrendStrategy.name: TsmomTrendStrategy,
    DonchianBreakoutStrategy.name: DonchianBreakoutStrategy,
    RangeMeanReversionStrategy.name: RangeMeanReversionStrategy,
    EmaTrendStrategy.name: EmaTrendStrategy,
    RsiMeanReversionStrategy.name: RsiMeanReversionStrategy,
}
STRATEGIES: tuple[str, ...] = (*SIMPLE_STRATEGIES, GuardedTrendStrategy.name)


def build_strategy(
    name: str,
    all_params: dict[str, dict[str, Any]],
    spec: ContractSpec,
    overrides: dict[str, Any] | None = None,
) -> Strategy:
    """Instantiate strategy ``name`` for the instrument ``spec``.

    ``all_params`` maps strategy names to their configured parameters; ``overrides``
    replaces individual parameters of ``name`` (used by parameter sweeps). The guarded
    strategy builds its ``base`` strategy from the same mapping.
    """
    if name not in STRATEGIES:
        raise ValueError(f"Unknown strategy '{name}'. Available: {', '.join(sorted(STRATEGIES))}")
    params = {**all_params.get(name, {}), **(overrides or {})}
    if name == GuardedTrendStrategy.name:
        base_name = params.pop("base", TsmomTrendStrategy.name)
        if base_name not in SIMPLE_STRATEGIES:
            raise ValueError(f"guarded_trend: base must be one of {', '.join(sorted(SIMPLE_STRATEGIES))}")
        base = SIMPLE_STRATEGIES[base_name](**all_params.get(base_name, {}))
        return GuardedTrendStrategy(base=base, asset_class=spec.asset_class, **params)
    return SIMPLE_STRATEGIES[name](**params)


__all__ = [
    "STRATEGIES",
    "DonchianBreakoutStrategy",
    "EmaTrendStrategy",
    "GuardedTrendStrategy",
    "RangeMeanReversionStrategy",
    "Regime",
    "RegimeFilter",
    "RsiMeanReversionStrategy",
    "Side",
    "Signal",
    "Strategy",
    "TsmomTrendStrategy",
    "build_strategy",
]
