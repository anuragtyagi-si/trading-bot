"""Performance metrics computed from an equity curve and closed trades.

Definitions follow ``docs/research/quant-methodology-gemini.md`` section 2. Every result is
reported on two ledgers: Ledger A (pre-tax, for comparing strategies) and Ledger B
(after estimated Indian VDA tax on winning trades with no loss offset, for go/no-go).
"""

from __future__ import annotations

import math
from statistics import fmean, stdev

import pandas as pd

from trading_bot.backtest.models import Trade

SECONDS_PER_YEAR = 365.25 * 24 * 3600
SECONDS_PER_DAY = 24 * 3600
TOP_TRADES = 3


def compute_metrics(equity_curve: pd.DataFrame, trades: list[Trade], starting_equity: float) -> dict[str, float]:
    """Return the metrics dashboard.

    Equity-curve metrics (per-candle returns, zero risk-free rate, annualised with the
    observed number of candles per year):

    * ``total_return_pct``, ``annual_return_pct`` (compound), ``sharpe_ratio``,
      ``sortino_ratio`` (downside deviation), ``max_drawdown_pct``, ``max_drawdown_days``
      (longest time under a previous peak), ``calmar_ratio`` (annual return / max drawdown).

    Trade metrics, Ledger A (``net_pnl``):

    * ``profit_factor`` (inf with no losers), ``win_rate_pct``, ``payoff_ratio`` (average
      win / average loss), ``trade_count``, ``expectancy``.
    * ``expectancy_r`` with ``expectancy_r_se`` and ``t_stat`` (mean R / standard error),
      and ``r_skew``, all on R multiples (PnL / initial risk).
    * ``avg_holding_days``; ``cost_drag_pct``: fees, GST, slippage and funding paid as a
      share of the profit of winning trades before those costs.
    * ``profit_ex_top_trades``: net profit with the three best trades removed.

    Ledger B: ``estimated_tax``, ``post_tax_profit``, ``post_tax_profit_factor``,
    ``post_tax_expectancy``.
    """
    equity = equity_curve["equity"].astype(float)
    final_equity = float(equity.iloc[-1]) if len(equity) else starting_equity
    pnls = [trade.net_pnl for trade in trades]
    post_tax = [trade.post_tax_pnl for trade in trades]
    wins = [pnl for pnl in pnls if pnl > 0]
    losses = [-pnl for pnl in pnls if pnl < 0]
    r_multiples = [trade.r_multiple for trade in trades if trade.initial_risk > 0]
    max_drawdown = _max_drawdown_pct(equity, starting_equity)
    annual_return = _annual_return_pct(equity_curve, starting_equity)
    costs = sum(trade.fees + trade.gst + trade.slippage + max(trade.funding, 0.0) for trade in trades)
    winners_before_costs = sum(
        max(0.0, trade.gross_pnl + trade.slippage) for trade in trades
    )
    r_se = stdev(r_multiples) / math.sqrt(len(r_multiples)) if len(r_multiples) > 1 else 0.0
    return {
        "starting_equity": starting_equity,
        "final_equity": final_equity,
        "total_return_pct": 100 * (final_equity / starting_equity - 1),
        "annual_return_pct": annual_return,
        "sharpe_ratio": _ratio(equity_curve, downside_only=False),
        "sortino_ratio": _ratio(equity_curve, downside_only=True),
        "max_drawdown_pct": max_drawdown,
        "max_drawdown_days": _max_drawdown_days(equity_curve, starting_equity),
        "calmar_ratio": annual_return / max_drawdown if max_drawdown > 0 else 0.0,
        "profit_factor": _profit_factor(pnls),
        "win_rate_pct": 100 * len(wins) / len(pnls) if pnls else 0.0,
        "payoff_ratio": fmean(wins) / fmean(losses) if wins and losses else 0.0,
        "trade_count": float(len(pnls)),
        "expectancy": fmean(pnls) if pnls else 0.0,
        "expectancy_r": fmean(r_multiples) if r_multiples else 0.0,
        "expectancy_r_se": r_se,
        "t_stat": fmean(r_multiples) / r_se if r_se > 0 else 0.0,
        "r_skew": _skew(r_multiples),
        "avg_holding_days": (
            fmean((trade.exit_time - trade.entry_time).total_seconds() for trade in trades) / SECONDS_PER_DAY
            if trades
            else 0.0
        ),
        "cost_drag_pct": 100 * costs / winners_before_costs if winners_before_costs > 0 else 0.0,
        "profit_ex_top_trades": sum(pnls) - sum(sorted(pnls, reverse=True)[:TOP_TRADES]),
        "total_fees": sum(trade.fees for trade in trades),
        "total_gst": sum(trade.gst for trade in trades),
        "total_slippage": sum(trade.slippage for trade in trades),
        "total_funding": sum(trade.funding for trade in trades),
        "total_tds": sum(trade.tds for trade in trades),
        "estimated_tax": sum(trade.estimated_tax for trade in trades),
        "post_tax_profit": sum(post_tax),
        "post_tax_profit_factor": _profit_factor(post_tax),
        "post_tax_expectancy": fmean(post_tax) if post_tax else 0.0,
    }


