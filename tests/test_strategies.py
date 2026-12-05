"""Strategy signals on synthetic series."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from trading_bot.strategies import EmaTrendStrategy, RsiMeanReversionStrategy, Side, Signal, build_strategy
from trading_bot.strategies.indicators import atr, ema, rsi

from conftest import TEST_SYMBOL, candles_from_rows


def candles_from_closes(closes: np.ndarray, spread: float = 0.5) -> pd.DataFrame:
    opens = np.concatenate([[closes[0]], closes[:-1]])
    rows = [
        (o, max(o, c) + spread, min(o, c) - spread, c) for o, c in zip(opens.tolist(), closes.tolist(), strict=True)
    ]
    return candles_from_rows(rows)


def signals_over_time(strategy, candles: pd.DataFrame) -> dict[int, Signal]:
    """Run the strategy on every prefix, exactly as the engine would."""
    signals = {}
    for end in range(1, len(candles) + 1):
        signal = strategy.on_candle(candles.iloc[:end])
        if signal.side is not Side.HOLD:
            signals[end - 1] = signal
    return signals


@pytest.fixture
def v_shaped() -> pd.DataFrame:
    """60 candles falling 200 -> 141, then 60 candles rising."""
    return candles_from_closes(np.concatenate([np.linspace(200, 141, 60), np.linspace(142, 260, 60)]))


def test_ema_crossover_buys_once_after_trend_turns_up(v_shaped):
    strategy = EmaTrendStrategy(fast_period=5, slow_period=20, atr_period=14, atr_stop_mult=2.0, atr_trail_mult=3.0)
    signals = signals_over_time(strategy, v_shaped)

    assert [signal.side for signal in signals.values()] == [Side.BUY]
    index, signal = next(iter(signals.items()))
    assert 60 <= index < 80  # shortly after the turn at candle 60

    history = v_shaped.iloc[: index + 1]
    spread = ema(history["close"], 5) - ema(history["close"], 20)
    assert spread.iloc[-2] <= 0 < spread.iloc[-1]
    volatility = atr(history, 14).iloc[-1]
    close = history["close"].iloc[-1]
    assert signal.stop == pytest.approx(close - 2.0 * volatility)
    assert signal.trail_distance == pytest.approx(3.0 * volatility)
    assert signal.stop < close


def test_ema_crossover_sells_when_trend_turns_down(v_shaped):
    inverted = candles_from_closes(400 - v_shaped["close"].to_numpy())
    strategy = EmaTrendStrategy(fast_period=5, slow_period=20, atr_trail_mult=0)
    signals = signals_over_time(strategy, inverted)

    assert [signal.side for signal in signals.values()] == [Side.SELL]
    index, signal = next(iter(signals.items()))
    assert signal.stop > inverted["close"].iloc[index]
    assert signal.trail_distance is None


def test_ema_holds_during_warmup_and_steady_trend():
    strategy = EmaTrendStrategy(fast_period=5, slow_period=20)
    rising = candles_from_closes(np.linspace(100, 200, 80))
    assert strategy.on_candle(rising.iloc[:10]).side is Side.HOLD
    assert signals_over_time(strategy, rising) == {}


@pytest.fixture
def oscillation() -> pd.DataFrame:
    """Sine wave around 100 with amplitude 10 and a 40-candle period."""
    return candles_from_closes(100 + 10 * np.sin(2 * np.pi * np.arange(200) / 40))


def test_rsi_buys_oversold_sells_overbought_and_exits_at_midline(oscillation):
    strategy = RsiMeanReversionStrategy(rsi_period=14, oversold=30, overbought=70, exit_level=50)
    signals = signals_over_time(strategy, oscillation)
    strength = rsi(oscillation["close"], 14)

    buys = [index for index, signal in signals.items() if signal.side is Side.BUY]
    sells = [index for index, signal in signals.items() if signal.side is Side.SELL]
    exits = [index for index, signal in signals.items() if signal.side is Side.FLAT]
    assert len(buys) >= 3 and len(sells) >= 3 and len(exits) >= 6

    for index in buys:
        assert strength.iloc[index] < 30 <= strength.iloc[index - 1]
        assert signals[index].stop < oscillation["close"].iloc[index]
    for index in sells:
        assert strength.iloc[index] > 70 >= strength.iloc[index - 1]
        assert signals[index].stop > oscillation["close"].iloc[index]

    # Entries alternate with a midline exit in between: BUY -> FLAT -> SELL -> FLAT -> ...
    sequence = [signals[index].side for index in sorted(signals)]
    entries = [side for side in sequence if side is not Side.FLAT]
    assert all(first is not second for first, second in zip(entries, entries[1:], strict=False))
    for first, second in zip(sequence, sequence[1:], strict=False):
        assert (first is Side.FLAT) != (second is Side.FLAT)


def test_rsi_atr_stop_and_target_distances(oscillation):
    strategy = RsiMeanReversionStrategy(atr_stop_mult=2.0, atr_target_mult=3.0)
    signals = signals_over_time(strategy, oscillation)
    index = next(index for index, signal in signals.items() if signal.side is Side.BUY)
    history = oscillation.iloc[: index + 1]
    close, volatility = history["close"].iloc[-1], atr(history, 14).iloc[-1]
    assert signals[index].stop == pytest.approx(close - 2.0 * volatility)
    assert signals[index].target == pytest.approx(close + 3.0 * volatility)


def test_rsi_trend_filter_blocks_counter_trend_entries():
    downtrend = candles_from_closes(300 - 0.5 * np.arange(300) + 10 * np.sin(2 * np.pi * np.arange(300) / 40))
    unfiltered = signals_over_time(RsiMeanReversionStrategy(trend_filter=False), downtrend)
    filtered = signals_over_time(RsiMeanReversionStrategy(trend_filter=True, trend_period=100), downtrend)

    assert any(signal.side is Side.BUY for signal in unfiltered.values())
    assert not any(signal.side is Side.BUY for signal in filtered.values())


def test_strategies_are_built_from_config_params(make_config):
    config = make_config(strategies={"ema_trend": {"fast_period": 8, "slow_period": 21}})
    strategy = build_strategy("ema_trend", config.strategies, config.spec(TEST_SYMBOL))
    assert isinstance(strategy, EmaTrendStrategy)
    assert (strategy.fast_period, strategy.slow_period, strategy.atr_stop_mult) == (8, 21, 2.0)
    with pytest.raises(ValueError, match="Unknown strategy"):
        build_strategy("martingale", {}, config.spec(TEST_SYMBOL))
    with pytest.raises(ValueError, match="fast_period < slow_period"):
        EmaTrendStrategy(fast_period=50, slow_period=20)


def test_signal_size_hint_cannot_exceed_full_risk_budget():
    with pytest.raises(ValueError, match="size_hint"):
        Signal(side=Side.BUY, size_hint=2.0, stop=1.0)
