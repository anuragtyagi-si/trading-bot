"""Writes a run's trade log, equity curve and metrics as CSV plus a Markdown report."""

from __future__ import annotations

from dataclasses import asdict, fields
from pathlib import Path

import pandas as pd

from trading_bot.backtest.engine import BacktestResult
from trading_bot.backtest.metrics import compute_metrics
from trading_bot.backtest.models import Trade
from trading_bot.backtest.validation import GateResult, verdict
from trading_bot.backtest.walk_forward import FoldResult

TRADES_FILE = "trades.csv"
EQUITY_FILE = "equity_curve.csv"
METRICS_FILE = "metrics.csv"
REPORT_FILE = "report.md"

TRADE_COLUMNS = [field.name for field in fields(Trade)]
_METRIC_LABELS = {
    "starting_equity": ("Starting equity", "{:,.2f}"),
    "final_equity": ("Final equity", "{:,.2f}"),
    "total_return_pct": ("Total return %", "{:.2f}"),
    "annual_return_pct": ("Annualised return %", "{:.2f}"),
    "sharpe_ratio": ("Sharpe ratio (annualised)", "{:.2f}"),
    "sortino_ratio": ("Sortino ratio (annualised)", "{:.2f}"),
    "max_drawdown_pct": ("Max drawdown %", "{:.2f}"),
    "max_drawdown_days": ("Longest drawdown (days)", "{:.1f}"),
    "calmar_ratio": ("Calmar ratio", "{:.2f}"),
    "profit_factor": ("Profit factor", "{:.2f}"),
    "win_rate_pct": ("Win rate %", "{:.2f}"),
    "payoff_ratio": ("Payoff ratio (avg win / avg loss)", "{:.2f}"),
    "trade_count": ("Closed trades", "{:.0f}"),
    "expectancy": ("Expectancy per trade", "{:,.2f}"),
    "expectancy_r": ("Expectancy (R)", "{:+.3f}"),
    "expectancy_r_se": ("Standard error of expectancy (R)", "{:.3f}"),
    "t_stat": ("t-statistic of trade R", "{:.2f}"),
    "r_skew": ("Skewness of trade R", "{:.2f}"),
    "avg_holding_days": ("Average holding period (days)", "{:.2f}"),
    "cost_drag_pct": ("Cost drag % of winning-trade profit", "{:.2f}"),
    "total_fees": ("Total fees", "{:,.2f}"),
    "total_gst": ("Total GST on fees", "{:,.2f}"),
    "total_slippage": ("Total slippage", "{:,.2f}"),
    "total_funding": ("Total funding paid", "{:,.2f}"),
    "total_tds": ("Total TDS withheld", "{:,.2f}"),
    "estimated_tax": ("Ledger B: estimated VDA tax", "{:,.2f}"),
    "post_tax_profit": ("Ledger B: post-tax profit", "{:,.2f}"),
    "post_tax_profit_factor": ("Ledger B: post-tax profit factor", "{:.2f}"),
    "post_tax_expectancy": ("Ledger B: post-tax expectancy", "{:,.2f}"),
}
FOLDS_FILE = "walk_forward.csv"
GATES_FILE = "gates.csv"


def format_metrics(metrics: dict[str, float]) -> str:
    """Render metrics as an aligned plain-text block for the console."""
    width = max(len(label) for label, _ in _METRIC_LABELS.values())
    lines = [
        f"{label:<{width}} : {template.format(metrics[key])}"
        for key, (label, template) in _METRIC_LABELS.items()
        if key in metrics
    ]
    return "\n".join(lines)


def format_gates(gates: list[GateResult]) -> str:
    """Render the promotion gates and the verdict as plain text."""
    width = max(len(gate.name) for gate in gates)
    lines = [f"{gate.status:<7} {gate.name:<{width}} : {gate.value} (need {gate.requirement})" for gate in gates]
    return "\n".join([*lines, f"Verdict: {verdict(gates)}"])


def trades_frame(trades: list[Trade]) -> pd.DataFrame:
    """Return closed trades as a DataFrame (one row per round trip)."""
    return pd.DataFrame([asdict(trade) for trade in trades], columns=TRADE_COLUMNS)


def write_report(
    result: BacktestResult,
    out_dir: str | Path,
    title: str,
    context: dict[str, str],
    gates: list[GateResult] | None = None,
    folds: list[FoldResult] | None = None,
) -> Path:
    """Write CSVs and ``report.md`` for ``result`` into ``out_dir``; return the report path.

    ``gates`` adds the promotion-gate table and verdict; ``folds`` adds the walk-forward
    fold table. Both are also written as CSV.
    """
    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)
    if gates:
        pd.DataFrame(
            [{"gate": gate.name, "status": gate.status, "value": gate.value, "requirement": gate.requirement} for gate in gates]
        ).to_csv(target / GATES_FILE, index=False)
    if folds:
        pd.DataFrame([{**asdict(fold), "params": str(fold.params)} for fold in folds]).to_csv(
            target / FOLDS_FILE, index=False
        )
    trades_frame(result.trades).to_csv(target / TRADES_FILE, index=False)
    result.equity_curve.to_csv(target / EQUITY_FILE, index=False)
    pd.DataFrame({"metric": list(result.metrics), "value": list(result.metrics.values())}).to_csv(
        target / METRICS_FILE, index=False
    )
    report_path = target / REPORT_FILE
    report_path.write_text(_markdown(result, title, context, gates, folds), encoding="utf-8")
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


def _markdown(
    result: BacktestResult,
    title: str,
    context: dict[str, str],
    gates: list[GateResult] | None,
    folds: list[FoldResult] | None,
) -> str:
    lines = [f"# {title}", ""]
    lines += [f"- **{key}**: {value}" for key, value in context.items()]
    lines += [f"- **Currency**: {result.currency}", "", "## Metrics", "", "| Metric | Value |", "| --- | ---: |"]
    lines += [
        f"| {label} | {template.format(result.metrics[key])} |"
        for key, (label, template) in _METRIC_LABELS.items()
        if key in result.metrics
    ]
    lines += [
        "",
        "Ledger A figures are pre-tax. Ledger B subtracts an estimated VDA income tax on every winning "
        "crypto trade with no loss offset, and treats TDS as a credit rather than a cost.",
    ]
    if gates:
        lines += ["", "## Promotion gates", "", f"**{verdict(gates)}**", ""]
        lines += ["| Gate | Status | Value | Requirement |", "| --- | --- | ---: | --- |"]
        lines += [f"| {gate.name} | {gate.status} | {gate.value} | {gate.requirement} |" for gate in gates]
    if folds:
        lines += ["", "## Walk-forward folds", ""]
        lines += [
            "| Fold | Test start (UTC) | Test end (UTC) | Parameters | IS return % | OOS return % |",
            "| ---: | --- | --- | --- | ---: | ---: |",
        ]
        lines += [
            f"| {fold.index} | {fold.test_start:%Y-%m-%d %H:%M} | {fold.test_end:%Y-%m-%d %H:%M} | "
            f"{fold.params or 'configured'} | {fold.in_sample_return_pct:.2f} | {fold.out_of_sample_return_pct:.2f} |"
            for fold in folds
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
