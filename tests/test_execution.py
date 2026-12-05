"""Paper engine, MCX session/tick rules, exchange adapters and the live-trading gate."""

from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from trading_bot.backtest import run_backtest
from trading_bot.backtest.feed import replay_feed
from trading_bot.config import ConfigError
from trading_bot.data.cache import CandleCache
from trading_bot.execution import (
    DeltaIndiaAdapter,
    ADAPTERS,
    CoinDCXAdapter,
    ExchangeAdapter,
    LiveTradingRefused,
    OrderRequest,
    PaperEngine,
    assert_live_trading_allowed,
    build_adapter,
)
from trading_bot.execution.paper import live_candle_feed
from trading_bot.instruments import WeeklySessionCalendar
from trading_bot.strategies import Side, Signal

from conftest import ScriptedStrategy, candles_from_rows

HOUR = pd.Timedelta(hours=1)
GOLDM = "MCX:GOLDM"


# -- paper engine --------------------------------------------------------------------------


def test_paper_engine_matches_backtester_on_replayed_candles(make_config, synthetic_candles):
    config = make_config(strategies={"ema_trend": {"fast_period": 5, "slow_period": 20}})
    data = {"BTC/INR": synthetic_candles}
    backtest = run_backtest(config, data, "ema_trend", "1h")
    paper = PaperEngine(config, ["BTC/INR"], "ema_trend", "1h").run(replay_feed(data, config.backtest.history_window))

    assert len(paper.trades) == len(backtest.trades) > 0
    assert [trade.net_pnl for trade in paper.trades] == [trade.net_pnl for trade in backtest.trades]
    assert paper.metrics == backtest.metrics
    assert {fill.mode for fill in paper.fills} == {"paper"}
    assert all(fill.order_id.startswith("paper-") for fill in paper.fills)


def test_paper_engine_simulates_inr_pairs_together_and_respects_max_candles(make_config, synthetic_candles):
    config = make_config(strategies={"ema_trend": {"fast_period": 5, "slow_period": 20}})
    data = {"BTC/INR": synthetic_candles, "ETH/INR": synthetic_candles.assign(volume=2.0)}
    engine = PaperEngine(config, list(data), "ema_trend", "1h")
    result = engine.run(replay_feed(data, config.backtest.history_window), max_candles=500)

    assert len(result.equity_curve) == 250
    assert {fill.symbol for fill in result.fills} == {"BTC/INR", "ETH/INR"}
    assert result.currency == "INR"


def test_paper_fills_use_inr_tick_size(make_config, synthetic_candles):
    config = make_config(
        strategies={"ema_trend": {"fast_period": 5, "slow_period": 20}}, backtest={"slippage_bps": 7}
    )
    result = run_backtest(config, {"BTC/INR": synthetic_candles}, "ema_trend", "1h")
    assert result.fills
    for fill in result.fills:
        assert round(fill.price * 10, 6) == round(fill.price * 10)  # 0.1 INR tick


class FakeAdapter(CoinDCXAdapter):
    """Serves a growing window of candles, the last of which is still forming."""

    def __init__(self, candles: pd.DataFrame) -> None:
        super().__init__()
        self.candles = candles
        self.visible = 5

    def fetch_ohlcv(self, symbol, timeframe, limit=500, since=None):
        return self.candles.iloc[: self.visible]


def test_live_feed_yields_only_closed_candles_once(synthetic_candles):
    adapter = FakeAdapter(synthetic_candles)
    clock = {"now": synthetic_candles["timestamp"][4] + pd.Timedelta(minutes=10)}  # candle 4 is forming

    def advance(_seconds: float) -> None:
        adapter.visible += 1
        clock["now"] += HOUR

    feed = live_candle_feed(adapter, ["BTC/INR"], "1h", 500, 300, 30, sleep=advance, now=lambda: clock["now"])
    events = [next(feed) for _ in range(3)]

    # Candles 0-3 only prime history; candle 4 is yielded once it has closed, then 5 and 6.
    assert [event.history["timestamp"].iloc[-1] for event in events] == list(synthetic_candles["timestamp"][4:7])
    assert [len(event.history) for event in events] == [5, 6, 7]


