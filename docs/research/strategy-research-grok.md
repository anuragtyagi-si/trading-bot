# Crypto & Gold Trading Bot — Strategy & Market Research Pack

**Sources:** Grok (Model: Expert — confirmed active), signed in as anuragtyagi.business@gmail.com (MiniNinja #anu.ty), research pass 5 Dec 2026 13:24 IST. Grok chat: "Crypto & Gold Algo Trading Research" — https://grok.com/c/8bc49633-ddf5-441d-a556-3d13dfdf4753?rid=67e53cea-8b1b-48b2-ba4e-18424ddc1ab3
**Verification:** buildbold independently verified the load-bearing references on 5 Dec 2026 (Moskowitz-Ooi-Pedersen 2012, Lempérière et al. 2014, Binance funding documentation, World Gold Council Q3 2026 data, CME COMEX hours, López de Prado overfitting tests). Labels: **[verified]** = checked against the primary source · **[Grok]** = Grok-reported, not independently confirmed · **[estimate]** = practitioner magnitude to re-measure on our own data · **[decision]** = our build choice/convention, not a market fact.
**Context:** Python bot, swing timeframes (4H/1D primary), BTC/ETH + gold primary. Strategy logic below is venue-agnostic; execution venues, fees and legal routes for India are in the companion pack `india-trading-routes-grok.md` — cost/funding parameters must be re-derived per venue before backtesting (global perp mechanics are described here because that is where the research evidence lives).
**Ground rule:** No strategy in this pack is claimed to be profitable. Every strategy is a hypothesis that must survive walk-forward testing net of full costs (fees + spread + slippage + funding) before it earns paper-trading time. Grok made no win-rate or return claims; neither does this pack.

## 1. Professional strategy families

### 1.1 Trend following / time-series momentum (TSMOM) — strongest evidence base
- **Mechanics:** Long if the instrument's own trailing excess return over lookback L is positive, short if negative; size inversely to realised volatility so each position carries similar risk. Exits: signal reversal, ATR trailing stop, or holding-period roll.
- **Evidence [verified]:** Moskowitz, Ooi & Pedersen (2012, *Journal of Financial Economics* 104:228–250; DOI 10.1016/j.jfineco.2011.11.003; https://ideas.repec.org/a/eee/jfinec/v104y2012i2p228-250.html) — 58 liquid futures (equity index, currency, commodity, bond), 1965–2009: past 12-month return predicted next-month return for **every** instrument; diversified vol-targeted portfolio Sharpe > 1 **gross of trading costs**; persistence 1–12 months, partial reversal beyond. Hurst, Ooi & Pedersen ("A Century of Evidence on Trend-Following Investing", SSRN 2993026) extend the effect to 1880 with positive average returns in every decade **[Grok — panel-confirmed title]**. Lempérière et al. (2014, arXiv:1404.3274, https://arxiv.org/abs/1404.3274v1) **[verified]**: t-stat ≈ 5 since 1960, ≈ 10 since 1800 across four asset classes; **long-horizon trends show no statistical degradation, shorter trends have significantly withered** — a direct caution for 4H-horizon trend signals: the proven effect is at monthly horizons, so our 4H/1D implementation is an extrapolation to be tested, not a proven result.
- **Regime fit:** Persistent trends, crisis periods (performs like a straddle on extremes). **Failure modes:** choppy ranges (whipsaw), sharp trend reversals at crisis ends (Moskowitz et al. flag Mar–May 2009-type losses **[verified]**).
- **Professional conventions:** daily–monthly signals; volatility-targeted sizing (the paper uses 40% annualised vol per instrument — far too hot for a retail bot; our sizing is risk-fraction based, §5); diversified across many instruments (we have 3 — concentration risk is ours to manage).

### 1.2 Momentum (cross-sectional / short-term)
- **Mechanics:** Rank instruments by relative performance, long winners/short losers; or short-horizon continuation trades. **Regime fit:** trending markets. **Failure modes:** momentum crashes (violent reversals after extended moves), turnover-driven cost bleed. Intraday crypto momentum evidence is mixed/anecdotal at 4H **[Grok]**. With only BTC/ETH/gold, cross-sectional ranking has little to rank — TSMOM (§1.1) is the applicable form for this bot.

### 1.3 Mean reversion
- **Mechanics:** Fade extremes — z-score of price vs its moving average, Bollinger-band excursions, spread/pairs reversion. **Regime fit:** range-bound, low-trend conditions. **Failure mode:** strong trends — adverse excursion is unbounded without hard stops ("catching falling knives").
- **Evidence:** mixed. Grok's cited study (ScienceDirect PII S0378426621001977) concerns **energy futures**, not crypto **[verified scope]** — transfer is unproven. Long-run commodity reversal has some support; short-horizon mean reversion frequently disappears after realistic costs **[Grok]**. Retail high-win-rate claims for mean reversion are marketing until independently replicated — a high win rate with occasional large losses is the classic profile of this family, so win rate alone proves nothing.
- **Professional conventions:** liquid instruments/spreads only, strict stops, position caps, smaller size than trend strategies.

### 1.4 Breakout (Donchian / volatility expansion)
- **Mechanics:** Enter on close beyond N-period high/low; exits via opposite channel, ATR trailing stop, or time stop; volatility-scaled sizing. **Regime fit:** volatility expansion after compression. **Failure mode:** false breaks in ranges; lower timeframes raise false-break rate and cost drag.
- **Evidence:** public Donchian backtests are overwhelmingly blog-level, not peer-reviewed **[Grok]** — treat parameter choices as anecdotal. The family is mechanically adjacent to TSMOM (both harvest trend persistence), so it inherits some of §1.1's plausibility, but the specific Donchian rule needs our own walk-forward proof.

### 1.5 Volatility-based (ATR) methods
- **Mechanics:** ATR sets stop distance (k × ATR, k ≈ 1.5–3 to optimise), position size (risk budget ÷ stop distance), targets, and volatility-breakout triggers. **Not an alpha source** — a risk/regime overlay that suits all regimes; fails only if mistaken for a directional signal.

### 1.6 Market-structure approaches
- Higher-highs/lower-lows, breaks of structure, swing-point systems. Mechanically testable versions exist (algorithmic swing detection), but evidence is weak and heavily definition-dependent. Full treatment in §4.

## 2. Crypto market structure (BTC/ETH)

- **Correlation:** BTC–ETH daily-return correlation typically 0.75–0.90, rising in stress **[estimate — measure on our data]**. A bot long both is largely one bet; crypto positions share one risk budget (§5).
- **24/7 market:** No official close; daily bars are UTC-convention artefacts; weekend liquidity thinner, spreads wider; flash moves occur at any hour. Risk systems must run continuously — scheduled downtime is itself a risk decision. Daily-bar strategies must fix a UTC bar boundary and never mix conventions mid-backtest.
- **Perpetual funding [verified mechanics]:** Funding Amount = Nominal Value × Funding Rate; Funding Rate = Premium Index + clamp(Interest Rate − Premium Index, ±0.05%); standard interest component 0.03%/day; default settlement every 8h (00:00/08:00/16:00 UTC) with dynamic 4h/1h adjustments since 2025; funding is a peer-to-peer transfer (exchange takes no cut). Sources: https://www.binance.com/en-AE/support/faq/detail/360033525031 · https://www.binance.com/en/academy/articles/what-are-funding-rates-in-crypto-markets?ref=R30T0FSD. **Magnitude snapshot [verified third-party]:** BTCUSDT funding summed +0.6291% over the 30 days to 14 Nov 2026 (≈ $62.91 per $10,000 long) — i.e. baseline funding is a real, compounding drag on held longs and income for held shorts; in crowded extremes it can reach ±0.1% per interval or beyond **[estimate]**. Swing strategies holding days–weeks **must** model the historical funding series; assuming zero funding materially overstates long-biased backtests. (India INR-settled perps have their own funding mechanics — see India pack; re-derive there.)
- **Volatility:** Strong clustering (GARCH-family fits are routine); BTC annualised realised vol commonly 40–80% in active regimes vs gold 15–20% **[estimate — orders of magnitude, regime-dependent]**. Implication: ATR/vol-targeted sizing is mandatory; fixed-notional sizing is reckless.
- **Sessions/liquidity:** Depth concentrates in the London–New York overlap; Asian session often sets ranges later tested in London/NY; weekends thin. A 4H bot should use session-aware slippage assumptions and expect more false breaks in thin hours **[Grok]**.
- **Spot vs perpetuals:** Perps give shorting + leverage with funding cost/benefit and liquidation/mark-price mechanics; spot has no funding/liquidation but no native shorts. For two-directional swing testing, perps are the practical default; spot suits long-only trend variants. USDT-margined pairs dominate global liquidity; stablecoin depeg and venue counterparty risk are low-frequency but real.
- **Venue note:** Global fee/liquidity comparisons (Binance vs Bybit) are out of scope for execution — Anurag trades India routes only. The mechanics above (funding formula shape, session effects, volatility clustering) transfer conceptually; every numeric parameter must be re-measured on the chosen Indian venue.

## 3. Gold market structure (XAUUSD / MCX gold)

- **Drivers:** US real yields (negative correlation — the most consistent medium-term relationship in the literature **[Grok]**), USD/DXY (negative), safe-haven flows (dominant in acute risk events), ETF flows (pro-cyclical, trend-reinforcing), and central-bank buying as a slow structural bid. **Verified current data (World Gold Council, Q3 2026):** central banks bought 321t in Q3 2026 (+42% y/y; five-year quarterly average 227t), 675t year-to-date (+6%); ~63% of Q3 demand was unreported buying; physically-backed ETFs added 211t in Q3; Q3 average price $4,262/oz. Sources: https://www.gold.org/goldhub/research/gold-demand-trends/gold-demand-trends-q3-2026/central-banks · https://www.gold.org/news-and-events/press-releases/central-bank-buying-and-etf-inflows-support-gold-demand-q3. **Regime warning:** gold has recently risen alongside higher yields at times — the real-yield relationship breaks down when other drivers dominate; do not hard-code a single-driver model **[Grok, consistent with WGC outlook commentary]**.
- **Sessions [verified]:** COMEX GC trades Sun 18:00 ET – Fri 17:00 ET with a 60-minute daily break (17:00–18:00 ET) — https://www.cmegroup.com/markets/metals/precious/gold/specs. Spot liquidity peaks London + London–NY overlap; Asian session quieter/range-bound; major moves cluster around US CPI/NFP/FOMC releases. MCX gold trades 09:00–23:30 IST (23:55 US winter) — the bot's gold session map must be built on MCX hours (India pack), with US-event windows flagged.
- **Volatility vs BTC:** Gold annualised vol roughly one-quarter to one-third of BTC's, with more persistent multi-month trends and fewer overnight gaps of crypto magnitude **[estimate]**. Gold tends to trend more cleanly at daily horizons; scheduled event volatility (CPI/FOMC) is plannable — reduce size or stand aside into releases, or model event windows explicitly.
- **Data:** For backtesting, COMEX GC continuous futures (vendor data) or MCX GOLDM history via broker API; spot XAUUSD feeds (OANDA-style) for research cross-checks. Reconcile timezone/session conventions carefully; MCX prices embed USDINR + import-duty premia, so XAUUSD signals must be re-validated on MCX data, not assumed to transfer 1:1.

## 4. Market-analysis toolkit — evidence vs hype

- **Multi-timeframe analysis:** Useful as a **regime filter** (higher-timeframe trend direction gating lower-timeframe entries). Mechanically testable, consistent with trend literature. This is its defensible role in the bot.
- **Support/resistance & liquidity levels:** Testable **only** when defined algorithmically (prior swing highs/lows from a stated swing algorithm, volume-profile nodes). Hand-drawn levels are unfalsifiable and banned from strategy code.
- **Volume profile (POC, value area):** Descriptive tool — shows where volume transacted. Predictive value beyond session/range structure is anecdotal **[Grok]**. Usable as a filter hypothesis (e.g. breakouts from low-volume nodes), not as a signal.
- **Order flow (CVD, absorption, imbalances):** CVD = cumulative (buy-initiated − sell-initiated) volume; absorption = heavy opposing volume failing to move price; imbalances = stacked bid/ask dominance in the book. These need tick/order-book data, are venue-specific in fragmented crypto markets, suit intraday horizons, and are marginal for a 4H/1D swing bot — high overfitting risk, low priority. Revisit only if the bot ever goes intraday.
- **ICT/SMC (Inner Circle Trader / Smart Money Concepts):** Order blocks, fair-value gaps (FVG), liquidity sweeps, breaks of structure, premium/discount zones, wrapped in a narrative of deliberate institutional stop-hunting. Honest separation:
  - **Mechanically testable proxies (codable, therefore admissible as hypotheses):** liquidity sweep = price trades beyond a defined prior swing high/low by x% then closes back inside within n bars; FVG = three-candle imbalance with gap > k × ATR; order block = last opposite candle before a displacement move exceeding a defined threshold; break of structure = close beyond a defined swing point.
  - **Unfalsifiable / marketing claims (inadmissible):** that "smart money" engineers price to hunt retail stops in a way the framework uniquely decodes; that untested levels "must" be revisited; after-the-fact relabelling of zones so any outcome fits. Win-rate screenshots, funded-account marketing and course sales are marketing, not evidence.
  - **Evidence status:** Public independent tests are blog/Medium-level (Grok's panel: e.g. Tickfloor, Medium backtests) — mixed-to-negative once look-ahead bias (defining zones with future candles) is removed, several near chance. There is **no peer-reviewed validation** of ICT/SMC concepts. That is weaker evidence than the narrative suggests, and the pack treats it accordingly.
  - **Admission gate for any ICT/SMC-derived rule (all five required):** (1) pre-registered unambiguous definition; (2) walk-forward out-of-sample profit net of fees/slippage; (3) statistical significance vs a matched random-entry baseline with identical risk rules; (4) robustness across BTC, ETH and gold and across parameter neighbourhoods; (5) incremental value over simpler baselines (Donchian breakout, z-score reversion). Until a concept passes, it is a hypothesis generator, not a strategy.

## 5. What separates professional algo traders from retail

**Backtesting discipline.** Professionals treat backtesting as adversarial hypothesis testing: walk-forward / rolling out-of-sample validation, purged splits where leakage is possible, parameter-stability checks (neighbourhoods, not peaks), and deflated expectations for multiple testing. The formal tools **[verified]**: the **Deflated Sharpe Ratio** (Bailey & López de Prado, *Journal of Portfolio Management* 2014) adjusts an observed Sharpe for the number of trials tried and return non-normality; the **Probability of Backtest Overfitting** (Bailey, Borwein, López de Prado & Zhu, 2015, via combinatorially symmetric cross-validation) estimates how often the in-sample winner lands below median out-of-sample. Reference: https://www.saral.money/blog/backtest-overfitting-deflated-sharpe/. Retail failure modes to engineer against: curve-fitting to full-sample optima, look-ahead bias (signals on unclosed candles), survivorship bias (testing only surviving coins/venues), ignoring funding/spread/slippage, presenting in-sample curves as expectations. **Rule for this project:** every parameter sweep logs its trial count; the winning configuration is judged by DSR/PBO, not raw Sharpe.

**Risk-first design [decision — starting conventions to validate, aligned with the lead build plan]:**
- Per-trade risk: **0.5–1% of equity** (start 0.5% in paper/pilot).
- Position size = risk budget ÷ stop distance (ATR-based); volatility-target cap per position.
- Portfolio heat cap: sum of open risk ≤ **4%** of equity; BTC+ETH share one crypto risk budget (correlation §2).
- Daily loss limit: **−2%** halts new entries for the day.
- Drawdown circuit-breakers: halve size at **−8%** from equity peak; halt and require human review at **−15%**.
- Kill switches: stale data, abnormal spreads, funding extremes, API failure, bot-vs-exchange state mismatch after restart (reconcile before resuming).
- No martingale, no averaging-down beyond pre-defined risk, stop-loss on every trade — hard rules from the build plan.

**Regime filters.** Explicit, testable rules only: ADX level, higher-timeframe MA slope, realised-volatility percentile vs its own history, efficiency ratio. Filters lag and misclassify — accepted costs. A filter's value must itself be validated out-of-sample (report performance with and without it); a filter tuned in-sample is just more curve-fitting.

**Transaction-cost model (reconciled magnitudes):**
- Crypto perps, taker both sides: ~0.05% per side → **~0.10% round-trip fees** + spread + slippage 1–5 bps in liquid conditions (more in thin hours/news) + funding per §2 **[estimate — re-derive per Indian venue]**.
- Maker-mix execution: **~0.04–0.06% round-trip** is achievable only with limit fills, which bring adverse selection (fills cluster when price is about to move against you) — backtests must model fill probability, not assume maker fills at touch.
- Gold (MCX): brokerage + exchange charges + spread/slippage per India pack; widen slippage around CPI/FOMC windows; include contract-roll costs (monthly expiry).
- Any backtest omitting one of fees/spread/slippage/funding is fiction and gets discarded.

**Portfolio thinking.** BTC/ETH correlation 0.75–0.90 → one crypto risk budget. Gold–crypto correlation is low on average but unstable, spiking in liquidity crises — diversification benefit exists but cannot be relied on in tails. Size the combined book to a volatility target and stress-test joint drawdowns (e.g. March-2020-style correlated selloff).

## 6. Starter strategy set (hypotheses for walk-forward testing)

Common rules for all four: closed-candle signals only; ATR-based stops; sizing per §5; costs per §5 model; **kill criteria (per strategy):** out-of-sample Sharpe ≤ 0 after costs · performance concentrated at a single parameter point (neighbourhood collapse) · max drawdown beyond pre-set tolerance (20% strategy-level) · profit explained by ≤3 outlier trades · DSR < 0.90 at the logged trial count. Any strategy failing a criterion is discarded regardless of in-sample appeal.

### S1 — Dual-timeframe trend (TSMOM)
- **Instruments:** BTC, ETH (perp/spot per India pack), MCX gold. **Timeframes:** daily signal, 4H entry refinement.
- **Entry:** Long if trailing L-day return > 0 **and** price above slow MA; short mirrored (gold: long/short via futures; crypto shorts only where the venue supports them legally).
- **Exit:** signal reversal or ATR trailing stop (k × ATR).
- **Regime filter:** trade only when ADX(14) above threshold or volatility percentile elevated.
- **Parameters to sweep (ranges, not magic numbers):** L = 20–120 days; MA = 50–200 days; k = 1.5–4; ADX threshold 15–30.
- **Failure mode:** prolonged ranges (whipsaw bleed). **Validation focus:** does the daily-horizon effect survive at our horizons after costs (Lempérière caution, §1.1)?

### S2 — Volatility breakout (Donchian-style)
- **Instruments/timeframes:** same set; 4H or daily.
- **Entry:** Close beyond N-period high/low, optionally only in the direction of the higher-timeframe trend (S1's regime).
- **Exit:** opposite band or ATR trailing stop. **Regime filter:** recent range compression (Bollinger-bandwidth percentile low) preceding expansion.
- **Parameters:** N = 10–55; k = 1.5–3; compression percentile 10–40.
- **Failure mode:** false breaks in chop. **Validation focus:** incremental value over S1 (correlation of trade sets); session-aware slippage (thin-hour breaks).

### S3 — Mean reversion on extremes (range regime only)
- **Instruments/timeframes:** BTC/ETH 4H; gold 4H/daily.
- **Entry:** Fade z-score beyond ±(1.5–2.5) or close outside Bollinger bands, **only** when higher-timeframe ADX is low / volatility percentile in lower range.
- **Exit:** mid-band/mean target or 0.5–1.5 ATR target; hard ATR stop; time stop (max bars in trade).
- **Sizing:** smaller than S1/S2 (half risk) — this family's tail is adverse.
- **Parameters:** lookback 20–100 bars; entry z 1.5–2.5; target 0.5–1.5 ATR; stop 1–2 ATR; time stop 6–24 bars.
- **Failure mode:** strong trends. **Validation focus:** performance net of the higher turnover costs; worst-trade distribution (the family's true risk).

### S4 — Gold event-aware trend + crypto funding guard (overlay strategy)
- **Gold leg:** S1 trend logic on MCX gold with an **event guard**: no new entries (and optionally reduced size) in defined windows around US CPI/NFP/FOMC releases; exits remain active. Hypothesis: scheduled-volatility windows degrade breakout/trend fill quality more than they add signal. **Parameters:** guard window 30–120 min pre/post release; size scalar 0–0.5 inside window. **Kill criterion specific:** guard must improve out-of-sample risk-adjusted return vs S1-without-guard, else drop the guard (complexity must pay rent).
- **Crypto leg (funding guard):** S1/S2 entries are blocked or size-reduced when the prevailing funding rate is extreme against the position direction (e.g. long entry while funding > +0.05%/interval) **[estimate threshold — sweep 0.03–0.10%]**; funding-extreme exits reviewed at each settlement. Hypothesis: crowded positioning (extreme funding) predicts poorer continuation returns net of funding drag. **Kill criterion specific:** same incremental-value test vs unguarded S1/S2.

### Regime-filter design (shared)
Compute a daily/4H regime score from ADX level + volatility percentile + higher-timeframe slope. States: **Trend/Expansion** → S1, S2, S4 active; **Range** → S3 active; **Neutral** → nothing trades. Risk budgets rebalance by regime, never by recent-PnL chasing. Validate the filter itself walk-forward; always report with/without-filter results side by side.

### Backtest cost assumptions (starting point — re-derive per venue)
| Leg | Fees (round-trip) | Slippage | Funding/other |
|---|---|---|---|
| Crypto perps (taker) | ~0.10% | 2–5 bps, vol-scaled | Historical funding series, never zero |
| Crypto perps (maker-mix) | 0.04–0.06% + fill-probability model | 2–5 bps | Same |
| MCX gold futures | Per India pack (brokerage + charges) | Spread + event widening | Roll cost at monthly expiry |

## 7. Sourcing, corrections and open gaps

**What Grok delivered:** A structurally complete six-section answer with no invented win-rates or return claims — that discipline held. Six inline URLs, all specific documents (3 SSRN abstracts, 2 ScienceDirect papers, 1 Binance FAQ), none fabricated on its face. A 125-entry source panel (Appendix).

**Corrections and completions by buildbold (5 Dec 2026):**
1. **Defective citation repaired:** Grok's "arXiv:1404.3..." is Lempérière et al. (2014), arXiv:1404.3274 **[verified]** — and its key nuance (long trends stable, short trends withered) now sits in §1.1 where it directly disciplines our 4H expectations.
2. **Evidence details added:** Moskowitz et al.'s sample (58 futures, 1965–2009), gross-of-costs Sharpe, 40% vol-target convention and crisis-reversal failure mode were absent from Grok's summary; verified and added.
3. **Funding mechanics verified against Binance's own documentation** (formula, 0.03%/day interest, 8h default + dynamic intervals, peer-to-peer nature) plus a dated real-world magnitude (BTC +0.6291%/30d to 14 Nov 2026) replacing Grok's unsourced "≈10% annualised".
4. **Gold central-bank claim grounded:** Grok named the World Gold Council without data; Q3 2026 figures (321t quarter, 675t YTD, ~63% unreported, ETF +211t, $4,262/oz average) verified and added with URLs.
5. **COMEX hours verified** from CME's official contract specs (Sun 18:00 ET – Fri 17:00 ET, 60-min daily break).
6. **Overfitting tooling added:** Grok described walk-forward discipline qualitatively; the Deflated Sharpe Ratio and Probability of Backtest Overfitting (Bailey & López de Prado) are now the project's formal gates (§5), with a trial-count logging rule.
7. **Risk conventions quantified:** Grok left circuit-breakers as placeholders (−x%/−y%) and gave no per-trade risk figures; §5 now carries concrete starting conventions labelled [decision].
8. **Cost figures reconciled:** Grok's §5 (~0.10% taker round-trip) and §6 (0.04–0.06%) differed without explanation; §5/§6 now distinguish taker vs maker-mix execution and require fill-probability modelling for maker assumptions.
9. **ICT/SMC verdict calibrated to its evidence:** Grok's "mixed-to-negative" rested on blog-level tests; §4 states the evidence level honestly (no peer-reviewed validation) while keeping the five-test admission gate.
10. **Scope flags:** Grok's mean-reversion citation is an energy-futures study (transfer to crypto unproven); correlation/volatility/spread magnitudes remain **[estimate]** until measured on our downloaded data in the backtest phase.
11. **Fourth strategy added (S4):** Grok delivered three strategies (the required minimum); S4 adds the gold event-guard and crypto funding-guard overlays, each with its own incremental-value kill criterion.
12. **Source-panel quality:** Grok's 125 sources include duplicates, two "google.com/url" placeholders, a raw GitHub README and many low-authority SEO blogs. The panel is preserved in the Appendix as an evidence trail, but only the references verified above are load-bearing in this pack.

**Open gaps for the build phase:** (a) measure BTC/ETH correlation, volatility percentiles and session slippage on downloaded data before locking cost models; (b) obtain historical funding series for the chosen Indian venue (or model from global series with a documented adjustment); (c) MCX gold history quality via broker API (continuous-contract construction, roll gaps); (d) ICT/SMC proxies stay out of v1 unless a concept passes the §4 gate in a dedicated test.

## Appendix — Grok source panel (125 sources, as displayed)

1. Time Series Momentum by Tobias J. Moskowitz, Yao Hua Ooi, Lasse Heje Pedersen :: SSRN — papers.ssrn.com
2. Time Series Momentum | Trend Following Library — trendfollowing.com
3. (PDF) Time series momentum — researchgate.net
4. google.com/url — google.com
5. EconPapers: Time series momentum — econpapers.repec.org
6. Time Series Momentum - CBS Research Portal — research.cbs.dk
7. google.com/url — google.com
8. Moskowitz, Ooi & Pedersen (2012): Time Series Momentum | Foxholm Financial — foxholm.com
9. scispace.com/pdf/time-series-momentum-in-nearly-100-years-of-stock-returns-3170r26uxs.pdf — scispace.com
10. Momentum de séries temporelles : règle et études — andlil.com
11. Managed Futures Research Library | TurtleTrader® — turtletrader.com
12. The Science and Practice of Trend-Following Systems — arxiv.org
13. What Is a CTA? Managed Futures Tested on 2008 and 2022 — yxinsights.com
14. Re-evaluating Short-and Long-Term Trend Factors in CTA Replication: A Bayesian Graphical Approach — papers.ssrn.com
15. Managed Futures, CTAs and Trend Following · Trading & Options industry study | The Equation Series — equationseries.com
16. Momentum Strategies in Futures Markets and Trend-following Funds by Nick Baltas, Robert Kosowski :: SSRN — papers.ssrn.com
17. Two centuries of trend following — arxiv.org
18. A Tale of Two CTAs: Short-Term vs. Trend-Following — lpl.com
19. The Performance Persistence, Flow and Survival of Systematic and Discretionary Commodity Trading Advisors — doi.org
20. Full article: Predictive modeling and statistical inference for Commodity Trading Advisors — tandfonline.com
21. Perpetual Futures Funding Rates: Formula and Examples — bypanther.pro
22. Binance Funding Rate & History: BTC -0.0019%, ETH -0.0005% | FundJu — fundju.com
23. docs.perpl.xyz/exchange/funding.md — docs.perpl.xyz
24. Crypto funding rates explained, with one year of data — edgoro.com
25. Important Updates on Funding Rate Formula and Mark Price Calculation of Futures Contracts (2025-09-1...) — binance.com
26. Bybit vs Binance vs OKX for Trading Bots (2026) | Bitsgap blog — bitsgap.com
27. Bybit vs Binance: Global Fees, Futures and Reserve Checks — cryptoslate.com
28. Crypto Exchange API Comparison 2026: Binance vs Coinbase vs Kraken vs Bybit for Trading Bots — botversusbot.com
29. Binance vs Bybit vs OKX 2026 — Fees, Liquidity & API Compared — EdgeLedger — edge-ledger.io
30. Binance vs Bybit (2026): Futures Fees, Liquidity & Safety — coinperps.com
31. What Drives the Gold Price? Four Forces Tested Since 2016 — yxinsights.com
32. Gold vs Real Yields and the Dollar: Correlation Tracker — xauusdglobal.com
33. What Moves Gold Price? 5 Drivers Explained for 2026 | FXNX — fxnx.com
34. What's Driving the Gold Rally? - by Seth Neumuller — mildlyefficient.com
35. Entrenched premium leaves gold primed to climb despite surge in US bond yields | Reuters — reuters.com
36. uabonline.org/wp-content/uploads/2026/10/Gold-Beyond-the-Safe-Haven-What-Has-Really-Driven-Its-Price — uabonline.org
37. Why can gold prices rise despite higher real yields? | Swissquote — swissquote.com
38. What moves gold—and why the driver changes | TradersView — tradersview.deriv.com
39. iif.com/LinkClick.aspx — iif.com
40. Does ICT trading work? Tested 2017-2025 | Tickfloor — tickfloor.com
41. ICT and SMC Concepts Systematically Tested: Every Result (2026) — puravidaedge.com
42. Backtesting Smart Money Concepts: Order Blocks, FVGs and Liquidity | Raw Edge — rawedge.io
43. ICT vs Smart Money: Do They Really Work? 87,563 Backtested Trades Say No! | by Sepehr Parsa | Nov, 2... — sepehrparsa.medium.com
44. ICT and Smart Money Concepts, tested · Research · Immy Yousafzai — imyousafzai.com
45. ICT smart money concepts tested: the 2026 SSRN FX study — setupbook.io
46. ICT Trading: Smart Money Concepts Explained and Tested — patternswizard.com
47. Backtesting Smart Money Concepts: Catch the Lookahead Trap | Backtestify — backtestify.com
48. Smart Money Concepts (SMC): ICT vs SMC and 5 Core Terms — xsrtrade.com
49. ICT Backtesting: Smart Money Concepts vs a Coin Flip · StatOasis — statoasis.com
50. Trading on mean-reversion in energy futures markets - ScienceDirect — sciencedirect.com
51. Long-run reversal in commodity returns: Insights from seven centuries of evidence - ScienceDirect — sciencedirect.com
52. Momentum and mean-reversion in commodity spot and futures markets - ScienceDirect — sciencedirect.com
53. A mean reverting affine GARCH model for commodities - ScienceDirect — sciencedirect.com
54. Long-run reversal in commodity returns: Insights from seven centuries of evidence - ScienceDirect — sciencedirect.com
55. Monte Carlo Analysis of Mean Reversion in Commodity Futures Prices - Irwin - 1996 - American Journal... — hdl.handle.net
56. Momentum strategies in commodity futures markets - ScienceDirect — sciencedirect.com
57. Do momentum and reversal strategies work in commodity futures? A comprehensive study - ScienceDirect — sciencedirect.com
58. Bitcoin's first ETF-era halving: Volatility and crypto factor exposure - ScienceDirect — sciencedirect.com
59. Regime-switching in bitcoin volatility under global uncertainty: Markov-switching GARCH and hidden M... — sciencedirect.com
60. High frequency volatility co-movements in cryptocurrency markets - ScienceDirect — sciencedirect.com
61. mdpi.com/1911-8074/19/11/845/pdf — mdpi.com
62. From Noise to Macro Fear: The Emergence of Predictability in Bitcoin Volatility by Bernadett Aradi,... — papers.ssrn.com
63. London Session Trading: Times and Data on Bitcoin — depthsonar.com
64. Crypto Trading Sessions: Asia, London and New York | SIMMENT — simment.ai
65. Best Trading Hours for Crypto: Asia, London and New York Compared | Gate Learn — gate.com
66. London–New York Overlap: Times and Logic | LiquidityScan — liquidityscan.io
67. Asian Range in Crypto: Does It Still Matter? | BiasNex — biasnex.com
68. raw.githubusercontent.com/Sai310421/xauusd-data/main/README.md — raw.githubusercontent.com
69. xaus.com/llms.txt — xaus.com
70. XAUUSD Historical Data API - Gold OHLC | Algo Special — algospecial.com
71. Free Forex & Gold News API for Python, MT5 & Claude MCP (Zero Key for EUR/USD) - DEV Community — dev.to
72. XAUUSD strategies, robots and price history | Algo Trading Space — algotradingspace.com
73. GitHub - Touhid-HZ/xauusd-tick-data-2025: Tick-by-tick XAUUSD (spot Gold/USD) dataset for 2025 — github.com
74. Free OHLC Preview & Data Quality API | Algo Special — algospecial.com
75. GitHub - getdata-finance/xauusd-5m-ohlcv-metals-historical-data: Ultra high-quality 5-minute OHLCV h... — github.com
76. GoldAPI.io | Real-Time Gold & Silver JSON REST API · GitHub — github.com
77. Data API · free gold JSON endpoints · Gold Data Reading · XAU Daily — xaudaily.com
78. Cookbook: From Backtest to Walk-Forward - QuanterLab — quanterlab.com
79. Walk-Forward Backtesting for Quant Portfolios: An Honest Research Playbook — portfolioai.com
80. What is Walk-Forward Validation? (Quant Backtesting Concept Explained) | TradeOdds — tradeodds.io
81. Backtesting Trading Strategies — Overfitting, Walk-Forward Analysis & Survivorship Bias | QuantNeuralEdge — quantneuraledge.com
82. Robust Backtesting Guide - Walk-Forward Validation, Transaction Costs, Out-of-Sample Testing - QuantConnect — quantconnect.com
83. A Century of Evidence on Trend-Following Investing by Brian Hurst, Yao Hua Ooi, Lasse Heje Pedersen :: SSRN — papers.ssrn.com
84. Two centuries of trend following | alphaXiv — alphaxiv.org
85. A Century of Evidence on Trend-Following Investing | Trend Following Library — trendfollowing.com
86. Get Funding Rate History | Binance Open Platform — developers.binance.com
87. Important Updates on Funding Rate Formula and Mark Price Calculation of Futures Contracts (2025-09-1...) — binance.com
88. Important Update on the Funding Rate Calculation Formula and Mark Price for Binance Contracts (2025-...) — binance.com
89. Get Funding Info | Binance Open Platform — developers.binance.com
90. Introduction to Binance Futures Funding Rates | Binance — binance.com
91. Cập nhật quan trọng về công thức tính Funding Rate và cách tính Giá đánh dấu của Hợp đồng Tương lai... — binance.com
92. Binance to Adjust Funding Rate Settlement Frequency for Perpetual Contracts | Binance News — binance.com
93. How to Use the Funding Rate Arbitrage on Binance Futures? | Binance — binance.com
94. What Are Funding Rates in Crypto Markets? | Binance Academy — binance.com
95. Giới thiệu về Funding Rate trên Binance Futures | Binance — binance.com
96. Gold Trading Sessions Explained: Asia, London, NY (Data) — Delta Terminal — deltaterminal.io
97. Gold Trading Sessions & Hours: Asia, London, New York Open — akorderflow.com
98. London vs New York Session for Gold Trading (XAUUSD) — xauusdglobal.com
99. Gold Trading Hours in New York Time (ET) | Kerwin's Trading Floor — kerwinstradingfloor.com
100. Where gold sets its daily high: 339 sessions, split by session for COMEX:GC1! by kh_badrr — TradingView — tradingview.com
101. Gold (XAU/USD) Trading Sessions: When Gold Moves and How to Plan Around It | ChartEdge AI — chartedge.app
102. COMEX Gold Hours — Sun 18:00 to Fri 17:00 ET | FxOpenHours — fxopenhours.com
103. Best time to trade gold: live session clock and the hours that matter | Markets Unpacked — marketsunpacked.com
104. New York Session Gold Trading: US Data, Overlap and Afternoon — xauusdglobal.com
105. Gold futures trading hours, sessions and the busiest times of day · SweepFlow — sweepflow.si
106. Crypto Correlation Matrix — CryptoKeyhole — cryptokeyhole.com
107. Is Crypto a Diversifier? A Correlation Matrix for Bitcoin, Ethereum, Gold and Stocks - BitBank Blog — bitbank.nz
108. Bitcoin vs Ethereum: 30d Correlation | Sharpe Terminal — sharpe.ai
109. Bitcoin vs Ethereum: BTC vs ETH Open Interest & Funding — swolecharts.com
110. Crypto & Stock Correlation Matrix: 30/90 Days | BRVX — brvx.com
111. Bitcoin vs Gold: Returns, Risk and Crashes Since 2011 — investwealth.com
112. Bitcoin's correlation with gold reaches a record 0.56, Galaxy Research says — cropty.io
113. Bitcoin and Ethereum together: how much it diversifies — caiomarchesani.com
114. Bitcoin-Gold Correlation: Gold +67%, BTC +400%, Then a Split — financefeeds.com
115. Crypto Correlation Matrix: Live BTC/ETH/SOL Correlations — sharpe.ai
116. Donchian Channel Strategy: Rules and 6-Year Backtest — profitprismx.com
117. Donchian Channel: How It Works, 900 Backtests, 15 Markets · StatOasis — statoasis.com
118. Donchian Channel Indicator: 20-Day Rules and Backtests – QuantifiedStrategies.com — quantifiedstrategies.com
119. Donchian Channel Breakout on Gold and Oil: 10-Year Test — wickcheck.com
120. Donchian Channel Strategy: Rules and a 9-Year BTC Backtest — altrady.com
121. Do Donchian Channels Work? 179-Stock, 8-Year Backtest — GU Analyser — guanalyser.com
122. Donchian Channel Breakout (20) Backtest: Does It Work? | BacktestingMax — backtestingmax.com
123. Moving Average Crossover Strategy: EUR/USD Backtest — be4tradingforex.com
124. Donchian channel explained, breakouts tested on 5 years of NIFTY — tradetron.tech
125. BTC Donchian Channel Strategy 12 Hour Backtest Results • CoinQuant — coinquant.ai
