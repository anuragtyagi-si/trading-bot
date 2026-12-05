"""Indian tax-compliance trade records (per-fill ledger and Schedule VDA summary)."""

from trading_bot.records.tax import (
    SCHEDULE_VDA_COLUMNS,
    TAX_LEDGER_COLUMNS,
    TaxRecord,
    TradeLedger,
    schedule_vda_frame,
)

__all__ = ["SCHEDULE_VDA_COLUMNS", "TAX_LEDGER_COLUMNS", "TaxRecord", "TradeLedger", "schedule_vda_frame"]
