# trading-bot

Research-first algorithmic trading scaffold for an Indian resident: crypto on
FIU-registered Indian venues and gold on MCX. Python 3.11+.

**Paper trading is the default. Live trading ships disabled and no live order code path
exists.** No strategy here is claimed to be profitable; each is a hypothesis that must
pass the [promotion gates](#promotion-gates). Read the [risk disclaimer](#risk-disclaimer)
before doing anything with real money.

## Research packs

The design follows five research packs saved verbatim in `docs/research/`. They are
inputs, not verified facts: check any figure against the primary source before relying
on it. They discuss offshore venues only as research evidence; nothing offshore is
integrated here.

| Pack | Where it lands in the code |
| --- | --- |
| `strategy-research-grok.md` | `strategies/` S1-S4 and regime filter; DSR / PBO kill gates in `backtest/validation.py` |
| `quant-methodology-gemini.md` | `backtest/` cost model, dual ledger, metrics dashboard, walk-forward, trial log, gates |
| `risk-architecture-chatgpt.md` | `risk/` defaults and rules in `config/default.yaml`; roadmap below |
| `india-trading-routes-grok.md` | `execution/` venue stack; instrument specs; `records/` fields |
| `india-compliance-chatgpt.md` | `records/`; India section and pre-live gates below |

Where packs disagree, the stricter value is used (for example a deflated Sharpe ratio
above 0.95, not 0.90), and risk limits follow the risk pack as instructed.

## Architecture

```
                  config/default.yaml  (+ env vars for secrets, never in YAML)
                            |
                     trading_bot.config ── validation, contract specs, session calendars
                            |
  ┌─────────────────────────┼───────────────────────────────────────────────┐
  │ data/                   │                                               │
  │  Delta India public REST├─> unified OHLCV (timestamp UTC, o, h, l, c, v │
  │  CoinDCX public REST    │    [+ funding_rate for perpetuals])           │
  │  CSV: generic / Stooq / │        |            cache: data/cache/*.csv   │
  │       MCX bhavcopy      │        v                                      │
  └─────────────────────────┘   candle feed (replay or live poll, closed candles only)
                                     |
                                     v
        ┌──────────────────── backtest/simulator.py ─────────────────────┐
        │ 1. fill orders queued on candle t-1 at the OPEN of candle t    │
        │    (slippage, fees + GST, TDS, tick rounding, session hours)   │
        │ 2. check stops / targets inside candle t                       │
        │ 3. accrue funding, mark to market, update risk limits          │
        │ 4. strategies/  on_candle(closed candles) -> Signal            │
        │    (regime filter and event / funding guards live here)        │
        │ 5. risk/        size + pre-trade check -> approve / reject     │
        └───────┬────────────────────────────────────────┬───────────────┘
                │ used by both                           │ every fill
     backtest/engine.py   execution/paper.py             v
     (stored candles)     (PaperEngine)           records/  tax ledger + Schedule VDA CSV
                │
                v
     backtest/walk_forward.py  sweep -> in-sample selection -> stitched out-of-sample
     backtest/validation.py    trial log, DSR, PBO, promotion gates
     reporting/                trades, equity, metrics (Ledger A and B), gates, report.md

     execution/ ExchangeAdapter: delta_india, coindcx (public data only)
                                 coinswitch, zebpay, kite_mcx (stubs)
     execution/live_guard.py: refuses live unless config flag AND env keys are present
```

## Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

No API keys are needed for anything in this repository today. `.env.example` lists the
variable names a future live mode would read; `.env` is gitignored.

## Strategies

All strategies see closed candles only, carry an ATR stop on every entry and take their
parameters from `strategies.<name>` in the config.

| Name | What it does |
| --- | --- |
| `tsmom_trend` (S1, default) | Dual-timeframe time-series momentum. Bias from completed daily bars (trailing return and moving average); entry on the data timeframe when the close confirms; ATR stop and trail; entries only in a `TREND` regime. |
| `donchian_breakout` (S2) | Close beyond the prior N-candle channel, after a Bollinger-bandwidth compression and in the direction of the daily trend; exit on the opposite channel or the stop. |
| `range_mean_reversion` (S3) | Fades a z-score extreme back to the mean, only in a `RANGE` regime; half risk, hard ATR stop, time stop. |
| `guarded_trend` (S4) | Wraps a base strategy (S1 by default). The event guard blocks or shrinks gold entries around scheduled US releases; the funding guard does the same for perpetual entries when funding is extreme against the trade. Exits are never blocked. |
| `ema_trend`, `rsi_mean_reversion` | The original starters, kept as simple reference implementations. |

**Regime filter** (`strategies/regime.py`): a 2-of-3 vote of ADX, realised-volatility
percentile and moving-average slope classifies the market as `TREND`, `RANGE` or
`NEUTRAL`. Nothing opens in `NEUTRAL`. Set `regime_filter: false` to compare results
with and without it; an untested filter is just more curve-fitting.

The event calendar (`strategies.guarded_trend.event_guard.events`) ships empty, like
the MCX holiday list: fill in release times by hand. The funding guard needs a
`funding_rate` column, which `fetch-data` provides for Delta Exchange India symbols.

## Usage

Run as `trading-bot <command>` or `python -m trading_bot <command>`. Every command has
`--help`. Global options (`--config PATH`, `--verbose`) go before the command.

### fetch-data

Downloads public candles (no keys) into `data/cache/<exchange>/`. The venue is taken
from the instrument's config entry.

```bash
trading-bot fetch-data --symbol BTC/USD:PERP --symbol ETH/USD:PERP --timeframe 4h --limit 3000   # Delta Exchange India
trading-bot fetch-data --symbol BTC/INR --symbol ETH/INR --timeframe 1h --limit 1500             # CoinDCX spot
```

CoinDCX public candles support `1m`, `15m`, `1h`, `1d`. Delta Exchange India also
serves `4h` and adds its funding-rate series.

### backtest

Data comes from `--csv`, from the bundled synthetic set with `--sample`, or from the cache.

```bash
trading-bot backtest --symbol BTC/INR --sample                                   # offline, synthetic
trading-bot backtest --symbol BTC/USD:PERP --symbol ETH/USD:PERP --timeframe 4h --strategy guarded_trend
trading-bot backtest --symbol MCX:GOLDM --sample --strategy range_mean_reversion
trading-bot backtest --symbol MCX:GOLD --timeframe 1d --csv bhavcopy.csv         # MCX bhavcopy
trading-bot backtest --symbol XAUUSD --timeframe 1d --csv xauusd_d.csv           # Stooq, research only
trading-bot backtest --symbol BTC/INR --sample --cost-multiplier 2               # cost-stress run
trading-bot backtest --symbol BTC/USD:PERP --sample --strategy donchian_breakout \
    --walk-forward 800 300 --embargo 24                                          # walk-forward validation
```

A plain backtest writes `reports/<run>/` (`report.md`, `trades.csv`, `equity_curve.csv`,
`metrics.csv`, `gates.csv`) and `records/<run>/` (`tax_ledger.csv`, `schedule_vda.csv`),
and prints the metrics and the promotion gates. All symbols in one run must share a
quote currency; starting equity is denominated in it.

`--walk-forward TRAIN TEST` (sizes in candles):

1. Backtests every combination of the strategy's grid under `sweeps` in the config (the
   configured parameters alone if there is no grid) over the whole data set, and logs
   each as a trial.
