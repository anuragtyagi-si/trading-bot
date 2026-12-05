# Crypto & Gold Trading Bot — Quantitative Methodology Research Pack (Gemini)

- **Purpose:** The quantitative/methodology research foundation for the crypto + gold algorithmic trading bot (goal_97bcc122c1b0): backtesting methodology, performance metrics, indicator systems with evidence, crypto+gold portfolio construction, Python stack, and a gated validation pipeline. Companion files: `trading-bot-plan-buildbold.md` (build plan & phases), `strategy-research-grok.md` (professional strategies), `india-trading-routes-grok.md` (India-compliant venues & tax routes — governs venue choice).
- **Produced by:** Gemini (Deeper analysis — 4 Neon, thinking High — the highest settings offered), signed in as si.anuragtyagi@gmail.com (Pro), 5 Dec 2026, in three parts plus one correction follow-up. Conversation: https://gemini.google.com/u/1/app/f3e21f07b39ee58d. Gemini's corrections (correlation ranges instead of vendor point values, verify-before-relying vendor terms, a Pardo source audit) have been spliced into the text below; the superseded sentences are listed in the conversation.
- **Scope fixed by the brief:** BTC/ETH + XAUUSD (MCX Gold as the live gold route), swing 4H/1D, Indian resident (30% VDA tax + 1% TDS on crypto, FEMA limits on offshore leveraged gold), research-first gates, risk controls mandatory, no martingale.

## Verification (buildbold, 5 Dec 2026)

