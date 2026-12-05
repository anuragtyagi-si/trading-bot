"""Execution layer: exchange adapter interface, India-first adapters and the paper engine."""

from trading_bot.execution.base import ExchangeAdapter, OrderRequest
from trading_bot.execution.coindcx import CoinDCXAdapter
from trading_bot.execution.coinswitch import CoinSwitchAdapter
from trading_bot.execution.delta_india import DeltaIndiaAdapter
from trading_bot.execution.kite_mcx import KiteMcxAdapter
from trading_bot.execution.live_guard import LiveTradingRefused, assert_live_trading_allowed
from trading_bot.execution.paper import PaperEngine
from trading_bot.execution.zebpay import ZebPayAdapter

ADAPTERS: dict[str, type[ExchangeAdapter]] = {
    DeltaIndiaAdapter.name: DeltaIndiaAdapter,
    CoinDCXAdapter.name: CoinDCXAdapter,
    CoinSwitchAdapter.name: CoinSwitchAdapter,
    ZebPayAdapter.name: ZebPayAdapter,
    KiteMcxAdapter.name: KiteMcxAdapter,
}


def build_adapter(name: str) -> ExchangeAdapter:
    """Instantiate the adapter registered as ``name`` (no credentials are passed)."""
    try:
        return ADAPTERS[name]()
    except KeyError as exc:
        raise ValueError(f"Unknown exchange '{name}'. Available: {', '.join(sorted(ADAPTERS))}") from exc


__all__ = [
    "ADAPTERS",
    "CoinDCXAdapter",
    "CoinSwitchAdapter",
    "DeltaIndiaAdapter",
    "ExchangeAdapter",
    "KiteMcxAdapter",
    "LiveTradingRefused",
    "OrderRequest",
    "PaperEngine",
    "ZebPayAdapter",
    "assert_live_trading_allowed",
    "build_adapter",
]