# -- MCX session hours and tick size ----------------------------------------------------------


def test_mcx_calendar_hours_weekends_and_holidays(make_config):
    config = make_config(sessions={"mcx": {"holidays": ["2024-01-26"]}})
    calendar = config.calendar(GOLDM)
    assert isinstance(calendar, WeeklySessionCalendar)
    assert date(2024, 1, 26) in calendar.holidays

    def is_open(ist: str, timeframe: pd.Timedelta = HOUR) -> bool:
        return calendar.is_open(pd.Timestamp(ist, tz="Asia/Kolkata").tz_convert("UTC"), timeframe)

    assert is_open("2024-01-01 09:00")  # Monday open
    assert is_open("2024-01-01 23:29")
    assert not is_open("2024-01-01 23:30")  # session closed
    assert not is_open("2024-01-01 08:59")
    assert not is_open("2024-01-06 12:00")  # Saturday
    assert not is_open("2024-01-26 12:00")  # configured holiday
    # Daily candles are stamped outside session hours but are tradable on trading days.
    assert is_open("2024-01-01 05:30", pd.Timedelta(days=1))
    assert not is_open("2024-01-06 05:30", pd.Timedelta(days=1))


def test_mcx_orders_wait_for_the_next_session_and_round_to_tick(make_config):
    config = make_config(account={"starting_equity": 1_000_000}, backtest={"slippage_bps": 5})
    # Hourly candles from Friday 21:00 IST through Monday 10:00 IST (62 candles, all hours).
    start = pd.Timestamp("2024-01-05 21:00", tz="Asia/Kolkata").tz_convert("UTC")
    rows = [(72_000 + i, 72_050 + i, 71_950 + i, 72_010 + i) for i in range(62)]
    candles = candles_from_rows(rows, start=start.isoformat())
    # Signal on the Friday 23:00 IST candle (3rd candle): the next candles are outside the session.
    # Close 72,012 with stop 71,512: 1% of 1,000,000 / (500 * 10 multiplier) = 2 lots.
    strategy = ScriptedStrategy({3: Signal(Side.BUY, stop=71_512.0)})
    engine = PaperEngine(config, [GOLDM], timeframe="1h")
    engine.simulator.strategies[GOLDM] = strategy
    result = engine.run(replay_feed({GOLDM: candles}, 500))

    assert len(result.fills) == 1
    fill = result.fills[0]
    monday_open = pd.Timestamp("2024-01-08 09:00", tz="Asia/Kolkata").tz_convert("UTC")
    assert fill.timestamp == monday_open  # not Friday 23:30+, not the weekend
    monday_candle = candles[candles["timestamp"] == monday_open].iloc[0]
    # 72,060 * 1.0005 = 72,096.03 -> rounded up to the 1 INR tick.
    assert monday_candle["open"] == 72_060
    assert fill.price == 72_097.0
    assert fill.quantity == 2  # lots


def test_mcx_stop_is_not_triggered_outside_session(make_config):
    config = make_config(account={"starting_equity": 1_000_000})
    start = pd.Timestamp("2024-01-01 21:00", tz="Asia/Kolkata").tz_convert("UTC")
    rows = [(72_000, 72_050, 71_950, 72_000)] * 3  # 21:00, 22:00, 23:00 IST (entry fills at 23:00)
    rows += [(71_000, 71_000, 70_000, 70_500)] * 9  # 00:00-08:00 IST: off-session prints below the stop
    rows += [(71_900, 71_950, 71_850, 71_900)] * 2  # 09:00, 10:00 IST: back above the stop
    candles = candles_from_rows(rows, start=start.isoformat())
    engine = PaperEngine(config, [GOLDM], timeframe="1h")
    engine.simulator.strategies[GOLDM] = ScriptedStrategy({2: Signal(Side.BUY, stop=71_500.0)})
    result = engine.run(replay_feed({GOLDM: candles}, 500))

    assert len(result.fills) == 1  # entry only: the off-session dip never stopped the position out
    assert len(result.open_positions) == 1


