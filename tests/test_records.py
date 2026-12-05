"""Indian tax-compliance records: ledger columns, IST timestamps, TDS and Schedule VDA shape."""

from __future__ import annotations

import pandas as pd
import pytest

from trading_bot.backtest import run_backtest
from trading_bot.backtest.feed import replay_feed
from trading_bot.backtest.simulator import Simulator
from trading_bot.records import SCHEDULE_VDA_COLUMNS, TAX_LEDGER_COLUMNS, TradeLedger, schedule_vda_frame
from trading_bot.strategies import Side, Signal

from conftest import TEST_SYMBOL, ScriptedStrategy, candles_from_rows
from test_backtest import BUY_THEN_EXIT, ROUND_TRIP

EXPECTED_LEDGER_COLUMNS = [
    "timestamp_ist",
    "timestamp_utc",
    "financial_year",
    "exchange",
    "instrument",
    "asset_class",
    "tax_regime",
    "side",
    "quantity",
    "price",
    "gross_value",
    "fees",
    "gst_amount",
    "tds_amount",
    "net_value",
    "currency",
    "order_id",
    "strategy",
    "mode",
    "remarks",
]

EXPECTED_SCHEDULE_VDA_COLUMNS = [
    "sl_no",
    "financial_year",
    "instrument",
    "exchange",
    "date_of_acquisition",
    "date_of_transfer",
    "head_of_income",
    "tax_treatment",
    "quantity",
    "cost_of_acquisition",
    "consideration_received",
    "income_from_transfer",
    "tds_deducted_194s",
    "fees_not_deductible",
    "gst_not_deductible",
    "funding_paid",
    "currency",
]


@pytest.fixture
def run(make_config):
    config = make_config(instruments={TEST_SYMBOL: {"tds_bps": 100}})
    ledger = TradeLedger(config)
    simulator = Simulator(
        config, {TEST_SYMBOL: ScriptedStrategy(BUY_THEN_EXIT)}, timeframe="1h", fill_listeners=(ledger.record,)
    )
    for event in replay_feed({TEST_SYMBOL: candles_from_rows(ROUND_TRIP)}, 500):
        simulator.on_candle(event.symbol, event.history)
    return config, ledger, simulator


def test_tax_ledger_csv_columns(run, tmp_path):
    _, ledger, _ = run
    path = ledger.export_csv(tmp_path / "records" / "tax_ledger.csv")
    exported = pd.read_csv(path)

    assert TAX_LEDGER_COLUMNS == EXPECTED_LEDGER_COLUMNS
    assert list(exported.columns) == EXPECTED_LEDGER_COLUMNS
    assert len(exported) == 2
    assert not exported[EXPECTED_LEDGER_COLUMNS[:-1]].isna().any().any()


def test_tax_ledger_values_for_a_round_trip(run):
    _, ledger, _ = run
    buy, sell = ledger.records

    assert buy.timestamp_ist == "2024-01-01 07:30:00+0530"  # 02:00 UTC
    assert sell.timestamp_ist == "2024-01-01 09:30:00+0530"  # 04:00 UTC
    assert (buy.exchange, buy.instrument, buy.side, buy.currency) == ("coindcx", TEST_SYMBOL, "BUY", "INR")
    assert (buy.quantity, buy.price, buy.gross_value) == (200, 101.0, 20_200.0)
    assert buy.fees == pytest.approx(20.2)
    assert buy.tds_amount == 0.0
    assert buy.net_value == pytest.approx(20_220.2)
    assert (buy.order_id, buy.strategy, buy.mode) == ("backtest-000001", "scripted", "backtest")

    assert (sell.side, sell.gross_value) == ("SELL", 22_000.0)
    assert sell.tds_amount == pytest.approx(220.0)  # 1% VDA TDS on sale consideration
    assert sell.net_value == pytest.approx(22_000.0 - 22.0 - 220.0)
    assert sell.order_id == "backtest-000002"


def test_schedule_vda_csv_columns_and_income(run, tmp_path):
    config, _, simulator = run
    frame = schedule_vda_frame(simulator.trades, config)
    frame.to_csv(tmp_path / "schedule_vda.csv", index=False)

    assert SCHEDULE_VDA_COLUMNS == EXPECTED_SCHEDULE_VDA_COLUMNS
    assert list(pd.read_csv(tmp_path / "schedule_vda.csv").columns) == EXPECTED_SCHEDULE_VDA_COLUMNS
    row = frame.iloc[0]
    assert (row["cost_of_acquisition"], row["consideration_received"]) == (20_200.0, 22_000.0)
    assert row["income_from_transfer"] == 1_800.0  # fees are not deductible under Sec. 115BBH
    assert row["tds_deducted_194s"] == pytest.approx(220.0)
    assert row["fees_not_deductible"] == pytest.approx(42.2)
    assert row["date_of_acquisition"] < row["date_of_transfer"]


def test_schedule_vda_excludes_non_crypto_and_empty_export_keeps_header(make_config, tmp_path):
    config = make_config(account={"starting_equity": 1_000_000})
    rows = [(72_000, 72_050, 71_950, 72_000)] * 6
    candles = candles_from_rows(rows, start="2024-01-01T04:30:00Z")
    ledger = TradeLedger(config)
    script = {2: Signal(Side.BUY, stop=71_500.0), 4: Signal(Side.FLAT)}
    simulator = Simulator(config, {"MCX:GOLDM": ScriptedStrategy(script)}, "paper", "1h", fill_listeners=(ledger.record,))
    for event in replay_feed({"MCX:GOLDM": candles}, 500):
        simulator.on_candle(event.symbol, event.history)

    assert len(simulator.trades) == 1
    assert schedule_vda_frame(simulator.trades, config).empty
    assert {record.exchange for record in ledger.records} == {"mcx"}
    assert {record.tds_amount for record in ledger.records} == {0.0}
    assert {record.mode for record in ledger.records} == {"paper"}

    empty = TradeLedger(config).export_csv(tmp_path / "empty.csv")
    assert list(pd.read_csv(empty).columns) == EXPECTED_LEDGER_COLUMNS


def test_every_fill_of_a_backtest_is_recorded(make_config, synthetic_candles):
    config = make_config(strategies={"ema_trend": {"fast_period": 5, "slow_period": 20}})
    ledger = TradeLedger(config)
    result = run_backtest(config, {"BTC/INR": synthetic_candles}, "ema_trend", "1h", fill_listeners=(ledger.record,))
    assert len(ledger.records) == len(result.fills) > 0
    assert [record.order_id for record in ledger.records] == [fill.order_id for fill in result.fills]
    sells = [record for record in ledger.records if record.side == "SELL"]
    assert all(record.tds_amount == pytest.approx(0.01 * record.gross_value) for record in sells)