def period_returns(equity_curve: pd.DataFrame) -> pd.Series:
    """Per-candle simple returns of the equity curve, indexed by timestamp."""
    equity = equity_curve.set_index("timestamp")["equity"].astype(float)
    return equity.pct_change().dropna()


def periods_per_year(timestamps: pd.Series) -> float:
    """Observed number of candles per year in ``timestamps`` (0 if the span is empty)."""
    if len(timestamps) < 2:
        return 0.0
    span = (timestamps.iloc[-1] - timestamps.iloc[0]).total_seconds()
    return (len(timestamps) - 1) * SECONDS_PER_YEAR / span if span > 0 else 0.0


def _profit_factor(pnls: list[float]) -> float:
    gross_profit = sum(pnl for pnl in pnls if pnl > 0)
    gross_loss = -sum(pnl for pnl in pnls if pnl < 0)
    if gross_loss > 0:
        return gross_profit / gross_loss
    return math.inf if gross_profit > 0 else 0.0


def _skew(values: list[float]) -> float:
    if len(values) < 3:
        return 0.0
    deviation = stdev(values)
    if deviation == 0:
        return 0.0
    mean = fmean(values)
    return fmean(((value - mean) / deviation) ** 3 for value in values)


def _max_drawdown_pct(equity: pd.Series, starting_equity: float) -> float:
    if equity.empty:
        return 0.0
    peak = equity.cummax().clip(lower=starting_equity)
    return float(100 * ((peak - equity) / peak).max())


def _max_drawdown_days(equity_curve: pd.DataFrame, starting_equity: float) -> float:
    """Longest stretch, in days, spent below a previous equity peak."""
    longest = 0.0
    peak = starting_equity
    peak_time: pd.Timestamp | None = None
    for timestamp, value in zip(equity_curve["timestamp"], equity_curve["equity"].astype(float), strict=True):
        if value >= peak or peak_time is None:
            peak, peak_time = max(peak, value), timestamp
        else:
            longest = max(longest, (timestamp - peak_time).total_seconds() / SECONDS_PER_DAY)
    return longest


def _annual_return_pct(equity_curve: pd.DataFrame, starting_equity: float) -> float:
    if len(equity_curve) < 2:
        return 0.0
    span = (equity_curve["timestamp"].iloc[-1] - equity_curve["timestamp"].iloc[0]).total_seconds()
    growth = float(equity_curve["equity"].iloc[-1]) / starting_equity
    if span <= 0 or growth <= 0:
        return 0.0
    return 100 * (growth ** (SECONDS_PER_YEAR / span) - 1)


def _ratio(equity_curve: pd.DataFrame, downside_only: bool) -> float:
    """Annualised Sharpe ratio, or Sortino ratio when ``downside_only`` is set."""
    if len(equity_curve) < 3:
        return 0.0
    returns = period_returns(equity_curve)
    if downside_only:
        deviation = math.sqrt(float((returns.clip(upper=0) ** 2).mean()))
    else:
        deviation = float(returns.std())
    per_year = periods_per_year(equity_curve["timestamp"])
    if deviation == 0 or math.isnan(deviation) or per_year <= 0:
        return 0.0
    return float(returns.mean() / deviation * math.sqrt(per_year))