def test_mcx_contract_specs_are_configurable(make_config):
    spec = make_config().spec("MCX:GOLD")
    assert (spec.contract_multiplier, spec.tick_size, spec.qty_step) == (100, 1, 1)
    assert spec.price_quotation == "INR per 10 g"
    assert spec.session == "mcx" and spec.expiry_note
    assert spec.notional(1, 72_000) == 7_200_000  # 1 kg at 72,000 per 10 g

    custom = make_config(instruments={"MCX:GOLD": {"tick_size": 5, "contract_multiplier": 50}}).spec("MCX:GOLD")
    assert custom.round_price(72_003, adverse_for_buy=True) == 72_005
    assert custom.round_price(72_003, adverse_for_buy=False) == 72_000
    with pytest.raises(ConfigError, match="tick_size must be > 0"):
        make_config(instruments={"MCX:GOLD": {"tick_size": 0}})


# -- adapters ------------------------------------------------------------------------------------


def test_adapter_registry_is_india_first():
    assert set(ADAPTERS) == {"delta_india", "coindcx", "coinswitch", "zebpay", "kite_mcx"}
    for name in ADAPTERS:
        assert isinstance(build_adapter(name), ExchangeAdapter)
    with pytest.raises(ValueError, match="Unknown exchange"):
        build_adapter("some-offshore-venue")


@pytest.mark.parametrize("name", sorted(ADAPTERS))
def test_no_adapter_can_place_cancel_or_query_orders(name):
    adapter = build_adapter(name)
    order = OrderRequest(symbol="BTC/INR", side="BUY", quantity=0.001)
    with pytest.raises(NotImplementedError):
        adapter.create_order(order)
    with pytest.raises(NotImplementedError):
        adapter.cancel_order("1", "BTC/INR")
    with pytest.raises(NotImplementedError):
        adapter.fetch_order_status("1", "BTC/INR")
    with pytest.raises(NotImplementedError):
        adapter.get_balance()


@pytest.mark.parametrize("name", ["coinswitch", "zebpay", "kite_mcx"])
def test_stub_adapters_explain_themselves(name):
    with pytest.raises(NotImplementedError, match="not implemented"):
        build_adapter(name).fetch_ohlcv("BTC/INR", "1h")


def test_coindcx_rest_market_data_is_parsed_into_unified_schema(monkeypatch):
    adapter = CoinDCXAdapter()
    monkeypatch.setattr(CoinDCXAdapter, "uses_ccxt", staticmethod(lambda: False))
    requested: list[str] = []

    def fake_get_json(url: str):
        requested.append(url)
        if "markets_details" in url:
            return [{"target_currency_short_name": "BTC", "base_currency_short_name": "INR", "pair": "I-BTC_INR"}]
        if len(requested) > 2:
            return []
        return [  # CoinDCX returns newest first
            {"open": 102.0, "high": 104.0, "low": 101.0, "close": 103.0, "volume": 2.0, "time": 1_704_070_800_000},
            {"open": 100.0, "high": 102.5, "low": 99.0, "close": 102.0, "volume": 1.5, "time": 1_704_067_200_000},
        ]

    monkeypatch.setattr(adapter, "_get_json", fake_get_json)
    candles = adapter.fetch_ohlcv("BTC/INR", "1h", limit=10)

    assert list(candles.columns) == ["timestamp", "open", "high", "low", "close", "volume"]
    assert candles["timestamp"].tolist() == [pd.Timestamp("2024-01-01T00:00Z"), pd.Timestamp("2024-01-01T01:00Z")]
    assert candles["close"].tolist() == [102.0, 103.0]
    assert "pair=I-BTC_INR" in requested[1] and "interval=1h" in requested[1]
    with pytest.raises(ValueError, match="does not list a market"):
        adapter.pair_code("DOGE/INR")
    with pytest.raises(ValueError, match="public candles support"):
        adapter.fetch_ohlcv("BTC/INR", "4h")


