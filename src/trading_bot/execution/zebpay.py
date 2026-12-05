"""ZebPay adapter slot (interface-conforming stub)."""

from trading_bot.execution.base import StubAdapter


class ZebPayAdapter(StubAdapter):
    """Reserved slot for ZebPay (India, FIU-registered). Nothing is implemented yet."""

    name = "zebpay"
    venue = "ZebPay"
    notes = (
        "CCXT ships a 'zebpay' exchange class that could back this slot, but it has not "
        "been wired or verified here. Use the CoinDCX adapter for public data and paper trading."
    )
