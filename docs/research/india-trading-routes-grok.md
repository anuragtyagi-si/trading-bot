# Trading Bot — India Trading Routes Research Pack

**Sources:** Grok (Model: Expert — confirmed active), signed in as anuragtyagi.business@gmail.com (MiniNinja #anu.ty), research pass 5 Dec 2026 13:25 IST. Grok chat: "India Crypto-Gold Algo Trading Routes" — https://grok.com/c/d17149f1-33c8-4a24-83fe-06359d0f3c71?rid=ec02bc7a-83d5-4834-8ee3-c0194b03abfd
**Verification:** buildbold independently verified the load-bearing facts on 5 Dec 2026 against primary/official pages (CoinDCX fee page read live, CoinSwitch PRO API docs read live, SEBI circular details, Zerodha Kite Connect FAQ, MCX contract specifications, WazirX restructuring record, Delta Exchange India registration/fees, Income-tax VDA/TDS provisions, RBI FEMA position). Labels: **[verified]** = checked against primary source · **[Grok]** = Grok-reported, not independently confirmed · **[decision]** = our build choice.
**Scope:** Anurag is an Indian resident and does not want Binance or other foreign exchanges. This pack covers India-compliant routes only. One clarification that matters: **FIU-IND registration is the registration that makes a crypto exchange legal to operate in India** (anti-money-laundering reporting under PMLA since March 2023) — it is not a licence, approval, or safety guarantee, and India has no crypto-exchange licensing regime. The clean domestic route is therefore FIU-registered Indian exchanges + SEBI-regulated brokers/exchanges. (Binance itself registered with FIU-IND in Aug 2024 after a ₹18.82 crore penalty — it is excluded here per Anurag's instruction, not legality.)
**Companion pack:** strategy logic, risk framework and backtesting discipline live in `strategy-research-grok.md`. This pack decides **where** the bot trades and **how money legally moves**.

## 1. "Rise Pay" — identification

**Main candidate [verified]: Rise Works, Inc. (riseworks.io)** — a US global payroll/contractor-payments platform (FinCEN MSB-registered; $1.5B+ lifetime payout volume, 190+ countries). Companies fund payroll in USD or stablecoins (USDC/USDT); workers withdraw in 90+ local currencies (including INR to an Indian bank account) or crypto. Pricing from USD 49/contractor/month (Oct 2026 materials: https://www.riseworks.io/blog/introducing-rise-pay). It is also widely used by **prop firms to pay performance fees to funded traders** [Grok, consistent with panel sources] — the most likely reason the name circulates in trading circles.

**What it is NOT:** Not an Indian payment gateway, not a UPI/IMPS product, not a crypto exchange or broker, holds no trading accounts, and provides no INR rails for funding an Indian crypto exchange. It plays **no legitimate role in funding this bot**. Its only adjacent use for Anurag would be receiving foreign freelance/prop income in stablecoins — and even then, converting to INR still requires an FIU-registered exchange with full VDA tax compliance (§5). Rise payouts landing in an Indian bank account are remittance income (generally business/freelance income when they are prop-firm performance fees, not VDA transfer income) — general information only, confirm treatment with a CA if ever used [Grok; not independently tax-verified].

**Second candidate:** risepay.tech — an Indian fintech for AEPS/bill payments/micro-ATMs for rural retailers [Grok]. Unrelated to trading. No Indian trading-specific product named "Rise Pay" was found.

## 2. FIU-registered Indian crypto exchanges for bot trading

FIU-IND registration (PMLA reporting-entity regime, March 2023 notification) obliges KYC/AML, record-keeping and suspicious-transaction reporting. It does **not** certify custody safety or solvency. Counts vary by source/date (47 VDA SPs in the MoF Lok Sabha list, Dec 2024 [verified]; "54" by Mar 2026 per Grok's blog sources [Grok]) — verify any platform's current status before depositing.

### CoinDCX (Neblio Technologies Pvt Ltd) — FIU-registered [verified]
- **API:** Public REST + Socket.IO WebSocket (https://docs.coindcx.com/); spot (INR + crypto pairs), margin, futures; market/limit/stop-limit/take-profit orders; **IP binding on API keys is mandatory** (CoinDCX algo guide: https://coindcx.com/blog/crypto-bot-trading/generate-api-key-for-algo-trading). No official public testnet documented [Grok].
- **Fees [verified live 5 Dec 2026, https://coindcx.com/fees]:** Spot INR Regular 1: **0.50%** maker & taker (tiers down to 0.03% at VIP 7); Spot C2C 0.17%; Futures USDT-M 0.02%/0.05%; Futures INR-M 0.02%/0.05%; +18% GST on fees. Note: USDT-quoted books mirror offshore venue liquidity (DefiLlama) — INR pairs are the domestic book.
- **INR rails:** UPI/IMPS/NEFT/RTGS deposits; withdrawals to linked verified bank account. 1% TDS deducted on sells/swaps; GST on fees.
- **Liquidity:** Among the better domestic BTC/ETH INR books, still materially thinner than global venues.
- **Risk note:** ED searched premises linked to CoinDCX's and Delta's operators on 4–5 Nov 2026 under FEMA (allegations re tokenized foreign shares; no charge or final finding as of late Nov 2026 reporting) [verified reporting — allegations only].

### CoinSwitch PRO (Bitcipher Labs LLP / Nextgendev Solutions) — FIU-registered [Grok; API verified]
- **API [verified live 5 Dec 2026, https://api-trading.coinswitch.co/get-started/introduction]:** CoinSwitch PRO API Trading — REST + WebSocket, four surfaces (**Spot, Futures, HFT, Options**), perpetual-futures position management, low-latency HFT endpoints; signature-header auth. Purpose-built for algo traders/bots.
- **Fees/liquidity:** Competitive tiers reported [Grok]; fee schedule not independently verified — confirm on the PRO fee page before building. USDT-margined perps available [Grok].

### Delta Exchange India (Excelium Technologies Pvt Ltd) — FIU-registered, REID VA00041101 [verified]
- **Focus:** INR-settled derivatives — perpetual futures (BTC/ETH + 50+ alts), options; spot added Apr 2026 [Grok]. Everything settles in INR; no crypto custody needed for the derivatives leg.
- **API:** Official REST (api.india.delta.exchange) + WebSocket; **demo/testnet account available** [verified]; bracket orders.
- **Fees [verified]:** Futures 0.02% maker / 0.05% taker + 18% GST; options ~0.03% capped at 3.5% of premium; spot buy free / sell 0.1%. INR deposits/withdrawals free via UPI/IMPS/NEFT/RTGS.
- **Tax caution (important):** Delta markets INR-settled F&O as outside the 1% TDS / 30% VDA regime. That is the platform/industry position (derivatives P&L as business income); it is **not** a settled CBDT clarification for crypto derivatives. Treat the tax treatment as **unsettled — confirm with a CA before relying on it** (§5).
- **Risk note:** ED FEMA searches Nov 2026 (see CoinDCX note; allegations, no finding).

### WazirX (Zanmai Labs Pvt Ltd) — FIU-registered; post-hack caution [verified timeline]
- 18 Jul 2024: ~$235M multisig hack (Lazarus-attributed); trading suspended ~15 months. Singapore Scheme of Arrangement sanctioned 13 Oct 2025; **relaunched 24 Oct 2025**; ~85% of approved claim value distributed; Recovery Tokens for the residual allocated 9 Jan 2026 (non-tradable; buybacks only if recoveries hit thresholds — none announced as of Oct 2026); BitGo custody; WazirX ZERO ₹99/month subscription; INR-settled perpetuals from May 2026 (0.02%/0.04%). Sources: https://en.wikipedia.org/wiki/WazirX · https://coinweb.com/comparison/exchanges/wazirx/
- **Verdict for the bot:** operational again, but residual recovery mechanics + thinner books + interruption history make it **not the first choice** for a production bot. Revisit only with eyes open.

### ZebPay, Giottus, BuyUcoin — FIU-registered [Grok; thinner verification]
- **ZebPay** (Awlencan Innovations): REST APIs for spot + futures (docs: https://apidocs.zebpay.com/); IP whitelisting in key generation [Grok]. Liquidity adequate for BTC/ETH, generally secondary.
- **Giottus** (Giottus Technologies): REST API (https://api.giottus.com/docs/) — spot MARKET/LIMIT/STOP orders, open orders, trade history [Grok]. Modest liquidity; lower-volume bots.
- **BuyUcoin** (IBLOCK Technologies): REST + WebSocket, IP whitelisting [Grok]. Smaller liquidity profile.
- Fee schedules, INR limits and testnet availability for these three were **not verified** — confirm on official pages before any build decision. None displaces CoinDCX/CoinSwitch/Delta for this bot's needs.

**Cross-cutting:** Domestic BTC/ETH INR spot liquidity is materially thinner than global books — wider spreads, more slippage, lower depth. The strategy pack's cost model must use **Indian-venue measurements**, not global-perp assumptions. Derivatives (Delta INR perps especially) are the most usable systematic-trading surface in India today.

## 3. How INR legally moves in and out

**Exchange rails (the bot's only funding route) [verified pattern]:** Deposit from your **own KYC-matched bank account** via UPI/IMPS/NEFT/RTGS. Name-match is enforced — third-party or mismatched transfers are rejected or frozen. UPI/IMPS typically near-instant to ~30 min; NEFT/RTGS within an hour or next business morning. Withdrawals only to the registered verified bank account; cooling-off periods after bank/2FA changes are common; large amounts may trigger manual review. Fees usually free/nominal.

**P2P (legal but hazardous):** Fully inside the 1% TDS regime (§5). On a pure P2P trade the **buyer** deducts 1%, deposits via **Form 26QE** (challan-cum-statement; no TAN needed for specified persons) within 30 days of month-end, and issues **Form 16E** to the seller [verified]. Thresholds: ₹50,000/year aggregate for specified persons (individuals/HUFs without large business), ₹10,000 otherwise. The bigger practical risk: **bank-account freezes** when a counterparty's funds are later flagged (mule accounts, proceeds of crime) — a well-documented Indian P2P hazard. For a bot funded once and trading on-exchange, P2P has no role; avoid it.

**Stablecoin routes:** Buying USDT/USDC on an FIU exchange is a VDA transfer (30% on gains, 1% TDS). Moving stablecoins offshore raises FEMA/reporting questions and defeats the India-only design. Not used.

**Practices to avoid (with the specific risk):**
- **Unregistered foreign exchanges** — PMLA/FIU non-compliance, URL-blocking history, no Indian recourse if funds freeze.
- **Third-party bank accounts / cash P2P** — name-mismatch rejection, money-laundering suspicion, bank freezes.
- **Informal OTC / Telegram groups** — no TDS trail, fraud and freeze risk.
- **Offshore XAUUSD/forex margin (§4)** — FEMA contravention, penal action.

## 4. Gold routes in India

### MCX gold futures [verified specs]
- **Gold Mini (GOLDM):** 100 g lot, quoted per 10 g, tick ₹1/10 g (₹10 per tick per lot), 995 purity, expiry 5th of contract month, initial margin minimum 6% (SPAN, whichever higher) + 1% extreme-loss margin — practically ~₹1.4 lakh per lot at Dec 2026 prices (~₹1.48L/10 g). Standard GOLD: 1 kg lot (₹100/tick). Smaller contracts exist (Gold Ten 10 g, Guinea 8 g, Petal 1 g — 999 purity, month-end expiry) but liquidity is thinner. Specs: https://www.mcxindia.com/docs/default-source/products/contract-specification/gold-mini/gold-mini-november-2025-contract-onwards8980504857fb64e3bdfdff00007acb35.pdf?sfvrsn=297b349e_0
- **Hours:** Mon–Fri 09:00–23:30 IST (23:55 during US winter). Near-month liquidity is high. Contracts are delivery-settled at expiry — retail brokers square off before the tender period; the bot must roll or exit before broker cut-offs.
- **Sizing reality:** One Gold Mini lot ≈ ₹14.8 lakh notional. At 0.5% risk per trade with a ~1.5×ATR stop, a pilot account needs roughly ₹3–5 lakh allocated to the gold leg to trade one lot without oversizing — or use Gold Ten/ETFs for smaller capital (liquidity/impact trade-offs). Exact sizing is a backtest-phase computation, flagged here so pilot-capital decisions are honest.

### Broker APIs — Zerodha Kite Connect [verified]
- **Plans:** Personal **free** (orders, GTT, margins, positions — no market data); Connect **₹500/month per API key** (live WebSocket data + historical candles). Source: https://support.zerodha.com/category/trading-and-markets/general-kite/kite-api/articles/kite-connect-api-faqs
- **Limits:** 10 orders/sec, 400/min, 5,000/day per API key; 25 modifications per order; daily login token (re-login each morning). Brokerage: ₹20/order futures (0.03% or ₹20, whichever lower). Supports MCX.
- **Static IP:** Mandatory for API order placement since 1 Apr 2026 (both plans); up to 2 IPs (primary + secondary), one change per week. A small Mumbai cloud VPS (~$5/month) is the standard compliance route — and the bot needs a 24/7 host anyway.
- Upstox/Groww offer APIs too [Grok — not independently evaluated]; Kite Connect is the default choice for MCX depth, documentation and community tooling. No official sandbox — paper-trade via the bot's own simulator against live data.

### Gold ETFs
Nippon India Gold BeES, ICICI Prudential Gold ETF etc. trade on NSE/BSE via the same broker APIs; physically backed, no expiry/roll, no leverage. Suitable for a slower directional gold leg or small capital; impact cost and equity-style charges apply. Futures remain the primary gold vehicle for a swing bot (two-directional, capital-efficient); ETFs are the fallback for long-only/small-size variants.

### SEBI retail algo framework — what the bot may and may not do [verified]
Circular SEBI/HO/MIRSD/MIRSD-PoD/P/CIR/2025/0000013 (4 Feb 2025); NSE implementation standards 5 May 2025; **applies to all stock brokers from 1 Apr 2026** (https://www.sebi.gov.in/sebi_data/attachdocs/feb-2025/1738665456458.pdf).
- **Broker is principal** for every algo order through its API; brokers handle complaints and enforce risk checks/kill switches.
- **Every algo order carries an exchange-issued algo ID.** A self-built algo sending **≤10 orders/second per exchange needs no registration** (generic algo ID); above that, register the algo with each exchange through the broker. Our 4H/1D swing bot is orders of magnitude below the threshold.
- **API access:** unique API keys, **static IP** whitelisted with the broker, OAuth/2FA. Daily session logout.
- **Algo providers** offering strategies to others must be exchange-empanelled (black-box providers also need SEBI research-analyst registration). Irrelevant while the bot trades only Anurag's own account — becomes relevant if the bot is ever sold/shared.
- **MCX applicability:** MCX commodity derivatives are SEBI-regulated and the framework's exchange-standards model extends to commodity exchanges; Zerodha enforces the same static-IP/OPS controls for MCX orders. Confirm MCX's current implementation circular at build time [flagged].
- **May:** run own Python bot via Kite Connect from a whitelisted static IP, ≤10 OPS, own account. **May not:** order flow from dynamic/unregistered IPs, unregistered >10 OPS algos, selling signals/algos to others without empanelment.

### Offshore XAUUSD — prohibited [verified]
Retail offshore forex/CFD/margin trading breaches FEMA: residents may transact forex only with authorised persons on RBI-authorised platforms or recognised exchanges (NSE/BSE/MSE currency derivatives in permitted pairs); **LRS cannot fund overseas margin**; the RBI Alert List names 95 unauthorised platforms (updated 19 Nov 2025; absence from the list ≠ authorisation); FEMA penalties can reach **3× the amount involved**. Sources: RBI press releases 3 Feb 2022 & 7 Sep 2022, RBI forex FAQs (28 Aug 2024) — summarised at https://www.xauusdglobal.com/blog/is-forex-trading-legal-in-india/ and https://coindcx.com/blog/cryptocurrency/is-forex-trading-legal-in-india. **Conclusion: no offshore XAUUSD brokers, no prop-firm funded accounts trading offshore CFDs with Anurag's money at risk, no exceptions.** Gold exposure comes from MCX/ETFs only.

## 5. Tax compliance workflow

**The regime [verified]:**
- **30% flat tax** on gains from VDA transfers (Section 115BBH, Income-tax Act 1961) + surcharge + 4% cess. **Only cost of acquisition is deductible** — fees, gas, slippage, software are not. **No loss set-off** (a VDA loss cannot offset another VDA gain or any other income) and **no carry-forward**. This no-set-off rule is the single harshest feature for a bot: a year of small wins and one big loss can still produce a large tax bill. Position sizing and drawdown control are tax controls too.
- **1% TDS** (Section 194S) on transfer consideration above thresholds (₹50,000 specified persons / ₹10,000 others). On FIU exchanges the exchange deducts and deposits it against your PAN (visible in Form 26AS/AIS) — mechanical. P2P: buyer deducts via Form 26QE + issues Form 16E. TDS is an advance credit, adjusted/refunded at filing.
- **Schedule VDA** in ITR-2/ITR-3: report **each transfer** (date of acquisition, date of transfer, cost, consideration) — per-transfer detail, not casual aggregation.
- **Advance tax:** payable when net liability ≥ ₹10,000; cumulative instalments **15% by 15 Jun, 45% by 15 Sep, 75% by 15 Dec, 100% by 15 Mar** [verified — Income Tax Department]. The bot's reporting should estimate running VDA tax liability so instalments are never a surprise.
- **Income-tax Act 2025 (from 1 Apr 2026):** substance unchanged; provisions renumbered (30% tax → Section 194; 1% TDS → Section 393(1); certificates → Form 132; new Section 509 exchange reporting) [Grok + secondary sources — **verify every section/form number on incometax.gov.in before filing**; the bot's records must be Act-agnostic].
- **Derivatives caution:** Whether INR-settled crypto F&O P&L (Delta/CoinDCX futures) is VDA-transfer income (30%/no set-off) or business income (slab rates, loss set-off, audit implications) is **not settled by a clear CBDT clarification**. Platforms market the business-income view. **Decision required before live derivatives trading: written CA opinion.** MCX commodity futures P&L is standard non-speculative business income (normal set-off/carry-forward rules, audit thresholds apply) — the gold leg is tax-cleaner than the crypto leg.
- **GST note:** 18% GST applies on exchange/broker fees (input cost, not deductible from VDA gains). Anurag's GST registration does not change VDA income-tax treatment; trading is not a GST supply by him as an investor — confirm with CA if trading ever becomes a business activity at scale.

**Records the bot must produce per trade (non-negotiable spec):**
| Field | Why |
|---|---|
| Trade ID + order IDs (exchange/broker) | Reconciliation with exchange statements |
| Timestamps: acquisition + transfer (IST + UTC) | Schedule VDA dates; holding analysis |
| Asset/contract identifier (pair, expiry for futures) | Schedule VDA asset column |
| Quantity + price | Cost/consideration computation |
| Cost of acquisition (INR, incl. allocation method) | Only deductible item — must be exact |
| Consideration received (INR) | Taxable gain = consideration − cost |
| Fees + GST paid (INR) | Cost analysis; business-income legs |
| TDS deducted (INR) + deductor | 26AS/AIS reconciliation |
| Funding paid/received (perps) | True P&L; business-income computation |
| Venue + account reference | Audit trail |
Export: CSV per financial year, exchange-statement-matched monthly; retain ≥8 years. If the bot cannot produce this table for every trade, it does not trade live.

## 6. Recommendation — the cleanest legal stack

**Crypto leg:**
- **Primary: Delta Exchange India** for INR-settled BTC/ETH perpetuals (two-directional swing strategies, funding modelled, demo account for paper phase, 0.02%/0.05% + GST fees) **+ CoinDCX** for INR spot (long-only variants, INR on/off-ramp, 0.50% base spot fee — expensive; use spot sparingly, prefer perps for active strategies). CoinSwitch PRO is the credible alternative/complement (HFT endpoints) if Delta/CoinDCX API limits bite.
- **Funding:** own-bank UPI/IMPS only; withdrawals to the same verified account. API keys trade-only permissions, IP-whitelisted, secrets in env/vault only.
- **Pre-live gate:** CA opinion on derivatives tax treatment (§5). If the opinion says VDA treatment applies to perps, re-run strategy economics under 30%/no-set-off before any live capital.

**Gold leg:**
- **Zerodha Kite Connect (Connect plan ₹500/mo) → MCX Gold Mini** for futures strategies; gold ETFs via the same account for small-capital/long-only variants. Static-IP VPS host; ≤10 OPS by design (swing bot: a few orders/day); daily re-login automated with manual fallback.
- **Capital honesty:** Gold Mini needs ~₹1.4L margin/lot and ₹3–5L allocated capital for sane 0.5% risk sizing. Below that, Gold Ten (10 g) or ETFs, accepting thinner liquidity.

**Infrastructure:** One Mumbai VPS with static IP (bot host + Kite whitelist + exchange IP whitelists), paper mode default, kill switch, daily reconciliation + tax-ledger export (§5 table).

**Costs (monthly, indicative):** Kite Connect ₹500; VPS ~₹400–500; exchange fees per trade (crypto perps ~0.118% round-trip taker incl. GST; MCX brokerage ₹20/order + charges); taxes per §5. No other subscriptions needed.

**Top risks of this stack:** (1) thin domestic liquidity → slippage worse than global backtests assume (mitigate: measure on-venue, limit orders, size caps); (2) exchange operational/regulatory risk — FIU registration is not a safety certificate (ED searches Nov 2026; WazirX precedent) → keep only trading float on-exchange, sweep profits to bank regularly; (3) tax-regime harshness (no loss set-off) → drawdown discipline + advance-tax provisioning; (4) single-broker/single-IP operational fragility → monitored VPS, alerting, manual kill path; (5) regulatory change (VDA rules, algo framework, MCX circulars) → quarterly compliance re-check.

**What to avoid (final list):** Binance/foreign exchanges for funding or trading; unregistered platforms; P2P (freeze risk, TDS burden — no bot benefit); third-party accounts; cash/informal OTC; offshore XAUUSD/forex/prop-firm CFD routes (FEMA); Rise Pay as a funding route (it isn't one); any backtest that treats VDA losses as set-offable.

**Setup checklist (build phase):** 1) CA opinion (derivatives tax + GST posture). 2) KYC accounts: Delta India, CoinDCX, Zerodha (commodity segment enabled). 3) VPS + static IP; whitelist everywhere. 4) API keys (trade-only, no withdrawal permission where the venue allows scoping). 5) Paper trading ≥4–8 weeks on Delta demo + Kite live-data simulator. 6) Tax-ledger export validated against exchange statements before first live rupee.

## 7. Sourcing, corrections and open gaps

**What Grok delivered:** A complete six-section map with the right conclusions (Rise Pay identification incl. the prop-firm angle and the risepay.tech namesake; FIU meaning; SEBI framework; FEMA ban; recommended stack). Citation discipline was weak: almost no inline URLs, zero "unverified" labels, and a 154-source panel padded with SEO blogs, directory listings and irrelevant pages (Gate.io/Bitget SDK pages, Trustpilot, a vidIQ stats page). The panel is preserved in the Appendix as an evidence trail; only the references verified below are load-bearing.

**Verified by buildbold (5 Dec 2026):**
1. **CoinDCX fees** read live from coindcx.com/fees — Grok's 0.50% base spot fee confirmed; full tier table + INR-M futures 0.02%/0.05% added.
2. **CoinSwitch PRO API** read live from official docs — four surfaces (Spot/Futures/HFT/Options) confirmed.
3. **SEBI framework** — circular number/date, 1 Apr 2026 applicability, 10 OPS threshold, static IP + 2FA, broker-as-principal (SEBI PDF + Zerodha/QuantInsti explainers cross-checked).
4. **Kite Connect** — Personal free / Connect ₹500, static-IP rules, 10 OPS/400-per-min/5,000-per-day limits from Zerodha's own FAQ.
5. **MCX Gold Mini specs** — 100 g, tick, margins, hours, expiry from MCX's official contract-spec PDF; margin-in-rupees worked example added.
6. **WazirX timeline** — hack, Singapore scheme (13 Oct 2025), relaunch (24 Oct 2025), ~85% distribution, Recovery Tokens (9 Jan 2026), BitGo custody.
7. **Delta India** — FIU REID VA00041101, fee schedule, demo account, INR rails; **ED searches 4–5 Nov 2026** (CoinDCX + Delta, FEMA allegations re tokenized shares, no charge/finding as of late Nov 2026) — Grok's hedge replaced with the dated, sourced version.
8. **Tax provisions** — 115BBH/194S mechanics, thresholds, 26QE/16E, Schedule VDA per-transfer reporting; **advance-tax instalments** (15/45/75/100% by 15 Jun/Sep/Dec/Mar) added — Grok omitted them.
9. **FEMA/RBI position** — Alert List (95 platforms, 19 Nov 2025), LRS margin ban, 3× penalty exposure, from RBI-citing sources (Grok cited only forex blogs).
10. **Rise Pay** — Rise Works identity, pricing, MSB status, volumes from riseworks.io + comparison sources.

**Corrections/nuances added:** (a) FIU-registration clarification for Anurag's "FIB" concern — FIU-registered Indian exchanges are the legal domestic route; registration ≠ licence/safety. (b) Derivatives tax-treatment uncertainty flagged as a pre-live CA gate — Grok presented the platform position without the unsettled-status warning. (c) Gold Mini capital-sizing reality (₹3–5L for sane risk) made explicit. (d) Schedule VDA corrected to per-transfer reporting (Grok's "aggregated where permitted" was imprecise). (e) 2025-Act renumbering (Sections 194/393(1)/509, Form 132) marked verify-on-official-portal — Grok's sources were blogs.

**Open gaps (build phase):** ZebPay/Giottus/BuyUcoin fee schedules + testnet status unverified (not needed unless the stack changes); Upstox/Groww APIs not evaluated (Kite chosen); MCX's current algo-implementation circular to confirm; per-exchange INR deposit/withdrawal limits to confirm at account opening; Delta funding-rate history availability for backtests.

## Appendix — Grok source panel (154 sources, titles + domains)

1. Rise Pay 2026: Hybrid Fiat and Crypto Payroll for Global Teams | Rise — riseworks.io
2. Prop Firm Payout Methods: Rise, Crypto, Bank Transfer and More — thepropfirmguide.com
3. How to Fund in USDC and Pay Out in INR | Rise — riseworks.io
4. Rise API Documentation - Rise API — docs.riseworks.io
5. Rise payouts for prop firms | Propper — proppertrading.com
6. Payroll & HR Integrations | Rise — riseworks.io
7. Pay Global Contractors Compliantly | Rise — riseworks.io
8. Rise for Prop Firm Payouts: Fees and Setup | PipValley — pipvalley.com
9. Search results: How Can I Get Paid on Rise | Rise Help Center — help.riseworks.io
10. Rise Launches Rise V2: Introducing Employer of Record, Direct Payroll, Daily Payroll, and Rise Earn | Rise — riseworks.io
11. Rise Works Reviews | Read Customer Service Reviews of www.riseworks.io — trustpilot.com
12. Payments - Rise API — docs.riseworks.io
13. Prop Firm Payout Glossary: Rise, Reserves and on-chain Terms — payoutjunction.com
14. Getting paid with Riseworks - PipFarm — pipfarm.com
15. About Rise — Global Payroll Built for the Modern Workforce — riseworks.io
16. Rise Contractor Withdrawal Guide: Everything You Need to Know About Getting Paid | Rise — riseworks.io
17. Rise and Find strategic partnership (X post) — x.com
18. Rise Work Account Setup, INR Payouts & Tax Impact on Crypto & Forex Trader– Complete Guide — youtube.com
19. Risepay - Best API Banking Solutions — risepay.tech
20. Rise Stablecoin Payroll Review 2026 - Pay Global Teams in USDC, USDT, and Fiat — stablecoininsider.org
21. Rise | Introducing Rise Pay — riseworks.io
22. List of FIU-IND Registered Crypto Exchanges in India (2026 Verified List) — buyucoin.com
23. Crypto exchanges in India: licensed, fees, features — cryptocountryguide.com
24. FIU-Registered Crypto Exchanges in India (Oct 2026) — withdrawfirst.com
25. Top 10 FIU-Compliant Crypto exchanges in India 2026 — suncrypto.in
26. 10 Best Crypto Apps in India 2026: Legal & FIU Status — indianhotdeal.com
27. 10 Best FIU Registered Crypto Exchanges in India (2026) — coincodecap.com
28. FIU-IND Registered Crypto Exchange & VASP List 2026 | Block Intelligence — blockintelligence.io
29. How many crypto exchanges are FIU-registered in India? 54 (Mar 2026) | productgrowth.in — productgrowth.in
30. FIU-IND registered crypto exchange list 2026: check a name | Infinilex — infinilex.io
31. Best Crypto Exchanges in India Ranked (2026) — coinperps.com
32. Best Crypto Exchange in India: 10 Tested 2026 | CoinCodeCap — coincodecap.com
33. Top 7 FIU-Registered Crypto Platforms in India for 2027 — ndtvprofit.com
34. Top FIU-Compliant Crypto Exchanges for Indian Users in 2026 — coinedition.com
35. Looking for a Crypto Exchange in India? Check These 10 FIU-Registered Platforms in 2026 | Asianet Newsable — newsable.asianetnews.com
36. List of FIU Registered Crypto Exchanges: 54 एक्सचेंज — cryptohindinews.in
37. One Year Since the WazirX Restart: The Journey Continues - WazirX Blog — wazirx.com
38. WazirX Founder Nischal Shetty on Post-Cyberattack Recovery, AI, and Reclaiming Top Spot - Rediff.com Business — rediff.com
39. WazirX Hack Victims Can't Cash a Single Recovery Token; Nischal Shetty Says Trust Is Back — cryptotimes.io
40. WAZIRX FINAL RESTART | REFUND PROCESS STARTED | WRX RT TOKEN… | vidIQ — vidiq.com
41. Nischal Shetty On Wazirx's Comeback, AI And Plans For A Broader Financial Platform - BW Businessworld — businessworld.in
42. WazirX and ZebPay Users' Data Breached Through Third-Party Vendor MoEngage — cryptotimes.io
43. WazirX Latest News, WazirX News | Telangana Today — telanganatoday.com
44. CoinSwitch Unveils a ₹600 Crore Recovery Initiative for WazirX Hack Victims — brutimes.com
45. WazirX: WazirX to resume operations, 15 Months after cyberheist - The Economic Times — m.economictimes.com
46. Is Your Crypto Safe in India? ED Raids CoinDCX, Unocoin Hacked, WazirX and ZebPay User Data Leaked — cryptotimes.io
47. Market Details | CoinDCX API Help Section — coindcx.com
48. @nemesis-oss/coindcx-sdk - npm — npmjs.com
49. CoinDCX Streaming Socket.IO API — OpenAPI & Docs | APIs.io — apis.io
50. RubyDoc.info: Class: CoinDCX::Configuration – Documentation for coindcx-client (0.1.0) – RubyDoc.info — rubydoc.info
51. raw.githubusercontent.com/svamja/coindcx-python/main/coindcx/client.py — raw.githubusercontent.com
52. jentic.com/apis/coindcx.com/coindcx — jentic.com
53. Project: coindcx-client - The Ruby Toolbox — ruby-toolbox.com
54. API Reference — docs.coindcx.com
55. RubyDoc.info: File: README – Documentation for coindcx-client (0.1.0) – RubyDoc.info — rubydoc.info
56. CoinDCX API — Docs, Endpoints & OpenAPI | APIs.io — apis.io
57. Introduction | CoinSwitch API Trading — api-trading.coinswitch.co
58. API Surfaces | CoinSwitch API Trading — api-trading.coinswitch.co
59. Generate API Keys | CoinSwitch API Trading — api-trading.coinswitch.co
60. CoinSwitch API Trading — api-trading.coinswitch.co
61. Recipes | CoinSwitch API Trading — api-trading.coinswitch.co
62. Elevate Your Trading With ZebPay's API Services | ZebPay — zebpay.com
63. raw.githubusercontent.com/zebpay/zebpay-api-references/main/spot/api-reference/public-endpoints.md — raw.githubusercontent.com
64. ZebPay Market API — OpenAPI & Docs | APIs.io — apis.io
65. Zebpay API Documentation — apidocs.zebpay.com
66. ZebPay API — Docs, Endpoints & OpenAPI | APIs.io — apis.io
67. Introduction – API Reference — giottus.com
68. REST API — documenter.getpostman.com
69. Giottus API Reference — api.giottus.com
70. GitHub - gateio/gateapi-go · GitHub — github.com
71. spot package - github.com/UnipayFI/go-bitget/classic/spot - Go Packages — pkg.go.dev
72. Perpetual Contracts Guide | Delta Exchange India - User Guide — guides.delta.exchange
73. deltain · PyPI — pypi.org
74. Delta Exchange Trading API: Complete Guide — delta.exchange
75. How to get All the tickers (Futures only) along with LTP and OHLC - APIs & Algo Trading - Delta Exchange India — community.delta.exchange
76. Delta Exchange API — Docs, Endpoints & OpenAPI | APIs.io — apis.io
77. Kickstarting Your Trading Journey with Delta India — delta.exchange
78. Delta Exchange Api — docs.delta.exchange
79. Delta Exchange India Bot & Options Automation | QuaTick — quatick.com
80. Delta Exchange India | Tardis.dev Documentation — docs.tardis.dev
81. Delta Exchange Products API — OpenAPI & Docs | APIs.io — apis.io
82. Crypto exchange WazirX says active traders have doubled after restart — thefederal.com
83. WazirX General API — OpenAPI & Docs | APIs.io — apis.io
84. Fee Structure | Low Fees and Fast Deposit/Withdrawals | CoinDCX — coindcx.com
85. CoinDCX Review 2026: Real Fees, Safety, TDS & Who It's For — aayushbhaskar.com
86. CoinDCX: licences, fees and reviews | Revain — revain.org
87. CoinDCX Fees, KYC & Regulation - DefiLlama — defillama.com
88. CoinDCX Review: Spot Fees, GST, VIP Levels and Withdrawal Access | Cryptogeek — cryptogeek.info
89. Is CoinDCX Available in India? Fees & Payment Methods (2026) — buybitcoinsmart.com
90. CoinDCX VIP: Exclusive Fees with Premium Crypto Trading Experience — coindcx.com
91. CoinDCX vs Delta Exchange | 2026 Fees, Features & Verdict — tradesteady.in
92. CoinDCX Review 2027: Fees, Volume, Licences and Safety — fxdailyinfo.com
93. CoinDCX Charges 2026: Trading, Deposit & Withdrawal Fees — coindcx.com
94. sebi.gov.in/sebi_data/attachdocs/feb-2025/1738665456458.pdf — sebi.gov.in
95. fyers.in/community/uploads/short-url/rgs5UhU8UT9vUrMkmtNeomFSuR4.pdf — fyers.in
96. Impact of SEBI's API Guidelines on Algo Trading - Leading Boutique Wealth Manager in India - Endovia Wealth | — endoviawealth.com
97. Systematic Execution in India: APIs, Algos & SEBI Rules — rupeecase.com
98. Explaining the latest SEBI algo trading regulations – Z-Connect by Zerodha — zerodha.com
99. SEBI algo trading rules for retail investors, explained — fintrens.com
100. SEBI Algo Trading Rules 2026: What Changed on 1 April — indfolio.com
101. ricago.com/assets/front/base/file/file_management/4552.pdf — ricago.com
102. Algo Trading Regulations in India: SEBI's Rules Explained - Leading Boutique Wealth Manager in India - Endovia Wealth | — endoviawealth.com
103. SEBI's 2025 Retail Algo Trading Framework Explained | Saral — saral.money
104. MCX Gold live market data and API capability - Kite Connect developer forum — kite.trade
105. mcxindia.com/docs/default-source/products/contract-specification/gold/gold-august-2026-contract-onwards.pdf — mcxindia.com
106. What is MCX? Gold, silver and crude oil lots, timings and margins · Conflutics Academy — conflutics.com
107. MCX GOLD vs GOLD MINI futures: lot size, expiry and rollover | Veloce — velocex.si
108. MCX Gold Trading Explained: How It Works, Contract Specs & How to Start - Aditya Birla Capital — adityabirlacapital.com
109. Gold Commodity Trading on MCX: Contracts, Margin, Costs — quantpower.tech
110. Gold mini MCX margin calculator · Cirrus — cirrus.trade
111. How to compute commodity margin on Zerodha | WebNotes.in — v2.webnotes.in
112. How to take physical delivery of commodity contracts? — support.zerodha.com
113. mcxindia.com/docs/default-source/products/contract-specification/gold/gold-august-2026-contract-onwardsd4df534857fb64e3bdfdff00007acb3574ea8ae7-7504-4567-a819-64dc0c700557.pdf — mcxindia.com
114. Income Tax Act 2025: What crypto investors should know about VDA provisions, TDS and ITR filing rules | Mint — livemint.com
115. Crypto Tax Section Map: 115BBH, 194S to 2025 Act Sections — calcguru.in
116. How to Fill Schedule VDA in ITR (2026): Step-by-Step Guide | CryptoITR Blog — cryptoitr.com
117. Crypto Tax Calculator India 2026: 30% VDA Tax, Cess & TDS — allindiaitr.com
118. Cryptocurrency & VDA Taxation in India: 30% Tax, 1% TDS | Finin2min — finin2min.com
119. Crypto Tax Calculator India: 30% VDA Tax & 1% TDS | SKAG — skagandassociates.com
120. Crypto investments: How gains, losses and TDS are treated under tax rules - CNBC TV18 — cnbctv18.com
121. India Keeps 30% Crypto Tax as New VDA Reporting Rules Take Effect — analyticsinsight.net
122. Crypto Tax India FY 2026-27: Section 115BBH + 1% TDS — moneykit.in
123. Cryptocurrency & VDA Taxation Under the Income-tax Act, 2025 — virtualauditor.in
124. 1% TDS on Crypto P2P Trades in India: Who Deducts, When — fastxp2p.com
125. TDS on Crypto P2P Transactions India 2026 — caselaadvisors.com
126. Is P2P Crypto Safe in India? Risks, Bank Freezes & Fixes — cryptose.co.in
127. P2P Crypto TDS in India Explained: Who Pays 1%, How to File, and What to Avoid — cryptotimes.io
128. Section 194S TDS on VDA: 1% Rate India Guide | Tax Garden — taxgarden.in
129. Forex Trading in India: Legal or Not, and Tax (2026) — regitom.com
130. Is Forex Trading Legal in India? 2026 Guide · RTI Wiki — righttoinformation.wiki
131. Is Forex Trading Legal in India? 2026 Rules Explained — fxrecap.com
132. FEMA Forex Trading in India: Rules, Limits & Legal Guide — insightfultrade.com
133. FEMA Forex Rules: Legal Routes, Offshore Apps and Penalties — pippenguin.net
134. Zerodha Kite Connect: what it costs and whether it's worth it — NineFifteenAM — ninefifteenam.com
135. Zerodha algo trading with Kite Connect: cost and limits — fintrens.com
136. Zerodha Static IP for Kite Connect: How to Add It (IPv6 OK) | TrueIP — trueip.in
137. Zerodha Kite Connect Pricing in 2026: 2 Plans Compared — itechguides.com
138. Kite Connect Pricing and API Rate Limits (2026 Guide) - Jayadev Rana — jayadevrana.com
139. Delta Exchange India Fees, KYC & Regulation - DefiLlama — defillama.com
140. Delta Exchange Contract Specifications – Lot Size, Fees & Leverage (All 262 Perpetuals) — perpscale.com
141. Delta Exchange charges: fees, GST, calculator | Algoclear — algoclear.in
142. Delta Exchange Review 2026: Fees, Features & Legal Status — tradelize.com
143. FIU-IND registration for crypto exchanges in India: rules | Infinilex — infinilex.io
144. What Is FIU-IND Registration? Definition & Examples — nhimg.org
145. FIU-IND Registration for Crypto Businesses: Who Needs It and What It Actually Is - Candour Legal — candourlegal.com
146. Does an Offshore Crypto Exchange Need FIU-IND Registration? — blog.compliance7.com
147. FIU-IND Registration in India: Who Needs It and Who Doesn't - Candour Legal — candourlegal.com
148. Best Gold ETFs in India 2026: 8 Funds Compared on Cost — stablecoininsider.org
149. Comparing the Best Gold ETFs in India for 2026: Cost and Performance Analysis - — qredo.com
150. Gold Trading in India: IIBX, MCX and Settlement | Nextyn — nextyncore.com
151. Can a Sub-Account perform INR deposits or withdrawals? | Help & Support — support.coindcx.com
152. How long does an INR deposit take? | Help & Support — support.coindcx.com
153. How do I deposit INR into my CoinDCX account using app? | Help & Support — support.coindcx.com
154. How do I deposit? | Help & Support — support.coindcx.com
