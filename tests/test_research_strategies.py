"""Research starter strategies S1-S4, the regime filter and the higher-timeframe resampler."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from trading_bot.data.schema import resample_closed
from trading_bot.strategies import (
    DonchianBreakoutStrategy,
    GuardedTrendStrategy,
    RangeMeanReversionStrategy,
    Regime,
    RegimeFilter,
    Side,
    Signal,
    TsmomTrendStrategy,
    build_strategy,
)
from trading_bot.strategies.indicators import adx, donchian, percentile_rank, zscore

from conftest import ScriptedStrategy, candles_from_rows

REGIME = {"adx_period": 14, "vol_period": 10, "vol_lookback": 30, "slope_period": 20, "slope_lookback": 5}


def candles_from_closes(closes: np.ndarray, spread: float = 0.5, freq: str = "1h") -> pd.DataFrame:
    opens = np.concatenate([[closes[0]], closes[:-1]])
    rows = [
        (o, max(o, c) + spread, min(o, c) - spread, c) for o, c in zip(opens.tolist(), closes.tolist(), strict=True)
    ]
    return candles_from_rows(rows, freq=freq)


def trend(periods: int = 400, step: float = 1.0, start: float = 1000.0) -> pd.DataFrame:
    wobble = np.sin(np.arange(periods) / 3.0)
    return candles_from_closes(start + step * np.arange(periods) + wobble)


def oscillation(periods: int = 400, amplitude: float = 5.0, period: int = 24) -> pd.DataFrame:
    return candles_from_closes(1000 + amplitude * np.sin(2 * np.pi * np.arange(periods) / period), spread=2.0)


def noisy_range(periods: int = 400, drift: float = 0.0, seed: int = 2) -> pd.DataFrame:
    """Seeded noise around a level (plus an optional slow drift): directionless at the candle scale."""
    noise = np.random.default_rng(seed).normal(0.0, 3.0, periods)
    return candles_from_closes(1000 + drift * np.arange(periods) + noise, spread=2.0)


def signals(strategy, candles: pd.DataFrame) -> dict[int, Signal]:
    found = {}
    for end in range(1, len(candles) + 1):
        signal = strategy.on_candle(candles.iloc[:end])
        if signal.side is not Side.HOLD:
            found[end] = signal
    return found


# -- building blocks --------------------------------------------------------------------------------


def test_resample_closed_never_exposes_a_forming_bar():
    hourly = candles_from_closes(np.arange(100.0, 150.0), spread=0.0)  # 50 hourly candles from 00:00 UTC

    daily = resample_closed(hourly, "1d")
    assert len(daily) == 2  # the third day has only two candles so far
    assert daily["timestamp"].tolist() == [pd.Timestamp("2024-01-01T00:00Z"), pd.Timestamp("2024-01-02T00:00Z")]
    assert (daily["open"].iloc[0], daily["close"].iloc[0]) == (100.0, 123.0)
    assert (daily["high"].iloc[0], daily["low"].iloc[0]) == (123.0, 100.0)

    assert len(resample_closed(hourly.iloc[:48], "1d")) == 2  # the 23:00 candle completes the day
    assert len(resample_closed(hourly.iloc[:47], "1d")) == 1
    assert resample_closed(hourly, "1h") is hourly


def test_indicators_adx_donchian_zscore_and_percentile():
    assert adx(trend(), 14).iloc[-1] > 40
    assert adx(oscillation(), 14).iloc[-1] < adx(trend(), 14).iloc[-1]

    candles = candles_from_rows([(10, 12, 9, 11), (11, 15, 10, 14), (14, 14, 13, 13), (13, 20, 12, 19)])
    upper, lower = donchian(candles, 2)
    assert (upper.iloc[-1], lower.iloc[-1]) == (15, 10)  # previous two candles only

    scores = zscore(pd.Series([1.0, 2.0, 3.0, 4.0, 10.0]), 5)
    assert scores.iloc[-1] == pytest.approx((10 - 4) / np.std([1, 2, 3, 4, 10], ddof=1))
    assert percentile_rank(pd.Series([5.0, 1.0, 2.0, 3.0, 4.0]), 4) == 100.0
    assert np.isnan(percentile_rank(pd.Series([1.0, 2.0]), 4))


def test_regime_filter_separates_trend_range_and_warmup():
    regime = RegimeFilter(**REGIME)

    trending = regime.classify(trend())
    assert (trending.regime, trending.direction) == (Regime.TREND, 1)
    assert regime.classify(trend(step=-1.0, start=2000.0)).direction == -1

    ranging = regime.classify(noisy_range())
    assert ranging.regime is Regime.RANGE and abs(ranging.slope_atr) < 1

    assert regime.classify(trend(periods=20)).regime is Regime.NEUTRAL
    with pytest.raises(ValueError, match="adx_range <= adx_trend"):
        RegimeFilter(adx_trend=10, adx_range=20)


# -- S1 ---------------------------------------------------------------------------------------------

TSMOM = {"signal_timeframe": "1d", "lookback": 3, "ma_period": 5, "entry_ema_period": 10, "regime": REGIME}


def test_tsmom_goes_long_in_an_uptrend_and_reverses_when_the_bias_flips():
    up = 1000 + np.arange(240.0)
    down = up[-1] - 3.0 * np.arange(1, 121)
    candles = candles_from_closes(np.concatenate([up, down]) + np.sin(np.arange(360) / 3.0))
    strategy = TsmomTrendStrategy(**TSMOM)
    found = signals(strategy, candles)

    first_end, first = next(iter(found.items()))
    assert first.side is Side.BUY
    assert first_end == 6 * 24  # the candle that completes the sixth daily bar; no bias exists before
    close = candles["close"].iloc[first_end - 1]
    assert first.stop < close and first.trail_distance == pytest.approx(1.5 * (close - first.stop))

    reversal = [signal.side for end, signal in found.items() if end > 240]
    assert reversal[0] in (Side.EXIT_LONG, Side.SELL)  # either closes the long at the next open
    assert Side.SELL in reversal
    assert strategy.bias(candles.iloc[:200]) == 1 and strategy.bias(candles) == -1


def test_tsmom_regime_filter_blocks_entries_outside_trend():
    candles = noisy_range(drift=0.05)  # daily closes drift up, hourly candles are directionless
    filtered = signals(TsmomTrendStrategy(**TSMOM), candles)
    unfiltered = signals(TsmomTrendStrategy(**{**TSMOM, "regime_filter": False}), candles)

    entries = (Side.BUY, Side.SELL)
    assert any(signal.side in entries for signal in unfiltered.values())
    assert not any(signal.side in entries for signal in filtered.values())


# -- S2 ---------------------------------------------------------------------------------------------

DONCHIAN = {
    "channel_period": 20,
    "exit_period": 10,
    "compression_period": 10,
    "compression_lookback": 40,
    "compression_window": 5,
    "trend_timeframe": None,
}


def squeeze_then_breakout() -> pd.DataFrame:
    wide = 1000 + 20 * np.sin(np.arange(80) / 4.0)
    tight = 1000 + 1.0 * np.sin(np.arange(40) / 2.0)
    rally = 1000 + 6.0 * np.arange(1, 21)
    fade = rally[-1] - 8.0 * np.arange(1, 21)
    return candles_from_closes(np.concatenate([wide, tight, rally, fade]))


def test_donchian_buys_the_breakout_after_compression_and_exits_on_the_opposite_channel():
    candles = squeeze_then_breakout()
    found = signals(DonchianBreakoutStrategy(**DONCHIAN), candles)

    first_end, first = next((end, signal) for end, signal in found.items() if end > 120)
    assert first.side is Side.BUY and first_end <= 125
    assert candles["close"].iloc[first_end - 1] > candles["high"].iloc[first_end - 21 : first_end - 1].max()
    assert first.stop < candles["close"].iloc[first_end - 1] and first.trail_distance is None
    assert any(signal.side is Side.EXIT_LONG for end, signal in found.items() if end > 140)


def test_donchian_compression_filter_rejects_breakouts_from_wide_ranges():
    wide = 1000 + 20 * np.sin(np.arange(120) / 4.0)
    candles = candles_from_closes(np.concatenate([wide, wide[-1] + 12.0 * np.arange(1, 11)]))

    with_filter = signals(DonchianBreakoutStrategy(**DONCHIAN), candles)
    without_filter = signals(DonchianBreakoutStrategy(**{**DONCHIAN, "compression_percentile": 0}), candles)
    assert any(signal.side is Side.BUY for end, signal in without_filter.items() if end > 120)
    assert not any(signal.side is Side.BUY for end, signal in with_filter.items() if end > 120)


# -- S3 ---------------------------------------------------------------------------------------------


def test_range_mean_reversion_fades_extremes_only_in_a_range():
    params = {"lookback": 20, "entry_z": 1.5, "max_bars": 12, "regime": REGIME}
    strategy = RangeMeanReversionStrategy(**params)
    ranging = noisy_range()
    found = signals(strategy, ranging)

    end, buy = next((end, signal) for end, signal in found.items() if signal.side is Side.BUY)
    close = ranging["close"].iloc[end - 1]
    mean = ranging["close"].iloc[end - 20 : end].mean()
    assert close < mean
    assert buy.target == pytest.approx(mean) and buy.stop < close
    assert (buy.size_hint, buy.max_bars) == (0.5, 12)
    assert {Side.SELL, Side.EXIT_LONG, Side.EXIT_SHORT} <= {signal.side for signal in found.values()}

    falling = trend(periods=300, step=-2.0, start=3000.0)
    dip = falling.copy()
    dip.loc[250, ["low", "close"]] = dip.loc[250, "close"] - 60  # an extreme inside a strong trend
    dip.loc[251, ["open", "high"]] = [dip.loc[250, "close"], dip.loc[251, "high"]]
    assert not any(signal.side is Side.BUY for signal in signals(strategy, dip).values())
    unfiltered = RangeMeanReversionStrategy(**{**params, "regime_filter": False})
    assert any(signal.side is Side.BUY for signal in signals(unfiltered, dip).values())


# -- S4 ---------------------------------------------------------------------------------------------

ENTRY = Signal(Side.BUY, stop=95.0, reason="base entry")


def guarded(asset_class: str, script: dict[int, Signal], **guards) -> GuardedTrendStrategy:
    return GuardedTrendStrategy(base=ScriptedStrategy(script), asset_class=asset_class, **guards)


def test_event_guard_blocks_or_shrinks_gold_entries_whose_fill_candle_overlaps_an_event():
    candles = candles_from_rows([(100, 100, 100, 100)] * 6)  # hourly from 2024-01-01 00:00 UTC
    guard = {"events": ["2024-01-01T04:15:00Z"], "minutes_before": 30, "minutes_after": 30}
    script = {2: ENTRY, 3: ENTRY, 4: ENTRY, 5: ENTRY, 6: Signal(Side.FLAT)}

    blocked = signals(guarded("gold", script, event_guard=guard), candles)
    # Fill candles: 02:00, 03:00, 04:00, 05:00. The window 03:45-04:45 overlaps the 03:00 and 04:00 candles.
    assert {end: signal.side for end, signal in blocked.items()} == {2: Side.BUY, 5: Side.BUY, 6: Side.FLAT}

    shrunk = signals(guarded("gold", script, event_guard={**guard, "size_scalar": 0.5}), candles)
    assert shrunk[3].size_hint == 0.5 and "event guard" in shrunk[3].reason
    assert shrunk[2].size_hint == 1.0

    crypto = signals(guarded("crypto_perp", script, event_guard=guard), candles)
    assert set(crypto) == {2, 3, 4, 5, 6}  # the event guard covers gold only by default


def test_funding_guard_blocks_entries_against_extreme_funding():
    candles = candles_from_rows([(100, 100, 100, 100)] * 4)
    candles["funding_rate"] = [0.01, 0.08, 0.01, -0.08]
    long_script = {index: ENTRY for index in range(1, 5)}
    short_script = {index: Signal(Side.SELL, stop=105.0) for index in range(1, 5)}
    guard = {"max_adverse_rate_pct": 0.05}

    assert set(signals(guarded("crypto_perp", long_script, funding_guard=guard), candles)) == {1, 3, 4}
    assert set(signals(guarded("crypto_perp", short_script, funding_guard=guard), candles)) == {1, 2, 3}

    no_funding = candles.drop(columns="funding_rate")
    assert set(signals(guarded("crypto", long_script, funding_guard=guard), no_funding)) == {1, 2, 3, 4}


def test_all_strategies_build_from_the_shipped_config(default_raw_config):
    from trading_bot.config import parse_config

    config = parse_config(default_raw_config)
    assert config.strategy == "tsmom_trend"
    for name in config.strategies:
        strategy = build_strategy(name, config.strategies, config.spec("MCX:GOLDM"))
        assert strategy.name == name
    wrapped = build_strategy("guarded_trend", config.strategies, config.spec("MCX:GOLDM"))
    assert isinstance(wrapped.base, TsmomTrendStrategy) and wrapped.event_guard is not None
    assert build_strategy("guarded_trend", config.strategies, config.spec("BTC/USD:PERP")).event_guard is None
    override = build_strategy("tsmom_trend", config.strategies, config.spec("BTC/INR"), overrides={"lookback": 60})
    assert override.lookback == 60