- **Maths spot-checked:** VDA break-even profit factor 1/0.688 = 1.45 ✓; post-tax Kelly example (p=0.42, b=2.0 → −0.15%, i.e. unbettable on Indian spot; b=3.0 → +13.9%) ✓; half-Kelly 75% growth / 75% variance reduction ✓; t-stat trade-count example (≈282 trades for t=3.0 at E[R]=+0.25R) ✓; Lo (2002) Sharpe standard-error figures ✓; IDM values 1.38 (calm) / 1.14 (stress) ✓; multiple-testing 1−0.95¹⁰⁰ = 99.4% ✓.
- **Literature checked:** Pardo (2008) WFA/WFE, White (2000), Harvey–Liu–Zhu (2016), Bailey & López de Prado (2014) DSR, Bailey et al. (2015) PBO, Moskowitz–Ooi–Pedersen (2012), Hurst–Ooi–Pedersen (2017), Liu–Tsyvinski (2021), Jegadeesh (1990), Lehmann (1990), Connors & Alvarez (2008), Engle (1982), Bollerslev (1986), Lo (1991) R/S critique, Lo & MacKinlay (1988), Baur & Lucey (2010), Conlon & McGee (2020), Hamilton (1989), Carver (2015), Tharp (1998), Turtle System 1 (20/10) & System 2 (55/20) with 2N stops — all real and correctly characterised.
- **Stack facts cross-checked against live sources:** vectorbt free edition is vectorized research only — no leverage, limit orders, or perpetual funding/liquidation modelling, and it ships fees/slippage defaults at zero (PRO, ~$25/mo or $240/yr or $500 lifetime as of late 2026, adds cross-validation automation, limit orders, leverage, portfolio optimizer); Freqtrade is free GPL-3.0 with backtest/hyperopt/dry-run/live, crypto-only, no native walk-forward module, and ships lookahead-analysis/recursive-analysis bias tools Gemini didn't mention; Binance has two distinct test environments (Spot Testnet at testnet.binance.vision with GitHub login and ~monthly resets, plus Demo Mode at demo-api.binance.com) and Bybit likewise (testnet at api-testnet.bybit.com, demo at api-demo.bybit.com using mainnet public data with 7-day order retention) — none of them prove live liquidity or slippage; Dukascopy XAUUSD tick history runs from 2003 (free); Twelve Data free tier is 8 credits/min, 800/day; OANDA v20 history from 2005 with a free demo account.
- **Flagged as unverified — treat as scenarios, confirm before relying:** the May 2026 MCX import-duty gap example (₹9,200/10g) in Section 4.2; GOLDTEN lot specs/margins in Section 4.7 (confirm current MCX contract specs at build time); all vendor pricing (Gemini's corrections already hedge these); SEBI OPS threshold and cutover dates (the India-routes pack states ≤10 orders/sec with the framework fully applicable 1 Apr 2026 — verify against current MCX circulars before the live pilot).
- **Convergence with the Grok packs:** Gemini's S1–S4 (Donchian trend, BB/KC squeeze breakout, trend-filtered RSI pullback, regime-gated dual-mode) overlaps Grok's four starter strategies (dual-timeframe TSMOM, Donchian breakout, range-only mean reversion, event/funding-guard overlay) on trend + breakout + mean-reversion + regime. Build direction: Gemini's S1–S4 structure with Grok's funding-rate guard and gold event-guard added as risk overlays, DSR/PBO gates from both packs. Venue stack follows the India-routes pack (Delta Exchange India INR perps + CoinDCX INR spot + Zerodha Kite Connect → MCX Gold); Gemini's venue-generic stack section (CCXT + broker API) implements that choice, and its dual-ledger tax modelling (pre-tax vs post-31.2% VDA) is adopted as written. Perpetuals tax treatment remains an open CA question — model conservatively as VDA until advised.

---

## 1. Backtesting Methodology Done Right

A professional backtest is not a performance demonstration; it is an adversarial audit designed to reject fragile strategies before capital is risked. On 4H and 1D swing timeframes, the primary failure modes are not transaction costs alone, but multiple-testing overfitting, look-ahead leakage in bar construction, and Indian tax/regulatory drag that destroys spot crypto expectancy.

### 1.1 Walk-Forward Analysis (WFA)

Walk-Forward Analysis (Pardo, 2008) tests whether a strategy's edge persists through sequential out-of-sample (OOS) windows rather than in a single static historical curve fit.

#### Anchored vs. Rolling Windows

| Window Architecture | IS Window Behaviour | OOS Window Behaviour | Best Application | Primary Risk |
|---|---|---|---|---|
| **Anchored (Expanding) WFA** | Starts fixed at $T_0$; expands forward at each step ($T_0 \to T_k$) | Sequential forward test folds | Stable macro trend systems on 1D; capturing multiple full crypto cycles | Early obsolete regimes (e.g., pre-2017 illiquid crypto) dominate late-period parameters |
| **Rolling (Sliding) WFA** | Fixed-length window ($L_{IS}$) slides forward by OOS step size | Sequential forward test folds | Regime-adaptive 4H swing systems; crypto microstructure shifts post-ETF (2024+) | Higher variance across folds; too-short $L_{IS}$ yields noisy parameter estimates |

**Professional Rule for This Bot:** Use **Rolling WFA** as the primary production gate. Crypto market structure (volatility, spreads, participant mix) changed materially across 2017–2020, 2021–2022, and 2024–2026, making anchored windows biased toward dead regimes. Use Anchored WFA only as a secondary robustness audit.

#### Split Ratios, Window Lengths & Folds

Avoid arbitrary 80/20 static splits. For swing systems (targeting 30–100 trades/year per asset), windows must balance parameter stability against sample size:

- **In-Sample (IS) Window:** 2–3 years on 4H/1D (BTC/ETH: 2020–2023 crypto data spans multiple volatility regimes; XAUUSD: minimum 5–7 years).
- **Out-of-Sample (OOS) Window:** 6 months (robust range: 3–12 months). On 1D swing systems, a 3-month OOS window often contains only 5–15 trades—too few for reliable inference. A 6-month window gives 15–40 trades per fold.
- **IS/OOS Ratio:** Target ~4:1 to 6:1 (e.g., 36 months IS / 6 months OOS).
- **Number of Folds:** **6–10 folds minimum** (e.g., rolling 6-month steps across 2019–2026 generates ~8–10 OOS folds for crypto; across 2015–2026 generates ~16 folds for gold).
- **Stitched OOS Curve:** Concatenate only OOS trades into a single master OOS equity curve. Never report IS performance as expected live performance.

#### Walk-Forward Efficiency (WFE)

Measure degradation via Walk-Forward Efficiency (Pardo, 2008):

$$\text{WFE} = \frac{\text{Annualized OOS Return (or Sharpe)}}{\text{Annualized IS Return (or Sharpe)}}$$

*(Pardo's original WFE compares annualized OOS vs. IS net return/profit; the Sharpe-ratio form above is a common practitioner extension.)*

- **WFE > 0.60:** Robust parameter persistence.
- **WFE 0.40–0.60:** Marginal; inspect parameter plateaus and regime sensitivity.
- **WFE < 0.40 or negative OOS Sharpe:** Reject the strategy or parameter set; the IS result is overfit.

### 1.2 Out-of-Sample Discipline

True OOS data can be used exactly once. The moment you inspect OOS results, tweak a filter, tighten a stop, or add a volatility gate, that OOS dataset is contaminated into in-sample data (White, *A Reality Check for Data Snooping*, 2000; Harvey, Liu & Zhu, *...and the Cross-Section of Expected Returns*, 2016). In systematic strategy development, heavily optimized in-sample optima routinely degrade severely once exposed to unseen data—a well-documented consequence of selection bias across multiple trials (Pardo, *The Evaluation and Optimization of Trading Strategies*, 2008; Bailey et al., 2014). As a purely illustrative example (not an empirical average), a parameter set selected from a wide grid search with an in-sample Sharpe of 2.0 can easily drop to 0.3—or turn negative—out-of-sample once market volatility or trend persistence shifts.

- **Lockbox Protocol:** Hold back the most recent 18–24 months (e.g., Jan 2025–Present) as a completely untouched **Final Holdout Lockbox**. Build and tune strategies only on pre-2025 data via WFA. Touch the lockbox exactly once before paper trading.
- **No "Just One Small Tweak":** If a strategy fails the lockbox test, you may not adjust a parameter and re-test on the same lockbox. Either discard the strategy or generate a new hypothesis requiring new unseen data (future live/paper data).
- **Audit Trail:** Log every strategy variant, parameter grid, and backtest trial count ($N_{trials}$). Without an honest $N_{trials}$, the Deflated Sharpe Ratio (Section 1.3) cannot be computed.

### 1.3 Overfitting & The Multiple-Testing Problem

The single largest cause of retail systematic failure is data mining: searching thousands of parameter combinations until historical noise masquerades as alpha.

#### The Multiple-Testing Math

If you test $N$ independent strategies at significance level $\alpha = 0.05$, the probability of at least one false discovery is:

$$P(\text{False Discovery}) = 1 - (1 - \alpha)^N$$

For $N = 100$ parameter combinations, $P \approx 99.4\%$. In quant research (López de Prado, 2018, *Advances in Financial Machine Learning*), the expected maximum Sharpe ratio under the null (true Sharpe = 0) across $N$ trials scales roughly with $\sqrt{2 \ln N}$—meaning grid-searching 1,000 backtests routinely produces "Sharpe 2.5" strategies out of pure noise.

#### Parameter Plateaus vs. Peaks

Never select the single maximum-Sharpe parameter point (the peak). Plot performance across parameter space (e.g., Donchian breakout length 15–60 days vs. ATR stop multiple 1.5–3.5):

- **Peak:** A sharp spike where Sharpe drops by >50% when a parameter shifts by ±10–20%. This is noise fitting—reject.
- **Plateau:** A broad region where adjacent parameters deliver Sharpe within ±15–25% of each other. Select the **centroid (median) of the plateau**, never the apex.
- **Cross-Asset Plateau Test:** A robust parameter (e.g., 30-day breakout, 2.5× ATR stop) must sit on a plateau simultaneously for BTC, ETH, *and* XAUUSD. If it works only on BTC with one exact lookback, it is overfit.

#### Deflated Sharpe Ratio (DSR) — Bailey & López de Prado (2014)

The Deflated Sharpe Ratio adjusts the observed Sharpe ratio $\widehat{SR}$ for selection bias across $N$ trials, non-normal returns (skewness $\gamma_3$, kurtosis $\gamma_4$), and track-record length $T$:

$$DSR = \Phi\left[ \frac{(\widehat{SR} - SR_0) \sqrt{T-1}}{\sqrt{1 - \gamma_3 \widehat{SR} + \frac{\gamma_4 - 1}{4} \widehat{SR}^2}} \right]$$

where $SR_0$ is the expected maximum Sharpe under the null across $N$ independent trials, and $\Phi$ is the standard normal CDF.

- **Rule:** Require **DSR > 0.95** (95% confidence the true Sharpe exceeds 0 after adjusting for all trials you ran) before paper trading.
- **Honesty Constraint:** $N$ must include *all* discarded variants, failed indicator ideas, and manual tweaks—not just the final grid size.

#### Probability of Backtest Overfitting (PBO) & Combinatorial Purged Cross-Validation (CPCV)

Standard $K$-fold cross-validation leaks information in time-series because labels span multiple bars and returns are autocorrelated.

- **Purging:** Remove training observations whose label horizon (trade holding period) overlaps the test fold.
- **Embargoing:** Drop an additional buffer (e.g., 5–10 trading days on 1D, or 1–2% of total sample length) immediately after each test fold to eliminate serial-correlation leakage.
- **Combinatorial Purged Cross-Validation (CPCV, López de Prado 2018):** Split the dataset into $N=6$–$10$ chronological groups, test on all $\binom{N}{k}$ combinations of $k$ test groups (with purging/embargo), generating a *distribution* of OOS paths instead of one fragile path.
- **PBO (Bailey et al., 2015):** The probability that the IS-best strategy underperforms the median OOS strategy. **Require PBO < 0.20** (ideally < 0.10) for production. If PBO > 0.40, your research process is selecting noise.

### 1.4 Look-Ahead Bias

Look-ahead bias is the silent backtest killer. On 4H/1D swing systems, it usually enters through bar-boundary handling, not intentional cheating.

- **Indicator Computation Timing:** All indicators (EMA, ATR, RSI, Donchian channels) at bar $t$ must use **only closed bars up to $t$**. Never compute a 20-day Donchian high including the current unclosed bar's high when simulating an intrabar entry.
- **Close vs. Next Open Execution:** If a signal triggers on the **close of bar $t$** (e.g., RSI(2) < 10 at 4H close), the earliest executable fill is the **open of bar $t+1$** (plus spread/slippage). Backtesting a fill at the exact close price of bar $t$ assumes zero-latency clairvoyance. Exception: intrabar stop-loss/take-profit orders resting on the exchange *can* fill intrabar, but only if the stop price was determined *before* bar $t$ opened.
- **Intrabar Path Ambiguity:** On 4H/1D OHLC data, if both stop-loss and take-profit are touched within the same bar, you cannot know which hit first. Professional standard: **assume stop-loss hits first** (pessimistic path). Optimistic or "midpoint" assumptions inflate win rates by 5–15 percentage points on volatile crypto bars.
- **Point-in-Time Data:** Use only data available at the decision timestamp. Common traps: using revised macro data (CPI revisions), today's constituent lists (see Section 1.5), corporate actions adjusted retroactively, and exchange candle data restated after an outage. Store raw, timestamped snapshots.
- **Timezone & Candle Boundaries:** A "1D BTC candle" differs by venue: Binance UTC daily close (00:00 UTC), CME futures (17:00 CT), and Indian exchanges (IST boundaries) produce different OHLC values and different indicator signals. Pick one venue's bar clock for research and execute live on that same clock. For XAUUSD, align to the broker/exchange session you will actually trade (see Section 1.7).

### 1.5 Survivorship Bias in Crypto

Crypto is the most survivorship-biased market in modern finance. Thousands of coins from 2017–2021 are dead, delisted, or illiquid.

- **The Trap:** Backtesting a "Top 10 crypto momentum portfolio" using *today's* top 10 (BTC, ETH, SOL, XRP...) on 2019 data silently excludes LUNA (collapsed May 2022, −99.9%), FTT (Nov 2022), and hundreds of dead altcoins—inflating returns by 10–30% annualized in published retail backtests.
- **This Bot's Exposure:** Limited but real. Trading only BTC and ETH (survivors since 2015) avoids most delisting bias. However, survivorship still contaminates research if you (a) borrow parameter sets validated on dead-coin universes, (b) use exchange data that backfills only currently listed pairs, or (c) ignore exchange failure risk (Mt. Gox, FTX) in venue selection.
- **Mitigation:** Restrict the universe to BTC/ETH with full point-in-time histories from at least 2019 (BTC from 2017+). If you later expand to altcoins, use a point-in-time universe (e.g., monthly reconstituted top-$N$ by market cap using data available at that date) and include delisted assets with terminal −100% (or last-traded) returns.

### 1.6 Realistic Cost Modelling

A backtest without full costs is fiction. Costs must be modelled per trade, per regime, and per jurisdiction.

#### Crypto Cost Stack (BTC/ETH)

| Cost Component | Realistic Range (Professional Assumption) | Modelling Rule |
|---|---|---|
| **Maker Fee** | 0.00%–0.10% (exchange/VIP dependent; Binance spot base 0.10%, Indian exchanges often higher) | Assume taker execution for market/stop orders; maker only for passive limit entries you can prove fill |
| **Taker Fee** | 0.05%–0.20% per side (base tiers; budget 0.10% spot, 0.05% futures as planning defaults) | Charge on **both entry and exit** (round-trip 0.10%–0.40%) |
| **Bid-Ask Spread** | BTC: 0.5–2 bps normal, 5–20 bps in stress; ETH: 1–3 bps normal, 10–30 bps in stress | Half-spread cost per market order, scaled by volatility regime |
| **Slippage** | Normal vol: 1–5 bps; High vol (ATR > 2× median): 10–50 bps; Liquidation cascades: 100+ bps | Model slippage as a multiple of current ATR or spread (e.g., 0.02–0.05× ATR per market order), never as zero |
| **Perpetual Funding** | Baseline +0.01% per 8h (~+11% annualized long cost); stressed longs +0.05% to +0.15%/8h; negative in bear capitulation | If using perps, accrue actual historical funding per 8h interval held; swing holds of 5–15 days can pay 0.15%–1.5% in funding |
| **Partial Fills / Market Impact** | Negligible for retail size (<$50k) on BTC/ETH majors except during cascades | Cap simulated participation; add impact penalty when 4H volume < 0.5× 20-bar median |

#### Gold Cost Stack (XAUUSD / MCX Gold Proxy)

| Cost Component | Realistic Range | Modelling Rule |
|---|---|---|
| **Spread — London/NY Overlap (13:00–17:00 UTC)** | $0.15–$0.35/oz on institutional spot feeds; MCX Gold spread typically ₹20–₹50 per 10g in liquid hours | Execute simulated entries only in liquid windows or charge session-specific spreads |
| **Spread — Asian Session / Rollover (21:00–22:00 UTC)** | $0.50–$1.50+/oz; spreads widen 3–10× at daily rollover | **Ban entries during 21:00–22:05 UTC rollover** in both backtest and live rules |
| **Swap / Rollover (Spot CFD)** | Long XAUUSD swap typically −$0.80 to −$2.50/oz/day (rate-differential driven); short swap smaller or positive | Accrue daily swap for every overnight hold; a 10-day swing hold can cost 0.2%–0.6% |
| **MCX Futures Costs** | Brokerage + exchange charges + STT (0.05% sell side on futures notional) + GST + stamp duty; budget 0.03%–0.06% round-trip all-in | Model contract rolls (expiry every ~2 months) with roll spread cost; no swap, but margin MTM funding applies |
| **Weekend Gaps** | XAUUSD closed ~49h/weekend; Monday gaps of 0.3%–1.5% occur on macro shocks; MCX adds overnight gaps daily | Simulate stops gapping through: fill at Monday open (or MCX 09:00 IST open), never at the stop price, when the gap jumps over it |

#### The Indian Tax Drag — The Decisive Cost

For an Indian resident, tax is not an afterthought; it is the largest single cost line in spot crypto.

- **VDA Tax (Section 115BBH):** 30% + 4% cess = **31.2%** on gains, computed **per transaction/asset with no loss offset** (losses cannot offset gains, and cannot be carried forward).
- **TDS (Section 194S):** **1%** deducted on sale consideration above thresholds—primarily a cash-flow drag (recoverable via ITR), but it reduces compounding capital intra-year and adds accounting burden.
- **Math of Asymmetric Taxation:** Let $G$ = gross wins, $L$ = gross losses. Pre-tax profit factor $PF = G/L$. After 31.2% tax on wins only, net profit $= 0.688G - L$. Break-even requires:

$$PF_{breakeven} = \frac{1}{0.688} \approx 1.45$$

A spot crypto strategy with pre-tax $PF = 1.40$ (respectable in the US) **loses money after Indian VDA tax**. Professional planning threshold: require **pre-tax PF ≥ 1.75** on Indian spot crypto to retain a post-tax edge after fees and TDS friction. This single fact pushes the design toward (a) low-turnover, high-payoff trend systems in crypto, and (b) MCX Gold futures (taxed as non-speculative business income, where losses *can* offset gains) for higher-turnover strategies.

- **FEMA Note:** Leveraged offshore XAUUSD CFDs/forex margin trading for Indian residents conflicts with RBI FEMA/LRS rules (margin trading in forex is not a permitted LRS purpose; RBI alert lists include unauthorized forex platforms). The compliant gold route is SEBI-regulated MCX Gold futures (GOLD/GOLDM/GOLDTEN/GOLDPETAL) via an Indian broker. Backtest gold on XAUUSD history for signal research, but validate final fills, sessions, and gaps on MCX contract data.

### 1.7 Data Quality Traps

- **Exchange Outages & Missing Bars:** Binance, Coinbase, and Indian exchanges all have historical outage gaps. If your data silently forward-fills missing 4H bars, volatility is understated and stops appear safer than reality. Rule: flag gaps >1 bar; never interpolate OHLC; either drop the window or model positions as frozen (no exits) during outages—matching live reality.
- **Wicks on Thin Venues:** Low-liquidity venues (and some Indian exchange pairs in early years) print extreme wicks from single small trades. A 4H low 8% below the global BTC low will trigger simulated stops that would never have filled on a liquid venue. Rule: use a high-liquidity reference venue (Binance/Coinbase spot) for BTC/ETH research; cross-check any bar where high-low range > 4× ATR(14) against a second venue.
- **XAUUSD Session Alignment:** "Daily" gold candles differ by feed: COMEX GC futures day (18:00–17:00 ET), spot XAUUSD (17:00 NY close convention), and MCX (09:00–23:30/23:55 IST) produce different daily OHLC and different indicator values. A 1D Donchian breakout on spot data may trigger a day earlier/later on MCX. Rule: research signals on the feed closest to execution; for MCX execution, validate on MCX continuous contract data with explicit roll adjustment (ratio-adjusted for indicators, unadjusted for P&L realism).
- **Candle Boundary Differences (Crypto):** A 4H candle aligned 00:00–04:00 UTC vs. 02:00–06:00 UTC yields different closes and different RSI/EMA values. Fix boundaries to your execution venue's clock (e.g., Binance UTC 4H boundaries: 00, 04, 08, 12, 16, 20 UTC) and never mix venues mid-backtest.
- **Volume Unreliability:** Crypto volume is venue-specific and wash-trading contaminated on some exchanges; gold spot volume is tick-count proxy only. Never make volume a hard entry gate without venue-consistent history; prefer volatility/price-based confirmation.

### 1.8 Recommended Backtest Protocol for This Bot (Concrete)

**Data:**
- **BTC/ETH:** Binance spot 4H + 1D OHLCV, **Jan 2019–Present** (7+ years; captures 2019 range, 2020 COVID crash, 2021 bull, 2022 bear, 2024 ETF regime, 2025–26 cycles). Cross-validate 2023+ bars against Coinbase. Store raw bars immutably; compute indicators point-in-time.
- **Gold:** XAUUSD spot (Dukascopy/OANDA) 4H + 1D, **Jan 2015–Present** (11+ years; captures 2015–18 range, 2020 breakout, 2022 rate shock, 2024–26 bull). Final validation pass on MCX Gold continuous (2019–Present) with session/gap rules.

**Validation Structure:**
1. **Research Set:** BTC/ETH 2019–2024; Gold 2015–2024. Rolling WFA: 36-month IS / 6-month OOS, 6-month step → ~6–8 crypto folds, ~14 gold folds.
2. **Parameter Selection:** Choose plateau centroids only; require cross-asset plateau (BTC, ETH, Gold) for shared parameters.
3. **Overfitting Gates:** DSR > 0.95 (with honest $N_{trials}$ log), PBO < 0.20 via CPCV ($N=8$ groups, 10-day embargo), WFE > 0.50 on stitched OOS.
4. **Final Holdout Lockbox:** Jan 2025–Present, touched once. Require OOS Sharpe degradation ≤ 40% vs. WFA stitched OOS and max drawdown ≤ 1.3× WFA max drawdown.

**Cost Assumptions (Charge in Every Backtest):**

| Asset / Route | Fees (Round-Trip) | Spread + Slippage | Carry | Tax Treatment in Ledger |
|---|---|---|---|---|
| BTC/ETH Spot (Indian exchange) | 0.20% (0.10%/side taker) | 0.05% normal / 0.25% stress (vol-scaled) | None | Ledger B: 31.2% on winning trades, no loss offset; 1% TDS cash-flow tracked separately |
| BTC/ETH Perpetuals (if used) | 0.10% (0.05%/side) | 0.04% normal / 0.20% stress | Historical funding accrued per 8h | Tax treatment per derivatives classification—confirm with CA; model conservatively as VDA |
| XAUUSD Spot (research feed) | — | $0.25/oz overlap, $0.80/oz off-hours; entries banned 21:00–22:05 UTC | Swap −$1.20/oz/day long (planning default) | Research only (FEMA) |
| MCX Gold Futures (live route) | 0.05% all-in round-trip | ₹35/10g liquid-hours spread; gap-through-stop fills at next open | Roll cost per expiry cycle; margin funding at 7% p.a. on blocked margin | Non-speculative business income; losses offset gains; STT 0.05% sell side included |

**Execution Rules in Simulation:** Signal on bar $t$ close → fill at bar $t+1$ open ± (half-spread + slippage). Stops are resting orders from bar $t+1$ onward; if stop and target both touched in one bar, stop fills first. Weekend/overnight gaps fill at next session open. Position sizing: fixed-fractional risk 0.5%–1.0% per trade via ATR (Section 3, Part 2), hard cap 1.0%, no martingale, portfolio heat cap 3%.

**Dual-Ledger Reporting:** Report every result twice—**Ledger A** (pre-tax, for strategy quality comparison) and **Ledger B** (post-Indian-tax, for go/no-go decisions). A strategy passes only if Ledger B expectancy > 0 and Ledger B PF ≥ 1.25 on stitched OOS.

---

## 2. Performance Metrics That Matter

No single metric certifies a strategy. Professional evaluation reads a dashboard of complementary metrics, each correcting another's blind spot, and demands enough trades for the numbers to mean anything.

### 2.1 The Core Metrics

#### Sharpe Ratio

$$SR = \frac{\bar{R} - R_f}{\sigma_R}$$

- **Annualisation Pitfalls:** Sharpe scales with $\sqrt{\text{periods per year}}$. Crypto trades 365 days/year; gold ~252–260. Annualising crypto daily Sharpe with $\sqrt{252}$ understates it by ~17% vs. $\sqrt{365}$; mixing conventions across assets corrupts portfolio comparisons. Rule: compute Sharpe from **daily portfolio equity returns** using each asset's actual trading calendar, state the convention explicitly (this pack: crypto $\sqrt{365}$, gold $\sqrt{252}$, blended portfolio on calendar days with gold flat on non-trading days), and use a realistic $R_f$ (Indian T-bill ~5.5%–6.5% for INR capital).
- **Non-Normal Returns:** Swing trend systems have positive skew (fat right tail); mean-reversion systems have negative skew (fat left tail). Sharpe penalises upside and downside volatility equally, flattering negatively-skewed strategies until the tail event arrives. Always pair Sharpe with Sortino, skew, and max drawdown.

#### Sortino Ratio

$$\text{Sortino} = \frac{\bar{R} - R_f}{\sigma_{downside}}$$

Downside deviation counts only returns below the target (0 or $R_f$). Sortino > Sharpe indicates upside-driven volatility (healthy for trend systems). Sortino ≈ Sharpe with negative skew is a warning: the "smooth" returns may be borrowed from an un-sampled tail.

#### Maximum Drawdown — Depth *and* Duration

$$\text{MDD} = \max_{t} \frac{\text{Peak}_t - \text{Trough}_t}{\text{Peak}_t}$$

Depth alone is insufficient. Report three numbers: **depth (%)**, **duration (peak-to-trough days)**, and **recovery time (trough-to-new-peak days)**. A 15% drawdown recovered in 40 days is a different psychological and capital experience from 15% underwater for 14 months. For a retail pilot, drawdown *duration* is the leading cause of strategy abandonment. Also report **95th-percentile drawdown** from Monte Carlo resampling—your historical MDD is a single draw from a distribution, and the next one is usually worse (expect live MDD ≈ 1.3–1.8× backtest MDD).

#### Profit Factor, Win Rate & Payoff Ratio

$$PF = \frac{\sum \text{Gross Wins}}{\sum |\text{Gross Losses}|}, \qquad \text{Payoff Ratio} = \frac{\text{Average Win}}{\text{Average Loss}}$$

Win rate alone misleads because expectancy depends on the product of hit rate and payoff asymmetry:

$$E[R] = p \cdot \bar{W}_R - (1-p) \cdot \bar{L}_R$$

- A **70% win-rate** system with payoff 0.4 (wins $0.4R$, loses $1R$) has $E[R] = 0.28 - 0.30 = -0.02R$—a loser that *feels* successful.
- A **35% win-rate** trend system with payoff 2.5 has $E[R] = 0.875 - 0.65 = +0.225R$—profitable while losing two trades in three.
- **India VDA corollary:** post-tax break-even needs $PF \geq 1.45$ (Section 1.6); low-payoff/high-win-rate systems are structurally disadvantaged under asymmetric taxation.

#### Expectancy in R Multiples (Tharp, 1998)

Define $1R$ = initial risk per trade (entry-to-stop distance × position size). Expectancy $E[R]$ is the average R earned per trade. It is the only metric that directly answers "what does one trade earn, per unit risked?" Report $E[R]$ with its standard error (Section 2.3), never as a bare point estimate. Swing-system planning range: $E[R]$ of **+0.15R to +0.40R** per trade is credible; claims above +0.60R sustained over hundreds of trades should trigger overfitting suspicion.

#### Calmar / MAR Ratio

$$\text{Calmar} = \frac{\text{Annualized Return}}{|\text{MDD}|}$$

Calmar (3-year window) / MAR (full history) measures return per unit of worst pain. It is unstable when MDD is shallow by luck (a system that dodged one crash shows infinite Calmar). Use it as a secondary check, never a selection criterion.

### 2.2 Reading Metrics Together (Diagnostic Patterns)

| Pattern Observed | Likely Diagnosis | Action |
|---|---|---|
| Sharpe 1.8, Sortino 1.7, skew −1.8, MDD 9% | Negatively-skewed strategy (e.g., stop-less mean-reversion) whose tail event is absent from sample | Reject or demand tail stress test (inject −3R gap losses); true MDD is unobserved |
| PF 2.6 on 38 trades | Small-sample illusion; PF standard error is enormous below ~100 trades | Extend sample / WFA folds; require DSR and t-stat gates |
| Win rate 68%, payoff 0.5, PF 1.06 | Feels good, earns nothing; fatal under Indian VDA tax | Reject for spot crypto; only viable if payoff improves structurally |
| Sharpe 0.9, MDD 28%, recovery 11 months | Statistically positive but psychologically untradeable for most retail capital | Reduce vol target / position size until MDD ≤ 20% and recovery ≤ 6 months |
| High IS Sharpe (2.2) + Low WFA OOS Sharpe (0.4) | Overfit parameter peak | Return to plateau selection; check PBO |
| Calmar 3.0 driven by MDD of only 4% | Lucky drawdown avoidance, not skill | Use Monte Carlo 95th-percentile MDD for Calmar denominator |
| Strong Ledger A, negative Ledger B (post-tax) | Edge exists pre-tax but Indian VDA asymmetry consumes it | Raise payoff filter, cut turnover, or route strategy to MCX Gold |

### 2.3 Minimum Trade Counts & Statistical Meaning

#### t-Statistic of Trade Returns

For $N$ trades with mean R $\bar{R}$ and standard deviation $s_R$:

$$t = \frac{\bar{R}}{s_R / \sqrt{N}}$$

- $t > 2.0$: ~95% confidence expectancy is positive (two-sided).
- $t > 3.0$: Professional bar for live capital (Harvey, Liu & Zhu, 2016, argue $t > 3.0$ for new factors given multiple testing).
- **Worked example:** A swing system with $E[R] = +0.25R$, $s_R = 1.4R$ needs $N = (3.0 \times 1.4 / 0.25)^2 \approx 282$ trades for $t = 3.0$. At 40 trades/year, that is **7 years of trades**—which is why WFA across 3 assets and long histories are mandatory, and why 50-trade backtests prove almost nothing.

#### Standard Error of Expectancy

$$SE(E[R]) = \frac{s_R}{\sqrt{N}}$$

Report expectancy as $E[R] \pm 1.96 \cdot SE$. Example: 100 trades, $E[R] = +0.25R$, $s_R = 1.4R$ → $SE = 0.14R$ → 95% CI is $[-0.02R, +0.52R]$—statistically indistinguishable from zero. At 300 trades, CI narrows to $[+0.09R, +0.41R]$—actionable.

#### How Many Trades Before Sharpe Is Trustworthy?

The standard error of an annualised Sharpe estimate over $T$ years (Lo, 2002) is approximately:

$$SE(SR) \approx \sqrt{\frac{1 + \frac{1}{2}SR^2}{T}}$$

- True SR = 1.0, $T = 3$ years → $SE \approx 0.71$: observed SR could plausibly print 0.3–1.7.
- True SR = 1.0, $T = 8$ years → $SE \approx 0.43$.
- **Minimum Track Record Length (Bailey & López de Prado):** to distinguish SR = 0.8 from 0 at 95% confidence with skew −0.5, kurtosis 5 requires ~4.2 years of daily data. **Planning rule: no Sharpe claim on <3 years or <150 trades is evidence; treat it as a hypothesis.**

#### Deflated Sharpe Adjustment (Recap)

Always report **DSR** alongside raw Sharpe, with the honest trial count $N_{trials}$ from your research log (Section 1.3). A raw Sharpe of 1.6 from 500 trials over 5 years deflates to DSR ≈ 0.80–0.88 (not significant); the same Sharpe from 20 trials deflates to DSR ≈ 0.97 (credible). The trial count is part of the result.

### 2.4 Metrics Dashboard Specification

Report weekly (live) and per WFA fold (research), on both Ledger A (pre-tax) and Ledger B (post-Indian-tax):

| Metric | Target Range (4H/1D Swing System) | Red-Flag Threshold | Notes |
|---|---|---|---|
| Stitched OOS Sharpe (annualised) | 0.7–1.4 | < 0.4, or > 2.0 (overfit suspicion) | State annualisation convention; DSR > 0.95 required |
| Sortino Ratio | 1.0–2.0 | Sortino < Sharpe (downside-driven vol) | Pair with skew |
| Max Drawdown (depth) | ≤ 20% at pilot vol target | > 25%, or live MDD > 1.5× backtest MDD | Report depth + duration + recovery |
| Drawdown Recovery Time | ≤ 6 months | > 9 months underwater | Leading abandonment predictor |
| Profit Factor (Ledger B, post-tax) | ≥ 1.25 (spot crypto pre-tax PF ≥ 1.75) | < 1.10 post-tax | PF on ≥150 trades only |
| Expectancy $E[R]$ | +0.15R to +0.40R | CI includes 0 at 95% | Always with $SE$ and t-stat |
| t-Statistic of Trade Returns | > 3.0 | < 2.0 | Harvey et al. (2016) bar |
| Win Rate / Payoff Ratio | Trend: 35–50% / 1.8–3.0; Mean-reversion: 55–70% / 0.8–1.3 | Win rate > 75% (hidden tail risk) | Judge jointly via $E[R]$ |
| Calmar (on MC 95th-pct MDD) | 0.6–1.5 | > 2.5 (lucky MDD) or < 0.3 | Never select on Calmar alone |
| Trade Count (stitched OOS) | ≥ 250 across portfolio | < 120 | Below this, metrics are anecdotes |
| WFE (WFA Efficiency) | > 0.50 | < 0.40 | Per-fold and stitched |
| PBO | < 0.20 | > 0.40 | CPCV-based |
| Avg. Holding Period | 3–15 days (swing mandate) | < 1 day (cost/tax bleed) or > 40 days (capital lockup) | Turnover drives Indian tax drag |
| Cost Drag (fees+spread+slippage+funding/swap) | ≤ 25% of gross profit | > 40% of gross profit | Rising drag = regime or venue problem |
| Skewness of Trade R | Trend: +0.8 to +2.5; MR: −0.5 to +0.5 with hard stops | < −1.0 (unpriced tail) | Negative skew demands gap stress tests |

**Dashboard Discipline:** Freeze this dashboard before paper trading. Adding metrics after seeing results is another form of data snooping. Review monthly against pre-registered red-flag thresholds; a single red flag triggers investigation, two simultaneous red flags trigger the kill/rollback protocol (Part 3).




## 3. Indicator Systems with Evidence

Every signal family in a systematic portfolio must rest on a defensible behavioral or structural market mechanism—never on an indicator combination discovered by brute-force grid search. Below is an evidence audit of the five core building blocks for 4H/1D swing trading across BTC, ETH, and Gold.

### 3.1 Moving-Average & Donchian Trend Systems

**Mechanism:** Markets underreact to fundamental regime shifts (anchoring, slow institutional reallocation, central-bank reserve cycles) and subsequently overreact through herding, margin cascades, and stop-runs. Trend-following harvests the resulting autocorrelation of multi-week directional moves while cutting losing probes early—producing a convex, right-skewed return profile (many small losses, few large multi-$R$ winners).

#### Published & Practitioner Evidence

- **Classic Commodity & Cross-Asset Evidence:** Richard Donchian pioneered price-channel breakouts in the 1960s; Richard Dennis and William Eckhardt operationalized them in the 1983 Turtle Experiment (documented in Faith, *Way of the Turtle*, 2007) using dual breakout horizons (System 1: 20-day entry / 10-day exit; System 2: 55-day entry / 20-day exit). Academic validation by Moskowitz, Ooi & Pedersen (2012, *JFE*, "Time Series Momentum") and Hurst, Ooi & Pedersen (2017, *JPM*, "A Century of Evidence on Trend-Following Investing") demonstrated persistent positive risk-adjusted returns across commodities (including gold), FX, bonds, and equities over 100+ years, particularly during macro dislocations.
- **Crypto-Specific Evidence:** Liu & Tsyvinski (2021, *Review of Financial Studies*) and Liu, Tsyvinski & Wu (2022, *Journal of Finance*) documented strong time-series momentum in cryptocurrencies at 1-to-4-week horizons—directly aligning with 4H and 1D swing trend systems—driven by retail attention flows and leverage cycles. However, empirical studies also show that raw trend returns in BTC/ETH have moderated from early 2013–2018 levels as institutional market-making and spot ETFs compressed extreme inefficiencies.

#### Parameters Professionals Actually Use (Robust Ranges)

- **Donchian Channels (1D):** Entry channel **20–55 days** (robust core: 20–40 days for faster swing capture; 50–55 days for macro trends); Exit channel **10–20 days** (typically $0.35\times$ to $0.50\times$ the entry lookback). On 4H, scale by $6\times$ (roughly 60–180 4H bars for entry, 30–90 bars for exit) or use a 1D breakout for direction and 4H trailing structure for execution.
- **EMA Crossovers / Trend Filters:** Fast EMA **12–25 periods**, Slow EMA **50–100 periods** (or a 1D 50/200 macro regime bias). Rather than binary single-cross triggers (which whipsaw heavily), institutional trend-followers (e.g., Carver, *Systematic Trading*, 2015) blend 2–3 lookback speeds (e.g., 16/64 and 32/128) or require a volatility-normalized distance above the slow EMA ($\text{Close} \geq \text{EMA}_{slow} + 0.5\text{ATR}$).

**Where It Fails:** Extended sideways ranges, choppy mean-reverting summers, and V-shaped news reversals (whipsaw drawdowns). Trend systems routinely suffer 40%–65% losing trades and multi-month underwater stretches during consolidation phases. Late-entry giveback is structural: exiting on a 10–20 day channel low typically surrenders 20%–35% of peak open profit.

**Asset & Jurisdiction Fit (BTC/ETH vs. XAUUSD/MCX):**
- **BTC & ETH (Strong Fit — Highest Tax Efficiency):** Crypto exhibits heavy right tails and multi-week directional regimes. Crucially for an Indian resident, slower 1D trend-following has low annual turnover (often 8–20 round-trips/year per asset), minimizing 1% TDS capital lockup while targeting the high Profit Factor ($PF \geq 1.75$) required to survive India's 31.2% asymmetric VDA tax.
- **Gold (Solid Fit — Moderate Speed):** Gold trends well during macro real-yield and central-bank accumulation cycles, though it experiences multi-year sideways stretches. Medium-to-slow 1D channels (30–55 days) outperform fast 4H EMA crosses on gold, which get chewed up by London/NY stop-hunts.

### 3.2 RSI Mean-Reversion

**Mechanism:** Short-term liquidity imbalances, forced stop-runs, and overextended panic selling push price temporarily away from fair value; once forced selling exhausts, liquidity providers step in and price snaps back toward the prevailing trend.

#### Published & Practitioner Evidence

- Academic short-term reversal effects were documented in equities by Jegadeesh (1990, *Journal of Finance*) and Lehmann (1990, *QJE*).
- In practitioner literature, Larry Connors & Cesar Alvarez (*Short Term Trading Strategies That Work*, 2008) popularized RSI(2) mean-reversion on equity indices (e.g., buy when $\text{Close} > \text{SMA}_{200}$ and $\text{RSI}(2) < 5\text{–}10$, exit when price closes above $\text{SMA}_5$ or $\text{RSI}(2) > 70$).
- **Honest Evidence Caveat:** Connors' original RSI(2) edge relies heavily on US equity index structural properties (persistent upward drift, buy-the-dip volatility compression, and no hard stop-loss—Connors famously noted that adding tight stops degraded historical SPY backtests while exposing the trader to catastrophic tail risk). In leveraged commodities and crypto, unfiltered, stop-less RSI(2) is a ruin machine because liquidation cascades stay oversold through $-25\%$ to $-40\%$ drops. Evidence for RSI mean-reversion in crypto is mixed and highly parameter-sensitive, surviving primarily as a pullback-entry timing tool inside a confirmed macro uptrend, not as a standalone counter-trend strategy.

**Why a Trend Filter Is Mandatory:** Without a macro trend filter (e.g., $\text{Close} > \text{EMA}_{100\text{–}200}$ on 1D, or positive slope on $\text{EMA}_{50}$), RSI oversold signals repeatedly "catch falling knives" during bear regimes (e.g., 2022 crypto deleveraging or 2013 gold crash). Buying short-term dips only in the direction of the dominant trend converts a fragile counter-trend bet into a structured pullback entry.

#### Parameters Professionals Actually Use (Robust Ranges)

- **RSI Lookback:** **2–4 periods** (aggressive 1D pullback, Connors-style) or **5–9 periods** (smoother 4H/1D swing reversion; reduces false triggers in crypto). Classic Wilder RSI(14) rarely hits extreme 30/70 zones cleanly on 1D swing charts without missing moves.
- **Entry Thresholds:** For RSI(2–3): $\leq 5\text{–}15$ (longs) / $\geq 85\text{–}95$ (shorts). For RSI(5–7): $\leq 20\text{–}25$ (longs) / $\geq 75\text{–}80$ (shorts). Require a confirmation trigger (e.g., next bar closes higher, or RSI hooks back above threshold) in crypto to avoid stepping in front of active liquidation waves.
- **Trend Filter:** 1D $\text{EMA}_{100}$ to $\text{SMA}_{200}$ (long only above, short only below—or long-only in Indian spot crypto).
- **Exit:** Time-stop (5–10 bars maximum holding period), return to short mean ($\text{EMA}_5\text{–}\text{EMA}_{10}$), or RSI crossing 50–65—always paired with a mandatory hard ATR stop-loss ($2.0\text{–}3.0\text{ATR}$).

**Where It Fails:** Regime breaks where price violently slices through the 200-day moving average, macro shock days (Fed surprises, exchange insolvencies, Indian gold import-duty jumps), and negative-skew tail events where a single $-3R$ gap wipes out 10 small $+0.5R$ wins.

**Asset & Jurisdiction Fit (BTC/ETH vs. XAUUSD/MCX):**
- **Gold (Moderate-to-Good Fit):** XAUUSD/MCX Gold frequently exhibits mean-reverting pullbacks within multi-quarter bull trends and choppy ranges. Because MCX Futures are taxed as non-speculative business income (allowing loss offsets and carrying no 1% TDS), higher-frequency mean-reversion is economically viable on MCX Gold.
- **BTC & ETH (Cautious Fit — Tax Warning):** High turnover plus lower payoff ratios ($0.7\text{–}1.2R$) make standalone 4H RSI mean-reversion hostile to India's spot VDA tax regime (high 1% TDS drain and tight margin over the $PF > 1.46$ break-even). Restrict crypto RSI signals to 1D trend-aligned pullbacks or deploy only in lower-turnover architectures.

### 3.3 Bollinger Band & Keltner Volatility Breakouts and Squeezes

**Mechanism:** Financial returns exhibit volatility clustering (Engle, 1982 ARCH; Bollerslev, 1986 GARCH) and volatility mean-reversion: periods of abnormally compressed realized volatility (order-book equilibrium and coiled leverage) tend to transition into explosive volatility expansion. A Bollinger Band (BB) / Keltner Channel (KC) Squeeze—formalized by John Bollinger (*Bollinger on Bollinger Bands*, 2001), Chester Keltner (1960), Linda Bradford Raschke (modern EMA+ATR Keltner bands), and John Carter (*Mastering the Trade*, 2005)—identifies compression when standard-deviation bands (BB) contract inside ATR-based bands (KC), then enters in the direction of the breakout once expansion resumes.

#### Published & Practitioner Evidence

- Volatility clustering and mean-reversion of realized variance are among the most robustly documented stylized facts in empirical finance.
- **Honest Evidence Caveat:** While volatility expansion after compression is statistically reliable, pure squeeze indicators do not predict breakout direction—empirical evidence for standalone BB/KC squeeze trading rules is considerably sparser and more parameter-sensitive than classic Donchian/TSMOM literature. Practitioners consistently find that first breakouts out of tight squeezes produce frequent "head-fakes" (Bollinger, 2001)—an initial stop-hunt in one direction followed by the true expansion in the opposite direction.

#### Parameters Professionals Actually Use (Robust Ranges)

- **Bollinger Bands:** **20-period** SMA/EMA (robust range: 15–30), standard deviation multiplier $2.0\sigma$ (robust range: $1.8\text{–}2.2\sigma$).
- **Keltner Channels:** **20-period** EMA, ATR multiplier $1.5 \times \text{ATR}_{20}$ (robust range: $1.25\text{–}1.75\times$).
- **Squeeze Definition:** $\text{BB}_{upper} < \text{KC}_{upper}$ AND $\text{BB}_{lower} > \text{KC}_{lower}$ for at least **3–6 consecutive bars**, OR Bollinger BandWidth $\left(\frac{\text{BB}_U - \text{BB}_L}{\text{Mid}}\right)$ sitting below its trailing **15th–25th percentile** over the past 100–200 bars (often cleaner and less threshold-brittle than binary BB-in-KC).
- **Direction & Anti-Fakeout Filter:** Require a full bar close outside the outer Keltner/Bollinger band, aligned with a higher-timeframe momentum/trend slope (e.g., 1D EMA slope or positive momentum oscillator), plus volume expansion ($\geq 1.2\times$ 20-bar average volume on crypto).

**Where It Fails:** False breakouts during thin liquidity hours (Asian session in Gold; weekend chop in BTC/ETH), whipsaws inside prolonged low-volatility drift, and late entries when the breakout candle itself is $3\text{–}4 \times \text{ATR}$ wide (destroying the entry reward-to-risk ratio—add a maximum breakout-bar extension cap, e.g., skip entries if the trigger bar range exceeds $2.5 \times \text{ATR}_{14}$).

**Asset & Jurisdiction Fit (BTC/ETH vs. XAUUSD/MCX):**
- **BTC & ETH (Strong Fit on 4H):** Crypto repeatedly builds massive perpetual open interest during multi-day range compressions, causing violent liquidation-driven breakouts once bands expand. A 4H squeeze breakout captures these moves earlier than a 20-day Donchian channel while maintaining asymmetric upside ($2\text{–}4R$ winners).
- **Gold (Good Fit on 4H/1D around Macro Catalysts):** Gold frequently compresses ahead of FOMC/CPI/NFP cycles and breaks cleanly out of 4H/1D Keltner bands once macro catalysts hit. Avoid triggering entries during the 21:00–22:05 UTC rollover or right before MCX close (23:30/23:55 IST).

### 3.4 ATR-Based Stops & Position Sizing (With the Maths)

Position sizing determines survival far more than entry indicator choice (Tharp, 1998). Every trade in this bot must have a hard, volatility-normalized stop-loss calculated before order transmission.

#### A. Wilder ATR Stop-Loss Multiples

J. Welles Wilder Jr. (*New Concepts in Technical Trading Systems*, 1978) defined True Range ($TR_t$) to capture overnight/weekend gaps:

$$TR_t = \max\left(H_t - L_t, \ |H_t - C_{t-1}|, \ |L_t - C_{t-1}|\right)$$

with Wilder-smoothed $\text{ATR}_n$ (commonly $n=14\text{–}20$ bars; robust range $10\text{–}21$).

**Initial Stop Distance:** $d_{\text{stop}} = m \cdot \text{ATR}_n$.

**Robust Multiples ($m$):** $1.5\text{–}2.0 \times \text{ATR}$ for tight 4H volatility breakouts; $2.0\text{–}3.0 \times \text{ATR}$ for 4H/1D trend-following (Turtle systems used $2.0 \times \text{ATR}_{20}$, called $2N$). Below $1.2 \times \text{ATR}$ gets stopped out routinely by normal intrabar noise—especially in BTC/ETH where 4H stop-hunt wicks are common.

**Trailing Stop (Chandelier Exit — Chuck LeBeau):**

$$\text{Stop}_{\text{long}, t} = \max_{k \in [t-L, t]} (H_k) - m_{\text{trail}} \cdot \text{ATR}_n$$

with $m_{\text{trail}} \in [2.5, 3.5]$, ratcheted monotonically upward (never widened).

#### B. Fixed-Fractional Risk Sizing (Tharp R-Model)

Risk a fixed fraction $r$ of current account equity $E_t$ (mandatory hard cap: $r \in [0.25\%, 1.0\%]$ per trade for a live pilot; **0.5% recommended starting default**):

$$Q = \left\lfloor \frac{E_t \cdot r}{d_{\text{stop}} \cdot M} \right\rfloor_{\text{lot step}}$$

where $d_{\text{stop}} = m \cdot \text{ATR}_n$ in quote price units and $M$ is the contract multiplier ($M=1$ for spot crypto; on MCX, GOLDTEN is quoted per 10g with a 10g lot so $M=1$, while GOLDM is quoted per 10g with a 100g lot so $M=10$).

**Cap on Notional Leverage:** Always apply a secondary notional ceiling ($Q \cdot P_t \cdot M \leq L_{\text{max}} \cdot E_t$) so abnormally low ATR in a quiet squeeze cannot accidentally generate excessive leverage right before a gap shock.

#### C. Volatility-Parity / Volatility-Targeting Sizing (Carver, 2015)

Instead of fixing stop-loss risk alone, volatility targeting scales notional position size inversely to asset realized volatility $\sigma_{i,t}$ (e.g., 20–36 day EWMA annualized volatility) to achieve a constant portfolio volatility target $\sigma_{\text{target}}$:

$$\text{Notional}_{i,t} = w_i \cdot \text{IDM} \cdot \left(\frac{\sigma_{\text{target}}}{\sigma_{i,t}}\right) \cdot E_t \cdot \left(\frac{\text{Forecast}_{i,t}}{10}\right)$$

where $w_i$ is asset risk weight, $\text{IDM}$ is the Instrument Diversification Multiplier (detailed in Section 4.3), and $\text{Forecast}_{i,t} \in [-20, +20]$ (scaled so average absolute signal $=10$) allows continuous position scaling by signal strength.

**Practical Link:** For discrete-entry swing systems with hard stops, combine both: use **Volatility Parity** to allocate risk budgets across assets (e.g., giving BTC ~3–4× smaller notional exposure than Gold because BTC volatility is ~3–4× higher), and use **ATR Fixed-Fractional Sizing** with a hard stop to enforce the strict per-trade risk cap $r$.

#### D. Kelly Criterion vs. Fractional Kelly (With India VDA Tax Adjustment)

Kelly (1956) and Thorp (2006) showed that asymptotic geometric wealth growth is maximized by betting fraction $f^*$ of capital:

**Discrete Binary Form** (win probability $p$, average win/loss payoff $b = \bar{W}_R / \bar{L}_R$, normalized to $\bar{L}_R = 1R$):

$$f^* = p - \frac{1-p}{b} = \frac{E_R}{b}$$

**Continuous / Portfolio Leverage Form** (excess return $\mu_e$, variance $\sigma^2$, Sharpe $SR$):

$$f^* = \frac{\mu_e}{\sigma^2} = \frac{SR}{\sigma}$$

**Why Full Kelly Is Dangerous in Live Trading:** Full Kelly assumes exact knowledge of $p$, $b$, and $\sigma$ with zero tail shocks. Because backtest parameters carry wide estimation error (Section 2.3), betting above $f^*$ produces negative compound growth and severe drawdowns. MacLean, Thorp & Ziemba (2011) proved the asymmetric trade-off of Fractional Kelly:

- **Half-Kelly ($0.5 f^*$):** Captures **75%** of maximum optimal excess growth while cutting return variance by **75%** (volatility and expected drawdown depth drop by 50%).
- **Quarter-Kelly ($0.25 f^*$):** Captures **43.75%** of optimal excess growth while cutting return variance by **93.75%** (volatility drops by 75%).

**Rule for This Bot:** Treat $0.20\times$ to $0.25\times$ Kelly as an **upper mathematical ceiling**, and let the smaller of Quarter-Kelly and your fixed per-trade cap ($0.5\%\text{–}1.0\%$) govern actual sizing.

**India Spot VDA Tax Impact on Kelly:** Under India's asymmetric 31.2% tax on winning trades with zero loss offset, effective net payoff collapses from $b$ to $b_{\text{net}} = 0.688b$:

$$f_{\text{VDA}}^* = p - \frac{1-p}{0.688b}$$

**Numerical Check:** A respectable pre-tax swing trend system with $p = 0.42$ and $b = 2.0$ has pre-tax $E_R = +0.26R$ and pre-tax $f^* = 13.0\%$. Under India's spot VDA tax, $b_{\text{net}} = 1.376 \implies f_{\text{VDA}}^* = 0.42 - 0.58/1.376 = \mathbf{-0.15\%}$ (negative Kelly—mathematically unbettable on Indian spot!). Only when $p = 0.42, b = 3.0$ ($PF = 2.17$) does $f_{\text{VDA}}^* = +13.9\%$ remain robustly positive.

| Sizing Method | Formula Core | Key Advantage | Key Danger | Role in This Bot |
|---|---|---|---|---|
| **Fixed-Fractional ATR** | $Q = (E \cdot r)/(m \cdot \text{ATR} \cdot M)$ | Simple, enforces hard $1R$ per-trade stop cap automatically | Ignores cross-asset correlation and signal confidence | **Mandatory per-trade execution layer** ($r = 0.5\%\text{–}0.75\%$) |
| **Volatility Parity** | $\text{Notional}_i \propto \sigma_{\text{target}}/\sigma_i$ | Equalizes risk contribution across BTC (high vol) & Gold (low vol) | Needs a hard leverage/notional cap during calm squeezes | **Mandatory portfolio-level asset allocation layer** |
| **Fractional Kelly ($0.25 f^*$)** | $0.25 \cdot (E_R / b)$ (post-tax adjusted) | Links sizing strictly to empirical edge & prevents overbetting | Sensitive to overestimated backtest $E_R$ | **Upper sanity ceiling**—never size above $0.25 f^*$ |

### 3.5 ADX & Regime Filters (Switching Without Overfitting)

Markets oscillate between trending/persistent regimes and range-bound/mean-reverting regimes, as well as low-volatility vs. panic-volatility regimes.

#### 1. ADX (Average Directional Index — Wilder, 1978)

**Mechanism:** Measures trend *strength* (unsigned directional movement normalized by ATR), not direction.

**Robust Parameters:** Wilder smoothing **14 periods** (robust range: 14–21 on 1D or 4H). Standard practitioner zones:
- **$\text{ADX} < 18\text{–}20$:** Low directional persistence (range/chop bias).
- **$\text{ADX} > 25\text{–}28$ (and rising):** Active directional trend.
- **$\text{ADX} > 45\text{–}50$ turning downward:** Mature/exhausting trend (tighten trails, avoid fresh breakout chasing).

**Where It Fails:** ADX is structurally lagging—by the time ADX(14) crosses above 25 after a sharp breakout, 30%–50% of a short swing move may already be over. Never use ADX as a standalone entry trigger; use it strictly as a regime weight or strategy gate.

#### 2. Hurst Exponent ($H$)

**Mechanism:** Introduced by H.E. Hurst (1951) and applied to finance by Mandelbrot (1971), $H \in (0,1)$ classifies autocorrelation scaling: $H \approx 0.5$ (random walk), $H > 0.5$ (persistent/trending), $H < 0.5$ (anti-persistent/mean-reverting).

**Published Warning (Critical Quant Caution):** Andrew Lo (1991, *Econometrica*) demonstrated that classical Rescaled Range (R/S) Hurst estimators suffer from massive finite-sample bias and variance and routinely mistake short-term autocorrelation for long-range memory. Estimating $H$ on rolling windows shorter than 200–300 bars produces severe noise (confidence bands of $\pm 0.10\text{–}0.15$ around 0.50).

**Practical Rule:** On 1D charts, 250 bars is a full year—too slow for swing switching. If you use a Hurst proxy at all, compute Variance Ratio ($\text{VR}(q) = \frac{\text{Var}(r_{t,q})}{q \cdot \text{Var}(r_{t,1})}$; Lo & MacKinlay, 1988) on 4H bars over a 200–300 bar rolling window (~33–50 days in crypto), where $\text{VR} > 1.15$ signals persistence and $\text{VR} < 0.85$ signals mean reversion. Even then, keep it secondary to simpler volatility/trend-efficiency metrics (like Kaufman's Efficiency Ratio, $\text{ER}_n = \frac{|C_t - C_{t-n}|}{\sum |C_i - C_{i-1}|}$).

#### 3. Volatility-Regime Switching

**Mechanism:** Realized volatility is far more predictable than return direction. Classify volatility using a simple, parameter-light ratio of short-to-long realized volatility:

$$\text{VolRatio}_t = \frac{\text{ATR}_{14,t}}{\text{ATR}_{60\text{–}100,t}} \quad \text{or trailing 1-year percentile of } \sigma_{20,t}$$

- **Low/Normal Vol ($\text{VolRatio} < 1.2$):** Full signal deployment; squeeze breakouts and mean-reversion active.
- **Crisis / High Vol ($\text{VolRatio} > 1.5\text{–}1.8$, or top 10% trailing vol):** Suspend mean-reversion completely, halve new breakout size, rely on trend-following and ATR volatility scaling to cut notional exposure automatically.

*(Note on Markov-Switching / HMMs — Hamilton, 1989):* 2-state Hidden Markov Models fit cleanly on realized vol + returns, but in small datasets they frequently suffer from label-switching and look-ahead refitting leaks. Unless you strictly refit HMMs inside each rolling WFA IS fold, a transparent 2-state rolling volatility percentile + 1D EMA slope filter achieves 90% of the benefit with far lower overfitting risk.

#### 4. How to Switch Strategies by Regime Without Overfitting the Switch

Regime switching is one of the easiest ways to secretly overfit a backtest ("just turn off the strategy whenever it historically lost money"). Enforce five anti-overfitting rules:

1. **Maximum 2 States (or Continuous Soft Weights):** Never build a 4- or 5-regime decision tree. Restrict to binary regimes (Trend vs. Range, or Calm vs. High-Vol) or continuous linear sizing ramps (e.g., scale mean-reversion weight smoothly from $1.0\times$ at $\text{ADX} \leq 20$ down to $0.0\times$ at $\text{ADX} \geq 30$) to eliminate cliff-edge threshold sensitivity.
2. **Add Hysteresis Buffers:** Require ADX to cross above **26** to enter Trend mode and drop below **20** to exit Trend mode (preventing rapid regime-chatter around a single threshold).
3. **Zero Regime-Threshold Optimization:** Lock regime thresholds *a priori* from economic intuition (e.g., 1D $\text{EMA}_{100}$, $\text{ADX}_{14}$ at 20/25, $\text{VolRatio}$ at 1.5) and test them identically across BTC, ETH, and Gold.
4. **Ablation Test Mandatory:** Compare the regime-gated portfolio against an equal-risk static blend (running trend and mean-reversion simultaneously without switching). Keep the regime switch *only* if it improves stitched WFA OOS Sharpe or cuts 95th-percentile MDD across at least **70% of WFA folds**—not just one historical crash.
5. **Test Regime Shift Lag:** Verify that lagging the regime state by 1–2 bars does not collapse OOS performance.

### 3.6 Recommended 4-Strategy Portfolio for This Bot

Running a single indicator guarantees prolonged drawdowns whenever its preferred market regime disappears. Below is a concrete 4-strategy orthogonal portfolio engineered for 4H/1D execution, strict risk controls, and Indian tax/regulatory realities:

| ID | Strategy Archetype | Core Signal Logic (Pre-Optimization Priors) | Timeframe & Primary Assets | Risk / Exit Rules | Why It Earns a Slot |
|---|---|---|---|---|---|
| **S1** | **Macro Trend (Donchian + EMA)** | Enter on 1D 30–40 bar Donchian breakout aligned with 1D $\text{EMA}_{50/100}$ slope (long-only on Indian spot crypto; long/short on MCX Gold & compliant futures). | **1D** — BTC, ETH, Gold (MCX/XAUUSD) | Initial stop: $2.5 \text{ATR}_{14}$. Exit: 15-day Donchian reverse channel or $3.0 \text{ATR}$ Chandelier trail. | Core alpha engine & right-tail convexity. Low turnover (~10–18 trades/yr/asset) minimizes 1% TDS drag and targets the high PF ($\geq 1.75$) required to beat India's VDA tax. |
| **S2** | **Volatility Squeeze Breakout (BB/KC)** | Enter when 4H BB(20, 2.0) compresses inside KC(20, 1.5) for $\geq 4$ bars, then a 4H bar closes outside KC in direction of 1D $\text{EMA}_{50}$ slope (skip if trigger bar $> 2.5 \text{ATR}$). | **4H (1D bias)** — BTC, ETH, Gold | Initial stop: $1.75\text{–}2.0 \text{ATR}_{14}$. Partial scale-out at $+2R$ (optional) + $2.5 \text{ATR}$ trail; 12-bar time-stop if flat. | Captures early volatility expansion out of consolidation days before S1 triggers, capturing crypto liquidation breakouts and gold macro releases. |
| **S3** | **Trend-Filtered Mean-Reversion (RSI Pullback)** | Long when 1D $\text{Close} > \text{EMA}_{100}$ AND 4H/1D RSI(4–6) drops $\leq 20$ and hooks up (short mirror on MCX Gold below $\text{EMA}_{100}$). Hard disabled if $\text{VolRatio} > 1.5$. | **1D / 4H** — Primary: Gold (MCX); Secondary: BTC (1D long-only, small weight) | Initial stop: $2.25 \text{ATR}_{14}$ (mandatory—never stop-less). Exit: Close above $\text{EMA}_7$ or 7-bar time-stop. | Uncorrelated return stream that earns steady gains during choppy ranges where S1 and S2 bleed whipsaws. Concentrated in Gold/MCX to avoid Indian spot VDA turnover/PF trap. |
| **S4** | **Regime-Gated Dual-Mode (ADX + Vol Switch)** | Evaluates 1D $\text{ADX}_{14}$ (hysteresis 20/26) and $\text{VolRatio}$: in strong trend ($\text{ADX} > 26$, normal vol), trades 4H EMA(20) trend-continuation pullbacks; in low-ADX chop ($\text{ADX} < 20$, calm vol), trades 4H Keltner outer-band fades toward the 20-EMA mean; in high-vol panic ($\text{VolRatio} > 1.6$), goes flat. | **4H (1D gate)** — Gold (MCX) & BTC/ETH (derivatives only if compliant; skip on high-tax spot) | Initial stop: $2.0 \text{ATR}_{14}$. Trend mode trails at $2.5 \text{ATR}$; range mode targets mid-band with 8-bar time-stop. | Acts as an explicit regime-adaptive sleeve; must pass the Section 3.5 Ablation Test (beating static S1+S3 blend OOS) before receiving live capital. |

**India Tax & Execution Architecture Note:** If crypto is executed on Indian spot exchanges under the strict 31.2% VDA + 1% TDS regime, deploy only **S1 (1D Trend)** and selective **S2 (high-conviction 4H/1D Squeeze)** on BTC/ETH, keeping higher-turnover **S3** and **S4** allocated primarily to SEBI-regulated MCX Gold where losses offset gains and 1% TDS does not apply.

---

## 4. Portfolio Construction Across Crypto + Gold

Combining BTC, ETH, and Gold does not automatically create a diversified portfolio. Because crypto annualized volatility is routinely $3\times$ to $4\times$ higher than gold, a naive equal-capital split is effectively a 90%+ crypto bet disguised as a balanced portfolio—and the correlation between the two assets flips violently across macro regimes.

### 4.1 BTC–Gold Correlation Behaviour: Regime-Dependent & Unstable

Empirical history shows that the correlation between Bitcoin and Gold is not a structural constant; it oscillates between strongly negative and moderately positive depending on which macro factor dominates market pricing. Any single correlation headline also depends materially on measurement methodology: rolling window length (e.g., 30-day vs. 90-day vs. 252-day), return frequency (daily vs. weekly), price series (XAUUSD spot vs. COMEX GC futures vs. INR-denominated MCX Gold; BTC spot vs. perpetuals), and calendar alignment (whether 24/7 crypto weekend returns are aggregated into Monday's return or dropped to match Gold's 5-day trading week).

- **Long-Term Multi-Year Baseline (Near Zero, High Dispersion):** Across multi-year rolling windows over the past decade, BTC–gold correlation has averaged near zero—an estimated **−0.10 to +0.20** on weekly or aligned daily spot returns (planning estimate; exact values shift meaningfully with sample start date, venue feed, and weekend alignment). Treating this near-zero long-run average as a stable constant creates a dangerous illusion of permanent diversification. *(Note: Earlier point claims such as 0.03 over 2012–2020 are omitted here because the exact return frequency, price feed, and calendar-alignment specification cannot be verified from a primary published methodology.)*
- **Acute Liquidity Crashes (Positive Spike — "Dash for Cash"):** During systemic margin-liquidation shocks such as the March 2020 COVID-19 selloff, short-horizon (30-to-60 trading-day aligned daily return) BTC–gold correlation has jumped sharply positive—into an estimated **+0.30 to +0.60** range (planning estimate; exact readings depend on window length and whether COMEX futures or spot XAUUSD are used)—as leveraged participants liquidate both crypto and gold simultaneously to raise USD cash.
- **Recent Macro Cycles (2025–2026) & Methodology Warning:** Recent market cycles reinforced the same instability: across 2025–2026, short-horizon vendor commentary reported sharp swings from deep decoupling (gold rallying on central-bank and safe-haven bids while BTC drew down with risk assets) back to positive co-movement during USD rate and liquidity repricings, with BTC exhibiting roughly **2.5× to 4×** gold's realized volatility during joint selloffs. Because third-party vendor blog snapshots (e.g., retail exchange or bot-vendor posts) routinely omit return frequency, price feed, and weekend-alignment rules, **do not parameterize portfolio weights off published point numbers**; compute rolling 30-day and 90-day Pearson correlations directly on your own aligned research dataset (Dukascopy XAUUSD / MCX Gold and Binance BTC daily closes).

| Macro Regime | Dominant Driver | Estimated BTC–Gold Correlation Range (30–90D Aligned Daily Returns — Planning Estimate) | Portfolio Implication |
|---|---|---|---|
| **Calm / Idiosyncratic Crypto Cycle** | Halving narratives, ETF flows, on-chain leverage | **−0.25 to +0.25** | Genuine diversification; vol-scaled allocations smooth the equity curve. |
| **Equity Risk-Off / Safe-Haven Divergence** | Central-bank and safe-haven bids for gold vs. high-beta tech/margin selling in BTC | **−0.60 to −0.15** (short 30-day windows can occasionally print more negative depending on calendar alignment) | Gold acts as a shock absorber while BTC behaves like high-beta risk. |
| **Synchronized USD Liquidity / Real-Yield Shock** | Hawkish Fed / rising real yields OR broad USD liquidity/debasement repricing | **+0.30 to +0.60** | Diversification breaks down. Both legs can draw down simultaneously—requiring strict total-portfolio heat caps and a capped IDM. |

### 4.2 Gold as Hedge vs. Crypto as Risk-On Asset ("Digital Gold" Audit)

- **Gold's Empirical Safe-Haven Status:** Baur & Lucey (2010, *Financial Review*) and Baur & McDermott (2010, *JBF*) established that gold acts as both a **hedge** (uncorrelated/negatively correlated on average) and a **safe haven** (negatively correlated during extreme stock market crashes) for major developed-market equities. Structural central-bank reserve demand (exceeding 1,000 metric tons annually in 2022–2024 as USD reserve shares gradually declined) anchors gold's downside floor.
- **Limitation:** Gold is not immune to sharp drawdowns during aggressive real-yield spikes or global margin-call squeezes, and it can endure multi-year dead ranges.
- **Limits of the "Digital Gold" Claim for Crypto:** Academic stress tests—including Conlon & McGee (2020, *Finance Research Letters*) and Smales (2019)—consistently show that Bitcoin fails the safe-haven test during equity market panics, behaving instead as a high-beta liquidity and risk-on asset. Institutional desks routinely group BTC alongside high-beta Nasdaq exposure; when equity volatility spikes, multi-asset funds sell BTC to meet margin requirements.
- **India-Specific Gold Nuance (USD/INR & Policy Risk):** For an Indian resident trading MCX Gold, gold carries an embedded USD/INR depreciation tailwind: during global risk-off episodes, the rupee typically weakens against the USD, buffering MCX Gold returns in INR even when global XAUUSD stalls. However, MCX Gold also carries acute sovereign policy gap risk: on May 13, 2026, when India raised gold import duty from 6% to 15%, MCX Gold gapped roughly ₹9,200 per 10g (~₹92,000 per Gold Mini lot) at the open before any stop-loss could execute. Never treat MCX Gold as "low-risk" enough to run excessive leverage.

### 4.3 Allocation Approaches: Fixed-Weight vs. Risk Parity vs. Volatility Targeting

Assume typical trailing annualized volatilities on daily returns:
- **Gold (XAUUSD / MCX):** $\sigma_{\text{Gold}} \approx 14\%\text{–}20\%$ (baseline ~17%)
- **Bitcoin (BTC):** $\sigma_{\text{BTC}} \approx 45\%\text{–}65\%$ (baseline ~55%)
- **Ethereum (ETH):** $\sigma_{\text{ETH}} \approx 55\%\text{–}80\%$ (baseline ~68%)
- **BTC–ETH Correlation:** Typically $+0.75$ to $+0.90$ (they are effectively two expressions of the same crypto risk factor, not two independent assets).

| Allocation Approach | Mechanism | Illustrative Risk / Capital Split (BTC / ETH / Gold) | Pros & Cons | Verdict for This Bot |
|---|---|---|---|---|
| **Naive Equal Capital (Fixed Weight)** | 33% BTC / 33% ETH / 33% Gold notional | Risk contribution: ~43% BTC, ~51% ETH, ~6% Gold. | Simple, zero turnover. Completely defeats diversification—crypto dominates 94% of portfolio variance. | **Reject.** |
| **Inverse-Volatility Risk Parity** | Weight notional proportional to $1/\sigma_i$ (grouping BTC+ETH into one crypto sleeve so crypto isn't double-counted) | 50% Risk Crypto / 50% Risk Gold $\implies$ Notional split approx. ~18% BTC / ~8% ETH / ~74% Gold (using MCX futures margin, cash usage is far lower!). | Equalizes risk contribution across macro buckets. Does not control total portfolio volatility when all volatilities double simultaneously. | **Strong baseline** for capital/risk split. |
| **Volatility Targeting (Carver, 2015)** | Scales total risk dynamically to hit a fixed annualized portfolio vol target $\sigma_{\text{target}}$ | Target $\sigma_{\text{target}} = 12\%\text{–}15\%$ (pilot) or $15\%\text{–}20\%$ (mature), scaled by IDM. | Automatically de-levers during volatility explosions (e.g., crypto crashes) and scales cleanly across regimes. Requires margin/cash headroom. | **Recommended production standard.** |

#### Volatility Targeting & Diversification Multiplier Math

For $N$ asset sleeves with target risk weights $w$ ($\sum w_i = 1$) and correlation matrix $C$:

$$\text{IDM} = \frac{1}{\sqrt{w^\top C w}}$$

With 2 sleeves (50% Crypto composite [65% BTC / 35% ETH], 50% Gold):
- If calm-regime $\rho_{\text{Crypto, Gold}} = 0.05$: $\text{IDM} = \frac{1}{\sqrt{0.5^2 + 0.5^2 + 2(0.5)(0.5)(0.05)}} = 1.38$.
- If stress-regime $\rho_{\text{Crypto, Gold}} = 0.55$: $\text{IDM} = \frac{1}{\sqrt{0.50 + 0.275}} = 1.14$.

**Conservative Rule:** Cap $\text{IDM} \leq 1.15\text{–}1.20$ in live sizing. Assuming $\text{IDM} = 1.40$ based on benign long-run correlations will cause you to overshoot your target volatility precisely during a synchronized macro selloff.

**Concrete Target Volatilities:**
- **Small Live Pilot (First 6 Months):** $\sigma_{\text{target}} = 10\%\text{–}12\%$ annualized (corresponds to expected realistic max drawdown of roughly 12%–20% over multi-year cycles).
- **Validated Production System (Post-Pilot):** $\sigma_{\text{target}} = 15\%\text{–}18\%$ annualized (never exceed 20% for a retail systematic account, as the psychological probability of abandoning the bot during a 30%+ drawdown spikes sharply).

### 4.4 Rebalancing Cadence

Separate trade-level volatility sizing from account-level capital rebalancing:

- **Volatility Estimate Update (Signal Sizing):** Compute realized volatility $\sigma_{i,t}$ using a 20-to-36-day EWMA (blended 70% 25-day short-term vol + 30% 180-day long-term vol to avoid overreacting to brief dead zones). Apply the updated $\sigma_{i,t}$ **only on new trade entries** (do not resize open swing positions every day—daily rebalancing of open positions incurs massive fee drag and, on Indian spot crypto, triggers 1% TDS + 31.2% tax realization on every partial trim).
- **Cross-Venue Capital Rebalancing (Crypto Exchange vs. MCX Broker):** Rebalance capital between your Crypto account and Gold (MCX) account **quarterly**, or via drift-band thresholds (only when either sleeve drifts more than $\pm 10\text{–}15$ percentage points from its target capital reserve), preferentially using cash profits or fresh deposits rather than forcibly closing open Indian VDA positions.

### 4.5 Session & Liquidity Structure (24/7 Crypto vs. Gold & MCX Gaps)

| Venue / Asset | Active Trading Hours | Peak Liquidity Window | Structural Gap & Risk Hazard | Bot Engineering Rule |
|---|---|---|---|---|
| **Crypto (BTC, ETH)** | 24/7 / 365 | US/Europe overlap (13:00–20:00 UTC) | **Thin Weekend Liquidity (Sat–Sun):** 30%–50% lower order-book depth causes wider slippage, fake breakout wicks, and Sunday-night CME Futures gap-fill reversals. | Keep hard stops active 24/7, but widen breakout volume confirmation on weekends or defer marginal 4H entries if weekend volume $< 0.6\times$ 20-bar weekday average. |
| **XAUUSD (Global Spot Benchmark)** | Sun 22:00 UTC – Fri 21:00 UTC | London/NY Overlap (13:00–17:00 UTC) & London Fix | **Daily Rollover (21:00–22:00 UTC):** Spreads explode 5–10×. **Weekend Gap (49 hrs):** Geopolitical news over weekends gaps past stops. | Ban automated entries during 21:00–22:05 UTC. Cap Friday-to-Sunday open risk (e.g., trim or skip new Friday late-afternoon entries if open heat $\geq 2.0\%$). |
| **MCX Gold (India-Compliant Live)** | 09:00–23:30 IST (US DST) / 09:00–23:55 IST (Winter) | 18:30–23:00 IST (US session open & macro data) | **9-Hour Overnight Closure** (misses Asian COMEX moves), **Weekend Gaps**, **Bi-Monthly / Monthly Expiry Delivery Risk** (compulsory delivery if held into tender period), and **Indian Import-Duty Gaps** (e.g., May 2026 9% duty shock). | Force auto-roll to next liquid contract $\geq 4\text{–}5$ trading days before tender period; block new entries in final 15 min before MCX close; size assuming a worst-case $2.5\text{–}3.5\times$ overnight gap over initial $1R$ stop. |

**Cross-Asset Weekend Desynchronization:** If a geopolitical shock breaks on Saturday morning, BTC will react immediately (often dropping hard), while MCX Gold / XAUUSD remains closed until Monday morning (or Sunday 22:00 UTC). Never design a bot that attempts real-time Saturday arbitrage or cross-asset hedging between BTC and closed Gold markets; treat weekend portfolio risk budgets conservatively by capping combined open crypto heat at Friday close.

### 4.6 Correlation of Strategies vs. Correlation of Assets

A common amateur mistake is trading one Donchian breakout rule across BTC, ETH, SOL, and AVAX and calling it a "diversified 4-asset portfolio." In reality, because pairwise crypto correlations hover between $0.75$ and $0.90$, all four positions enter on the same day and stop out on the same liquidation candle—giving an effective number of independent bets ($N_{\text{eff}}$) of roughly 1.15.

True portfolio variance reduction requires two-dimensional orthogonality:
- **Cross-Asset Orthogonality:** Combining Crypto (BTC/ETH) with Gold (XAUUSD/MCX) lowers average asset correlation from ~0.85 down toward ~0.05–0.30 across normal cycles (while acknowledging +0.55 stress spikes).
- **Cross-Strategy Orthogonality:** Even on the exact same asset, a 1D Trend-Following strategy (S1) and a Trend-Filtered Mean-Reversion pullback strategy (S3) exhibit near-zero or slightly negative trade-return correlation ($-0.25$ to $+0.15$) during range-to-trend transitions: S3 profits during pullbacks and mild chop where S1 incurs whipsaws, while S1 captures runaway parabolic/macro breakouts where S3 gets stopped out or sits flat.

**Monitoring Metric:** Compute a rolling 60-day Strategy Return Correlation Matrix across all active (Asset × Strategy) sleeves in your live dashboard. If pairwise sleeve correlation exceeds $+0.60$ during a drawdown, enforce a **Correlated-Cluster Risk Cap** (never allow simultaneous open risk across BTC + ETH in the same direction to exceed $1.25\text{–}1.50\%$ of total portfolio equity, even if individual trade risk is $0.50\%$).

### 4.7 Concrete Starting Allocation Framework (Small Pilot Account — Indian Resident)

Because MCX Gold Mini (GOLDM, 100g) has a notional value around ₹14–15 lakh (requiring ~₹1.4 lakh margin per lot at ~9.5% margin), smaller Indian pilot accounts cannot granularly size GOLDM at 0.5% risk per trade without blowing past risk caps. The launch of MCX Gold Ten (GOLDTEN, 10g) in April 2025 (~₹1.4–1.5 lakh notional, ~₹14,000 margin, ₹1 P&L per ₹1 move)—and GOLDPETAL (1g) for micro-pilots—solves position-sizing granularity cleanly under SEBI/FEMA compliance.

#### Recommended Pilot Blueprint (Illustrative Scale: ₹5,00,000 / ~$5,000–$6,000 Equivalent)

*(Scale linearly for ₹2L–₹15L; below ₹2L, use GOLDPETAL / GOLDTEN 1-lot caps or paper-trade until capital supports $\leq 1\%$ per-trade stop risk without rounding distortion.)*

| Sleeve | Execution Venue (India-Compliant) | Risk Weight ($w_i$) | Capital Reserve Allocation | Active Strategies | Per-Trade Risk Cap ($r$) | Max Open Sleeve Heat |
|---|---|---|---|---|---|---|
| **Gold Sleeve** | SEBI Broker — MCX GOLDTEN (10g lots; upgrade to GOLDM above ₹20L equity) | **50%** | 50% of account (~₹2.5L; ~15%–25% deployed as SPAN/ELM margin, remainder held as liquid buffer / MTM cushion) | S1 (1D Trend), S2 (4H Squeeze), S3 (1D/4H MR Pullback), S4 (if ablation passes) | 0.50% of total portfolio equity (₹2,500) | **1.50%** (max 3 simultaneous non-overlapping strategy positions) |
| **Bitcoin (BTC) Sleeve** | FIU-Registered Indian Exchange (Spot or compliant INR-margined derivatives—verify tax treatment with CA) | **35%** | 35% of account (~₹1.75L, including 5%–8% liquid INR TDS working-capital buffer if trading spot VDA) | S1 (1D Trend — primary), S2 (4H Squeeze — selective) | 0.50% of total portfolio equity (₹2,500) | **1.00%** |
| **Ethereum (ETH) Sleeve** | Same FIU-Registered Venue | **15%** | 15% of account (~₹0.75L) | S1 (1D Trend — primary) | 0.35% of total portfolio equity (₹1,750) | **0.70%** |
| **Combined Portfolio Limits** | Cross-Venue Aggregated Risk Engine | **100%** | 100% (100% funded; max gross notional leverage $\leq 1.5\times$ on Gold, $1.0\times$ on Spot Crypto) | Target Vol: 10%–12% annualized (IDM capped at $1.15$) | Hard Cap: $\leq 0.75\%$ single trade | **Total Portfolio Heat Cap: $\leq 3.0\%$** (and Crypto BTC+ETH Directional Cluster Cap: $\leq 1.25\%$) |

#### Key Operational Guardrails Built Into This Allocation

1. **Why BTC + ETH = 50% Combined Risk (35% / 15%), Not 67%:** Because BTC and ETH move with $0.75\text{–}0.90$ correlation, treating them as two separate full-sized assets would double-count crypto beta. Weighting BTC at 35% and ETH at 15% concentrates liquidity in BTC while retaining ETH's occasional relative-strength breakouts without unbalancing the 50/50 Crypto-vs.-Gold risk split.
2. **Margin Buffer on MCX Gold:** Never run MCX futures at full $10\times$ exchange leverage. Holding 50% of total account equity in the MCX brokerage account while targeting 10%–12% portfolio volatility keeps effective gold leverage near $0.6\times$ to $1.2\times$, ensuring you easily survive both a sudden exchange margin hike and an extreme import-duty overnight gap without forced broker liquidation.
3. **Explicit TDS Cash-Flow Reserve (India Spot Crypto):** On spot crypto, reserve ~5%–8% of the crypto sleeve in liquid INR to absorb 1% TDS withholdings across the financial year so compounding and ATR sizing math do not stall before annual ITR refund/credit reconciliation.
4. **Lot-Size Rounding Check (Small Account Trap):** Before going live, run a **Discrete Lot-Size Backtest** using exact integer GOLDTEN (10g) / GOLDPETAL (1g) lot sizes and exchange minimum crypto order sizes. If rounding up to 1 minimum lot forces single-trade stop risk above 1.25% of total equity, **skip the trade**—never override the per-trade risk cap to satisfy a minimum lot size.




## 5. Python Stack for the Bot

Software selection in quantitative trading is an engineering risk decision: every library choice introduces hidden assumptions about fills, event timing, corporate actions, and API state that can silently diverge between backtest and live execution. For a 4H/1D swing bot targeting Indian spot crypto and MCX Gold futures, the ideal stack separates high-throughput research (vectorized simulation) from deterministic live execution (event-driven state machines) rather than forcing one library to do both poorly.

### 5.1 CCXT: Unified Exchange Abstraction

CCXT (CryptoCurrency eXchange Trading Library) provides a unified Python interface across 100+ cryptocurrency exchanges, standardizing symbols (BTC/USDT), order types, and account balances into common data structures.

**Core Strengths:**
- **Unified REST API:** A single codebase (`fetch_ohlcv`, `create_order`, `fetch_balance`) can target Binance, Bybit, OKX, or Indian exchanges (WazirX, CoinDCX, Zebpay) by swapping exchange IDs and credentials—critical if an Indian exchange alters its API or restricts withdrawals.
- **Built-in Rate Limiting:** CCXT parses exchange-specific rate-limit weights and throttles requests automatically (`enableRateLimit: True`), preventing IP bans during historical data backfills.
- **Precision & Market Normalization:** Handles lot-size steps, price ticks, minimum notionals, and fee schedules (`exchange.markets`) so order quantities conform to venue rules without manual rounding logic per exchange.

**Critical Limitations (What CCXT Does NOT Do):**
- **No Strategy or Risk Engine:** CCXT is a transport layer, not a trading framework. It provides no portfolio accounting, position reconciliation, stop-loss management, tax tracking, or drawdown circuit breakers—all must be engineered above it.
- **Lowest-Common-Denominator Abstraction:** Exchange-specific order types (e.g., Binance OCO, Bybit conditional TP/SL, Indian exchange GTT orders) are either hidden behind `params` dictionaries or unsupported. Serious bots inevitably drop to raw `private_post_*` calls for advanced order control.
- **WebSocket via CCXT Pro:** REST polling is perfectly adequate for 4H/1D swing trading (signal evaluation once per closed bar + stop monitoring every 30–60 seconds). CCXT Pro (WebSocket streaming via `watch_ohlcv`, `watch_orders`) adds value for real-time stop monitoring and fill notifications, but introduces reconnection, sequence-gap, and stale-book failure modes that must be tested. For swing timeframes, REST polling with idempotent order-state reconciliation is simpler and more robust.
- **No MCX / Indian Broker Support:** CCXT does not cover MCX Gold futures. Gold execution requires SEBI-broker APIs (Zerodha Kite Connect, DhanHQ, Angel One SmartAPI, Upstox) with entirely different session models (daily OAuth/2FA token refresh, static IP whitelisting under SEBI's algo framework).

**Indian Resident Note:** CCXT works with FIU-IND registered Indian exchanges and global venues, but library support does not equal legal access. Offshore perpetual futures via CCXT raise the same FEMA/PMLA questions as manual trading; the stack must enforce venue allowlists in code (see Section 5.5).

### 5.2 Backtesting Libraries Compared

| Dimension | vectorbt (Free / Open-Source) | backtesting.py | Freqtrade | Custom Event-Driven Backtester |
|---|---|---|---|---|
| **Execution Model** | Vectorized NumPy/Numba array operations across all bars simultaneously | Event-loop over bars (Python-level iteration per bar) | Event-loop candle simulation inside a full live-bot framework | Bar-by-bar event loop you write and control |
| **Speed** | Extremely fast: 10,000+ parameter combinations across 7 years of 4H data in seconds–minutes | Moderate: single backtests in seconds; large grids take minutes–hours | Slow-to-moderate: hyperopt grids can take hours; optimized for final validation, not broad research | As fast as you engineer it (Numba-compiled loops approach vectorbt; naive Python loops are slowest) |
| **Learning Curve** | Steep: vectorized thinking, broadcasting, and portfolio simulation semantics differ from intuitive bar loops | Gentle: subclass `Strategy`, implement `init()` / `next()`—closest to how traders think | Moderate: strategy class + config JSON; Docker deployment; FreqAI adds ML complexity | Steepest: you own correctness of fills, fees, funding, gaps, and state |
| **Fill Realism** | Configurable fees/slippage; intrabar path assumptions must be set explicitly; excellent for signal research, weaker for complex order-state logic (partial fills, conditional orders) | Built-in commission/spread handling; intrabar stop/target logic is transparent but simplified | Realistic candle-based fills, dry-run/live parity is its core selling point; supports stoploss-on-exchange, trailing stops, protections | Exact realism you specify: gap-through-stop fills, funding accrual, MCX session calendars, tax ledgers—nothing hidden |
| **Free vs. Paid** | Free core is powerful for research; vectorbt PRO (paid) adds advanced portfolio simulation, walk-forward tooling, and support | Fully free (MIT) | Fully free (GPLv3); active community | Free (your time is the cost) |
| **Key Danger** | Vectorized convenience makes look-ahead leakage easy (e.g., using `close.shift(-1)` semantics or full-series normalization) and parameter overfitting frictionless | Event-loop simplicity can hide unrealistic assumptions (e.g., fills at bar close) if defaults are trusted blindly | **Hyperopt overfitting risk:** Freqtrade's hyperopt makes 10,000-trial grid searches one command away—exactly the multiple-testing trap of Section 1.3; strategy model (enter/exit signals per candle) constrains multi-leg/portfolio logic | Bugs are yours: a subtle state error (e.g., stop not updated after partial fill) invalidates everything silently |
| **Best Role in This Bot** | **Primary research engine:** WFA folds, CPCV, parameter-plateau mapping, DSR/PBO computation | **Teaching & sanity checks:** quick single-strategy verification against vectorbt results | **Optional live shell for crypto leg** if its strategy model fits; or skip entirely | **Final validation & live engine:** MCX session logic, Indian tax dual-ledger, gap-through-stop simulation, and live parity |

**When to Write a Custom Event-Driven Backtester:** Build your own when (a) fill logic is path-dependent (trailing stops ratcheting on intrabar highs, scale-outs, conditional re-entries), (b) venue rules are idiosyncratic (MCX tender-period rolls, import-duty gaps, SEBI Algo-ID tagging), (c) you need dual-ledger tax accounting inside the simulation (Ledger A/B from Part 1), or (d) backtest-to-live parity is paramount—the same state machine should drive backtest, paper, and live modes with only the data feed and broker adapter swapped. For this bot, conditions (a)–(d) all apply at the final validation stage.

**Recommended Research Workflow:** Prototype signals in vectorbt (fast plateau mapping across BTC/ETH/Gold) → verify 2–3 finalist configurations in a custom event-driven backtester with full cost/tax/session realism → require both engines to agree on trade lists within tolerance (≥95% identical trades, equity curves within 2%) before paper trading. Disagreement between engines is a bug hunt, not a rounding issue.

### 5.3 Data Sources

| Source | Asset Coverage | Free-Tier Limits & Pricing | Data Quality & Indian Resident Notes |
|---|---|---|---|
| **Binance Public Data Archive** (data.binance.vision) | BTC/ETH spot & futures OHLCV, trades, aggTrades, funding history (monthly/daily ZIP files) | Free, no API key; full history back to 2017 | **Gold standard for crypto research:** bulk-downloadable, checksummed, point-in-time raw bars. Use as primary BTC/ETH source; cross-check outages against Coinbase. |
| **Exchange Public REST APIs** (Binance, Bybit, Coinbase) | Live + recent historical OHLCV | Free with rate limits (e.g., Binance klines 1000 bars/request, IP weight limits) | Ideal for incremental daily updates and live signal data. Paginate carefully; never scrape years of 4H data bar-by-bar when the archive exists. |
| **CoinGecko API** | Broad CEX + DEX aggregated crypto prices & metadata | **Verify current terms on the CoinGecko API pricing page before relying on this.** Planning assumption: Free Demo tiers are rate-limited and capped at roughly 1 year of historical OHLCV; multi-year history requires a paid tier (historically ~$100–$150/mo range). | Free tier is too short for a 7-year crypto WFA. Use only for auxiliary market-cap/metadata checks, not primary BTC/ETH OHLCV backtesting (use Binance Public Data Archive instead). |
| **CryptoCompare (now CoinDesk Data)** | CEX spot & derivatives | **Verify current terms on the CoinDesk Data / CryptoCompare API documentation before relying on this.** Planning assumption: Legacy free-tier bulk historical endpoints have been progressively deprecated or restricted following CoinDesk's acquisition; assume commercial/paid access is required for deep OHLCV backfills. | Do not build new ingestion pipelines on legacy CryptoCompare free-tier tutorials. |
| **Dukascopy Bank SA** | XAUUSD tick & OHLCV history (2003+) | Free tick-data downloads via JForex/QuantDataManager-style tools; no API key for historical files | **Best free XAUUSD research feed:** true tick-derived bars with session structure. Build 4H/1D bars aligned to your execution clock; validate Monday gaps against MCX. |
| **OANDA v20 REST API** | Global XAUUSD (multi-timeframe historical candles & streams) | **Verify current v20 API division eligibility, account requirements, and rate limits on OANDA's official v20 developer portal before relying on this.** Planning assumption: API access is gated by regional OANDA corporate division (historically available in select regulated divisions such as US/UK/Canada/Australia/Singapore, not uniformly across global/offshore entities). | Clean benchmark FX/XAUUSD feed where eligible, but unsuitable for live Indian execution because funding offshore leveraged OTC forex/XAUUSD accounts conflicts with RBI FEMA/LRS rules for Indian residents. |
| **Twelve Data** | XAUUSD, BTC, ETH multi-asset OHLCV | Free tier: 800 credits/day, 8 req/min; historical depth limited on free plan | Convenient unified API for prototyping; free-tier depth/rate limits force paid plans for 11-year gold WFA. Verify bar-boundary alignment (UTC vs. NY close) before use. |
| **MT5 Broker History** | XAUUSD broker-specific history | Free with broker terminal; depth varies (often 5–10+ years on 1H/4H/D1) | Feed quality is broker-specific (spread-widened bars, server-time offsets). Acceptable for signal prototyping; never final validation—your live venue is MCX, not an MT5 CFD broker. |
| **SEBI MCX Broker APIs (Zerodha / Dhan / Angel One)** | Onshore MCX Gold (GOLD, GOLDM, GOLDTEN, GOLDPETAL) | **Verify current API subscription fees and historical candle entitlements on each broker's official API pricing page (Zerodha Kite Connect, DhanHQ, Angel One SmartAPI) before relying on this.** Planning assumption: Budget ₹0–₹1,000/month (+ GST) for official broker trading + historical/WebSocket data access (historical pricing has ranged from free order APIs to roughly ₹500/month per data or connect module, subject to broker revision). | Mandatory for final India Gold verification because MCX reflects live INR/USD exchange rate movement, local import-duty gaps, and 09:00–23:30/23:55 IST session boundaries. |
| **Storing Your Own Candles** | All assets, your exact bar clock | Cost: a small VPS + PostgreSQL/TimescaleDB or Parquet files | **Non-negotiable professional practice:** record raw exchange bars immutably (append-only), compute indicators point-in-time, and snapshot the dataset version used for every backtest (git-tagged data releases). Vendor data can be revised; your archive cannot. |


**Data Engineering Rules:** Store bars in UTC with venue bar-clock metadata; never overwrite historical bars (append corrections as new versions); run automated integrity checks (gap detection, OHLC sanity: $L \leq \min(O,C) \leq \max(O,C) \leq H$, range > 4× ATR flagged for cross-venue verification); version every research dataset (`btc_4h_binance_v2026.12`) and record the version hash in every backtest report.

### 5.4 Paper Trading & Testnets: Realism Limits

| Environment | Access & Indian Resident Notes | Critical Realism Limitations |
|---|---|---|
| **Binance Spot Testnet & Futures Testnet / Demo** | **Confirmed primary source (registration):** Binance announced its registration as a reporting entity with India's FIU-IND on August 15, 2024 (Binance official announcement, Aug 2024). **Verify current Indian resident onboarding rules, PMLA/Travel Rule transfer-info requirements, derivatives availability, and testnet endpoint terms directly on Binance's official India compliance notices and API docs before relying on this.** Planning assumption: Expect strict KYC, transfer-origin disclosures, and separate API keys for Spot vs. Futures testnets. | Spot Testnet balances and open orders reset periodically without long advance notice. Testnet order books carry thin, artificial liquidity that produces either unrealistic zero-slippage fills or erratic disconnected price spikes; symbol filters can diverge from live production. |
| **Bybit Testnet** | **Verify current FIU-IND registration status and active Indian resident product/API availability directly on the FIU-IND reporting-entity register and Bybit's official India notices before relying on this.** Planning assumption: Treat FIU-IND registration strictly as AML reporting compliance—not deposit insurance—and cap idle capital on any single crypto exchange given historical industry custody losses (including Bybit's widely reported February 2025 security incident). | Mirrors Bybit's V5 API cleanly for code-path testing, but suffers the same artificial order-book depth, distorted funding rates, and unrealistic stop-loss execution as other exchange testnets. |
| **OANDA fxTrade Practice** | **Verify current Practice account and v20 API jurisdiction eligibility on OANDA's official documentation before relying on this.** Planning assumption: Even if a practice feed is accessible for signal testing, live offshore leveraged XAUUSD funding remains restricted for Indian residents under RBI FEMA/LRS rules. | Real-time bid/ask spreads are closer to production than crypto testnets, but simulated market and stop orders still understate slippage during violent CPI/NFP or weekend gaps. |
| **MCX Shadow Execution (Recommended Gold Method)** | No true MCX testnet exists for retail. Run the bot live-connected to broker APIs in **shadow mode**: real MCX quotes, simulated fills computed by your own engine (next-tick/next-bar open + session spread model + gap-through-stop logic). | Fill model is your assumption, not the exchange's—but it uses real prices, real sessions, real duty gaps, and real roll dates. This is strictly more honest than any vendor testnet for MCX Gold. |

#### SEBI Retail Algorithmic Trading Framework (Compliance)

| Compliance Requirement | Primary Source & Verification Status | Robust Planning Assumption for This 4H/1D Bot |
|---|---|---|
| **Broker API Controls, Static IP, 2FA/OAuth & Algo-ID Tagging** | **Confirmed primary source (framework):** SEBI Circular No. SEBI/HO/MIRSD/MIRSD-PoD/P/CIR/2025/0000013 ("Safer Participation of Retail Investors in Algorithmic Trading", dated February 4, 2025) established mandatory broker-level API controls, static-IP whitelisting, 2FA/OAuth authentication, and exchange Algo-ID tagging for retail algo orders. **Verify current live cutover/enforcement dates and exact broker static-IP onboarding rules in the latest MCX and broker compliance circulars before going live.** | Provision a whitelisted static IP (e.g., Mumbai cloud VPS) and implement daily broker 2FA/OAuth refresh and Algo-ID order tagging from Day 1, regardless of transitional exchange extension dates. |
| **Strategy Registration & Order-Per-Second (OPS) Threshold** | **Verify the exact numeric OPS threshold and self-developed retail algo registration exemptions directly in the latest MCX implementation circulars before going live.** (The February 4, 2025 SEBI circular delegates the exact OPS threshold specification to exchange-level implementation standards; do not rely on a single unverified cutover date or fixed OPS number without checking current MCX circulars.) | A 4H/1D swing bot submits roughly 0.0001 orders/second—orders of magnitude below any retail high-frequency OPS threshold—so it is structurally suited to low-frequency personal-account API rules once static IP and Algo-ID tagging are satisfied. |

**Paper Trading Honesty Rule:** Paper results validate plumbing, timing, and operational reliability. They systematically *overstate* fills quality. Carry a paper-to-live haircut into Gate 3 criteria (Section 6): assume live slippage will be 1.5–3× paper slippage and require paper expectancy to clear the live threshold *after* that haircut.

### 5.5 Recommended Stack for This Bot

| Layer | Recommended Choice | Why |
|---|---|---|
| **Language & Core** | Python 3.11+, pandas/NumPy, Numba for hot loops | Ecosystem depth for quant research; Numba closes the speed gap with compiled languages for backtest loops |
| **Research Backtesting** | vectorbt (free) for signal research, WFA, CPCV, plateau mapping | Fastest path to honest DSR/PBO/plateau analysis across 3 assets × 4 strategies |
| **Validation Backtesting** | Custom event-driven backtester (shared state machine with live engine) | Exact MCX session/gap/tax realism; backtest-live parity; dual-ledger accounting |
| **Crypto Execution** | CCXT (REST polling + optional CCXT Pro WebSocket for order/fill streams) against FIU-registered Indian venue(s) | Unified API with venue-swap optionality; 4H/1D cadence does not need HFT-grade streaming |
| **Gold Execution** | SEBI broker API (Zerodha Kite Connect or DhanHQ) → MCX GOLDTEN/GOLDM | Only FEMA/SEBI-compliant leveraged gold route; GOLDTEN solves small-account granularity |
| **Data** | Binance Public Archive (BTC/ETH) + Dukascopy (XAUUSD research) + MCX broker history (gold validation); own immutable Parquet/TimescaleDB archive | Free, deep, point-in-time; own archive prevents vendor revision risk |
| **Live Engine** | Custom asyncio service: bar-close scheduler → signal evaluation → risk engine (ATR sizing, heat caps, circuit breakers) → order manager (idempotent, reconciled) → kill switch | Full control of risk logic; no framework lock-in; identical code path in backtest/paper/live |
| **Infrastructure** | Mumbai-region VPS with static IP (SEBI requirement), systemd/Docker, PostgreSQL for orders/trades/tax ledger | Static IP compliance, low latency to Indian exchanges/brokers, durable audit trail |
| **Monitoring** | Structured logging + Telegram/email alerts (fills, errors, drawdown breaches, token-refresh failures); daily reconciliation job (bot state vs. exchange/broker state) | A bot you cannot observe is a liability; reconciliation catches silent state drift |

**Explicitly Not Recommended:** Freqtrade hyperopt-driven strategy discovery (multiple-testing machine), MT5/EA-based gold execution via offshore CFD brokers (FEMA conflict), and any "AI signal" black-box library whose fills you cannot audit bar-by-bar.

---

## 6. Validation Pipeline with Go/No-Go Gates

A strategy earns live capital through a sequence of gates, each designed to kill it cheaply. Skipping a gate does not save time; it converts a research failure into a capital loss. All thresholds below are pre-registered—write them into the research log before running Gate 1, and do not renegotiate them after seeing results.

### Gate 0 — Research Hygiene (Pre-Backtest)

- **Duration/Count:** N/A (process gate).
- **Go Criteria:** Research log initialized (trial counter $N_{trials}$ running); dataset versions frozen and hashed; cost/tax assumptions documented (Part 1, Section 1.8); dashboard metrics frozen (Part 1, Section 2.4); strategy hypotheses written in plain language with mechanism *before* coding.
- **No-Go:** Any backtest run before the trial log exists invalidates DSR honesty—restart the log and rerun.

### Gate 1 — Historical Backtest (In-Sample Research)

- **Minimum Data:** BTC/ETH 2019–2024, Gold 2015–2024 (research set only; lockbox untouched).
- **Go Criteria (all required):**
  - Parameter plateau exists (adjacent parameters within ±20% Sharpe) on at least 2 of 3 assets.
  - Ledger A (pre-tax) PF ≥ 1.60 and $E[R] \geq +0.20R$ on full research set.
  - Cost drag ≤ 30% of gross profit at planning cost assumptions; strategy survives 2× cost stress (double fees+slippage) with $E[R] > 0$.
  - Trade count ≥ 150 across portfolio on research set.
- **Kill Criteria:** Edge exists only at a single parameter peak; edge vanishes under 2× costs; edge concentrated in one 6-month window (>50% of total profit from <15% of trades/time).
- **Monitor:** Parameter heatmaps, per-year P&L decomposition, long/short and per-asset attribution.

### Gate 2 — Walk-Forward + Lockbox Validation

- **Minimum Structure:** Rolling WFA (36m IS / 6m OOS, ≥6 folds crypto, ≥10 folds gold) + CPCV ($N=8$, 10-day embargo) + one-time lockbox test (Jan 2025–Present).
- **Go Criteria (all required):**
  - Stitched OOS Sharpe ≥ 0.7 (Ledger A) and Ledger B (post-tax) expectancy > 0 with PF ≥ 1.25.
  - OOS Sharpe degradation vs. IS ≤ 40% (WFE ≥ 0.50); no more than 2 of 8 folds with negative OOS expectancy, and no fold with MDD > 2× median fold MDD.
  - DSR > 0.95 with honest $N_{trials}$; PBO < 0.20.
  - t-statistic of stitched OOS trade returns > 3.0; stitched OOS trades ≥ 250.
  - Lockbox: Sharpe within 40% of WFA stitched OOS; MDD ≤ 1.3× WFA MDD; Ledger B PF ≥ 1.20.
  - Monte Carlo (trade-order bootstrap, 10,000 paths): 95th-percentile MDD ≤ 25% at pilot sizing; probability of 30%+ drawdown < 5%.
- **Kill Criteria:** Lockbox failure (no re-tuning on lockbox—strategy returns to Gate 0 with a new hypothesis or dies); PBO > 0.40; edge attributable to a single fold/regime.
- **Monitor:** Fold-by-fold table, parameter drift across folds (stable plateaus vs. wandering optima), regime attribution.

### Gate 3 — Paper Trading (Live Data, Simulated Fills)

- **Minimum Duration & Trades:** **90 days minimum** AND **≥ 40 paper trades** across the portfolio (4H/1D swing cadence), whichever is later. Must include at least one high-volatility episode (VolRatio > 1.5) or extend until one occurs.
- **Go Criteria (all required):**
  - Paper expectancy within ±50% of WFA OOS expectancy (drift tolerance), and paper Sharpe ≥ 0.5× WFA OOS Sharpe.
  - Paper MDD ≤ 1.5× WFA OOS MDD over the same window length.
  - Signal fidelity: ≥ 98% of paper signals match backtest-engine signals on identical live bars (engine parity check); zero missed signals due to downtime > 1 bar.
  - Operational: zero unreconciled positions; daily reconciliation clean ≥ 99% of days; token-refresh/static-IP failures auto-recovered < 15 min.
  - Slippage realism: paper fill model re-calibrated against observed live spreads (crypto) and MCX quote data (gold shadow mode); re-run Gate 2 backtest with calibrated costs—Ledger B must still pass.
- **Kill/Rollback:** Paper expectancy negative after 40+ trades; signal parity < 95% (engine bug—fix and restart Gate 3 clock); any simulated fill that would have been impossible live (e.g., filled during MCX closure) invalidates the run.
- **Daily Monitoring:** Signal log vs. expected signals, simulated fills vs. quote snapshots, spread/slippage observations, uptime, data-gap alerts.

### Gate 4 — Small Live Pilot

- **Minimum Duration & Trades:** **90 days minimum** AND **≥ 30 live trades**, at pilot sizing (below).
- **Position-Size Ramp Schedule:**
  - **Phase 4a (Trades 1–15 or first 30 days):** 0.25% risk per trade, max portfolio heat 1.5%, vol target 8%.
  - **Phase 4b (Trades 16–30, if Phase 4a criteria pass):** 0.50% risk per trade, max heat 2.5%, vol target 10–12%.
  - **Phase 4c (Post-Gate 4, scale-up):** 0.50–0.75% risk per trade, max heat 3.0%, vol target 12–15%. Hard caps never exceeded: single-trade risk ≤ 1.0%, BTC+ETH cluster heat ≤ 1.25%.
- **Go Criteria (to advance each phase, all required):**
  - Live slippage ≤ 1.5× paper-model slippage (median per trade); live fees within 10% of modelled fees.
  - Live expectancy (after real costs, pre-tax Ledger A) within ±60% of paper expectancy; no statistically significant degradation (two-sample test on trade R distributions, p > 0.05 for difference—small samples, so treat as a smoke alarm, not proof).
  - Live MDD ≤ 12% during pilot (pilot vol target implies 12–20% multi-year MDD; 12% in 90 days signals model error).
  - Zero risk-control failures: every trade had a resting stop-loss; kill switch tested monthly (simulated trigger); circuit breakers armed (daily loss limit −2%, weekly −4%, portfolio MDD halt at −15% pending review).
- **Kill/Rollback Criteria (immediate, no discretion):**
  - Live MDD reaches 15% → halt all new entries, flatten or trail existing positions, full post-mortem before any restart.
  - Two consecutive weeks of negative expectancy with ≥ 10 trades → revert to paper (Gate 3) for diagnosis.
  - Any unreconciled position, duplicate order, or stop-loss missing on a live position → kill switch, flatten, incident review.
  - Exchange/broker API outage > 4 hours with open positions → manual risk reduction per pre-written playbook.
- **Daily Monitoring (15-minute checklist):** Open positions vs. bot state reconciliation; stops resting and correct; margin utilization (MCX < 40% of sleeve capital); realized slippage log; TDS withheld (crypto) vs. ledger; alerts review; next-day event calendar (FOMC/CPI/RBI/MCX expiry).

### Gate 5 — Scale-Up & Ongoing Decay Surveillance

- **Scale-Up Rule:** Increase risk only in 25% increments of vol target (e.g., 12% → 15%), each increment requiring 60 additional days and ≥ 20 trades passing Gate 4 criteria at the new size. Capital additions follow the same rule—never double account size and risk simultaneously.
- **Decay Detection (Is the Edge Dying?):**
  - **Rolling Metrics vs. Backtest Distribution:** Track rolling 30-trade and 90-day expectancy, PF, win rate, and payoff. Compare against the WFA OOS distribution (bootstrap confidence bands). Two consecutive months below the 10th percentile of the OOS expectancy distribution → formal decay review.
  - **CUSUM / Sequential Testing:** Cumulative sum of (live R − expected R) drifting beyond −5R triggers investigation; beyond −10R triggers size halving.
  - **Regime Attribution:** Decompose live underperformance by regime (trend/range, vol state). Underperformance concentrated in a regime the backtest also struggled in = normal variance. Underperformance in the strategy's *home* regime = genuine decay.
  - **Structural Breaks:** Exchange fee changes, tax law changes, MCX contract changes, or volatility regime shifts (e.g., BTC vol permanently compressing post-ETF) require Gate 2 re-validation with new data—not parameter tweaks on live results.
- **Retirement Rule:** A strategy that fails decay review twice, or whose post-tax Ledger B expectancy CI includes zero over 100+ live trades, is retired to paper. Retired strategies may re-enter only via Gate 0 with a new hypothesis.

### Indian Tax Record-Keeping (Built Into Every Gate)

- **Trade Ledger (per trade, immutable):** Timestamp (IST + UTC), venue, asset/contract, side, quantity, entry/exit prices, fees (itemized: brokerage, exchange charges, STT, GST, stamp duty), slippage vs. signal price, strategy ID, R multiple, realized P&L (Ledger A), tax classification.
- **Crypto VDA Tracking:** Per-transaction gain computation under Section 115BBH (no loss offset); 1% TDS withheld per sale (Section 194S) reconciled monthly against exchange TDS statements and Form 26AS/AIS; maintain cost-basis records per acquisition lot (FIFO identification) with exchange statements archived. Budget note: the Income-tax Act, 2025 (effective April 1, 2026) renumbers provisions—confirm current section references and ITR schedules (VDA schedule) with a CA annually; the 30% + cess rate and no-offset rule carry over as of this writing.
- **MCX Gold Tracking:** Non-speculative business income records: contract notes, daily MTM statements, turnover computation for audit thresholds (Section 44AB), STT paid (not creditable against tax on F&O business income but part of cost), margin statements. Maintain books sufficient for presumptive vs. regular assessment decision with CA.
- **Retention:** Preserve all records ≥ 8 assessment years; store encrypted backups off the trading VPS. Reconcile bot ledger vs. broker/exchange statements monthly—unreconciled differences > ₹100 halt scale-up until resolved.

### One-Page Gate Checklist

| Gate | Min. Duration / Trades | Go Criteria (All Required) | Kill / Rollback Triggers |
|---|---|---|---|
| **0. Hygiene** | — | Trial log running; data frozen+hashed; costs & dashboard pre-registered | Backtest run before log exists → restart |
| **1. Backtest** | Research set (BTC/ETH 2019–24, Gold 2015–24); ≥150 trades | Plateau on ≥2 assets; Ledger A PF ≥ 1.60; $E[R] \geq +0.20R$; survives 2× costs | Single-peak optimum; edge in one window only |
| **2. WFA + Lockbox** | ≥6 crypto / ≥10 gold folds; ≥250 stitched OOS trades | OOS Sharpe ≥ 0.7; WFE ≥ 0.50; DSR > 0.95; PBO < 0.20; t > 3.0; Ledger B PF ≥ 1.25; lockbox within 40% | Lockbox fail → no re-tune; PBO > 0.40 |
| **3. Paper** | ≥90 days AND ≥40 trades, incl. 1 vol episode | Paper expectancy within ±50% of OOS; signal parity ≥ 98%; recalibrated costs still pass Gate 2 | Negative expectancy @ 40+ trades; parity < 95% → restart clock |
| **4a. Pilot I** | 15 trades / 30 days @ 0.25% risk | Slippage ≤ 1.5× model; stops always resting; MDD ≤ 12% | MDD 15% → halt; any missing stop → kill switch |
| **4b. Pilot II** | 15 more trades @ 0.50% risk | Live expectancy within ±60% of paper; zero reconciliation failures | 2 negative weeks (≥10 trades) → back to paper |
| **5. Scale-Up** | +60 days & ≥20 trades per 25% vol step | Rolling metrics inside OOS bands; tax ledger reconciled monthly | CUSUM < −10R → halve size; decay review ×2 → retire |

---

## Closing Synthesis

### The 10 Most Important Quant Decisions for This Bot

| # | Decision | Recommended Choice | One-Line Reason |
|---|---|---|---|
| 1 | Validation architecture | Rolling WFA (36m/6m) + CPCV + untouched 2025+ lockbox | Single-split backtests are the primary retail failure mode; WFA+CPCV exposes overfitting before capital does |
| 2 | Overfitting gate | DSR > 0.95 with honest trial log; PBO < 0.20; plateau centroids only | A Sharpe without a trial count is marketing, not evidence |
| 3 | Execution realism | Signal on close $t$ → fill at open $t+1$; stop-first intrabar path; gap-through-stop fills | Close-price fills and optimistic intrabar paths fabricate 5–15 points of win rate |
| 4 | Cost & tax modelling | Dual ledger: pre-tax (quality) and post-31.2% VDA tax (go/no-go); spot crypto PF ≥ 1.75 pre-tax | India's asymmetric VDA tax makes PF < 1.45 strategies mathematically unbettable on spot |
| 5 | Gold venue | MCX GOLDTEN/GOLDM via SEBI broker; XAUUSD for research only | Offshore leveraged XAUUSD conflicts with FEMA/LRS; MCX losses offset gains and GOLDTEN solves lot granularity |
| 6 | Strategy portfolio | 4 sleeves: S1 Donchian trend, S2 BB/KC squeeze, S3 trend-filtered RSI pullback (Gold-weighted), S4 regime-gated (ablation-tested) | Orthogonal mechanisms survive regime rotation; single-indicator bots die in their off-regime |
| 7 | Position sizing | ATR fixed-fractional 0.5% risk/trade, capped by 0.25× post-tax Kelly and 3% portfolio heat | Sizing, not signal choice, determines whether drawdowns are survivable |
| 8 | Portfolio allocation | 50% Gold / 35% BTC / 15% ETH risk weights; vol target 10–12% pilot → 15–18% mature; IDM capped 1.15 | BTC/ETH are one risk factor (ρ 0.75–0.90); vol targeting auto-de-levers in crises |
| 9 | Software architecture | vectorbt for research → custom event-driven engine (shared backtest/paper/live state machine) → CCXT (crypto) + broker API (MCX) | Research speed without sacrificing fill realism or backtest-live parity |
| 10 | Deployment discipline | 5 gates with pre-registered thresholds; 0.25%→0.50%→0.75% risk ramp; kill switch + decay surveillance (CUSUM, rolling-vs-OOS bands) | Strategies should earn capital incrementally and lose it automatically when evidence decays |

### The 5 Most Common Ways Retail Bots Blow Up — and How This Design Prevents Each

| # | Blow-Up Mechanism | How It Happens | Prevention in This Design |
|---|---|---|---|
| 1 | **Overfit Backtest, Live Collapse** | 10,000-parameter grid search finds a Sharpe-2.5 mirage; live trading reverts to zero or negative expectancy within months | Rolling WFA + CPCV + DSR/PBO gates, plateau centroids, untouched lockbox, honest trial log (Gates 1–2) |
| 2 | **Martingale / Averaging-Down Death Spiral** | Doubling size after losses to "recover" converts a normal drawdown into account ruin on one extended trend | Martingale prohibited by design; fixed-fractional ATR sizing with hard 1.0% per-trade cap and 3% heat cap; every trade has a pre-placed stop |
| 3 | **Tail Event Without a Stop** | Stop-less mean-reversion or oversized leverage meets a liquidation cascade / weekend gap; −30% in a day | Mandatory ATR stops on every trade, gap-through-stop modelling, vol targeting that cuts size as vol explodes, 15% MDD circuit breaker with kill switch |
| 4 | **Cost & Tax Bleed** | High-turnover strategy wins gross but loses net to fees, funding, slippage—and in India, 31.2% asymmetric VDA tax + 1% TDS lockup | Dual-ledger accounting from Gate 1; low-turnover trend core in crypto; high-turnover sleeves routed to MCX Gold; 2× cost stress test |
| 5 | **Operational / Venue Failure** | API outage with open positions, duplicate orders after reconnection, exchange insolvency, or silent state drift between bot and broker | Idempotent order manager, daily reconciliation, static-IP + token-refresh automation, venue allowlists, capital caps per venue, pre-written outage playbook, monthly kill-switch drills |

**Final Word:** This bot's edge, if it exists, will not come from a clever indicator. It will come from the compound effect of honest validation (WFA + DSR + lockbox), asymmetric-payoff trend capture that survives Indian taxation, volatility-scaled sizing that respects gap risk, and the discipline to let gates kill strategies before the market does. Build the audit machinery first; let strategies apply for capital through it.

---

## Build integration notes (buildbold)

- **Gate 0 first:** before any backtest code, stand up the research log (trial counter), the immutable data archive (Binance public archive for BTC/ETH, Dukascopy XAUUSD, MCX history via broker API), and the frozen metrics dashboard — Gemini's Gate 0 is cheap insurance for every later claim.
- **Engine order:** vectorbt (free) for signal/plateau research → custom event-driven engine (shared backtest/paper/live state machine) for final validation with MCX sessions, gap-through-stop fills, and dual-ledger tax accounting. The two engines must agree on ≥95% of trades before paper trading.
- **Strategies:** implement S1 (Donchian trend) and S2 (squeeze breakout) first; S3 (RSI pullback) Gold-weighted; S4 only if it passes the ablation test against a static S1+S3 blend. Add Grok's funding-guard (crypto perps) and event-guard (gold macro calendar) as overlays.
- **Risk defaults locked from this pack + plan:** 0.5% risk/trade starting (hard cap 1.0%), portfolio heat ≤3%, BTC+ETH cluster heat ≤1.25%, vol target 10–12% for the pilot, 15% MDD halt, daily −2% / weekly −4% circuit breakers, kill switch tested monthly.
- **Still needed from Anurag before the live pilot (per build plan):** pilot capital he can afford to lose, exchange/broker final choice within the India-routes stack, CA opinion on crypto-derivatives tax treatment, and static-IP VPS for SEBI algo compliance.
