"""Contract specifications: tick size, lot size, multiplier, session and tax attributes."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal

ALWAYS_OPEN_SESSION = "24x7"
TAX_REGIMES = ("", "vda", "vda_assumed", "business")
VDA_REGIMES = ("vda", "vda_assumed")


@dataclass(frozen=True)
class ContractSpec:
    """Static description of a tradable instrument.

    Quantities are expressed in units of ``qty_step`` (coins for spot crypto, lots for
    MCX futures). One unit of quantity moves PnL by ``contract_multiplier`` per unit of
    quoted price, e.g. MCX GOLD is quoted per 10 g with a 1 kg lot, so the multiplier is 100.

    ``fee_bps``/``slippage_bps`` override the global cost model per venue. ``tax_regime``
    is ``vda`` (spot crypto, Sec. 115BBH), ``vda_assumed`` (crypto derivatives: treatment
    unsettled, modelled as VDA until a CA advises), ``business`` (MCX futures) or empty.
    Instruments sharing a ``risk_cluster`` share one correlated-risk budget. A positive
    ``funding_interval_hours`` marks a perpetual; ``default_funding_rate_pct`` (percent per
    interval) is charged when the data has no ``funding_rate`` column.
    """

    symbol: str
    exchange: str
    asset_class: str
    quote_currency: str
    tick_size: float
    qty_step: float
    min_qty: float
    contract_multiplier: float = 1.0
    price_quotation: str = ""
    session: str = ALWAYS_OPEN_SESSION
    allow_short: bool = False
    tds_bps: float = 0.0
    max_leverage: float | None = None
    expiry_note: str = ""
    fee_bps: float | None = None
    slippage_bps: float | None = None
    tax_regime: str = ""
    risk_cluster: str = ""
    funding_interval_hours: float = 0.0
    default_funding_rate_pct: float = 0.0

    def round_price(self, price: float, *, adverse_for_buy: bool) -> float:
        """Round ``price`` to the tick grid against the trader (buys up, sells down)."""
        tick = Decimal(str(self.tick_size))
        ticks = (Decimal(str(price)) / tick).to_integral_value(
            rounding=ROUND_CEILING if adverse_for_buy else ROUND_FLOOR
        )
        return float(ticks * tick)

    def round_quantity(self, quantity: float) -> float:
        """Round ``quantity`` down to the lot grid; never rounds up into more risk."""
        step = Decimal(str(self.qty_step))
        steps = (Decimal(str(quantity)) / step).to_integral_value(rounding=ROUND_FLOOR)
        return float(steps * step)

    def notional(self, quantity: float, price: float) -> float:
        """Contract value of ``quantity`` at ``price`` in the quote currency."""
        return quantity * price * self.contract_multiplier

    @property
    def is_vda(self) -> bool:
        """True when gains are reported (or conservatively assumed reportable) as VDA income."""
        return self.tax_regime in VDA_REGIMES

    @property
    def is_perpetual(self) -> bool:
        """True for perpetual futures, which accrue funding."""
        return self.funding_interval_hours > 0
