"""Command-line interface: fetch-data, backtest, paper-trade, report, live-trade."""

from __future__ import annotations

import argparse
import dataclasses
import logging
import sys
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from trading_bot import __version__
from trading_bot.backtest.engine import BacktestResult, run_backtest
from trading_bot.backtest.feed import replay_feed
from trading_bot.backtest.metrics import period_returns
from trading_bot.backtest.validation import (
    GateResult,
    TrialLog,
    data_fingerprint,
    deflated_sharpe_ratio,
    evaluate_gates,
    probability_of_backtest_overfitting,
)
from trading_bot.backtest.walk_forward import run_sweep, walk_forward
from trading_bot.config.loader import Config, ConfigError, load_config
from trading_bot.data.cache import CandleCache
from trading_bot.data.csv_loader import FORMATS, load_csv
from trading_bot.data.schema import SchemaError
from trading_bot.execution import ADAPTERS, build_adapter
from trading_bot.execution.live_guard import LiveTradingRefused, assert_live_trading_allowed
from trading_bot.execution.paper import PaperEngine, live_candle_feed
from trading_bot.logging_setup import setup_logging
from trading_bot.records.tax import TradeLedger, schedule_vda_frame
from trading_bot.reporting.report import REPORT_FILE, format_gates, format_metrics, load_run, write_report
from trading_bot.strategies import STRATEGIES

logger = logging.getLogger(__name__)

