"""MCX gold via Zerodha Kite Connect: adapter slot (interface-conforming stub).

MCX gold is simulated today by the paper engine using the contract specs and session
calendar in the config. The live route needs a paid Kite Connect subscription and a
daily access token, neither of which exists yet.
"""

from trading_bot.execution.base import StubAdapter


class KiteMcxAdapter(StubAdapter):
    """Reserved slot for MCX gold futures (GOLD, GOLDM) through Zerodha Kite Connect."""

    name = "kite_mcx"
    venue = "Zerodha Kite Connect (MCX)"
    notes = (
        "Kite Connect is a paid API and no keys are configured. Backtest and paper-trade "
        "MCX gold from CSV data (MCX bhavcopy archives) instead."
    )
