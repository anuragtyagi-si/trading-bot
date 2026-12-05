"""Command-line interface: fetch-data, backtest, paper-trade, report, live-trade."""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from trading_bot import __version__
from trading_bot.backtest.engine import BacktestResult, run_backtest
from trading_bot.backtest.feed import replay_feed
from trading_bot.backtest.walk_forward import walk_forward_splits
from trading_bot.config.loader import Config, ConfigError, load_config
from trading_bot.data.cache import CandleCache
from trading_bot.data.csv_loader import FORMATS, load_csv
from trading_bot.data.schema import SchemaError
from trading_bot.execution import build_adapter
from trading_bot.execution.live_guard import LiveTradingRefused, assert_live_trading_allowed
from trading_bot.execution.paper import PaperEngine, live_candle_feed
from trading_bot.logging_setup import setup_logging
from trading_bot.records.tax import TradeLedger, schedule_vda_frame
from trading_bot.reporting.report import REPORT_FILE, format_metrics, load_run, write_report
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
    fetch.add_argument("--exchange", help="Adapter name (default: data.exchange)")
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
        help="Report in-sample vs out-of-sample metrics over rolling windows of TRAIN/TEST candles",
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
    exchange = args.exchange or config.data.exchange
    timeframe = args.timeframe or config.data.timeframe
    adapter = build_adapter(exchange)
    cache = CandleCache(config.data.cache_dir)
    since = pd.Timestamp(args.since, tz="UTC") if args.since else None
    for symbol in args.symbol:
        candles = adapter.fetch_ohlcv(symbol, timeframe, limit=args.limit, since=since)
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
    data = _load_data(args, config, timeframe)
    if args.walk_forward:
        return _walk_forward(args, config, data, strategy, timeframe)
    ledger = TradeLedger(config)
    result = run_backtest(config, data, strategy, timeframe, fill_listeners=(ledger.record,))
    _finish_run(args, config, result, ledger, "backtest", strategy, timeframe, data)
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
) -> None:
    """Write report + tax records for a run and print the metrics."""
    run_id = f"{mode}-{strategy}-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
    out_dir = Path(args.out) if args.out else Path(config.reports_dir) / run_id
    records_dir = Path(config.records_dir) / run_id
    context = {
        "Mode": mode,
        "Strategy": strategy,
        "Symbols": ", ".join(args.symbol),
        "Timeframe": timeframe,
        "Candles": ", ".join(f"{symbol}: {len(candles)}" for symbol, candles in data.items()) or "live feed",
        "Fees / slippage (bps)": f"{config.backtest.fee_bps:g} / {config.backtest.slippage_bps:g}",
    }
    report_path = write_report(result, out_dir, f"{mode.capitalize()} report: {strategy}", context)
    ledger_path = ledger.export_csv(records_dir / TAX_LEDGER_FILE)
    schedule_vda_frame(result.trades, config).to_csv(records_dir / SCHEDULE_VDA_FILE, index=False)

    print(f"\n=== {mode.upper()} METRICS ({strategy}, {result.currency}) ===")
    print(format_metrics(result.metrics))
    print(f"Open positions at end : {len(result.open_positions)}")
    print(f"\nReport      : {report_path}")
    print(f"Tax records : {ledger_path.parent}/ ({TAX_LEDGER_FILE}, {SCHEDULE_VDA_FILE})")


def _walk_forward(
    args: argparse.Namespace, config: Config, data: dict[str, pd.DataFrame], strategy: str, timeframe: str
) -> int:
    """Print in-sample vs out-of-sample metrics for each rolling window (no parameter fitting)."""
    if len(data) != 1:
        raise ConfigError("--walk-forward supports a single --symbol")
    symbol, candles = next(iter(data.items()))
    train_size, test_size = args.walk_forward
    windows = walk_forward_splits(candles, train_size, test_size)
    if not windows:
        raise ConfigError(f"Not enough candles ({len(candles)}) for train={train_size} + test={test_size}")
    print(f"\n=== WALK-FORWARD ({strategy}, {symbol}, {len(windows)} folds) ===")
    print(f"{'fold':>4} {'test start (UTC)':<20} {'train ret%':>10} {'test ret%':>10} {'test sharpe':>11} {'test trades':>11}")
    for window in windows:
        train = run_backtest(config, {symbol: window.train}, strategy, timeframe).metrics
        test = run_backtest(config, {symbol: window.test}, strategy, timeframe).metrics
        print(
            f"{window.index:>4} {window.test['timestamp'].iloc[0]:%Y-%m-%d %H:%M}     "
            f"{train['total_return_pct']:>10.2f} {test['total_return_pct']:>10.2f} "
            f"{test['sharpe_ratio']:>11.2f} {test['trade_count']:>11.0f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