2. For each fold, picks the parameter set on the in-sample slice only, by Sharpe ratio
   averaged with its grid neighbours so a plateau beats a lone peak.
3. Stitches the out-of-sample slices into one curve and reports its metrics and gates.

Folds roll by default; `--anchored` grows the train window instead. `--embargo N` drops
N candles between train and test. Each simulation is continuous, so positions and risk
state carry across fold boundaries.

### paper-trade

Same simulator as the backtest, tagged `paper`. Never sends an order, never reads a key.

```bash
trading-bot paper-trade --symbol BTC/INR --symbol ETH/INR --sample --max-candles 1200   # replay
trading-bot paper-trade --symbol BTC/USD:PERP --timeframe 1h --live-feed                # live public candles
```

With `--live-feed` the first poll only primes indicator history; trading starts with the
next candle that closes. Stop with Ctrl-C; the report is written on exit.

### report

```bash
trading-bot report --run-dir reports/backtest-tsmom_trend-20240101T000000Z
```

### live-trade

Exists only to exercise the gate. It exits with an error unless `mode: live`,
`live_trading.enabled: true` and both key environment variables are set, and even then it
stops with "no live order routing exists".

## Backtest methodology

- **No look-ahead.** A signal on candle `t` fills at the open of `t+1`. Higher-timeframe
  bars are built from completed candles only.
