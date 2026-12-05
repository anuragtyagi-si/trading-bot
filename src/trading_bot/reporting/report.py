"""Writes a run's trade log, equity curve and metrics as CSV plus a Markdown report."""

from __future__ import annotations

from dataclasses import asdict, fields
from pathlib import Path

import pandas as pd

from trading_bot.backtest.engine import BacktestResult
from trading_bot.backtest.metrics import compute_metrics
from trading_bot.backtest.models import Trade

TRADES_FILE = "trades.csv"
EQUITY_FILE = "equity_curve.csv"
METRICS_FILE = "metrics.csv"
REPORT_FILE = "report.md"

TRADE_COLUMNS = [field.name for field in fields(Trade)]
_METRIC_LABELS = {
    "starting_equity": ("Starting equity", "{:,.2f}"),
    "final_equity": ("Final equity", "{:,.2f}"),
    "total_return_pct": ("Total return %", "{:.2f}"),
    "sharpe_ratio": ("Sharpe ratio (annualised)", "{:.2f}"),
    "max_drawdown_pct": ("Max drawdown %", "{:.2f}"),
    "profit_factor": ("Profit factor", "{:.2f}"),
    "win_rate_pct": ("Win rate %", "{:.2f}"),
    "trade_count": ("Closed trades", "{:.0f}"),
    "expectancy": ("Expectancy per trade", "{:,.2f}"),
    "total_fees": ("Total fees", "{:,.2f}"),
    "total_tds": ("Total TDS withheld", "{:,.2f}"),
}


def format_metrics(metrics: dict[str, float]) -> str:
    """Render metrics as an aligned plain-text block for the console."""
    width = max(len(label) for label, _ in _METRIC_LABELS.values())
    lines = [
        f"{label:<{width}} : {template.format(metrics[key])}"
        for key, (label, template) in _METRIC_LABELS.items()
        if key in metrics
    ]
    return "\n".join(lines)


def trades_frame(trades: list[Trade]) -> pd.DataFrame:
    """Return closed trades as a DataFrame (one row per round trip)."""
    return pd.DataFrame([asdict(trade) for trade in trades], columns=TRADE_COLUMNS)


def write_report(result: BacktestResult, out_dir: str | Path, title: str, context: dict[str, str]) -> Path:
    """Write CSVs and ``report.md`` for ``result`` into ``out_dir``; return the report path."""
    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)
    trades_frame(result.trades).to_csv(target / TRADES_FILE, index=False)
    result.equity_curve.to_csv(target / EQUITY_FILE, index=False)
    pd.DataFrame({"metric": list(result.metrics), "value": list(result.metrics.values())}).to_csv(
        target / METRICS_FILE, index=False
    )
    report_path = target / REPORT_FILE
    report_path.write_text(_markdown(result, title, context), encoding="utf-8")
    return report_path


def load_run(run_dir: str | Path) -> tuple[pd.DataFrame, list[Trade], dict[str, float]]:
    """Reload a run directory and recompute its metrics from the stored CSVs."""
    source = Path(run_dir)
    for name in (TRADES_FILE, EQUITY_FILE, METRICS_FILE):
        if not (source / name).is_file():
            raise FileNotFoundError(f"{source} is not a run directory: missing {name}")
    equity_curve = pd.read_csv(source / EQUITY_FILE, parse_dates=["timestamp"])
    stored = pd.read_csv(source / TRADES_FILE, parse_dates=["entry_time", "exit_time"])
    trades = [Trade(**row) for row in stored.to_dict(orient="records")]
    starting_equity = float(
        pd.read_csv(source / METRICS_FILE).set_index("metric").loc["starting_equity", "value"]
    )
    return equity_curve, trades, compute_metrics(equity_curve, trades, starting_equity)


def _markdown(result: BacktestResult, title: str, context: dict[str, str]) -> str:
    lines = [f"# {title}", ""]
    lines += [f"- **{key}**: {value}" for key, value in context.items()]
    lines += [f"- **Currency**: {result.currency}", "", "## Metrics", "", "| Metric | Value |", "| --- | ---: |"]
    lines += [
        f"| {label} | {template.format(result.metrics[key])} |"
        for key, (label, template) in _METRIC_LABELS.items()
        if key in result.metrics
    ]
    lines += ["", "## Trades", ""]
    if result.trades:
        lines += [
            "| # | Symbol | Side | Qty | Entry (UTC) | Entry px | Exit (UTC) | Exit px | Net PnL | Exit reason |",
            "| ---: | --- | --- | ---: | --- | ---: | --- | ---: | ---: | --- |",
        ]
        lines += [
            f"| {number} | {trade.symbol} | {trade.side} | {trade.quantity:g} | {trade.entry_time:%Y-%m-%d %H:%M} | "
            f"{trade.entry_price:,.2f} | {trade.exit_time:%Y-%m-%d %H:%M} | {trade.exit_price:,.2f} | "
            f"{trade.net_pnl:,.2f} | {trade.exit_reason} |"
            for number, trade in enumerate(result.trades, start=1)
        ]
    else:
        lines.append("No closed trades.")
    if result.open_positions:
        lines += ["", "## Open positions at end of run", ""]
        lines += [
            f"- {position.symbol}: {'long' if position.side > 0 else 'short'} {position.quantity:g} "
            f"@ {position.entry_price:,.2f} (stop {position.stop})"
            for position in result.open_positions
        ]
    lines += [
        "",
        "_Simulated results. Past or simulated performance does not guarantee future results._",
        "",
    ]
    return "\n".join(lines)
