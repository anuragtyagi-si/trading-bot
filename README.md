# trading-bot

Research-first algorithmic trading scaffold, built India-first: INR crypto pairs on
FIU-registered Indian exchanges (CoinDCX first) and gold via MCX, with XAUUSD kept for
research. Python 3.11+.

**Paper trading is the default. Live trading ships disabled and no live order code path
exists.** Read the [risk disclaimer](#risk-disclaimer) before doing anything with real money.

## Architecture

```
                  config/default.yaml  (+ env vars for secrets, never in YAML)
                            |
                     trading_bot.config ── validation, contract specs, session calendars
                            |
  ┌─────────────────────────┼──────────────────────────────────────────────┐
  │ data/                   │                                              │
  │  CoinDCX public REST ───┤                                              │
  │  CCXT (public only)     ├─> unified OHLCV (timestamp UTC, o, h, l, c, v)│
  │  CSV: generic / Stooq / │        |            cache: data/cache/*.csv  │
  │       MCX bhavcopy      │        v                                     │
  └─────────────────────────┘   candle feed (replay or live poll, closed candles only)
                                     |
                                     v
        ┌──────────────────── backtest/simulator.py ────────────────────┐
        │ 1. fill orders queued on candle t-1 at the OPEN of candle t   │
        │    (slippage, fees, TDS, tick rounding, session hours)        │
        │ 2. check stops / targets inside candle t                      │
        │ 3. mark to market, update risk limits                         │
        │ 4. strategies/  on_candle(closed candles) -> Signal           │
        │ 5. risk/        size + pre-trade check -> approve / reject    │
        └───────┬───────────────────────────────────────┬───────────────┘
                │ used by both                          │ every fill
     backtest/engine.py   execution/paper.py            v
     (stored candles)     (PaperEngine)          records/  tax ledger + Schedule VDA CSV
                │                                reporting/ trades, equity, metrics, report.md
                v
     execution/ ExchangeAdapter: coindcx (public data only) | coinswitch, zebpay, kite_mcx (stubs)
     execution/live_guard.py: refuses live unless config flag AND env keys are present
```

| Package | Responsibility |
| --- | --- |
| `config/` | YAML loading, validation, rejects inline secrets |
| `instruments/` | `ContractSpec` (tick, lot, multiplier, TDS, leverage cap) and session calendars |
| `data/` | Unified OHLCV schema, CSV cache, CSV loader (generic, Stooq, MCX bhavcopy), CCXT fetcher, gold adapters, synthetic generator |
| `strategies/` | `Strategy.on_candle(candles) -> Signal`; EMA trend-following, RSI mean-reversion |
| `risk/` | Position sizing, per-trade cap, max positions, daily-loss limit, drawdown breaker, kill switch |
| `backtest/` | Event-driven simulator, metrics, walk-forward splits |
| `execution/` | `PaperEngine`, `ExchangeAdapter` interface, CoinDCX/CoinSwitch/ZebPay/Kite adapters, live gate |
| `records/` | Indian tax-compliance ledger and Schedule VDA summary |
| `reporting/` | Trade log, equity curve, metrics as CSV + Markdown |

## Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

No API keys are needed for anything in this repository today. `.env.example` lists the
variable names a future live mode would read; `.env` is gitignored.

## Usage

Run as `trading-bot <command>` or `python -m trading_bot <command>`. Every command has `--help`.
Global options (`--config PATH`, `--verbose`) go before the command.

### fetch-data

Downloads public candles (no keys) into `data/cache/<exchange>/`.

```bash
trading-bot fetch-data --symbol BTC/INR --symbol ETH/INR --timeframe 1h --limit 1500
trading-bot fetch-data --symbol BTC/INR --timeframe 1d --since 2024-01-01 --limit 365
```

CoinDCX public candles support `1m`, `15m`, `1h`, `1d`.

### backtest

Data comes from `--csv`, from the bundled synthetic set with `--sample`, or from the cache.

```bash
trading-bot backtest --symbol BTC/INR --sample                       # offline, synthetic
trading-bot backtest --symbol BTC/INR --symbol ETH/INR               # cached CoinDCX candles
trading-bot backtest --symbol MCX:GOLDM --sample --strategy rsi_mean_reversion
trading-bot backtest --symbol XAUUSD --timeframe 1d --csv xauusd_d.csv          # Stooq
trading-bot backtest --symbol MCX:GOLD --timeframe 1d --csv bhavcopy.csv        # MCX bhavcopy
trading-bot backtest --symbol BTC/INR --sample --walk-forward 800 400
```

Writes `reports/<run>/` (`report.md`, `trades.csv`, `equity_curve.csv`, `metrics.csv`) and
`records/<run>/` (`tax_ledger.csv`, `schedule_vda.csv`). All symbols in one run must share
a quote currency; starting equity is denominated in it.

`--walk-forward TRAIN TEST` prints in-sample and out-of-sample metrics per rolling window.
It does not fit parameters; that is on the roadmap.

### paper-trade

Same simulator as the backtest, tagged `paper`. Never sends an order, never reads a key.

```bash
trading-bot paper-trade --symbol BTC/INR --symbol ETH/INR --sample --max-candles 1200   # replay
trading-bot paper-trade --symbol BTC/INR --timeframe 15m --live-feed                    # live public candles
```

With `--live-feed` the first poll only primes indicator history; trading starts with the
next candle that closes. Stop with Ctrl-C; the report is written on exit.

### report

```bash
trading-bot report --run-dir reports/backtest-ema_trend-20240101T000000Z
```

### live-trade

Exists only to exercise the gate. It exits with an error unless `mode: live`,
`live_trading.enabled: true` and both key environment variables are set, and even then it
stops with "no live order routing exists".

## Simulation rules

- Strategies see closed candles only. A signal on candle `t` fills at the open of `t+1`.
- Market and stop fills pay `slippage_bps` against you, then round to the tick against you.
  Targets fill at the limit price. Fees are `fee_bps` of notional per fill.
- If a candle touches both stop and target, the stop is assumed to have filled first.
- An entry is cancelled if the next open has already gapped through its stop.
- Nothing fills outside an instrument's session; queued orders wait for the next session.
  Daily candles are tradable on any trading day.
- 1% TDS is withheld on the sell leg of crypto instruments and reduces simulated equity
  (`backtest.tds_reduces_equity`), because it is cash you do not have until you file.
- Positions open at the end of a run stay open, marked at the last close.

## Config reference

`config/default.yaml`; unknown keys are rejected.

| Key | Default | Meaning |
| --- | --- | --- |
| `mode` | `paper` | `paper` or `live`; `live` also needs the flag below and env keys |
| `live_trading.enabled` | `false` | Explicit opt-in for live mode |
| `live_trading.api_key_env`, `api_secret_env` | `COINDCX_API_KEY`, `COINDCX_API_SECRET` | Names of env vars holding keys |
| `account.starting_equity` | `1000000` | In the quote currency of the traded symbols |
| `data.cache_dir`, `data.exchange`, `data.timeframe` | `data/cache`, `coindcx`, `1h` | Market-data source and cache |
| `strategy` | `ema_trend` | Default strategy; parameters under `strategies.<name>` |
| `strategies.ema_trend` | 20 / 50 EMA, ATR 14, stop 2 ATR, trail 3 ATR | `atr_trail_mult: 0` disables trailing |
| `strategies.rsi_mean_reversion` | RSI 14, 30 / 70, exit 50, stop 2 ATR | `atr_target_mult`, `trend_filter`, `trend_period` |
| `risk.risk_per_trade_pct` | `1.0` | Equity risked between entry and stop |
| `risk.max_risk_per_trade_pct` | `2.0` | Hard cap; larger proposals are rejected (values above 5 are refused) |
| `risk.max_concurrent_positions` | `3` | |
| `risk.max_daily_loss_pct` | `3.0` | Blocks new entries until the next day (`risk.timezone`, IST) |
| `risk.max_drawdown_pct` | `15.0` | Circuit breaker; halts until `RiskManager.reset_halt()` |
| `risk.flatten_on_halt` | `true` | Close open positions at the next open when halted |
| `risk.max_leverage` | `1.0` | Notional / equity cap; instruments may override |
| `risk.kill_switch_file` | `KILL_SWITCH` | Create the file, or set `TRADING_BOT_KILL=1`, to block entries |
| `backtest.fee_bps`, `slippage_bps` | `10`, `5` | Cost model shared with paper trading |
| `backtest.history_window` | `500` | Closed candles passed to the strategy |
| `paper.poll_seconds`, `warmup_candles` | `30`, `300` | Live public feed |
| `sessions.<name>` | `mcx`: 09:00-23:30 IST, Mon-Fri | `timezone`, `open`, `close`, `weekdays`, `holidays` |
| `instruments.<symbol>` | see file | `exchange`, `asset_class`, `quote_currency`, `tick_size`, `qty_step`, `min_qty`, `contract_multiplier`, `price_quotation`, `session`, `allow_short`, `tds_bps`, `max_leverage`, `expiry_note` |
| `logging.*` | INFO, `logs/trading_bot.log` | Console key=value lines; rotating JSON-lines file |

Risk sizing is `equity * risk% / (stop distance * contract multiplier)`, rounded down to the
lot. There is no martingale, averaging down or loss-doubling anywhere.

## India

### Exchanges: FIU-registered only

Only Indian exchanges registered with FIU-IND are in scope. No offshore crypto exchange
adapter exists and none should be added.

| Adapter | Status |
| --- | --- |
| `coindcx` | Public market data implemented. Balance and order methods raise `NotImplementedError` (paper only). |
| `coinswitch` | Interface-conforming stub. |
| `zebpay` | Interface-conforming stub. |
| `kite_mcx` | Interface-conforming stub for MCX gold via Zerodha Kite Connect. |

CCXT and CoinDCX, checked against CCXT 4.5.x:

- CCXT ships **no `coindcx` exchange class**. The adapter checks at runtime
  (`CoinDCXAdapter.uses_ccxt()`), uses CCXT if a future release adds one, and otherwise
  calls CoinDCX's public REST API (`markets_details` and `market_data/candles`).
- Public candles are limited to `1m`, `15m`, `1h`, `1d` and 1000 rows per request; the
  adapter pages backwards for longer histories.
- CoinDCX's USDT markets carry a different exchange code from its INR markets in the
  public API, which suggests they are served from an external order book. Prefer the INR
  pairs, and confirm with CoinDCX how USDT pairs are executed and taxed before trading them.
- CCXT has no CoinSwitch class. It does have `zebpay`, which is not wired here.
- Contract specs in the config (ticks, steps) were read from CoinDCX's market list once and
  are not refreshed automatically.

### VDA tax and record-keeping

Crypto is a virtual digital asset: gains are taxed at a flat 30% (plus surcharge and cess)
under Sec. 115BBH, with no deduction other than cost of acquisition and no set-off or
carry-forward of losses. 1% TDS under Sec. 194S applies to the sale consideration.

Every simulated fill is written to `records/<run>/tax_ledger.csv`:

`timestamp_ist, exchange, instrument, asset_class, side, quantity, price, gross_value, fees,
tds_amount, net_value, currency, order_id, strategy, mode, remarks`

Closed crypto round trips are summarised in `schedule_vda.csv`, shaped like Schedule VDA:

`sl_no, instrument, exchange, date_of_acquisition, date_of_transfer, head_of_income,
quantity, cost_of_acquisition, consideration_received, income_from_transfer,
tds_deducted_194s, fees_not_deductible, currency`

`head_of_income` is left blank for your CA. USDT rows need converting to INR. The TDS model
is a simplification (1% on every sell leg); reconcile against the exchange's TDS
certificates and Form 26AS. These files are record-keeping aids, not tax advice.

TDS matters for strategy design: at 1% of sale value per round trip, a strategy that turns
over its full equity 100 times a year has 100% of equity withheld during the year.

### Gold: MCX route vs offshore XAUUSD

- **MCX gold** (GOLD 1 kg, GOLDM 100 g, quoted in INR per 10 g) is the domestic, regulated
  route. Contract specs, the 09:00-23:30 IST session and a holiday list are configurable;
  paper fills respect session hours and the 1 INR tick. The calendar is a stub: holidays
  are empty by default, and the later close during US winter time and special sessions
  are not modelled. Expiry and rollover are not automated; roll manually before the tender
  period.
- **Offshore leveraged XAUUSD** (CFDs / margin forex with foreign brokers) is problematic
  for Indian residents under FEMA and the Liberalised Remittance Scheme, which does not
  permit remittances for margin trading. `XAUUSD` is included for research and backtesting
  only. Evaluate MCX or other domestic routes before any live gold trading.
- **Kite Connect cost**: Zerodha's Kite Connect API is a paid monthly subscription and
  needs a Zerodha account with the commodity segment enabled. No keys exist yet, so the
  Kite adapter is an interface plus paper simulation. Check current pricing with Zerodha.

### Free historical gold data

| Source | Use | Loader |
| --- | --- | --- |
| MCX bhavcopy archives (mcxindia.com, Market Data → Bhavcopy) | Daily MCX GOLD / GOLDM | `--csv file.csv --timeframe 1d` (auto-detected). Concatenate daily files; the nearest expiry per day becomes the series. No back-adjustment, so roll gaps remain. |
| Stooq daily CSV (stooq.com, symbol `xauusd`) | Daily XAUUSD | `--csv xauusd_d.csv --timeframe 1d` (auto-detected) |

The bhavcopy parser expects the columns `Date, Instrument Name, Symbol, Expiry Date, Open,
High, Low, Close, Volume(Lots)` and was tested against a hand-made fixture, not a
downloaded file. Verify it against a real archive before relying on it.

## Testing

```bash
pytest
```

Runs offline. Covers risk limits, backtest accounting against hand-computed PnL and fees,
no-look-ahead fill timing, both strategies, MCX session and tick rules, adapters, the live
gate, tax record columns and the CLI end to end. GitHub Actions runs it on every push.

`data/sample/synthetic/` holds seeded random-walk candles for offline runs. They are not
market data, and results on them say nothing about real performance.

## Development roadmap

Each stage is a gate: do not move on until the previous one holds up.

1. **Backtest**: real CoinDCX and MCX history, realistic fees and slippage, TDS on. Add
   parameter fitting and more strategies here.
2. **Walk-forward**: fit on train windows, judge only on out-of-sample windows. Stop if
   out-of-sample results collapse.
3. **Paper trading, 4-8 weeks**: live public candles, daily comparison of paper fills with
   backtest expectations. Needs persistent state across restarts, which is not built yet.
4. **Live pilot gates**, all required: paper results consistent with backtests; exchange
   order routing implemented and tested with the smallest order size; trade-only API keys
   with no withdrawal permission and IP whitelisting; kill switch and breakers exercised;
   order reconciliation against the exchange; CA sign-off on record-keeping; capital
   limited to an amount you can lose entirely.

## Known gaps

- No order placement, balance or order-status calls for any venue.
- No Kite Connect integration (data or orders); MCX gold is CSV plus paper only.
- Paper state is in memory; a restart loses open positions.
- MCX holiday calendar, expiry and rollover are manual.
- Walk-forward does not optimise parameters.
- One strategy per run, one quote currency per run, no INR/USD conversion.

## Risk disclaimer

- **No strategy guarantees profit.** Backtests and paper results overstate what live
  trading delivers; the included strategies are starting points, not edges. You can lose
  all the capital you trade.
- **Crypto tax in India**: 30% on gains plus 1% TDS on sales, no loss set-off. Many
  strategies that look profitable before tax and TDS are not after.
- **Gold**: leveraged offshore XAUUSD has FEMA complications for Indian residents.
  Evaluate MCX or spot routes before any live gold trading.
- **API keys**: trade-only, never with withdrawal permission, never committed. Keys are
  read from environment variables only.
- Nothing here is financial, legal or tax advice. Consult a SEBI-registered adviser and a
  chartered accountant.