SAMPLE_DIR = Path("data/sample")
SAMPLE_SOURCE = "synthetic"
TAX_LEDGER_FILE = "tax_ledger.csv"
SCHEDULE_VDA_FILE = "schedule_vda.csv"


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for all sub-commands."""
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Research-first trading scaffold. Paper trading is the default; live trading ships disabled.",
    )
    parser.add_argument("--version", action="version", version=f"trading-bot {__version__}")
    parser.add_argument("--config", help="Path to a YAML config (default: config/default.yaml)")
    parser.add_argument("--verbose", action="store_true", help="Log every fill and risk decision to the console")
    commands = parser.add_subparsers(dest="command", required=True)

    fetch = commands.add_parser("fetch-data", help="Download public OHLCV candles into the local cache (no keys)")
    fetch.add_argument("--symbol", action="append", required=True, help="e.g. BTC/INR (repeatable)")
    fetch.add_argument("--timeframe", help="Candle size, e.g. 1m, 15m, 1h, 1d (default: data.timeframe)")
    fetch.add_argument("--exchange", help="Adapter name (default: the symbol's own exchange, else data.exchange)")
    fetch.add_argument("--limit", type=int, default=1000, help="Number of candles to fetch (default: 1000)")
    fetch.add_argument("--since", help="ISO date/time (UTC) to start from; default is the most recent candles")
    fetch.set_defaults(handler=_cmd_fetch_data)

    backtest = commands.add_parser("backtest", help="Backtest a strategy on cached, CSV or bundled synthetic data")
    _add_run_arguments(backtest)
    backtest.add_argument(
        "--walk-forward",
        nargs=2,
        type=int,
        metavar=("TRAIN", "TEST"),
        help="Walk-forward validation over folds of TRAIN/TEST candles, sweeping the config's 'sweeps' grid",
    )
    backtest.add_argument("--anchored", action="store_true", help="Walk-forward: expanding train window (default: rolling)")
    backtest.add_argument("--embargo", type=int, default=0, help="Walk-forward: candles dropped between train and test")
    backtest.add_argument(
        "--cost-multiplier", type=float, help="Scale fees and slippage, e.g. 2 for a cost-stress run (default: config)"
    )
    backtest.set_defaults(handler=_cmd_backtest)

    paper = commands.add_parser("paper-trade", help="Simulated trading on replayed or live public candles (no keys)")
    _add_run_arguments(paper)
    paper.add_argument("--live-feed", action="store_true", help="Poll the exchange's public candles instead of replaying")
    paper.add_argument("--max-candles", type=int, help="Stop after this many candles (default: run until the feed ends)")
    paper.set_defaults(handler=_cmd_paper_trade)

    report = commands.add_parser("report", help="Rebuild and print the metrics report of a previous run")
    report.add_argument("--run-dir", required=True, help="Run directory, e.g. reports/backtest-ema_trend-<stamp>")
    report.set_defaults(handler=_cmd_report)

    live = commands.add_parser("live-trade", help="Disabled. Verifies the live-trading gate and exits")
    live.set_defaults(handler=_cmd_live_trade)
    return parser


def _add_run_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--symbol", action="append", required=True, help="e.g. BTC/INR or MCX:GOLDM (repeatable)")
    parser.add_argument("--strategy", choices=sorted(STRATEGIES), help="Default: the config's 'strategy'")
    parser.add_argument("--timeframe", help="Candle size of the data (default: data.timeframe)")
    parser.add_argument("--csv", action="append", default=[], help="CSV file per --symbol, in the same order")
    parser.add_argument("--csv-format", choices=FORMATS, default="auto", help="CSV dialect (default: auto)")
    parser.add_argument("--sample", action="store_true", help="Use the bundled synthetic dataset in data/sample/")
    parser.add_argument("--out", help="Output directory for the report (default: reports/<run id>)")


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point. Returns a process exit code."""
    args = build_parser().parse_args(argv)
    try:
        config = load_config(args.config)
        console_level = None if args.verbose or args.command == "paper-trade" else "WARNING"
        setup_logging(config.logging, console_level)
        return args.handler(args, config)
    except (ConfigError, SchemaError, LiveTradingRefused, FileNotFoundError, ValueError, NotImplementedError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


# -- commands ----------------------------------------------------------------------------


def _cmd_fetch_data(args: argparse.Namespace, config: Config) -> int:
    timeframe = args.timeframe or config.data.timeframe
    cache = CandleCache(config.data.cache_dir)
    since = pd.Timestamp(args.since, tz="UTC") if args.since else None
    for symbol in args.symbol:
        venue = config.spec(symbol).exchange
        exchange = args.exchange or (venue if venue in ADAPTERS else config.data.exchange)
        candles = build_adapter(exchange).fetch_ohlcv(symbol, timeframe, limit=args.limit, since=since)
        if candles.empty:
            print(f"{symbol}: no candles returned by {exchange}")
            continue
        path = cache.save(exchange, symbol, timeframe, candles)
        print(
            f"{symbol}: {len(candles)} candles {candles['timestamp'].iloc[0]} -> "
            f"{candles['timestamp'].iloc[-1]} cached at {path}"
        )
    return 0


def _cmd_backtest(args: argparse.Namespace, config: Config) -> int:
    strategy = args.strategy or config.strategy
    timeframe = args.timeframe or config.data.timeframe
    if args.cost_multiplier is not None:
        if args.cost_multiplier < 1:
            raise ConfigError("--cost-multiplier must be >= 1")
        config = dataclasses.replace(
            config, backtest=dataclasses.replace(config.backtest, cost_multiplier=args.cost_multiplier)
        )
    data = _load_data(args, config, timeframe)
    if args.walk_forward:
        return _walk_forward(args, config, data, strategy, timeframe)
    ledger = TradeLedger(config)
    result = run_backtest(config, data, strategy, timeframe, fill_listeners=(ledger.record,))
    returns = period_returns(result.equity_curve)
    trials = TrialLog(config.validation.trial_log)
    data_id = data_fingerprint(data)
    trials.record(strategy, args.symbol, timeframe, data_id, _trial_params(config, strategy, {}), returns)
    n_trials, trial_variance = trials.stats(strategy, args.symbol, timeframe, data_id)
    gates = evaluate_gates(
        result.metrics,
        config.validation,
        deflated_sharpe_ratio(returns, n_trials, trial_variance),
        n_trials,
        out_of_sample=False,
    )
    _finish_run(args, config, result, ledger, "backtest", strategy, timeframe, data, gates)
    return 0


def _cmd_paper_trade(args: argparse.Namespace, config: Config) -> int:
    strategy = args.strategy or config.strategy
    timeframe = args.timeframe or config.data.timeframe
    ledger = TradeLedger(config)
    engine = PaperEngine(config, args.symbol, strategy, timeframe, fill_listeners=(ledger.record,))
    print(f"PAPER MODE: simulated fills only, no API keys used, no orders sent. Strategy: {strategy}")
    if args.live_feed:
        exchanges = {config.spec(symbol).exchange for symbol in args.symbol}
        if len(exchanges) != 1:
            raise ConfigError(f"--live-feed needs all symbols on one exchange, got {sorted(exchanges)}")
        feed = live_candle_feed(
            build_adapter(exchanges.pop()),
            args.symbol,
            timeframe,
            config.backtest.history_window,
            config.paper.warmup_candles,
            config.paper.poll_seconds,
        )
        data: dict[str, pd.DataFrame] = {}
        print("Polling public candles; press Ctrl-C to stop.")
    else:
        data = _load_data(args, config, timeframe)
        feed = replay_feed(data, config.backtest.history_window)
    result = engine.run(feed, args.max_candles)
    _finish_run(args, config, result, ledger, "paper", strategy, timeframe, data)
    return 0


def _cmd_report(args: argparse.Namespace, config: Config) -> int:
    _, trades, metrics = load_run(args.run_dir)
    print(f"Run: {args.run_dir} ({len(trades)} closed trades)")
    print(format_metrics(metrics))
    report_path = Path(args.run_dir) / REPORT_FILE
    if report_path.is_file():
        print(f"Markdown report: {report_path}")
    return 0


def _cmd_live_trade(args: argparse.Namespace, config: Config) -> int:
    assert_live_trading_allowed(config)
    raise NotImplementedError(
        "Live trading gate passed, but no live order routing exists in this scaffold. "
        "Complete the roadmap gates in the README before implementing it."
    )


# -- helpers -----------------------------------------------------------------------------


def _load_data(args: argparse.Namespace, config: Config, timeframe: str) -> dict[str, pd.DataFrame]:
    """Resolve candles for every requested symbol from --csv, --sample or the cache."""
    if args.csv and len(args.csv) != len(args.symbol):
        raise ConfigError("Pass one --csv per --symbol, in the same order")
    data: dict[str, pd.DataFrame] = {}
    for position, symbol in enumerate(args.symbol):
        spec = config.spec(symbol)
        if args.csv:
            candles = load_csv(args.csv[position], fmt=args.csv_format, symbol=symbol.split(":")[-1])
            source = args.csv[position]
        elif args.sample:
            candles = CandleCache(SAMPLE_DIR).load(SAMPLE_SOURCE, symbol, timeframe)
            source = "bundled synthetic sample (not market data)"
        else:
            candles = CandleCache(config.data.cache_dir).load(spec.exchange, symbol, timeframe)
            source = f"cache ({spec.exchange})"
        if candles is None or candles.empty:
            raise FileNotFoundError(
                f"No {timeframe} candles for {symbol}. Run 'fetch-data', pass --csv, or use --sample."
            )
        print(f"{symbol}: {len(candles)} candles from {source}")
        data[symbol] = candles
    return data


def _finish_run(
    args: argparse.Namespace,
    config: Config,
    result: BacktestResult,
    ledger: TradeLedger,
    mode: str,
    strategy: str,
    timeframe: str,
    data: dict[str, pd.DataFrame],
    gates: list[GateResult] | None = None,
) -> None:
    """Write report + tax records for a run and print the metrics (and gates, if any)."""
    run_id = f"{mode}-{strategy}-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
    out_dir = Path(args.out) if args.out else Path(config.reports_dir) / run_id
    records_dir = Path(config.records_dir) / run_id
    context = {
        "Mode": mode,
        "Strategy": strategy,
        "Symbols": ", ".join(args.symbol),
        "Timeframe": timeframe,
        "Candles": ", ".join(f"{symbol}: {len(candles)}" for symbol, candles in data.items()) or "live feed",
        "Costs": _cost_summary(config, args.symbol),
    }
    report_path = write_report(result, out_dir, f"{mode.capitalize()} report: {strategy}", context, gates)
    ledger_path = ledger.export_csv(records_dir / TAX_LEDGER_FILE)
    schedule_vda_frame(result.trades, config).to_csv(records_dir / SCHEDULE_VDA_FILE, index=False)

    print(f"\n=== {mode.upper()} METRICS ({strategy}, {result.currency}) ===")
    print(format_metrics(result.metrics))
    print(f"Open positions at end : {len(result.open_positions)}")
    if gates:
        print(f"\n=== PROMOTION GATES ===\n{format_gates(gates)}")
    print(f"\nReport      : {report_path}")
    print(f"Tax records : {ledger_path.parent}/ ({TAX_LEDGER_FILE}, {SCHEDULE_VDA_FILE})")


def _cost_summary(config: Config, symbols: list[str]) -> str:
    """Describe the fee and slippage assumptions per symbol for the report header."""
    backtest = config.backtest
    parts = []
    for symbol in symbols:
        spec = config.spec(symbol)
        fee = spec.fee_bps if spec.fee_bps is not None else backtest.fee_bps
        slippage = spec.slippage_bps if spec.slippage_bps is not None else backtest.slippage_bps
        parts.append(f"{symbol} fee {fee:g} bps + slippage {slippage:g} bps per fill")
    return f"{'; '.join(parts)}; GST {backtest.gst_pct_on_fees:g}% on fees; cost multiplier {backtest.cost_multiplier:g}x"


def _trial_params(config: Config, strategy: str, overrides: dict[str, object]) -> dict[str, object]:
    """Everything that defines a trial: strategy parameters, overrides and the cost multiplier."""
    return {**config.strategies.get(strategy, {}), **overrides, "cost_multiplier": config.backtest.cost_multiplier}


def _walk_forward(
    args: argparse.Namespace, config: Config, data: dict[str, pd.DataFrame], strategy: str, timeframe: str
) -> int:
    """Sweep the configured grid, walk forward, and judge the stitched out-of-sample result."""
    train_size, test_size = args.walk_forward
    grid = config.sweeps.get(strategy, {})
    sweep = run_sweep(config, data, strategy, timeframe, grid)
    trials = TrialLog(config.validation.trial_log)
    data_id = data_fingerprint(data)
    for position, combination in enumerate(sweep.params):
        trials.record(
            strategy, args.symbol, timeframe, data_id, _trial_params(config, strategy, combination), sweep.returns[position]
        )
    report = walk_forward(sweep, config.account.starting_equity, train_size, test_size, args.anchored, args.embargo)
    n_trials, trial_variance = trials.stats(strategy, args.symbol, timeframe, data_id)
    gates = evaluate_gates(
        report.metrics,
        config.validation,
        deflated_sharpe_ratio(report.returns, n_trials, trial_variance),
        n_trials,
        out_of_sample=True,
        pbo=probability_of_backtest_overfitting(sweep.returns, config.validation.pbo_blocks),
        wfe=report.efficiency,
        positive_neighbour_share=sweep.positive_neighbour_share(),
    )
    currency = sweep.results[0].currency
    result = BacktestResult(report.equity_curve, report.trades, [], [], report.metrics, currency)
    run_id = f"walkforward-{strategy}-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
    out_dir = Path(args.out) if args.out else Path(config.reports_dir) / run_id
    context = {
        "Mode": "walk-forward (stitched out-of-sample)",
        "Strategy": strategy,
        "Symbols": ", ".join(args.symbol),
        "Timeframe": timeframe,
        "Folds": f"{len(report.folds)} {'anchored' if args.anchored else 'rolling'}, train {train_size} / "
        f"test {test_size} candles, embargo {args.embargo}",
        "Parameter sets swept": f"{len(sweep.params)} ({', '.join(grid) or 'configured parameters only'})",
        "Costs": _cost_summary(config, args.symbol),
    }
    report_path = write_report(result, out_dir, f"Walk-forward report: {strategy}", context, gates, report.folds)

    print(f"\n=== WALK-FORWARD ({strategy}, {len(report.folds)} folds, {len(sweep.params)} parameter set(s)) ===")
    print(f"{'fold':>4} {'test start (UTC)':<17} {'IS ret%':>8} {'OOS ret%':>9}  parameters")
    for fold in report.folds:
        print(
            f"{fold.index:>4} {fold.test_start:%Y-%m-%d %H:%M}  {fold.in_sample_return_pct:>8.2f} "
            f"{fold.out_of_sample_return_pct:>9.2f}  {fold.params or 'configured'}"
        )
    print(f"\n=== STITCHED OUT-OF-SAMPLE METRICS ({result.currency}) ===")
    print(format_metrics(report.metrics))
    print(f"\n=== PROMOTION GATES ===\n{format_gates(gates)}")
    print(f"\nReport      : {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
