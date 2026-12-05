"""CoinSwitch PRO adapter slot (interface-conforming stub): the alternative crypto venue."""

from trading_bot.execution.base import StubAdapter


class CoinSwitchAdapter(StubAdapter):
    """Reserved slot for CoinSwitch PRO, the alternative to Delta Exchange India / CoinDCX. Nothing is implemented yet."""

    name = "coinswitch"
    venue = "CoinSwitch PRO"
    notes = (
        "CCXT has no CoinSwitch integration and the CoinSwitch PRO API has not been wired or "
        "verified here. Use the Delta Exchange India or CoinDCX adapters for public data and paper trading."
    )