def test_delta_india_public_candles_carry_funding_and_orders_stay_disabled(monkeypatch):
    adapter = DeltaIndiaAdapter()
    requested: list[str] = []

    def fake_get_json(url: str):
        requested.append(url)
        if "FUNDING%3ABTCUSD" in url:  # funding prints only on the first candle
            return [{"time": 1_704_067_200, "open": 0.01, "high": 0.01, "low": 0.01, "close": 0.01, "volume": None}]
        return [  # newest first
            {"time": 1_704_081_600, "open": 102.0, "high": 104.0, "low": 101.0, "close": 103.0, "volume": 20.0},
            {"time": 1_704_067_200, "open": 100.0, "high": 102.5, "low": 99.0, "close": 102.0, "volume": 15.0},
        ]

    monkeypatch.setattr(adapter, "_get_json", fake_get_json)
    candles = adapter.fetch_ohlcv("BTC/USD:PERP", "4h", limit=10, since=pd.Timestamp("2024-01-01T00:00Z"))

    assert list(candles.columns) == ["timestamp", "open", "high", "low", "close", "volume", "funding_rate"]
    assert candles["timestamp"].tolist() == [pd.Timestamp("2024-01-01T00:00Z"), pd.Timestamp("2024-01-01T04:00Z")]
    assert candles["funding_rate"].tolist() == [0.01, 0.01]  # the last known rate is carried forward
    assert "symbol=BTCUSD" in requested[0] and "resolution=4h" in requested[0]
    assert DeltaIndiaAdapter.product_symbol("ETH/USD:PERP") == "ETHUSD"
    with pytest.raises(ValueError, match="look like 'BTC/USD:PERP'"):
        adapter.fetch_ohlcv("BTC/INR", "4h")
    with pytest.raises(ValueError, match="candles support"):
        adapter.fetch_ohlcv("BTC/USD:PERP", "7h")
    with pytest.raises(NotImplementedError, match="paper-only"):
        adapter.create_order(OrderRequest(symbol="BTC/USD:PERP", side="BUY", quantity=1))


def test_candle_cache_keeps_the_funding_column(tmp_path, synthetic_candles):
    cache = CandleCache(tmp_path)
    candles = synthetic_candles.head(5).assign(funding_rate=[0.01, 0.02, 0.0, -0.01, 0.03])
    cache.save("delta_india", "BTC/USD:PERP", "1h", candles)
    loaded = cache.load("delta_india", "BTC/USD:PERP", "1h")
    assert loaded["funding_rate"].tolist() == [0.01, 0.02, 0.0, -0.01, 0.03]


# -- live-trading gate ----------------------------------------------------------------------------

KEYS = {"COINDCX_API_KEY": "k", "COINDCX_API_SECRET": "s"}


def test_default_config_is_paper_with_live_disabled(make_config):
    config = make_config()
    assert config.mode == "paper"
    assert config.live_trading.enabled is False


def test_live_refused_without_flag_even_with_keys(make_config):
    with pytest.raises(LiveTradingRefused, match="disabled"):
        assert_live_trading_allowed(make_config(), env=KEYS)
    with pytest.raises(LiveTradingRefused, match="disabled"):
        assert_live_trading_allowed(make_config(live_trading={"enabled": True}), env=KEYS)  # mode still paper


def test_live_refused_without_env_keys(make_config):
    config = make_config(mode="live", live_trading={"enabled": True})
    with pytest.raises(LiveTradingRefused, match="COINDCX_API_KEY, COINDCX_API_SECRET"):
        assert_live_trading_allowed(config, env={})
    with pytest.raises(LiveTradingRefused, match="COINDCX_API_SECRET"):
        assert_live_trading_allowed(config, env={"COINDCX_API_KEY": "k", "COINDCX_API_SECRET": " "})
    assert_live_trading_allowed(config, env=KEYS)  # both conditions met: gate opens


def test_mode_live_without_enabled_flag_is_a_config_error(make_config):
    with pytest.raises(ConfigError, match="live_trading.enabled"):
        make_config(mode="live")