- **Fills.** Market and stop fills pay slippage against you, then round to the tick
  against you. A stop gapped through fills at the open, not at the stop price. If a
  candle touches both stop and target, the stop is assumed first. An entry is cancelled
  if the next open has already gapped through its stop. Nothing fills outside an
  instrument's session.
- **Costs, charged on every fill.** Venue fee (`instruments.<symbol>.fee_bps`) plus 18%
  GST; slippage, multiplied by `stress_slippage_mult` after a candle whose range is more
  than twice the recent median; funding on perpetuals from the data's `funding_rate`
  (or the instrument's default rate, never zero); 1% TDS on VDA sells.
  `--cost-multiplier 2` doubles fees and slippage; a strategy should survive it.
- **Two ledgers.** Ledger A is pre-tax and is for comparing strategies. Ledger B is
  for go/no-go: it charges 31.2% on the gross gain of every winning VDA trade, gives no
  credit for losing trades, and treats TDS as a tax credit rather than a cost. A
  pre-tax profit factor below 1.45 loses money after that tax.
- **Metrics.** Total and annualised return, Sharpe, Sortino, max drawdown depth and
  duration, Calmar, profit factor, win rate, payoff ratio, expectancy in currency and in
  R with its standard error and t-statistic, skew of R, holding period, cost drag, and
  the Ledger B figures. Sharpe and Sortino use per-candle returns, zero risk-free rate,
  annualised by the observed candles per year.
- **Trial log.** Every configuration backtested is appended to `reports/trial_log.csv`
  (local, not committed). The deflated Sharpe ratio is computed against the number of
  trials logged for that strategy, symbols, timeframe and data set, so repeated tweaking
  raises the bar. Deleting the log defeats the gate.

### Promotion gates

Printed with every backtest and written to `gates.csv`. A strategy with any failed or
unevaluated gate is reported as **FLAGGED, not promoted**. Thresholds are under
`validation` in the config.

| Gate | Default | Evaluated in |
| --- | --- | --- |
| Deflated Sharpe ratio at the logged trial count | > 0.95 | every run |
| Probability of backtest overfitting (CSCV, 8 blocks) | < 0.20 | walk-forward with a grid |
| Walk-forward efficiency (out-of-sample / in-sample return) | >= 0.50 | walk-forward |
| Out-of-sample Sharpe after costs | >= 0.7 | walk-forward |
| Share of the best set's grid neighbours with positive Sharpe | >= 0.5 | walk-forward with a grid |
| Max drawdown | <= 20% | every run |
| Closed trades | >= 150 | every run |
| t-statistic of trade R multiples | > 3 | every run |
| Post-tax profit factor (Ledger B) | >= 1.25 | every run |
| Net profit without the three best trades | > 0 | every run |
| Cost drag | <= 40% of winning-trade profit | every run |

A plain backtest can therefore never be promoted: the out-of-sample gates are "NOT RUN"
until a walk-forward run evaluates them. Passing every gate makes a strategy eligible
for paper trading; it is not a profit claim.

## Risk management

Defaults in `config/default.yaml` are the conservative settings of the risk pack for an
unproven system. Limits only block new risk; exits are never blocked.

| Rule | Default |
| --- | --- |
| Risk per trade (stop distance plus round-trip costs) | 0.5% of equity; proposals above 1.0% rejected; the config refuses a cap above 2% |
| Drawdown response | 3%: half size; 5%: quarter size; 7.5%: no new positions; 10%: hard halt, flatten, manual reset |
| Daily / weekly loss | 2% / 4%: no new entries until the next IST day / week |
| Aggregate open risk | 1.5% of equity across all open positions |
| Correlated cluster | 1.0% across instruments sharing a `risk_cluster` (BTC and ETH, spot and perps) |
| Concurrent positions | 3 |
| Fractional Kelly | Once 30 trades have closed, risk per trade is capped at a quarter of the realised Kelly fraction; a non-positive edge stops new entries |
| Leverage | 1.0x notional / equity; MCX futures override to 5x because one lot cannot be bought otherwise |
| Stop-loss | Required on every entry |
| Reward-to-risk | At least 1.5 for entries with a fixed target |
| Kill switch | `KILL_SWITCH` file or `TRADING_BOT_KILL=1` |

**Psychology as rules.** The behaviours that wreck discretionary traders are blocked
mechanically:

- Revenge trading: three consecutive losses pause new entries for 120 minutes; the daily
  and weekly stops end the session.
- Overtrading: at most 5 entries a day, 2 per instrument, 30 minutes apart.
- Martingale and averaging down: not implemented anywhere; size can only be scaled down.
- Chasing news: the S4 event guard blocks entries around scheduled releases.
- Tilt: risk limits are read from the config at start-up and cannot be changed while a
  run is in progress. Change them only between runs, and re-test.

## Config reference

`config/default.yaml` is commented key by key; unknown keys are rejected.

| Section | Contents |
| --- | --- |
| `mode`, `live_trading` | `paper` by default; live needs `enabled: true` and env-var names for keys |
| `account`, `data`, `paper`, `logging`, `records`, `reporting` | Starting equity, cache, feed polling, log file, output directories |
| `strategy`, `strategies`, `sweeps` | Default strategy, parameters per strategy, walk-forward grids |
| `risk` | The table above |
| `backtest` | Fallback fee and slippage, GST, cost multiplier, stress slippage, history window, VDA tax rate |
| `validation` | Gate thresholds and the trial-log path |
| `sessions` | Named calendars: `timezone`, `open`, `close`, `weekdays`, `holidays` |
| `instruments` | Per symbol: venue, tick, lot, multiplier, session, shorting, fees, slippage, TDS, funding, `tax_regime`, `risk_cluster`, leverage cap |

## India

### Execution stack

| Leg | Venue | Adapter | Status |
| --- | --- | --- | --- |
| Crypto, primary | Delta Exchange India perpetuals (`BTC/USD:PERP`, `ETH/USD:PERP`) | `delta_india` | Public candles and funding implemented; orders raise `NotImplementedError` (paper only) |
| Crypto, spot | CoinDCX INR spot (`BTC/INR`, `ETH/INR`) | `coindcx` | Public candles implemented; orders raise `NotImplementedError` (paper only) |
| Gold | MCX Gold Mini via Zerodha Kite Connect (`MCX:GOLDM`, also `MCX:GOLD`) | `kite_mcx` | Interface stub; paper simulation with MCX specs and session |
| Crypto, alternative | CoinSwitch PRO | `coinswitch` | Interface stub |
| Crypto, secondary | ZebPay | `zebpay` | Interface stub |

Rules of the stack:

- **FIU-registered Indian venues only.** FIU-IND registration is an anti-money-laundering
  registration, not a licence or a safety guarantee. Verify a venue's current status
  before depositing, keep only trading float on an exchange, and sweep profits to the bank.
- **WazirX is not a first choice** (2024 hack, long suspension, residual recovery
  mechanics) and has no adapter.
- **P2P is avoided**: bank-freeze risk and the TDS burden falls on you, with no benefit
  to a bot. Fund only from your own bank account by UPI/IMPS/NEFT, and withdraw to it.
- **Offshore XAUUSD, forex and CFD trading is prohibited** for Indian residents under
  FEMA; the Liberalised Remittance Scheme cannot fund overseas margin, and that includes
  prop-firm accounts trading offshore CFDs. `XAUUSD` exists here for backtesting on
  free historical data only and must never be routed to a broker. Gold exposure comes
  from MCX (or gold ETFs) only.

Venue notes:

- Delta's perpetuals are quoted in USD and margined and settled through INR at the
  exchange's own conversion rate. The simulator accounts in USD for these symbols and
  does not model that conversion. Quantity is in contracts (0.001 BTC, 0.01 ETH).
  Funding is read from Delta's public funding series, which this code treats as percent
  per 8-hour interval; confirm that unit against Delta's documentation before relying
  on funding figures.
- CCXT (4.5.x) ships no `coindcx` class. The adapter checks at runtime
  (`CoinDCXAdapter.uses_ccxt()`) and otherwise calls CoinDCX's public REST API, which
  serves 1000 candles per request at `1m`, `15m`, `1h`, `1d`.
- CoinDCX INR spot costs 0.50% per side at the base tier plus GST. With 1% TDS on
  sells, spot is expensive to trade actively, which is why perpetuals are the primary
  leg. CoinDCX's USDT books mirror offshore liquidity; prefer INR pairs.
- Fees and contract specs in the config were taken from the packs and from the venues'
  public market lists on one day. They are not refreshed automatically.

### Tax and records

- **Spot crypto (VDA):** 30% tax on gains plus cess under Sec. 115BBH, with only the
  cost of acquisition deductible and no set-off or carry-forward of losses; 1% TDS on
  sale consideration under Sec. 194S. A year of small wins and one large loss can still
  produce a large tax bill.
- **Crypto derivatives: unsettled.** Venues market INR-settled perpetuals as business
  income outside the VDA regime. There is no clear CBDT clarification. This code
  models them under the harsher VDA treatment (`tax_regime: vda_assumed`, no TDS) until
  advised otherwise. **A written CA opinion on derivatives tax treatment is a pre-live
  gate.**
- **MCX gold futures:** non-speculative business income; losses can be set off and
  carried forward under the normal rules.
- The Income-tax Act 2025 renumbers these provisions from April 2026. Verify section
  and form numbers on incometax.gov.in before filing.

Every simulated fill is written to `records/<run>/tax_ledger.csv`:

`timestamp_ist, timestamp_utc, financial_year, exchange, instrument, asset_class,
tax_regime, side, quantity, price, gross_value, fees, gst_amount, tds_amount, net_value,
currency, order_id, strategy, mode, remarks`

Closed crypto round trips are summarised in `schedule_vda.csv`, one row per transfer as
Schedule VDA requires:

`sl_no, financial_year, instrument, exchange, date_of_acquisition, date_of_transfer,
head_of_income, tax_treatment, quantity, cost_of_acquisition, consideration_received,
income_from_transfer, tds_deducted_194s, fees_not_deductible, gst_not_deductible,
funding_paid, currency`

`head_of_income` is left blank for your CA. USD and USDT rows need converting to INR.
Exchange-side identifiers (exchange trade ids, TDS references, algo ids) exist only
for live fills and are not produced. Amounts are floats, not fixed-precision decimals.
Reconcile against exchange statements and Form 26AS monthly and keep records for at
least eight years. These files are record-keeping aids, not tax advice.

### SEBI retail algo framework (MCX leg)

| Date | Event |
| --- | --- |
| 4 Feb 2025 | SEBI circular on retail participation in algorithmic trading |
| 5-6 May 2025 | NSE and MCX implementation standards |
| 1 Oct 2025 | Phased implementation begins for ready brokers |
| 1 Apr 2026 | Applies to all stock brokers |

What it means for this bot once the MCX leg goes live: orders through a broker API
must come from a static IP whitelisted with the broker; a self-built algo below the
exchange's orders-per-second threshold (10 per second in the packs) trades under a
generic algo id without registration; selling or sharing the algo needs exchange
empanelment. A swing bot sends a few orders a day. Confirm the current MCX circular and
your broker's requirements before the live pilot. Crypto exchanges are outside this
framework.

Kite Connect: the packs report a free personal plan for orders without market data and
a paid plan (about ₹500 a month) for live and historical data, with a daily login.
Check current pricing with Zerodha. No keys exist yet.

MCX contract notes: Gold Mini is a 100 g lot quoted per 10 g with a ₹1 tick. One lot is
a large notional, so a small account cannot size it at 0.5% risk; the packs suggest
roughly ₹3-5 lakh for the gold leg. The session is 09:00-23:30 IST; the later winter
close, holidays and special sessions are not modelled, and expiry and rollover are
manual.

### Free historical gold data

| Source | Use | Loader |
| --- | --- | --- |
| MCX bhavcopy archives (mcxindia.com) | Daily MCX GOLD / GOLDM | `--csv file.csv --timeframe 1d` (auto-detected). Nearest expiry per day; no back-adjustment, so roll gaps remain. |
| Stooq daily CSV (symbol `xauusd`) | Daily XAUUSD, research only | `--csv xauusd_d.csv --timeframe 1d` (auto-detected) |

The bhavcopy parser expects `Date, Instrument Name, Symbol, Expiry Date, Open, High,
Low, Close, Volume(Lots)` and was tested against a hand-made fixture, not a downloaded
file. Verify it against a real archive before relying on it.

## Testing

```bash
pytest
```

Runs offline. `data/sample/synthetic/` holds seeded random-walk candles for offline
runs. They are not market data, and results on them say nothing about real performance.
GitHub Actions runs the suite on every push.

## Roadmap: 90 days, gated

Each stage is a gate. Failing one means staying at that stage or stopping, not
loosening the gate.

| When | Stage | Gate to move on |
| --- | --- | --- |
| Days 1-7 | Specification: venues, hypotheses, risk policy, cost assumptions (this repository) | Every strategy has documented invalidation, stop logic and costs |
| Weeks 2-3 | Backtest on real Delta, CoinDCX and MCX history with full costs | Plausible under `--cost-multiplier 2`; Ledger B positive |
| Weeks 2-3 | Walk-forward with sweeps | All promotion gates pass; otherwise the strategy is discarded |
| Weeks 4-6 | Paper trading on live public candles | No unresolved reconciliation or risk-control defects |
| Weeks 7-10 | Extended paper; venue demo accounts; restart, kill-switch and tax-export drills | Paper results consistent with out-of-sample backtests; operational tests pass |
| Weeks 11-13 | Evaluation report and capital decision | All pre-live gates below |

Pre-live gates, all required:

1. Venue, broker and instruments verified (FIU registration, SEBI-registered broker).
2. Own-name bank funding route verified.
3. Written CA opinion on crypto-derivatives tax treatment, and CA review of the records.
4. Trade-only API keys with no withdrawal permission, IP-whitelisted; static-IP host.
5. Order routing implemented and tested with the smallest order size; order
   reconciliation against the venue on every restart.
6. Paper period and trade count complete; drawdown and slippage within tolerance.
7. Kill switch and circuit breakers exercised.
8. Explicit written decision to enable live trading, with capital you can lose entirely.

Capital increases only after a further period in which the same criteria hold.

## Known gaps

- No order placement, balance or order-status calls for any venue; no Kite Connect
  integration.
- Paper state is in memory; a restart loses open positions. No persistence, order
  reconciliation, alerting or heartbeat.
- Stale-data, clock-drift and abnormal-spread kill-switch triggers are not implemented;
  the kill switch is manual plus the loss and drawdown limits.
- No volatility-targeted portfolio allocation across instruments, and no purged
  combinatorial cross-validation; PBO uses the simpler CSCV on sweep returns.
- Walk-forward selects parameters from continuous full-sample simulations rather than
  re-running each fold from a clean state.
- MCX roll costs, margin funding, holidays and the INR conversion of Delta's USD
  perpetuals are not modelled.
- One strategy per run, one quote currency per run.

## Risk disclaimer

- **No strategy guarantees profit.** Backtests and paper results overstate what live
  trading delivers. You can lose all the capital you trade.
- **Crypto tax in India**: 30% on gains plus 1% TDS on sales, with no loss set-off.
  Many strategies that look profitable before tax are not after it. Derivatives
  treatment is unsettled; get a CA opinion first.
- **Gold**: offshore leveraged XAUUSD is prohibited for Indian residents under FEMA.
  Use MCX or domestic ETFs.
- **API keys**: trade-only, never with withdrawal permission, never committed. Keys are
  read from environment variables only.
- Nothing here is financial, legal or tax advice. Consult a SEBI-registered adviser and a
  chartered accountant.
