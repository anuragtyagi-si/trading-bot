"""CoinSwitch adapter slot (interface-conforming stub)."""

from trading_bot.execution.base import StubAdapter


class CoinSwitchAdapter(StubAdapter):
    """Reserved slot for CoinSwitch (India, FIU-registered). Nothing is implemented yet."""

    name = "coinswitch"
    venue = "CoinSwitch"
    notes = (
        "CCXT has no CoinSwitch integration and the CoinSwitch PRO API has not been wired or "
        "verified here. Use the CoinDCX adapter for public data and paper trading."
    )
