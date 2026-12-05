"""Data layer: schema normalisation, cache, CSV dialects and gold adapters."""

from __future__ import annotations

import pandas as pd
import pytest

from trading_bot.data import CandleCache, load_csv, normalize_ohlcv, timeframe_to_timedelta
from trading_bot.data.gold import CsvGoldAdapter, KiteMcxGoldDataAdapter
from trading_bot.data.schema import OHLCV_COLUMNS, SchemaError

STOOQ_XAUUSD = """Date,Open,High,Low,Close
2024-01-02,2062.98,2078.86,2056.03,2058.96
2024-01-03,2058.82,2065.91,2030.56,2041.42
2024-01-04,2041.16,2050.74,2036.07,2043.59
"""

MCX_BHAVCOPY = """Date,Instrument Name,Symbol,Expiry Date,Option Type,Strike Price,Open,High,Low,Close,Previous Close,Volume(Lots),Volume(In 000's),Value(Lacs),Open Interest(Lots)
02 Jan 2024,FUTCOM,GOLD,05 Feb 2024,-,0,63300,63500,63100,63350,63203,5200,5.2 KGS,329000,14500
02 Jan 2024,FUTCOM,GOLD,05 Apr 2024,-,0,63700,63900,63600,63780,63650,410,0.41 KGS,26100,2100
02 Jan 2024,FUTCOM,GOLDM,05 Jan 2024,-,0,63150,63300,63000,63200,63100,9000,0.9 KGS,56900,8000
02 Jan 2024,OPTFUT,GOLD,29 Jan 2024,CE,63000,900,950,850,910,880,100,0.1 KGS,6400,300
03 Jan 2024,FUTCOM,GOLD,05 Feb 2024,-,0,63350,63400,62500,62650,63350,6100,6.1 KGS,383000,14900
03 Jan 2024,FUTCOM,GOLD,05 Apr 2024,-,0,63800,63850,63000,63100,63780,500,0.5 KGS,31700,2200
"""


def test_normalize_sorts_dedups_and_forces_utc():
    frame = pd.DataFrame(
        {
            "timestamp": ["2024-01-01 02:00", "2024-01-01 01:00", "2024-01-01 01:00"],
            "open": [3, 1, 2],
            "high": [4, 2, 3],
            "low": [2, 0.5, 1],
            "close": ["3.5", "1.5", "2.5"],
            "volume": [1, None, 5],
            "extra": [0, 0, 0],
        }
    )
    candles = normalize_ohlcv(frame)
    assert list(candles.columns) == OHLCV_COLUMNS
    assert str(candles["timestamp"].dt.tz) == "UTC"
    assert candles["close"].tolist() == [2.5, 3.5]  # the later duplicate wins, sorted ascending
    assert candles["volume"].tolist() == [5.0, 1.0]


@pytest.mark.parametrize(
    "bad",
    [
        {"open": [0.0]},  # non-positive price
        {"high": [0.5]},  # high below open/close
        {"close": ["n/a"]},  # non-numeric
    ],
)
def test_normalize_rejects_invalid_candles(bad):
    row = {"timestamp": ["2024-01-01"], "open": [1.0], "high": [2.0], "low": [0.9], "close": [1.5], "volume": [1.0]}
    with pytest.raises(SchemaError):
        normalize_ohlcv(pd.DataFrame({**row, **bad}))
    with pytest.raises(SchemaError, match="missing column"):
        normalize_ohlcv(pd.DataFrame(row).drop(columns="close"))


def test_timeframe_parsing():
    assert timeframe_to_timedelta("15m") == pd.Timedelta(minutes=15)
    assert timeframe_to_timedelta("1d") == pd.Timedelta(days=1)
    with pytest.raises(SchemaError):
        timeframe_to_timedelta("1x")


def test_cache_round_trip_and_merge(tmp_path, synthetic_candles):
    cache = CandleCache(tmp_path / "cache")
    assert cache.load("coindcx", "BTC/INR", "1h") is None

    path = cache.save("coindcx", "BTC/INR", "1h", synthetic_candles.iloc[:100])
    assert path == tmp_path / "cache" / "coindcx" / "BTC-INR_1h.csv"
    cache.save("coindcx", "BTC/INR", "1h", synthetic_candles.iloc[50:150])  # overlapping fetch

    loaded = cache.load("coindcx", "BTC/INR", "1h")
    pd.testing.assert_frame_equal(loaded, synthetic_candles.iloc[:150])


def test_generic_csv_with_epoch_milliseconds(tmp_path):
    path = tmp_path / "generic.csv"
    path.write_text("Timestamp,Open,High,Low,Close,Volume\n1704067200000,100,102,99,101,5\n1704070800000,101,103,100,102,6\n")
    candles = load_csv(path)
    assert candles["timestamp"].tolist() == [pd.Timestamp("2024-01-01T00:00Z"), pd.Timestamp("2024-01-01T01:00Z")]
    assert candles["close"].tolist() == [101.0, 102.0]


def test_stooq_xauusd_daily_csv(tmp_path):
    path = tmp_path / "xauusd_d.csv"
    path.write_text(STOOQ_XAUUSD)
    candles = load_csv(path)  # auto-detected
    assert len(candles) == 3
    assert candles["timestamp"].iloc[0] == pd.Timestamp("2024-01-02T00:00Z")
    assert candles["close"].iloc[-1] == 2043.59
    assert (candles["volume"] == 0).all()  # Stooq spot gold has no volume


def test_mcx_bhavcopy_csv_builds_front_month_series(tmp_path):
    path = tmp_path / "bhavcopy.csv"
    path.write_text(MCX_BHAVCOPY)

    gold = load_csv(path, symbol="GOLD")  # auto-detected; options and GOLDM rows are ignored
    assert gold["close"].tolist() == [63350.0, 62650.0]  # nearest expiry (Feb) each day
    assert gold["volume"].tolist() == [5200.0, 6100.0]
    # Daily candles are stamped at the 09:00 IST session open.
    assert gold["timestamp"].iloc[0] == pd.Timestamp("2024-01-02 09:00", tz="Asia/Kolkata")

    assert load_csv(path, symbol="GOLDM")["close"].tolist() == [63200.0]
    with pytest.raises(SchemaError, match="need a symbol"):
        load_csv(path)
    with pytest.raises(SchemaError, match="No futures rows"):
        load_csv(path, symbol="SILVER")


def test_gold_adapters(tmp_path):
    path = tmp_path / "bhavcopy.csv"
    path.write_text(MCX_BHAVCOPY)
    adapter = CsvGoldAdapter(path)
    candles = adapter.fetch_ohlcv("MCX:GOLD", "1d", start=pd.Timestamp("2024-01-03T00:00Z"))
    assert candles["close"].tolist() == [62650.0]

    with pytest.raises(NotImplementedError, match="Kite Connect is a paid API"):
        KiteMcxGoldDataAdapter().fetch_ohlcv("MCX:GOLD", "1d")
