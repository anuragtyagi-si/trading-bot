"""Performance metrics computed from an equity curve and closed trades."""

from __future__ import annotations

import math

import pandas as pd

from trading_bot.backtest.models import Trade

SECONDS_PER_YEAR = 365.25 * 24 * 3600


def compute_metrics(equity_curve: pd.DataFrame, trades: list[Trade], starting_equity: float) -> dict[str, float]:
    """Return headline metrics.

    * ``total_return_pct`` - final equity versus starting equity.
    * ``sharpe_ratio`` - annualised mean/std of per-candle equity returns, zero risk-free
      rate; the annualisation factor is the observed number of candles per year.
    * ``max_drawdown_pct`` - largest peak-to-trough fall of the equity curve.
    * ``profit_factor`` - gross profit / gross loss of closed trades (inf with no losers).
    * ``win_rate_pct``, ``trade_count``, ``expectancy`` (mean net PnL per closed trade).
    """
    equity = equity_curve["equity"].astype(float)
    final_equity = float(equity.iloc[-1]) if len(equity) else starting_equity
    pnls = [trade.net_pnl for trade in trades]
    gross_profit = sum(pnl for pnl in pnls if pnl > 0)
    gross_loss = -sum(pnl for pnl in pnls if pnl < 0)
    if gross_loss > 0:
        profit_factor = gross_profit / gross_loss
    else:
        profit_factor = math.inf if gross_profit > 0 else 0.0
    return {
        "starting_equity": starting_equity,
        "final_equity": final_equity,
        "total_return_pct": 100 * (final_equity / starting_equity - 1),
        "sharpe_ratio": _sharpe(equity_curve),
        "max_drawdown_pct": _max_drawdown_pct(equity, starting_equity),
        "profit_factor": profit_factor,
        "win_rate_pct": 100 * sum(pnl > 0 for pnl in pnls) / len(pnls) if pnls else 0.0,
        "trade_count": float(len(pnls)),
        "expectancy": sum(pnls) / len(pnls) if pnls else 0.0,
        "total_fees": sum(trade.fees for trade in trades),
        "total_tds": sum(trade.tds for trade in trades),
    }


def _max_drawdown_pct(equity: pd.Series, starting_equity: float) -> float:
    if equity.empty:
        return 0.0
    peak = equity.cummax().clip(lower=starting_equity)
    return float(100 * ((peak - equity) / peak).max())


def _sharpe(equity_curve: pd.DataFrame) -> float:
    if len(equity_curve) < 3:
        return 0.0
    returns = equity_curve["equity"].astype(float).pct_change().dropna()
    deviation = float(returns.std())
    span = (equity_curve["timestamp"].iloc[-1] - equity_curve["timestamp"].iloc[0]).total_seconds()
    if deviation == 0 or math.isnan(deviation) or span <= 0:
        return 0.0
    periods_per_year = len(returns) * SECONDS_PER_YEAR / span
    return float(returns.mean() / deviation * math.sqrt(periods_per_year))
