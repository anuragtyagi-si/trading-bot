"""Paper-trading engine.

Drives the same :class:`~trading_bot.backtest.simulator.Simulator` as the backtester, so
fills, fees, slippage, TDS, tick rounding, session gating and risk checks are identical.
Candles come either from stored data (replay) or from an exchange's public endpoint.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Iterable, Iterator

import pandas as pd

from trading_bot.backtest.engine import BacktestResult, build_simulator, collect_result
from trading_bot.backtest.feed import CandleEvent
from trading_bot.backtest.simulator import FillListener
from trading_bot.config.loader import Config
from trading_bot.data.schema import normalize_ohlcv, timeframe_to_timedelta
from trading_bot.execution.base import ExchangeAdapter

logger = logging.getLogger(__name__)


def live_candle_feed(
    adapter: ExchangeAdapter,
    symbols: list[str],
    timeframe: str,
    history_window: int,
    warmup_candles: int,
    poll_seconds: float,
    sleep: Callable[[float], None] = time.sleep,
    now: Callable[[], pd.Timestamp] = lambda: pd.Timestamp.now(tz="UTC"),
) -> Iterator[CandleEvent]:
    """Poll public candles and yield each candle once, only after it has closed.

    The first poll only primes indicator history; trading starts with candles that close
    after start-up. The still-forming candle is always excluded.
    """
    step = timeframe_to_timedelta(timeframe)
    history: dict[str, pd.DataFrame] = {}
    while True:
        for symbol in symbols:
            candles = adapter.fetch_ohlcv(symbol, timeframe, limit=warmup_candles)
            closed = candles[candles["timestamp"] + step <= now()]
            known = history.get(symbol)
            if known is None:
                history[symbol] = closed.tail(history_window).reset_index(drop=True)
                logger.info("primed history", extra={"event": "paper_warmup", "symbol": symbol, "rows": len(closed)})
                continue
            fresh = closed[closed["timestamp"] > known["timestamp"].iloc[-1]] if len(known) else closed
            for _, row in fresh.iterrows():
                known = normalize_ohlcv(pd.concat([known, row.to_frame().T])).tail(history_window)
                history[symbol] = known.reset_index(drop=True)
                yield CandleEvent(symbol, history[symbol])
        sleep(poll_seconds)


class PaperEngine:
    """Simulated trading against a candle feed. Never touches an order endpoint."""

    def __init__(
        self,
        config: Config,
        symbols: list[str],
        strategy_name: str | None = None,
        timeframe: str | None = None,
        fill_listeners: tuple[FillListener, ...] = (),
    ) -> None:
        self.simulator = build_simulator(config, symbols, strategy_name, "paper", timeframe, fill_listeners)

    def run(self, feed: Iterable[CandleEvent], max_candles: int | None = None) -> BacktestResult:
        """Consume ``feed`` until it ends, ``max_candles`` is reached or Ctrl-C is pressed."""
        processed = 0
        try:
            for event in feed:
                self.simulator.on_candle(event.symbol, event.history)
                processed += 1
                if max_candles is not None and processed >= max_candles:
                    break
        except KeyboardInterrupt:
            logger.info("paper trading interrupted by user", extra={"event": "paper_stop"})
        logger.info(
            "paper session finished",
            extra={"event": "paper_summary", "candles": processed, "equity": round(self.simulator.equity, 2)},
        )
        return collect_result(self.simulator)
