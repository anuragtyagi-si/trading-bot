"""Trade records shaped for Indian tax compliance and CA review.

Two exports are produced:

* a per-fill **tax ledger** with IST and UTC timestamps, financial year, venue, fees,
  GST on fees and the 1% VDA TDS (Sec. 194S) amount for every simulated or live execution;
* a **Schedule VDA summary** with one row per closed crypto round trip, mirroring the
  columns of Schedule VDA in the ITR forms (date of acquisition, date of transfer, cost
  of acquisition, consideration received, income).

These are record-keeping aids, not tax advice. Under Sec. 115BBH only the cost of
acquisition is deductible, so fees, GST and funding are reported separately and not
netted from income. Crypto derivatives appear with ``tax_treatment = vda_assumed``:
whether their PnL is VDA income or business income is unsettled, so they are shown
under the harsher VDA treatment until a CA advises otherwise. Field list per
``docs/research/india-trading-routes-grok.md`` section 5 and
``docs/research/india-compliance-chatgpt.md`` section 5.2 (the exchange-side identifiers
in that list only exist for live fills and are not produced by simulations).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

from trading_bot.backtest.models import Fill, Trade
from trading_bot.config.loader import Config

IST = "Asia/Kolkata"
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S%z"

TAX_LEDGER_COLUMNS = [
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

SCHEDULE_VDA_COLUMNS = [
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


@dataclass(frozen=True)
class TaxRecord:
    """One execution with the fields a CA needs. Field order matches the CSV columns."""

    timestamp_ist: str
    timestamp_utc: str
    financial_year: str
    exchange: str
    instrument: str
    asset_class: str
    tax_regime: str
    side: str
    quantity: float
    price: float
    gross_value: float
    fees: float
    gst_amount: float
    tds_amount: float
    net_value: float
    currency: str
    order_id: str
    strategy: str
    mode: str
    remarks: str


def to_ist(timestamp: pd.Timestamp) -> str:
    """Format a UTC timestamp as an IST string with offset, e.g. ``2024-01-01 05:30:00+0530``."""
    return timestamp.tz_convert(IST).strftime(TIMESTAMP_FORMAT)


def financial_year(timestamp: pd.Timestamp) -> str:
    """Indian financial year (1 April - 31 March, IST) containing ``timestamp``, e.g. ``2026-27``."""
    local = timestamp.tz_convert(IST)
    start = local.year if local.month >= 4 else local.year - 1
    return f"{start}-{(start + 1) % 100:02d}"


class TradeLedger:
    """Collects a :class:`TaxRecord` for every fill; register :meth:`record` as a fill listener."""

    def __init__(self, config: Config) -> None:
        self._config = config
        self.records: list[TaxRecord] = []

    def record(self, fill: Fill) -> None:
        """Append the tax record for ``fill``."""
        spec = self._config.spec(fill.symbol)
        gross = spec.notional(fill.quantity, fill.price)
        selling = fill.side == "SELL"
        self.records.append(
            TaxRecord(
                timestamp_ist=to_ist(fill.timestamp),
                timestamp_utc=fill.timestamp.strftime(TIMESTAMP_FORMAT),
                financial_year=financial_year(fill.timestamp),
                exchange=spec.exchange,
                instrument=fill.symbol,
                asset_class=spec.asset_class,
                tax_regime=spec.tax_regime,
                side=fill.side,
                quantity=fill.quantity,
                price=fill.price,
                gross_value=gross,
                fees=fill.fee,
                gst_amount=fill.gst,
                tds_amount=fill.tds,
                net_value=gross - fill.fee - fill.gst - fill.tds if selling else gross + fill.fee + fill.gst,
                currency=spec.quote_currency,
                order_id=fill.order_id,
                strategy=fill.strategy,
                mode=fill.mode,
                remarks=f"{'entry' if fill.is_entry else 'exit'}: {fill.reason}",
            )
        )

    def to_frame(self) -> pd.DataFrame:
        """Return the ledger as a DataFrame with :data:`TAX_LEDGER_COLUMNS`."""
        return pd.DataFrame([asdict(record) for record in self.records], columns=TAX_LEDGER_COLUMNS)

    def export_csv(self, path: str | Path) -> Path:
        """Write the ledger to ``path`` and return it."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        self.to_frame().to_csv(target, index=False)
        return target


def schedule_vda_frame(trades: list[Trade], config: Config) -> pd.DataFrame:
    """Summarise closed crypto round trips in the shape of ITR Schedule VDA.

    ``head_of_income`` is left blank for the CA (business income vs capital gains).
    Non-INR rows must be converted to INR before filing; losses cannot be set off.
    Rows with ``tax_treatment = vda_assumed`` are crypto derivatives whose treatment
    needs a written CA opinion before any live trading.
    """
    rows = []
    for trade in trades:
        spec = config.spec(trade.symbol)
        if not spec.is_vda:
            continue
        long = trade.side == "LONG"
        buy_price, sell_price = (trade.entry_price, trade.exit_price) if long else (trade.exit_price, trade.entry_price)
        buy_time, sell_time = (trade.entry_time, trade.exit_time) if long else (trade.exit_time, trade.entry_time)
        cost = spec.notional(trade.quantity, buy_price)
        consideration = spec.notional(trade.quantity, sell_price)
        rows.append(
            {
                "sl_no": len(rows) + 1,
                "financial_year": financial_year(sell_time),
                "instrument": trade.symbol,
                "exchange": spec.exchange,
                "date_of_acquisition": to_ist(buy_time),
                "date_of_transfer": to_ist(sell_time),
                "head_of_income": "",
                "tax_treatment": spec.tax_regime,
                "quantity": trade.quantity,
                "cost_of_acquisition": cost,
                "consideration_received": consideration,
                "income_from_transfer": consideration - cost,
                "tds_deducted_194s": trade.tds,
                "fees_not_deductible": trade.fees,
                "gst_not_deductible": trade.gst,
                "funding_paid": trade.funding,
                "currency": spec.quote_currency,
            }
        )
    return pd.DataFrame(rows, columns=SCHEDULE_VDA_COLUMNS)
