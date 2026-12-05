<!-- Generated with ChatGPT (GPT-6.2, thinking effort High — top model on the Plus account, confirmed in picker) on 5 Dec 2026. Research pack for the crypto & gold trading bot build (research-first: backtest → paper → small live pilot). ChatGPT chat: https://chatgpt.com/c/6b13c34d-8878-83ec-b6f6-8973892de0fc -->

# Crypto & Gold Trading Bot — Risk Management & System Architecture Research Pack

> **Disclaimer:** This document is engineering and risk-management research for a paper-first algorithmic trading project. It is not financial, investment, tax or legal advice, and it does not recommend any strategy, asset, broker, exchange or live-trading decision. Tax and regulatory statements must be verified with qualified Indian professionals before use.

## Executive Summary

This research pack defines the minimum risk, engineering and operational controls for a Python-based crypto and gold algorithmic trading system.

The governing principles are:

1. **Risk is controlled before return is pursued.**
2. **Strategies generate trade intents; they never place orders directly.**
3. **The risk engine is the final pre-trade authority.**
4. **Exchange state, not internal assumptions, is the source of truth.**
5. **No strategy graduates from research to live capital without backtesting, paper trading, reconciliation and operational testing.**
6. **Capital preservation takes priority over activity, signal frequency and short-term performance.**
7. **The system must be capable of stopping itself without human intervention.**

No risk framework can make an unprofitable strategy profitable. It can only constrain loss, expose defective behaviour and prevent a recoverable drawdown from becoming account destruction.

---

# 1. Risk Management Framework

## 1.1 Risk Terminology

**Capital or equity (`E`)**  
Account value used for position sizing. In live trading, this should normally be marked-to-market equity after accounting for unrealised profit and loss, margin, fees and pending withdrawals.

**Planned risk (`R`)**  
The monetary loss expected if price reaches the planned stop under assumed execution conditions. Actual loss may be larger because of gaps, slippage, spread widening, partial fills, liquidation or failed order handling.

**R-multiple**  
A normalised measure of trade outcome:

```text
R-multiple = Realised profit or loss / Planned risk
```

A trade that loses its planned risk is `-1R`. A trade that earns twice its planned risk is `+2R`.

**Drawdown**

```text
Drawdown = (Peak equity - Current equity) / Peak equity
```

**Expectancy**

```text
Expectancy per trade = (Win rate × Average win) - (Loss rate × Average loss)
```

When expressed in R:

```text
Expectancy (R) = (Win rate × Average win in R) - (Loss rate × 1R)
```

For a simplified strategy with win probability `p` and reward-to-risk ratio `b`:

```text
Expectancy = p × b - (1 - p)
```

A positive expectancy requires:

```text
p > 1 / (1 + b)
```

For example, a strategy risking 1 unit to make 2 units has a mathematical break-even win rate of approximately 33.33%, before trading costs and execution imperfections. This is an arithmetic relationship, not a performance expectation.

## 1.2 Per-Trade Risk

### Professional risk range

A conservative research and early-live range is:

| Risk per trade | Interpretation |
|---:|---|
| 0.10%–0.25% | Very conservative; suitable for unproven live systems or highly volatile strategies |
| 0.25%–0.50% | Conservative professional range |
| 0.50%–1.00% | Standard professional range for validated strategies |
| 1.00%–2.00% | Aggressive; requires strong evidence, low correlation and strict portfolio controls |
| Above 2.00% | Generally inappropriate for a beginner automated system |

Risk percentage must refer to **planned loss at the stop**, not the position's notional value.

For example:

```text
Account equity:                 ₹1,00,000
Risk per trade:                 0.50%
Planned loss at stop:           ₹500
Position notional:              Determined by stop distance
```

A ₹50,000 position with a 1% adverse move to its stop risks ₹500. The notional is ₹50,000, but the planned capital risk is 0.50%.

### Why risk above 2% is dangerous

At high fixed-fractional risk, a short sequence of ordinary losses causes severe capital impairment. Lower capital then requires a disproportionately larger percentage gain merely to return to the previous peak.

The following table assumes each loss equals the planned risk percentage of the then-current equity.

| Risk per losing trade | Losses to lose ~50% | Losses to lose ~75% | Losses to lose ~90% | Losses to lose ~99% |
|---:|---:|---:|---:|---:|
| 1% | 69 | 138 | 230 | 459 |
| 2% | 35 | 69 | 115 | 229 |
| 5% | 14 | 28 | 46 | 91 |
| 10% | 7 | 14 | 23 | 46 |

The calculation is:

```text
Remaining equity after n losses = E × (1 - risk fraction)^n
```

Illustrative equity paths under consecutive planned losses:

**Simulation: Equity remaining after consecutive full-risk losses**
Arithmetic simulation only. Assumes each loss equals the stated percentage of current equity.

- Starting equity: ₹1,00,000
- 1% risk: after 10 losses ₹90,438; after 20 ₹81,791; after 30 ₹73,970; after 50 ₹60,501; after 75 ₹47,103; after 100 ₹36,603
- 2% risk: after 10 losses ₹81,707; after 20 ₹66,761; after 30 ₹54,548; after 50 ₹36,417; after 75 ₹22,043; after 100 ₹13,263
- 5% risk: after 10 losses ₹59,874; after 20 ₹35,849; after 30 ₹21,464; after 50 ₹7,695; after 75 ₹2,135; after 100 ₹592
- 10% risk: after 10 losses ₹34,868; after 20 ₹12,158; after 30 ₹4,239; after 50 ₹515; after 75 ₹37; after 100 ₹3

The chart is a mechanical simulation, not a prediction of trading outcomes.

High per-trade risk also creates secondary problems:

- Minimum order sizes become relatively larger after losses.
- Fees consume a larger fraction of remaining capital.
- Psychological pressure increases.
- Correlated losses can exceed the nominal single-trade limit.
- A model error or execution defect can destroy a disproportionate amount of capital.
- The trader may be tempted to increase size to recover.

### Drawdown recovery mathematics

| Drawdown from peak | Gain required to return to peak |
|---:|---:|
| 5% | 5.26% |
| 10% | 11.11% |
| 15% | 17.65% |
| 20% | 25.00% |
| 25% | 33.33% |
| 30% | 42.86% |
| 40% | 66.67% |
| 50% | 100.00% |
| 60% | 150.00% |
| 75% | 300.00% |
| 90% | 900.00% |

Formula:

```text
Required recovery gain = Drawdown / (1 - Drawdown)
```

A 50% drawdown is therefore not recovered by a 50% gain. It requires a 100% gain on the reduced capital base.

## 1.3 Position Sizing Models

Position sizing must be calculated after entry price, stop price, contract specification, fees, spread, slippage allowance and available portfolio risk are known.

### 1.3.1 Fixed fractional sizing

```text
Risk budget = Equity × Risk fraction

Quantity = Risk budget / Loss per unit if stop is reached
```

For a spot crypto long position:

```text
Loss per unit = Entry price - Stop price
Quantity = (Equity × Risk fraction) / (Entry price - Stop price)
```

For a short position:

```text
Loss per unit = Stop price - Entry price
```

For futures:

```text
Loss per contract =
    Absolute(entry price - stop price)
    × Contract multiplier
    × Currency conversion rate

Contracts = Risk budget / Loss per contract
```

The result must be rounded **down** to the permitted quantity step or whole contract.

### 1.3.2 Cost-adjusted sizing

A more realistic effective risk calculation is:

```text
Effective risk per unit =
    Price distance to stop × Contract multiplier
    + Entry cost per unit
    + Exit cost per unit
    + Spread allowance per unit
    + Slippage allowance per unit

Quantity = Risk budget / Effective risk per unit
```

For crypto, exit costs should include exchange fees and, where relevant to strategy economics, a separate tax or withholding cash-flow allowance. Tax is not a market loss at the stop, but it affects reusable capital and after-tax viability.

For MCX futures, costs may include brokerage, exchange charges, taxes and other statutory charges applicable to the contract and broker.

### 1.3.3 ATR-based volatility sizing

Average True Range (ATR) measures recent price movement.

A volatility-adjusted stop may be defined as:

```text
Stop distance = ATR × ATR multiplier
```

For a long position:

```text
Stop price = Entry price - (ATR × ATR multiplier)
```

Quantity:

```text
Quantity =
    (Equity × Risk fraction)
    / (ATR × ATR multiplier × Contract multiplier)
```

ATR sizing makes quantity smaller when volatility rises and larger when volatility falls.

It does not determine whether a trade is valid. It only converts a volatility estimate into a position size.

Important ATR controls:

- Use only completed candles for signal and ATR calculation.
- Use the same timeframe as the strategy unless a deliberate multi-timeframe design is specified.
- Prevent ATR from becoming so small that the stop lies inside normal spread and noise.
- Apply minimum stop-distance floors based on spread, tick size and market structure.
- Apply maximum stop-distance limits so a trade is rejected when volatility makes it uneconomic.
- Recalculate size if the actual entry fill differs materially from the planned entry.

A safer effective stop distance is:

```text
Effective stop distance = max(
    ATR × ATR multiplier,
    Structural stop distance,
    Minimum ticks × Tick size,
    Spread multiple × Current spread
)
```

### 1.3.4 Kelly criterion

For a binary betting model, the Kelly fraction is:

```text
Kelly fraction f* = (b × p - q) / b
```

Where:

- `p` = probability of winning
- `q = 1 - p`
- `b` = net odds received per unit risked

For trading, a common approximation is:

```text
Kelly fraction =
    Win rate - ((1 - Win rate) / Average win-loss ratio)
```

Where:

```text
Average win-loss ratio = Average win / Average loss
```

#### Worked arithmetic example

Assume a historical sample produced:

```text
Win rate:              45%
Average win:           2.0R
Average loss:          1.0R
Average win/loss:      2.0
```

Then:

```text
Full Kelly = 0.45 - (0.55 / 2.0)
           = 0.45 - 0.275
           = 0.175
           = 17.5%
```

This is a theoretical capital allocation under highly restrictive assumptions. It is **not** a recommended risk per trade.

Fractional Kelly would produce:

| Fraction | Arithmetic allocation |
|---:|---:|
| Full Kelly | 17.50% |
| Half Kelly | 8.75% |
| Quarter Kelly | 4.38% |
| One-eighth Kelly | 2.19% |

Even quarter Kelly from this example exceeds the conservative limits recommended for this project.

### Why fractional Kelly is used

Full Kelly assumes:

- The win probability is known accurately.
- The payoff distribution is stable.
- Trades are independent.
- Losses cannot exceed the planned amount.
- There are no liquidity, gap or execution failures.
- The trader can tolerate extreme interim drawdowns.

None of those assumptions is reliably true in live trading.

Fractional Kelly is used because:

- Estimated edge is uncertain.
- Backtest statistics are usually optimistic.
- Market regimes change.
- Trades may be correlated.
- Drawdowns under full Kelly can be psychologically and operationally intolerable.
- Parameter estimation error has asymmetric consequences: overbetting is more damaging than underbetting.
- Actual losses can exceed planned risk.

For this project, Kelly should be treated as a diagnostic ceiling, not as the primary sizing method. A practical rule is:

```text
Applied risk = min(
    Configured fixed-fractional risk,
    Fractional Kelly risk,
    Portfolio risk remaining,
    Instrument risk cap
)
```

If estimated Kelly is zero or negative, the strategy has no demonstrated positive edge under the model and should not trade live.

### 1.3.5 Crypto sizing considerations

Crypto markets trade continuously, but continuous trading does not mean continuous liquidity.

Specific risks include:

- Weekend and holiday liquidity changes.
- Exchange-specific outages.
- Sudden liquidation cascades.
- Stablecoin depegging.
- Exchange withdrawal restrictions.
- Different prices across venues.
- Funding-rate effects in perpetual futures.
- API or matching-engine incidents.
- Rapid volatility expansion following market-wide liquidations.

Crypto sizing controls:

- Use volatility-adjusted sizing.
- Apply lower risk during illiquid periods.
- Monitor spread and order-book depth.
- Avoid assuming stop orders will execute at the stop price.
- Cap exposure by exchange as well as by asset.
- Treat highly correlated altcoins as one risk cluster.
- Use spot or non-leveraged instruments during research and early live phases.
- Model funding costs if perpetual futures are later introduced.

### 1.3.6 Gold sizing considerations

Gold has session, macroeconomic and geopolitical drivers.

Specific risks include:

- US CPI, PPI, employment and FOMC events.
- Central-bank announcements.
- Dollar and Treasury-yield repricing.
- Geopolitical shocks.
- Session-open gaps in futures markets.
- Contract expiry and rollover.
- Wider spreads around major releases.
- Rapid intraday reversals.

Gold sizing controls:

- Reduce or suspend new entries around scheduled high-impact releases.
- Use session-aware volatility measures.
- Account for contract multiplier and margin.
- Include expiry and rollover logic.
- Prevent positions from being held into illiquid or prohibited periods unintentionally.
- Treat MCX gold futures and offshore XAUUSD as different instruments with different legal, tax and execution characteristics.

## 1.4 Stop-Loss Design

A stop-loss is a risk-control instruction, not a guaranteed maximum loss.

### 1.4.1 ATR-multiple stops

```text
Long stop = Entry price - (ATR × Multiplier)
Short stop = Entry price + (ATR × Multiplier)
```

Typical research ranges may include 1.5× to 3× ATR, but the correct value is strategy- and timeframe-dependent. It must be tested rather than copied.

Advantages:

- Adapts to volatility.
- Reduces arbitrary fixed-percentage stops.
- Produces consistent volatility-normalised risk.

Limitations:

- ATR is backward-looking.
- Sudden volatility expansion can make the stop too close.
- ATR does not identify structural invalidation.
- A larger ATR stop reduces position size but may produce poor reward-to-risk.

### 1.4.2 Structure-based stops

Structure-based stops are placed beyond a level that would invalidate the trade thesis, such as:

- A swing low for a long trade.
- A swing high for a short trade.
- A range boundary.
- A volatility-adjusted breakout level.
- A predefined maximum adverse excursion.

The stop should include a buffer for spread and ordinary price noise:

```text
Structural stop distance =
    Distance to invalidation level
    + Spread allowance
    + Tick buffer
    + Slippage allowance
```

The trade should be rejected if the structural stop produces unacceptable reward-to-risk or exceeds the maximum permitted stop distance.

### 1.4.3 Fixed-percentage stops

A fixed percentage stop is simple:

```text
Long stop = Entry price × (1 - Stop percentage)
```

It is usually inferior to volatility- or structure-based stops because a fixed percentage may be:

- Too tight in volatile conditions.
- Too wide in quiet conditions.
- Unrelated to the trade thesis.
- Vulnerable to normal market noise.

Fixed-percentage stops may still serve as a maximum-loss failsafe.

### 1.4.4 Stop placement and execution costs

The risk engine must include:

- Current bid-ask spread.
- Expected slippage.
- Entry and exit fees.
- Tick size.
- Minimum quantity.
- Contract multiplier.
- Possible partial fills.
- Stop-order type supported by the venue.

A stop placed inside the spread is not a meaningful risk boundary.

The execution layer should distinguish:

| Stop mechanism | Behaviour | Main risk |
|---|---|---|
| Stop-market | Triggers a market order | Slippage and gap-through |
| Stop-limit | Triggers a limit order | May not fill |
| Exchange-native stop | Managed by exchange | Venue outage or product restrictions |
| Bot-managed stop | Bot monitors and submits exit | Bot, network or API failure |
| Reduce-only stop | Can only reduce position | Configuration or venue support issues |

Where available, protective stops should be exchange-native and reduce-only. Bot-managed stops are a secondary control, not the only protection.

## 1.5 Take-Profit Design

### 1.5.1 Fixed R-multiple targets

```text
Target distance = Planned risk distance × Target R
```

For a long trade:

```text
Target price = Entry price + (Stop distance × Target R)
```

Examples:

| Target | Meaning |
|---:|---|
| 1R | Profit equal to planned risk |
| 1.5R | Profit equal to 1.5 times planned risk |
| 2R | Profit equal to twice planned risk |
| 3R | Profit equal to three times planned risk |

R-multiple targets simplify expectancy analysis but ignore market structure and volatility changes after entry.

### 1.5.2 Partial take-profits

A position may be divided into tranches:

```text
Example structure:
- 50% exits at 1R
- 30% exits at 2R
- 20% remains under a trailing stop
```

This is an implementation pattern, not a recommendation. It must be tested because partial exits:

- Reduce exposure to a full reversal.
- Lock in some profit.
- Reduce participation in large moves.
- Increase order count and fees.
- Complicate reconciliation.

### 1.5.3 Structure-based targets

Targets may be placed before:

- Prior swing highs or lows.
- Range boundaries.
- High-volume price areas.
- Round-number liquidity zones.
- Volatility expansion limits.

The target should account for spread and the probability of price reversing before reaching the exact level.

### 1.5.4 Time stops

A time stop exits a trade that has not behaved as expected within a defined period.

Examples:

```yaml
time_stop:
  enabled: true
  max_bars_in_trade: 48
  exit_if_unrealised_r_below: 0.25
```

Time stops are useful when:

- The strategy thesis is time-sensitive.
- Capital is tied up in inactive positions.
- Overnight or weekend exposure is undesirable.
- A breakout fails to follow through.

They can damage strategies that require long holding periods. The rule must be strategy-specific and tested.

## 1.6 Trailing Stops

### 1.6.1 ATR trailing stop

For a long position:

```text
Trailing stop = Highest price since entry - (ATR × Multiplier)
```

For a short position:

```text
Trailing stop = Lowest price since entry + (ATR × Multiplier)
```

The stop should move only in the favourable direction.

### 1.6.2 Chandelier exit

The Chandelier Exit is an ATR-based trailing stop anchored to the highest high or lowest low over a lookback period.

For a long position:

```text
Chandelier stop =
    Highest high over N periods
    - (ATR × Multiplier)
```

For a short position:

```text
Chandelier stop =
    Lowest low over N periods
    + (ATR × Multiplier)
```

It is commonly associated with trend-following systems because it permits a position to remain open while price continues making favourable extremes.

### 1.6.3 Break-even moves

A break-even rule moves the stop to entry price, or entry plus estimated costs, after price reaches a specified favourable threshold.

Example:

```text
If favourable movement >= 1R:
    Move stop to entry price + estimated round-trip cost per unit
```

Advantages:

- Converts an initially profitable trade into a planned no-loss trade.
- Reduces give-back.

Limitations:

- Price may revisit entry before continuing.
- Fees and slippage can still create a small loss.
- It can materially reduce expectancy in trend systems.
- The threshold is highly strategy-dependent.

### 1.6.4 Selection guide

| Method | Suitable context | Avoid when |
|---|---|---|
| ATR trailing | Trend-following, volatility expansion | Mean-reversion strategies with fixed targets |
| Chandelier exit | Sustained trends and breakout systems | Choppy, range-bound markets |
| Break-even move | Trades with rapid favourable movement | Strategies requiring normal retracements |
| Fixed target | Range and mean-reversion systems | Open-ended trend systems |
| Time stop | Momentum and event-driven trades | Long-duration positional strategies |

Trailing-stop parameters are part of the strategy and must be backtested and paper-traded. They must not be changed during a live trade to avoid an exit.

## 1.7 Portfolio-Level Risk Limits

Individual trade risk is insufficient. The portfolio must have aggregate controls.

### 1.7.1 Loss limits

Recommended control categories:

| Limit | Conservative beginner setting |
|---|---:|
| Risk per trade | 0.50% |
| Maximum daily loss | 2.00% |
| Maximum weekly loss | 4.00% |
| Risk-reduction drawdown | 5.00% |
| Hard drawdown halt | 10.00% |
| Maximum concurrent positions | 2–3 |
| Maximum trades per day | 3–5, strategy-dependent |
| Maximum leverage | 1× initially |
| Maximum single-instrument exposure | Strategy-specific, but capped |
| Maximum correlated-cluster risk | 1.00%–1.50% |

Daily and weekly loss limits should be calculated from a defined reference equity, normally the equity at the start of the period.

```text
Daily loss % =
    (Start-of-day equity - Current equity)
    / Start-of-day equity
```

The calculation should include realised and unrealised losses, fees and funding costs.

### 1.7.2 Drawdown circuit-breakers

A staged response is preferable to a single cliff-edge halt:

| Drawdown from peak | Required action |
|---:|---|
| 0%–3% | Normal operation |
| 3%–5% | Reduce new-trade risk to 50% of normal |
| 5%–7.5% | Reduce new-trade risk to 25% of normal; review system health |
| 7.5%–10% | Stop opening new positions; manage existing positions only |
| 10% or above | Hard halt; manual review required |

These thresholds are conservative defaults for an unproven system. They should be tightened if backtesting or paper trading shows unacceptable loss behaviour.

The reference peak should be based on closed or marked-to-market equity according to a documented policy. The peak must not be manually reset to conceal drawdown.

### 1.7.3 Concurrent positions and aggregate open risk

The risk engine must calculate total planned open risk:

```text
Aggregate open risk =
    Sum of remaining planned loss for every open position
```

A new trade is permitted only if:

```text
Aggregate open risk + New trade risk <= Maximum portfolio risk
```

Example:

```text
Maximum portfolio risk:       1.50%
Existing open risk:           1.00%
Proposed trade risk:          0.50%
Result:                       Permitted, subject to other checks
```

If existing open risk is 1.25%, a further 0.50% trade must be rejected or resized to no more than 0.25%, if the strategy permits resizing.

### 1.7.4 Correlation risk

BTC and ETH frequently move in the same direction during market-wide risk events. Multiple altcoin positions may therefore represent one economic bet, not diversification.

Controls:

- Assign instruments to correlation clusters.
- Cap planned risk per cluster.
- Treat BTC, ETH and large-cap crypto assets as correlated during stress unless evidence demonstrates otherwise.
- Reduce size when several signals occur simultaneously in the same direction.
- Monitor realised correlation over rolling windows.
- Use stress assumptions rather than calm-period correlation alone.
- Prevent one market-wide move from triggering every stop at full size.

Example cluster policy:

```yaml
correlation_clusters:
  crypto_major:
    instruments: [BTC, ETH, SOL]
    max_cluster_risk_pct: 1.0

  crypto_alt:
    instruments: [ADA, XRP, DOGE, AVAX, LINK]
    max_cluster_risk_pct: 0.75

  gold:
    instruments: [MCX_GOLD, MCX_GOLDM, XAUUSD_PAPER]
    max_cluster_risk_pct: 0.75
```

Correlation estimates change. Cluster caps are a safety mechanism, not a claim that correlation is constant.

### 1.7.5 Leverage caps

For the initial system:

```text
Maximum effective leverage: 1.0×
```

Effective leverage should be calculated as:

```text
Gross notional exposure / Account equity
```

Leverage increases:

- Liquidation risk.
- Margin-call risk.
- Funding costs.
- Sensitivity to gaps and slippage.
- Operational complexity.
- Tax and regulatory complexity for some products.

If leveraged instruments are considered later, the system must enforce:

- Maximum gross leverage.
- Maximum net leverage.
- Margin utilisation limits.
- Liquidation-distance checks.
- Funding-rate limits.
- Automatic deleveraging rules.
- Separate approval and testing gates.

Leverage must never be used to compensate for insufficient capital or to reach a desired income target.

## 1.8 Kill Switch

The kill switch is a system-level safety mechanism independent of strategy logic.

### 1.8.1 Kill-switch modes

| Mode | Behaviour |
|---|---|
| `STOP_NEW_TRADES` | Prevent new entries; continue managing exits and protective stops |
| `REDUCE_ONLY` | Permit only orders that reduce or close exposure |
| `FLATTEN_ALL` | Cancel open orders and close positions using controlled execution |
| `EMERGENCY_HALT` | Stop automated order submission, preserve state, alert operator and require manual intervention |

`FLATTEN_ALL` should not blindly submit market orders without liquidity and slippage controls unless an emergency policy explicitly requires immediate exit. Controlled liquidation may use aggressive limit orders, staged exits or venue-supported reduce-only orders.

### 1.8.2 Automatic triggers

The kill switch should activate when any configured condition occurs:

- Daily loss limit reached.
- Weekly loss limit reached.
- Hard drawdown halt reached.
- Exchange position state cannot be reconciled.
- Duplicate or unknown orders are detected.
- Market data becomes stale.
- WebSocket and REST states diverge beyond tolerance.
- Clock drift exceeds the permitted threshold.
- API authentication fails repeatedly.
- Order rejection rate exceeds threshold.
- Actual position differs from expected position.
- Margin utilisation exceeds the hard limit.
- A strategy attempts to bypass risk controls.
- Configuration hash differs from the approved production configuration.
- Heartbeat from a critical component stops.
- Available balance becomes negative or inconsistent.
- Exchange announces a critical incident affecting trading or withdrawals.

### 1.8.3 Manual triggers

Manual activation must be available through:

- A local command-line control.
- A secured operator interface.
- A physical or operating-system-level process stop where appropriate.

A messaging application may provide alerts, but it should not be the only kill-switch mechanism. Messaging services can fail or be compromised.

### 1.8.4 Reset authority

| Trigger type | Reset requirement |
|---|---|
| Daily loss limit | Automatic reset only at the next defined trading day, if policy permits |
| Weekly loss limit | Manual review before next trading week |
| Hard drawdown halt | Manual review and written reset reason |
| Reconciliation failure | Successful reconciliation and operator approval |
| Data failure | Data integrity verified and operator approval |
| Security incident | Credential rotation, investigation and operator approval |
| Configuration mismatch | Approved configuration restored and verified |

The strategy process must not be able to reset its own kill switch.

Reset events must be logged with:

- Timestamp.
- Operator identity.
- Trigger that caused the halt.
- Corrective action.
- Current equity and open positions.
- Configuration version.
- Approval reason.

### 1.8.5 Kill-switch state machine

```text
NORMAL
  |
  | risk warning
  v
REDUCED_RISK
  |
  | loss limit / operational fault
  v
STOP_NEW_TRADES
  |
  | severe fault / hard drawdown
  v
REDUCE_ONLY
  |
  | emergency
  v
FLATTEN_ALL
  |
  | state verified
  v
EMERGENCY_HALT
  |
  | manual review and approval
  v
NORMAL
```

No transition from `EMERGENCY_HALT` to `NORMAL` should be automatic.

---

# 2. Bot Architecture

## 2.1 Architectural Principles

The system must enforce a strict separation of responsibilities:

1. **Strategies emit intents, never orders.**
2. **The risk engine approves, resizes or rejects every intent.**
3. **Only the execution layer communicates order instructions to venues.**
4. **The portfolio tracker reconciles internal state with exchange state.**
5. **Every material event is persisted.**
6. **Paper and live environments use the same core logic but separate credentials, configuration and data stores.**
7. **A strategy can be replaced without modifying risk or execution code.**
8. **Failure of one component must not create uncontrolled trading.**

## 2.2 Component Diagram

```text
┌────────────────────────────────────────────────────────────────────┐
│                         OPERATOR / CONTROL PLANE                  │
│  Configuration approval | Kill switch | Dashboards | Alerts        │
└───────────────────────────────┬────────────────────────────────────┘
                                │
                                ▼
┌────────────────────────────────────────────────────────────────────┐
│                         CONFIGURATION SERVICE                      │
│ Strategy config | Risk limits | Venue config | Environment profile │
│ Versioned config | Hash verification | Change audit                 │
└───────────────────────────────┬────────────────────────────────────┘
                                │
                                ▼
┌────────────────────────────────────────────────────────────────────┐
│                              DATA LAYER                            │
│ REST clients | WebSocket clients | Candle builder | Tick store     │
│ Data validation | Gap detection | Clock monitoring | Replay        │
└───────────────────────────────┬────────────────────────────────────┘
                                │
                                ▼
┌────────────────────────────────────────────────────────────────────┐
│                           STRATEGY ENGINE                          │
│ Market state -> Indicators -> Signals -> Trade intents             │
│ No API credentials | No order submission | No balance authority    │
└───────────────────────────────┬────────────────────────────────────┘
                                │
                                ▼
┌────────────────────────────────────────────────────────────────────┐
│                             RISK ENGINE                            │
│ Position sizing | Loss limits | Exposure checks | Correlation      │
│ News blackouts | Kill-switch state | Approve / resize / reject     │
└───────────────────────────────┬────────────────────────────────────┘
                                │
                                ▼
┌────────────────────────────────────────────────────────────────────┐
│                           EXECUTION LAYER                          │
│ Order validation | Idempotency | Rate limits | Retries             │
│ Slippage control | Partial fills | Cancellation | Venue adapters   │
└───────────────────────────────┬────────────────────────────────────┘
                                │
                                ▼
┌────────────────────────────────────────────────────────────────────┐
│                    EXCHANGES / BROKERS / PAPER VENUE               │
│ Crypto exchange | MCX broker | XAUUSD paper feed | Testnet         │
└───────────────────────────────┬────────────────────────────────────┘
                                │
                                ▼
┌────────────────────────────────────────────────────────────────────┐
│                     PORTFOLIO & POSITION TRACKER                   │
│ Orders | Fills | Positions | Balances | Margin | Reconciliation    │
│ Exchange state is authoritative                                    │
└───────────────────────────────┬────────────────────────────────────┘
                                │
              ┌─────────────────┼─────────────────┐
              ▼                 ▼                 ▼
┌──────────────────┐ ┌──────────────────┐ ┌────────────────────────┐
│    PERSISTENCE   │ │ LOGGING / METRICS│ │ ALERTING / MONITORING  │
│ Orders, fills,   │ │ Structured logs  │ │ Health checks          │
│ positions,       │ │ Audit events     │ │ Telegram / email       │
│ signals, risk    │ │ Performance data │ │ Incident escalation    │
└──────────────────┘ └──────────────────┘ └────────────────────────┘
```

## 2.3 Data Layer

### Responsibilities

- Connect to REST and WebSocket APIs.
- Subscribe to trades, order books, candles, balances and order updates.
- Build candles from tick or trade data where required.
- Store raw and normalised market data.
- Detect missing, duplicated, delayed or out-of-order events.
- Validate timestamps, prices, quantities and symbols.
- Maintain venue-specific instrument metadata.
- Provide replay capability for backtesting and incident reconstruction.

### Data validation checks

| Check | Failure action |
|---|---|
| Timestamp is stale | Mark feed unhealthy; stop new trades |
| Candle sequence has gaps | Rebuild from REST or reject signal |
| Duplicate event received | Deduplicate by venue event ID |
| Price is zero or negative | Reject event and alert |
| Quantity is invalid | Reject event and alert |
| Bid is greater than ask beyond tolerance | Mark book invalid |
| Spread exceeds strategy limit | Reject new trade |
| Symbol metadata changes | Reload instrument specification |
| Clock drift exceeds threshold | Halt order submission |
| WebSocket disconnects | Reconnect, backfill and reconcile |

### Candle construction

Candles must be built from completed intervals. A strategy must not use a partially formed candle as if it were final unless the strategy is explicitly designed and tested for intrabar execution.

Each candle should store:

```text
symbol
timeframe
open_time
close_time
open
high
low
close
volume
trade_count
source
is_complete
received_at
```

Backtests must use the same candle-boundary rules as live trading.

## 2.4 Strategy Engine

The strategy engine evaluates market state and emits structured trade intents.

A trade intent should contain:

```json
{
  "intent_id": "uuid",
  "strategy_id": "gold_trend_v1",
  "strategy_version": "1.0.0",
  "symbol": "MCX_GOLD",
  "side": "BUY",
  "intent_type": "OPEN_POSITION",
  "reference_price": "0000.00",
  "stop_price": "0000.00",
  "target_price": "0000.00",
  "signal_time": "2026-01-01T00:00:00Z",
  "candle_close_time": "2026-01-01T00:00:00Z",
  "reason_code": "TREND_BREAKOUT",
  "metadata": {}
}
```

The strategy must not specify final order quantity unless quantity is merely a requested maximum. Final quantity belongs to the risk engine.

Strategies must not:

- Hold exchange API secrets.
- Call order endpoints.
- Modify risk limits.
- Override kill-switch state.
- Access production credentials.
- Write directly to position tables.
- Suppress risk rejection events.

## 2.5 Risk Engine

The risk engine is the gatekeeper between strategy intent and execution.

### Pre-trade checks

Every intent must pass:

1. Strategy is enabled.
2. Environment permits trading.
3. Kill switch is not active.
4. Market data is fresh and valid.
5. Instrument is approved.
6. Trading session is open.
7. News blackout is not active.
8. Daily and weekly loss limits have capacity.
9. Drawdown state permits the requested risk.
10. Maximum trades per day has not been reached.
11. Cooldown rules are satisfied.
12. Existing position does not conflict with the intent.
13. Aggregate open risk has capacity.
14. Correlated-cluster risk has capacity.
15. Leverage and margin limits have capacity.
16. Stop price is valid.
17. Reward-to-risk meets the strategy minimum.
18. Spread and liquidity are acceptable.
19. Order value is within limits.
20. Quantity satisfies venue minimums and increments.
21. Account balance and margin are sufficient.
22. No duplicate intent or order exists.
23. Configuration version is approved.

### Risk decision output

```json
{
  "intent_id": "uuid",
  "decision": "APPROVED",
  "approved_quantity": "0.01000000",
  "planned_risk": "500.00",
  "risk_fraction": "0.005",
  "stop_price": "0000.00",
  "target_price": "0000.00",
  "decision_time": "2026-01-01T00:00:00Z",
  "checks_passed": [],
  "rejection_reasons": []
}
```

Possible decisions:

- `APPROVED`
- `APPROVED_RESIZED`
- `REJECTED`
- `DEFERRED`
- `REDUCE_ONLY`

Every rejection must be persisted with a machine-readable reason code.

## 2.6 Execution Layer

The execution layer converts approved risk decisions into venue orders.

### Responsibilities

- Validate order parameters again immediately before submission.
- Generate deterministic client order IDs.
- Apply rate limits.
- Submit orders through venue adapters.
- Track acknowledgements, rejections, fills and cancellations.
- Handle partial fills.
- Prevent duplicate submissions.
- Monitor slippage.
- Cancel stale orders.
- Place or verify protective stops.
- Reconcile order state with the venue.
- Escalate unknown order states.

### Idempotency

Each order must have a unique client order ID derived from stable identifiers:

```text
client_order_id = hash(
    environment
    + strategy_id
    + intent_id
    + order_purpose
    + sequence_number
)
```

If a submission times out, the execution layer must query the venue by client order ID before retrying. It must not blindly submit a second order.

### Retry policy

Retries are permitted only when the previous outcome is known to be unsuccessful or when idempotency can be verified.

| Failure | Correct response |
|---|---|
| Network timeout before acknowledgement | Query order status; do not immediately resubmit |
| Explicit venue rejection | Record reason; retry only if transient and policy permits |
| Rate-limit response | Back off and respect venue headers |
| Invalid price or quantity | Do not retry without correction |
| Insufficient balance | Reject and alert |
| Partial fill | Update position; manage remainder according to policy |
| Unknown state | Halt new orders for that instrument and reconcile |
| Exchange maintenance | Stop new trades; monitor protective orders |

### Slippage control

The execution layer should enforce:

```text
Maximum acceptable slippage =
    Minimum of configured percentage and configured price distance
```

If market price moves beyond tolerance before execution:

- Cancel or do not submit the order.
- Return the intent for re-evaluation.
- Do not chase price.
- Recalculate quantity if entry price changes materially.

## 2.7 Portfolio and Position Tracker

The tracker maintains the system's view of:

- Balances.
- Open orders.
- Partial fills.
- Positions.
- Average entry prices.
- Realised and unrealised P&L.
- Margin.
- Fees.
- Funding.
- Protective stops.
- Risk exposure.

The exchange or broker is authoritative. Internal records are a reconciled representation, not the truth by assertion.

### Reconciliation process

At startup and at scheduled intervals:

1. Fetch balances.
2. Fetch open orders.
3. Fetch positions.
4. Fetch recent fills.
5. Compare venue state with internal state.
6. Resolve differences using venue records.
7. Quarantine unknown positions or orders.
8. Block new trades until reconciliation succeeds.

### Startup rule

```text
No reconciliation = no trading.
```

The bot must not resume trading after a crash until it has verified:

- Open positions.
- Open orders.
- Protective stops.
- Balances.
- Margin.
- Last processed event sequence.
- Kill-switch state.
- Approved configuration.

## 2.8 Persistence

### Database schema sketch

```sql
CREATE TABLE strategies (
    strategy_id TEXT PRIMARY KEY,
    version TEXT NOT NULL,
    config_hash TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE signals (
    signal_id TEXT PRIMARY KEY,
    strategy_id TEXT NOT NULL,
    strategy_version TEXT NOT NULL,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    signal_time TIMESTAMP NOT NULL,
    candle_close_time TIMESTAMP,
    reference_price NUMERIC,
    stop_price NUMERIC,
    target_price NUMERIC,
    reason_code TEXT,
    payload_json JSONB,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE trade_intents (
    intent_id TEXT PRIMARY KEY,
    signal_id TEXT,
    strategy_id TEXT NOT NULL,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    intent_type TEXT NOT NULL,
    status TEXT NOT NULL,
    payload_json JSONB NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE risk_decisions (
    risk_decision_id TEXT PRIMARY KEY,
    intent_id TEXT NOT NULL,
    decision TEXT NOT NULL,
    approved_quantity NUMERIC,
    planned_risk NUMERIC,
    risk_fraction NUMERIC,
    rejection_reasons JSONB,
    checks_json JSONB,
    decided_at TIMESTAMP NOT NULL
);

CREATE TABLE orders (
    order_id TEXT PRIMARY KEY,
    client_order_id TEXT UNIQUE NOT NULL,
    exchange_order_id TEXT,
    intent_id TEXT,
    venue TEXT NOT NULL,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    order_type TEXT NOT NULL,
    quantity NUMERIC NOT NULL,
    price NUMERIC,
    stop_price NUMERIC,
    status TEXT NOT NULL,
    purpose TEXT NOT NULL,
    submitted_at TIMESTAMP,
    updated_at TIMESTAMP NOT NULL,
    raw_response JSONB
);

CREATE TABLE fills (
    fill_id TEXT PRIMARY KEY,
    exchange_fill_id TEXT,
    order_id TEXT NOT NULL,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    quantity NUMERIC NOT NULL,
    price NUMERIC NOT NULL,
    fee_amount NUMERIC,
    fee_currency TEXT,
    filled_at TIMESTAMP NOT NULL,
    raw_payload JSONB
);

CREATE TABLE positions (
    position_id TEXT PRIMARY KEY,
    venue TEXT NOT NULL,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    quantity NUMERIC NOT NULL,
    average_entry_price NUMERIC,
    realised_pnl NUMERIC DEFAULT 0,
    unrealised_pnl NUMERIC DEFAULT 0,
    planned_risk NUMERIC,
    stop_order_id TEXT,
    status TEXT NOT NULL,
    opened_at TIMESTAMP,
    closed_at TIMESTAMP,
    updated_at TIMESTAMP NOT NULL
);

CREATE TABLE risk_events (
    risk_event_id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    symbol TEXT,
    strategy_id TEXT,
    details JSONB,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE account_snapshots (
    snapshot_id TEXT PRIMARY KEY,
    venue TEXT NOT NULL,
    equity NUMERIC NOT NULL,
    available_balance NUMERIC,
    margin_used NUMERIC,
    unrealised_pnl NUMERIC,
    realised_pnl_day NUMERIC,
    drawdown_pct NUMERIC,
    captured_at TIMESTAMP NOT NULL
);

CREATE TABLE system_events (
    event_id TEXT PRIMARY KEY,
    component TEXT NOT NULL,
    event_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    details JSONB,
    created_at TIMESTAMP NOT NULL
);
```

Financial values should use decimal types, not binary floating-point, in persistent accounting records.

### Persistence rules

- Write the intent before risk evaluation.
- Write the risk decision before execution.
- Write the order record before or atomically with submission workflow.
- Never delete financial records to correct errors; append correcting events.
- Preserve raw venue responses for audit and debugging.
- Back up the database.
- Test restoration.
- Separate paper and live databases or enforce strict environment partitioning.

## 2.9 Logging, Monitoring and Alerting

### Structured logging

Logs should be machine-readable JSON with fields such as:

```json
{
  "timestamp": "2026-01-01T00:00:00Z",
  "level": "INFO",
  "component": "risk_engine",
  "event": "intent_rejected",
  "intent_id": "uuid",
  "strategy_id": "gold_trend_v1",
  "symbol": "MCX_GOLD",
  "reason_code": "DAILY_LOSS_LIMIT",
  "environment": "paper"
}
```

Secrets, API keys, signatures and full authentication headers must never be logged.

### Health checks

Monitor:

- Process heartbeat.
- WebSocket connection age.
- Last market-data timestamp.
- Last successful REST request.
- Database connectivity.
- Disk space.
- Memory and CPU.
- Clock drift.
- Order acknowledgement latency.
- Reconciliation status.
- Kill-switch state.
- Strategy evaluation latency.
- Number of rejected orders.
- Unknown order states.

### Alerts

Critical alerts should be sent for:

- Kill-switch activation.
- Reconciliation failure.
- Unknown position.
- Missing protective stop.
- Daily loss limit reached.
- Hard drawdown reached.
- Exchange disconnection.
- Repeated order rejection.
- Authentication failure.
- Database failure.
- Unexpected configuration change.
- Margin threshold breach.

Telegram or email may be used for notification, but alerting must not be the only safety mechanism. The bot must protect capital even if the operator does not see the alert.

## 2.10 Configuration Management

Configuration should be version-controlled and separated by environment:

```text
config/
  base.yaml
  paper.yaml
  testnet.yaml
  live.yaml
  strategies/
    btc_strategy.yaml
    gold_strategy.yaml
  risk/
    default_risk.yaml
  venues/
    crypto_exchange.yaml
    mcx_broker.yaml
```

Configuration rules:

- Live configuration requires explicit approval.
- Configuration files must have version identifiers and hashes.
- Risk limits cannot be changed by strategy code.
- Secrets are not stored in configuration files.
- Production changes require restart and review.
- The running process must report its configuration hash.
- A mismatch between approved and running configuration blocks trading.
- Backtests must record the exact configuration used.

## 2.11 Event-Driven Versus Polling Design

| Design | Advantages | Disadvantages | Suitable use |
|---|---|---|---|
| Event-driven | Low latency, efficient, responsive | More complex state handling | WebSocket market data, order updates |
| Polling | Simpler, easier recovery | Higher latency, API load | Reconciliation, slow strategies |
| Hybrid | Responsive with periodic verification | Requires careful sequencing | Recommended for this project |

Recommended architecture:

- WebSocket events for market and order updates.
- REST polling for reconciliation and recovery.
- Scheduled jobs for snapshots, reports and health checks.
- Event sequence numbers and deduplication.
- A single-writer model for order state transitions.

## 2.12 Suggested Python Stack

| Component | Suggested technology | Rationale |
|---|---|---|
| Runtime | Python 3.11+ | Mature ecosystem and developer productivity |
| Concurrency | `asyncio` | Suitable for WebSocket and API-heavy workloads |
| Crypto venue access | CCXT where supported | Unified exchange abstraction; verify venue-specific behaviour |
| HTTP | `httpx` or venue SDK | Async support and explicit timeout control |
| Data analysis | `pandas`, `numpy` | Research and backtesting |
| Decimal arithmetic | `decimal.Decimal` | Safer financial calculations |
| Database | PostgreSQL for production; SQLite for early research | PostgreSQL offers stronger concurrency and durability |
| Scheduling | Custom asyncio scheduler or APScheduler | Periodic reconciliation and reporting |
| Configuration | YAML plus Pydantic validation | Human-readable config with schema enforcement |
| Logging | `structlog` or standard `logging` with JSON formatter | Structured, searchable logs |
| Testing | `pytest` | Unit, integration and simulation tests |
| Process management | systemd, Docker or a supervised process manager | Restart and health supervision |
| Secrets | Environment injection from a secret manager | Avoids secrets in source control |
| Backtesting | Custom event-driven engine | Must match live execution assumptions |

CCXT must not be treated as a guarantee of correct venue behaviour. Each exchange adapter requires venue-specific tests for:

- Symbol formats.
- Quantity precision.
- Price precision.
- Order types.
- Stop-order semantics.
- Partial fills.
- Rate limits.
- Error codes.
- WebSocket event formats.
- Testnet differences.

For MCX, the broker's official API or a maintained broker-specific adapter should be used. The architecture should isolate broker differences behind a venue adapter interface.

---

# 3. Safety Rules for Automated Trading

## 3.1 API Key Hygiene

### Mandatory rules

- Use trade-only API keys.
- Disable withdrawal permission.
- Disable transfer permission where possible.
- Restrict keys by IP address.
- Use separate keys for research, testnet, paper and live.
- Use separate keys for different venues.
- Never embed keys in source code.
- Never commit keys to Git.
- Never log keys or signed request headers.
- Rotate keys periodically.
- Rotate immediately after suspected exposure.
- Restrict production key access to the execution service.
- Maintain an inventory of key creation and rotation dates.
- Delete unused keys.

### Secrets storage

Acceptable approaches include:

- A dedicated secrets manager.
- Encrypted environment files with restricted permissions.
- Operating-system credential stores.
- Cloud secret-management services.

Unacceptable approaches:

- Plain-text keys in code.
- Keys in screenshots.
- Keys in chat messages.
- Keys in shared documents.
- Production keys on an unsecured laptop.
- The same key across paper and live environments.

### IP whitelisting

The execution host should use a stable outbound IP where the venue supports IP restriction. If the IP changes, trading must stop until the whitelist is updated through the venue's secure process.

## 3.2 Testnet-First Workflow

### Stage 1 — Unit and integration testing

Purpose:

- Validate calculations.
- Test order-state transitions.
- Simulate API failures.
- Verify risk rejections.
- Test database recovery.

Exit criteria:

- Position-sizing tests pass.
- Kill-switch tests pass.
- Duplicate-order tests pass.
- Reconciliation tests pass.
- Failure-injection tests pass.

### Stage 2 — Backtesting

Purpose:

- Evaluate strategy logic on historical data.
- Model fees, spread and slippage.
- Test parameter sensitivity.
- Identify obvious defects.

Exit criteria:

- No look-ahead bias.
- Realistic transaction costs included.
- Out-of-sample results reviewed.
- Walk-forward testing completed.
- Results remain plausible under adverse cost assumptions.

### Stage 3 — Exchange testnet

Purpose:

- Validate API integration.
- Test order submission and cancellation.
- Test partial fills and error handling.
- Verify WebSocket behaviour.

Exit criteria:

- Orders reconcile correctly.
- Duplicate submission is prevented.
- Protective stops behave as expected.
- Restart recovery succeeds.
- Venue error handling is documented.

Testnet liquidity and behaviour may differ materially from live markets.

### Stage 4 — Paper trading

Paper trading uses live market data and simulated execution with fake money.

Purpose:

- Validate live data handling.
- Measure signal timing.
- Compare simulated fills with market conditions.
- Test monitoring and alerts.
- Observe strategy behaviour across market regimes.

Exit criteria:

- Minimum predefined paper-trading period completed.
- Sufficient trades observed.
- No unresolved reconciliation defects.
- Risk limits operated correctly.
- Simulated slippage and fees remained plausible.
- Operator reviewed every material incident.

### Stage 5 — Tiny live capital

Purpose:

- Validate real execution with capital whose total loss is acceptable.
- Measure actual slippage, fees and latency.
- Test broker or exchange statements and tax records.

Exit criteria:

- Real fills match internal records.
- Protective orders work.
- Kill switch works.
- Withdrawal and deposit records reconcile.
- Tax and accounting exports are usable.
- No unexplained orders or positions.

### Stage 6 — Controlled scaling

Capital may be increased only after predefined gates are met.

Scaling gates should include:

- Minimum live duration.
- Minimum completed trade count.
- Maximum permitted drawdown.
- Reconciliation accuracy.
- Operational incident review.
- Slippage within tolerance.
- No risk-limit breaches caused by software defects.
- Strategy performance consistent with research assumptions.

Capital increases should be incremental. A profitable short period is not sufficient evidence for rapid scaling.

## 3.3 Order Validation

Before submission, the execution layer must validate:

| Validation | Rule |
|---|---|
| Symbol | Must be on the approved instrument list |
| Side | Must match approved risk decision |
| Quantity | Must be positive and within venue increments |
| Price | Must be within sanity band around reference price |
| Notional | Must not exceed order-value limit |
| Stop price | Must be on the correct side of entry |
| Target price | Must be on the correct side of entry |
| Balance | Must be sufficient |
| Margin | Must remain within limit after order |
| Market status | Venue must be accepting orders |
| Data age | Reference price must be fresh |
| Duplicate | Client order ID must not already exist |
| Rate limit | Submission must remain within venue limits |
| Environment | Live orders only from live environment |
| Kill switch | Must not prohibit the order |

### Price sanity bands

A reference-price band prevents fat-finger and stale-data orders:

```text
Buy limit price <= Reference price × (1 + Maximum deviation)
Sell limit price >= Reference price × (1 - Maximum deviation)
```

The maximum deviation should be instrument- and strategy-specific. It must account for spread and volatility.

### Duplicate-order protection

Use:

- Unique client order IDs.
- Database uniqueness constraints.
- Idempotency keys where supported.
- Pre-submission order-state lookup.
- Single execution writer per account or instrument.
- Locks around order submission.
- Post-timeout status queries before retry.

### Rate-limit handling

The execution layer must:

- Track venue rate limits.
- Respect `Retry-After` headers.
- Apply exponential backoff with jitter.
- Prioritise cancellations and risk-reducing orders.
- Stop new entries when rate-limit capacity is uncertain.
- Alert on repeated throttling.

## 3.4 Failure Handling

### Exchange downtime

Response:

1. Stop new entries.
2. Preserve internal state.
3. Attempt to verify open orders and positions.
4. Alert the operator.
5. Resume only after venue health and reconciliation are confirmed.

Protective stops held by the venue may continue to operate during bot downtime, but this must be verified by product and venue.

### WebSocket disconnects

Response:

1. Mark data stale.
2. Stop new trades if freshness thresholds are exceeded.
3. Reconnect with backoff.
4. Backfill missing data through REST.
5. Reconcile orders and positions.
6. Resume only after sequence integrity is restored.

### Partial fills

The system must:

- Update position quantity after each fill.
- Recalculate remaining planned risk.
- Adjust or replace protective stops.
- Track average entry price.
- Decide whether the unfilled remainder remains valid.
- Cancel stale remainders according to strategy policy.
- Prevent the original full-size stop from remaining attached to a smaller filled position incorrectly.

### Rejected orders

Rejections must be classified:

| Rejection type | Action |
|---|---|
| Invalid parameters | Correct logic; do not retry unchanged |
| Insufficient balance | Reject intent and alert |
| Market closed | Defer or cancel intent |
| Rate limit | Back off |
| Price outside band | Re-evaluate signal |
| Venue maintenance | Stop new trades |
| Unknown rejection | Halt instrument and investigate |

### Clock drift

Trading systems depend on accurate time for:

- Candle boundaries.
- API signatures.
- Order sequencing.
- News blackouts.
- Session rules.
- Log correlation.

Controls:

- Synchronise the host clock using NTP.
- Monitor offset continuously.
- Halt order submission if drift exceeds a configured threshold, such as 1 second for API-sensitive systems.
- Store timestamps in UTC.
- Record both venue time and local receipt time.

### Crash recovery

On restart, the bot must:

1. Load approved configuration.
2. Verify configuration hash.
3. Load kill-switch state.
4. Connect in read-only reconciliation mode.
5. Fetch balances, orders, positions and recent fills.
6. Compare venue state with database state.
7. Resolve or quarantine discrepancies.
8. Verify protective stops.
9. Rebuild market-data state.
10. Enable trading only after all checks pass.

### Dead-man's switch and heartbeat

Each critical component should publish a heartbeat.

If the execution component stops reporting:

- The supervisor alerts the operator.
- New orders are blocked.
- The system enters `STOP_NEW_TRADES` or `REDUCE_ONLY`.
- Venue-native protective orders remain the primary position protection.

A dead-man's switch may cancel open non-protective orders if the bot loses contact. It must not cancel protective stops unless a controlled flatten procedure is active.

## 3.5 Pre-Live Checklist

1. Strategy logic is documented and version-controlled.
2. Backtest uses completed candles only.
3. Backtest includes fees, spread, slippage and relevant taxes or withholding cash-flow effects.
4. Out-of-sample testing is complete.
5. Walk-forward testing is complete.
6. Paper trading has run for the predefined minimum period.
7. Paper-trading trade count is sufficient for preliminary evaluation.
8. Position sizing uses decimal arithmetic.
9. Risk per trade is capped at the approved limit.
10. Daily and weekly loss limits are implemented.
11. Drawdown circuit-breakers are implemented.
12. Correlation and aggregate-risk limits are implemented.
13. Kill switch has been tested in every mode.
14. API keys are trade-only with withdrawals disabled.
15. API keys are IP-restricted where supported.
16. Secrets are stored outside source control.
17. Duplicate-order protection has been tested.
18. Partial-fill handling has been tested.
19. Restart reconciliation has been tested.
20. WebSocket failure recovery has been tested.
21. Clock-drift protection is active.
22. Protective stops are verified after every fill.
23. Alerts have been tested.
24. Database backups and restoration have been tested.
25. Paper and live environments are fully separated.
26. Live configuration hash matches the approved configuration.
27. Maximum live capital is defined and affordable to lose.
28. Tax and accounting record exports have been tested.
29. Regulatory and broker requirements have been verified.
30. A manual emergency exit procedure is documented.
31. The operator can revoke API keys immediately.
32. Live trading requires explicit manual enablement.

---

# 4. Trader Psychology as System Rules

Psychology cannot be eliminated from trading. It must be constrained by system design.

## 4.1 Revenge Trading Controls

Revenge trading is the attempt to recover losses quickly by increasing size, frequency or risk.

### Required controls

```yaml
cooldown:
  after_consecutive_losses: 3
  pause_minutes: 120

  after_daily_loss_limit:
    action: stop_for_day

  size_increase_after_loss:
    allowed: false

  martingale:
    allowed: false

  averaging_down_to_recover:
    allowed: false
```

Rules:

- After three consecutive losses, pause new entries for a predefined period.
- After the daily loss limit is reached, stop for the day.
- Position size must never increase because the previous trade lost.
- Losses must not create a "recovery target" for subsequent trades.
- The bot must not raise risk limits during a drawdown.
- Manual restart after a cooldown does not reset daily or weekly loss accounting.

### Martingale prohibition

A martingale system increases position size after losses, commonly doubling exposure to recover prior losses with one win.

Illustrative sequence with a 1% initial risk and doubling after every loss:

| Loss number | Risk on trade | Cumulative planned loss |
|---:|---:|---:|
| 1 | 1% | 1% |
| 2 | 2% | 3% |
| 3 | 4% | 7% |
| 4 | 8% | 15% |
| 5 | 16% | 31% |
| 6 | 32% | 63% |

This simplified table ignores compounding and execution costs. It demonstrates the structural problem: a short losing sequence creates extreme exposure.

Martingale does not remove risk. It converts frequent small losses into a smaller probability of catastrophic loss.

### Averaging down prohibition

Averaging down means adding to a losing position to improve the average entry price.

It is prohibited when used to recover losses or avoid accepting invalidation.

A strategy may scale into a position only if:

- The scaling plan existed before entry.
- Total planned risk was calculated before the first entry.
- The aggregate position remains within the original risk budget.
- The invalidation stop remains valid.
- The strategy was backtested with the scaling rule.

Adding exposure after price moves against the position without a precomputed aggregate risk budget is not position management; it is uncontrolled risk expansion.

## 4.2 Overtrading Controls

Overtrading increases costs, operational errors and exposure to noise.

Controls:

| Control | Conservative default |
|---|---:|
| Maximum trades per day | 3–5 |
| Minimum time between new trades | 15–60 minutes, strategy-dependent |
| Maximum trades per instrument per day | 2 |
| Maximum trades after consecutive losses | 0 during cooldown |
| Minimum signal quality | Strategy-defined threshold |
| Minimum reward-to-risk | Strategy-defined, commonly at least 1.5 |
| Maximum spread | Strategy-defined |
| Minimum liquidity | Strategy-defined |

Additional controls:

- Do not trade every indicator fluctuation.
- Require completed-candle confirmation where applicable.
- Reject signals generated from stale data.
- Reject signals that appear only because parameters were changed.
- Prevent multiple strategies from entering the same instrument simultaneously without aggregate-risk approval.
- Record rejected signals to identify excessive signal generation.

## 4.3 FOMO and Chasing Controls

FOMO appears in automated systems when parameters allow late entries, excessive slippage or trades outside the tested strategy.

Controls:

- Maximum entry deviation from signal price.
- Maximum slippage tolerance.
- Limit orders where appropriate.
- No market order if spread exceeds threshold.
- No entry after price has moved beyond the valid entry zone.
- No widening of stops to accommodate a late entry.
- No increase in size because a move appears strong.
- No manual override to "catch" a missed trade.

### News blackouts

Gold and crypto can react sharply to macroeconomic releases and exchange-specific events.

Configurable blackout windows should cover:

- US Consumer Price Index.
- US Producer Price Index.
- US Non-Farm Payrolls.
- FOMC decisions and press conferences.
- Major central-bank announcements.
- Exchange maintenance or critical incidents.
- Contract expiry periods where applicable.

Example configuration:

```yaml
news_blackout:
  enabled: true
  events:
    - US_CPI
    - US_NFP
    - FOMC
  minutes_before: 15
  minutes_after: 30
  action: block_new_entries
  existing_positions: manage_with_existing_stops
```

Blackout rules must be based on a reliable economic calendar and synchronised clock. The calendar source and timezone handling must be tested.

A blackout does not require closing existing positions automatically. It blocks new exposure unless a tested event-specific strategy explicitly permits trading.

## 4.4 Tilt Protection and Change Control

Tilt is a state of impaired judgement caused by losses, missed opportunities or frustration.

The system must assume tilt will occur and prevent it from altering risk controls.

### Non-overridable controls

During a live session, the operator must not be able to:

- Increase per-trade risk.
- Increase daily or weekly loss limits.
- Disable the kill switch.
- Remove correlation limits.
- Increase maximum leverage.
- Disable news blackouts.
- Cancel protective stops without a controlled replacement.
- Reset drawdown accounting.
- Change strategy parameters to justify a trade.

### Parameter change procedure

Any material parameter change requires:

1. Stop live trading.
2. Document the reason for the change.
3. Update configuration under version control.
4. Run relevant tests.
5. Backtest or paper-trade the change where required.
6. Review risk impact.
7. Approve the new configuration hash.
8. Restart the bot.
9. Record the change in the audit log.

Emergency risk reductions may be permitted immediately. Emergency risk increases must not be.

### Human override policy

Permitted human actions during live operation:

- Activate kill switch.
- Stop new trades.
- Reduce position size.
- Close positions through controlled procedures.
- Revoke API keys.
- Stop the bot.

Prohibited human actions:

- Force a trade rejected by the risk engine.
- Increase size after losses.
- Move a stop farther away to avoid a loss.
- Disable loss limits.
- Reset a hard halt without review.
- Trade manually in the same account without recording the activity in the risk system.

Manual trades in the same account can corrupt bot accounting and aggregate-risk calculations. They should be prohibited or performed in a separate account.

---

# 5. Capital & Expectations Reality Check

## 5.1 What Professional Results Actually Look Like

Professional trading performance is usually less dramatic and more uneven than retail marketing suggests.

A viable system may have:

- Win rate between 40% and 60%.
- Average win larger than average loss.
- Extended losing sequences.
- Months of flat or negative performance.
- Annual drawdowns of 10%–25% or more.
- Returns dependent on market regime.
- Significant operational and tax costs.

These are general characteristics, not targets or promises.

### Win rate and reward-to-risk

| Win rate | Average win | Average loss | Expectancy before costs |
|---:|---:|---:|---:|
| 40% | 2.0R | 1.0R | +0.20R |
| 50% | 1.5R | 1.0R | +0.25R |
| 60% | 1.0R | 1.0R | +0.20R |
| 60% | 0.7R | 1.0R | +0.02R |
| 70% | 0.5R | 1.0R | +0.05R |
| 90% | 0.1R | 1.0R | -0.01R |

Costs reduce every expectancy figure.

### Why a 90% win rate can be a red flag

A very high win rate may indicate:

- Small profits are taken quickly.
- Losses are allowed to become very large.
- Stops are absent or excessively wide.
- Martingale or averaging-down is being used.
- The backtest excludes losing trades.
- The sample period is unusually favourable.
- The strategy sells tail risk.
- Unrealised losses are excluded from reported performance.

A system can win most trades and still lose money if its rare losses are sufficiently large.

Example:

```text
90 wins × 0.1R = +9R
10 losses × 1.0R = -10R
Net = -1R before costs
```

Win rate alone is not a measure of quality.

## 5.2 Performance Metrics

### Sharpe ratio

The Sharpe ratio measures excess return relative to total return volatility:

```text
Sharpe ratio =
    (Average portfolio return - Risk-free rate)
    / Standard deviation of portfolio returns
```

It is useful for comparing return consistency, but it penalises upside and downside volatility equally.

### Sortino ratio

The Sortino ratio focuses on harmful downside volatility:

```text
Sortino ratio =
    (Average portfolio return - Target return)
    / Downside deviation
```

It is often more relevant for trading systems with asymmetric returns.

### Calmar ratio

The Calmar ratio compares annualised return with maximum drawdown:

```text
Calmar ratio =
    Annualised return
    / Absolute maximum drawdown
```

It is sensitive to the selected measurement period and to a single severe drawdown.

### Additional required metrics

The research system should report:

- Net profit after all costs.
- Maximum drawdown.
- Drawdown duration.
- Win rate.
- Average win and average loss.
- Profit factor.
- Expectancy in R.
- Number of trades.
- Largest winning trade.
- Largest losing trade.
- Consecutive losses.
- Exposure time.
- Turnover.
- Fees as a percentage of gross profit.
- Slippage as a percentage of planned risk.
- Performance by month, year, instrument and regime.
- Longest period without a new equity high.

No single metric establishes that a strategy is safe or profitable.

## 5.3 Backtest Versus Live Trading

A backtest is a simulation under assumptions. It is not evidence that live trading will reproduce the result.

### Overfitting

Overfitting occurs when parameters are adjusted until they fit historical noise rather than a durable market effect.

Warning signs:

- Many parameters.
- Narrow profitable parameter ranges.
- Performance collapses with small parameter changes.
- Rules depend on specific historical dates.
- Results improve every time a losing trade is excluded.
- The strategy has been repeatedly redesigned after viewing test results.

Controls:

- Limit parameter count.
- Test parameter neighbourhoods.
- Use out-of-sample data.
- Use walk-forward analysis.
- Prefer simple rules.
- Record every experiment.
- Penalise complexity.

### Look-ahead bias

Look-ahead bias occurs when a backtest uses information unavailable at the decision time.

Examples:

- Using the completed candle close to enter earlier in the same candle.
- Using revised economic data.
- Using future contract specifications.
- Selecting instruments based on later success.
- Using indicators calculated with future bars.

Controls:

- Generate signals only after candle completion.
- Execute at the next tradable price.
- Store data as it was available at the time.
- Test event ordering carefully.

### Survivorship bias

Survivorship bias occurs when failed instruments, delisted tokens or discontinued contracts are excluded from historical data.

Crypto backtests are especially vulnerable because many tokens lose liquidity or disappear.

Controls:

- Include delisted instruments where data is available.
- Use point-in-time instrument universes.
- Record listing and delisting dates.
- Avoid selecting only currently successful assets.

### Fees, spread and slippage

Backtests must model:

- Entry fees.
- Exit fees.
- Bid-ask spread.
- Slippage.
- Partial fills.
- Minimum order sizes.
- Quantity increments.
- Funding costs where applicable.
- Taxes and withholding cash-flow effects.
- Market impact for larger orders.

A strategy that is profitable only under zero-cost assumptions is not viable.

### Walk-forward analysis

Walk-forward testing repeatedly:

1. Optimises or selects parameters on an earlier period.
2. Tests them on the following unseen period.
3. Moves the window forward.
4. Repeats the process.

This reduces, but does not eliminate, overfitting.

### Out-of-sample testing

The final out-of-sample period must remain untouched during strategy development. If it is repeatedly inspected and used to redesign the strategy, it is no longer genuinely out of sample.

### Paper-trading duration

Minimum paper-trading requirements should include both time and trade count.

Conservative starting gates:

| Strategy frequency | Minimum paper period | Minimum completed trades |
|---|---:|---:|
| Intraday | 6–8 weeks | 50–100 |
| Swing | 3–6 months | 30–50 |
| Low-frequency | 6–12 months | 20–30 |

These are research gates, not proof of profitability. A strategy may require longer if market conditions during paper trading are unrepresentative.

### Statistical significance

A small number of trades cannot reliably establish edge.

As a rough guide:

| Completed trades | Interpretation |
|---:|---|
| Under 30 | Very weak evidence |
| 30–100 | Preliminary evidence |
| 100–300 | More useful, but still regime-dependent |
| 300+ | Stronger sample, provided trades are not highly correlated |

Trade count alone is insufficient. One hundred correlated trades during one market event may contain less information than thirty independent trades across different regimes.

The system should calculate confidence intervals for win rate and expectancy where practical. If the lower confidence bound for expectancy is negative, live deployment is not justified.

## 5.4 Capital Reality

### Minimum sensible capital

There is no universal minimum capital. It depends on:

- Instrument minimum order size.
- Contract multiplier.
- Margin requirement.
- Stop distance.
- Fees.
- Risk per trade.
- Maximum drawdown tolerance.
- Tax and withholding effects.
- Ability to diversify or limit correlation.

Capital is too small if:

- One minimum-size trade risks more than the permitted percentage.
- Fees consume an excessive share of planned risk.
- A normal losing sequence makes minimum order sizes unusable.
- Margin requirements force excessive leverage.
- The account cannot tolerate the strategy's expected drawdown.

### Why testnet and paper trading are mandatory

Testnet and paper trading expose defects without financial loss.

They validate:

- API behaviour.
- Order lifecycle.
- Data integrity.
- Risk controls.
- Reconciliation.
- Alerting.
- Restart recovery.
- Accounting.
- Operator procedures.

Skipping these stages converts software defects into financial losses.

### Total loss possibility

Total loss of live trading capital is a real possible outcome.

This can occur through:

- Strategy failure.
- Market gaps.
- Exchange failure.
- Broker failure.
- Software defects.
- Credential compromise.
- Regulatory changes.
- Liquidity disappearance.
- Operator error.

Live capital must therefore be limited to an amount whose complete loss would not impair essential financial obligations.

## 5.5 India-Specific Considerations

This section is general research information, not tax or legal advice. Indian tax and regulatory rules change, and the builder should verify the current position with a Chartered Accountant and, where necessary, legal counsel.

### 5.5.1 Crypto Virtual Digital Asset taxation

Under the Indian framework applicable to Virtual Digital Assets (VDAs):

- Gains from VDA transfers are generally taxed at 30%, plus applicable surcharge and cess.
- A 1% tax deducted at source (TDS) generally applies to specified VDA transfer consideration.
- VDA losses are subject to restrictive set-off rules.
- VDA losses cannot be carried forward.
- Only the cost of acquisition is generally permitted as a deduction in computing taxable VDA gains.
- Trading fees and operating expenses must not automatically be assumed deductible for VDA tax computation.
- Reporting obligations may include Schedule VDA in the income-tax return.

The precise treatment depends on the transaction structure, taxpayer status, exchange arrangement and current law.

**Verify current position:** Income Tax Department guidance, Finance Act amendments and a CA experienced in VDA taxation.

### 5.5.2 Effect of 1% TDS on high-frequency strategies

TDS is generally calculated on transfer consideration, not merely on profit. For an automated strategy with frequent sells, withholding can create a significant cash-flow drag even when final tax liability is lower.

Arithmetic example:

```text
Assumptions:
- 100 sell transactions in a month
- Average sale consideration per transaction: ₹10,000
- TDS rate: 1%

Monthly sale consideration:
100 × ₹10,000 = ₹10,00,000

Monthly TDS withheld:
₹10,00,000 × 1% = ₹10,000
```

**Illustrative TDS cash-flow drag — 100 sell transactions**
Arithmetic example only; not a performance or tax-liability forecast.

| Metric | Value |
|---|---:|
| Sell transactions | 100 |
| Average sale consideration | ₹10,000 |
| Monthly sale consideration | ₹10,00,000 |
| TDS withheld | ₹10,000 |
| Starting paper capital | ₹1,00,000 |
| TDS as percentage of starting capital | 10.0% |
| Remaining liquid capital before trading P&L and other costs | ₹90,000 |
| Annual TDS at constant turnover | ₹1,20,000 |

Interactive model assumptions: Starting capital ₹1,00,000; Average sale value ₹10,000; Completed trading cycles per month 100. Outputs: Monthly TDS withheld ₹10,000; Percentage of starting capital 10.0%; Monthly sale consideration ₹10,00,000; Annual TDS at constant turnover ₹1,20,000; Remaining liquid capital ₹90,000. Excludes trading profits, losses, fees, reinvestment constraints, tax refunds and crypto-to-crypto withholding.

TDS may be creditable against final tax liability, subject to correct deduction, reporting and reconciliation. It is nevertheless unavailable as trading capital until adjusted or refunded through the applicable process.

High-frequency crypto strategies must therefore model:

- Gross turnover.
- TDS withheld per transaction.
- Timing of TDS credit.
- Capital locked in withholding.
- Final tax liability.
- Refund delay.
- Fees and GST where applicable.
- Loss set-off restrictions.

A strategy can appear profitable before tax and be uneconomic after tax and withholding cash-flow effects.

### 5.5.3 VDA record-keeping

For every VDA transaction, preserve:

- Date and time.
- Exchange or platform.
- Asset pair.
- Buy or sell direction.
- Quantity.
- Execution price.
- Gross consideration.
- Fees.
- TDS deducted.
- Net amount received or paid.
- Exchange order ID.
- Trade ID.
- Wallet or account identifier.
- Cost of acquisition.
- Transfer consideration.
- Counterparty or exchange reporting details where available.
- Bank deposit and withdrawal references.

Records should reconcile across:

- Exchange statements.
- Internal bot ledger.
- Bank statements.
- TDS records.
- Form 26AS or AIS where applicable.
- Income-tax return schedules.

### 5.5.4 Gold through MCX

MCX gold futures are INR-denominated, exchange-traded contracts operating within India's regulated commodity derivatives framework.

Important characteristics:

- Contracts have defined lot sizes.
- Margins are required.
- Contracts expire.
- Positions must be rolled, squared off or handled according to contract rules before expiry.
- Prices are quoted in INR.
- Trading occurs during exchange-defined sessions.
- Broker and exchange charges apply.
- Contract specifications can change and must be verified before deployment.

The bot must load current contract specifications from the broker or exchange rather than hardcoding lot size, tick size, margin or expiry rules.

### 5.5.5 Offshore XAUUSD and CFD caution

Offshore XAUUSD spot or CFD products differ legally and operationally from MCX gold futures.

For Indian residents, margin trading through offshore brokers and misuse of the Liberalised Remittance Scheme (LRS) are restricted. Offshore CFD and leveraged forex arrangements can create FEMA and regulatory exposure.

The legal-safe research approach is:

- Use MCX or another Indian-regulated route for live gold exposure.
- Use offshore XAUUSD data only for research or paper trading where lawful.
- Do not fund offshore margin accounts without specific legal advice.
- Do not assume that a foreign broker's acceptance of an Indian client makes the arrangement compliant.
- Verify broker authorisation and product legality independently.

**Verify current position:** Reserve Bank of India and FEMA guidance, SEBI and MCX circulars, and qualified Indian legal counsel.

### 5.5.6 Tax treatment of MCX gold trading

MCX commodity derivative income may be treated as non-speculative business income when the activity is conducted as a business, or under capital-gains principles depending on the facts, holding pattern and intent.

Frequent algorithmic trading is more likely to require business-income analysis, bookkeeping and possible audit consideration.

The builder should verify:

- Income classification.
- Applicable tax slab.
- Deductible expenses.
- GST on brokerage and services.
- Turnover computation.
- Audit thresholds.
- Advance-tax obligations.
- Loss set-off and carry-forward rules.

**Verify current position:** Income Tax Department guidance and a CA experienced in commodity derivatives.

### 5.5.7 Regulatory policy configuration

```yaml
regulatory_policy:
  jurisdiction: "IN"

  crypto:
    venue_policy: "indian_regulated_or_fiu_registered_only"
    require_tax_records: true
    model_vda_tds_cashflow: true
    model_vda_loss_restrictions: true

  gold:
    live_route: "MCX"
    offshore_xauusd_live: false
    offshore_xauusd_paper_only: true
    require_contract_spec_refresh: true

  verification:
    tax_professional_review_required: true
    legal_review_required_for_offshore: true
```

---

# 6. Recommended Default Risk Settings — Beginner, Conservative

## 6.1 Default Configuration Table

| Parameter | Default value | Rationale |
|---|---:|---|
| Environment | Paper | No live capital during research |
| Risk per trade | 0.50% | Conservative fixed-fractional risk |
| Maximum daily loss | 2.00% | Stops a poor session before severe damage |
| Maximum weekly loss | 4.00% | Prevents repeated daily losses from compounding |
| Risk-reduction drawdown | 5.00% | Reduces size before hard halt |
| Hard drawdown halt | 10.00% | Requires manual review |
| Maximum aggregate open risk | 1.50% | Limits simultaneous exposure |
| Maximum correlated-cluster risk | 1.00% | Prevents correlated positions acting as one oversized trade |
| Maximum concurrent positions | 2–3 | Keeps monitoring and reconciliation manageable |
| Maximum trades per day | 5 | Limits overtrading and costs |
| Maximum trades per instrument per day | 2 | Reduces repeated exposure to the same signal |
| Minimum minutes between trades | 30 | Reduces impulsive re-entry |
| Cooldown after consecutive losses | 3 losses → 2-hour pause | Interrupts revenge-trading patterns |
| Cooldown after daily loss limit | Stop for the day | Prevents recovery trading |
| Maximum leverage | 1.0× | Spot or fully collateralised exposure initially |
| ATR period | 14 | Common starting point for research |
| ATR stop multiple | 2.0× | Balanced initial research value; must be tested |
| Minimum reward-to-risk | 1.5 | Prevents structurally poor trades |
| Maximum spread | Strategy-specific | Avoids illiquid execution |
| Maximum slippage | Strategy-specific | Prevents chasing |
| News blackout | Enabled | Avoids scheduled gold volatility events |
| News blackout before event | 15 minutes | Prevents late entries |
| News blackout after event | 30 minutes | Allows initial repricing to settle |
| Time stop | Strategy-specific | Exits trades that fail to progress |
| Martingale | Disabled | Prevents exponential loss escalation |
| Averaging down | Disabled | Prevents uncontrolled exposure growth |
| Manual risk override | Disabled | Protects against tilt |
| Kill switch | Enabled | Independent safety control |
| Paper minimum duration | 6–8 weeks for intraday systems | Research gate before live consideration |
| Paper minimum trades | 50–100 for intraday systems | Preliminary statistical sample |
| Initial live capital | Amount affordable to lose entirely | Controls model and operational risk |

## 6.2 Reference YAML Configuration

```yaml
environment: paper

execution:
  adapter: paper
  allow_live_orders: false
  require_manual_live_enable: true

account:
  base_currency: INR
  initial_paper_capital: 100000

risk:
  risk_per_trade_pct: 0.50
  max_daily_loss_pct: 2.00
  max_weekly_loss_pct: 4.00
  risk_reduction_drawdown_pct: 5.00
  hard_drawdown_halt_pct: 10.00
  max_aggregate_open_risk_pct: 1.50
  max_correlated_cluster_risk_pct: 1.00
  max_concurrent_positions: 3
  max_trades_per_day: 5
  max_trades_per_instrument_per_day: 2
  min_minutes_between_trades: 30
  max_leverage: 1.0

  drawdown_response:
    - drawdown_pct: 3.00
      risk_multiplier: 0.50
    - drawdown_pct: 5.00
      risk_multiplier: 0.25
    - drawdown_pct: 7.50
      action: stop_new_trades
    - drawdown_pct: 10.00
      action: hard_halt

position_sizing:
  model: fixed_fractional_atr
  atr_period: 14
  atr_stop_multiplier: 2.0
  minimum_reward_to_risk: 1.5
  round_quantity_down: true
  include_fees_in_risk: true
  include_slippage_allowance: true

cooldown:
  consecutive_losses: 3
  pause_minutes: 120
  daily_loss_action: stop_for_day
  weekly_loss_action: stop_for_week
  martingale_enabled: false
  averaging_down_enabled: false
  size_increase_after_loss_enabled: false

news_blackout:
  enabled: true
  events:
    - US_CPI
    - US_NFP
    - FOMC
  minutes_before: 15
  minutes_after: 30
  action: block_new_entries

kill_switch:
  enabled: true
  triggers:
    daily_loss_limit: stop_new_trades
    weekly_loss_limit: stop_new_trades
    hard_drawdown: hard_halt
    reconciliation_failure: reduce_only
    stale_market_data: stop_new_trades
    unknown_position: reduce_only
    missing_protective_stop: reduce_only
    clock_drift: stop_new_trades
    repeated_order_rejections: stop_new_trades
  automatic_reset_from_hard_halt: false

execution_controls:
  max_slippage_pct: 0.10
  require_price_sanity_band: true
  require_client_order_id: true
  prevent_duplicate_orders: true
  retry_unknown_orders: false
  query_before_retry: true
  max_order_value_pct_of_equity: 25.0

paper_trading:
  minimum_weeks_intraday: 8
  minimum_completed_trades_intraday: 50
  require_reconciliation: true
  require_incident_review: true
```

The `max_order_value_pct_of_equity` limit is an additional notional safeguard. It does not replace planned-risk calculation.

## 6.3 Reference Position-Sizing Implementation

The following Python example demonstrates the required control logic. It is an engineering reference, not a complete production risk engine.

```python
from dataclasses import dataclass
from decimal import Decimal, ROUND_FLOOR


D = Decimal
ZERO = D("0")


@dataclass(frozen=True)
class SizingInput:
    equity: Decimal
    risk_fraction: Decimal
    entry_price: Decimal
    stop_price: Decimal
    contract_multiplier: Decimal
    quote_to_account_fx: Decimal
    round_trip_cost_per_unit: Decimal
    quantity_step: Decimal
    minimum_quantity: Decimal
    minimum_notional: Decimal
    max_position_notional: Decimal
    available_portfolio_risk: Decimal
    available_group_risk: Decimal
    available_daily_risk: Decimal
    available_weekly_risk: Decimal
    available_notional_budget: Decimal


@dataclass(frozen=True)
class SizingResult:
    approved: bool
    reason_code: str
    quantity: Decimal
    planned_risk: Decimal
    position_notional: Decimal
    risk_budget: Decimal
    effective_risk_per_unit: Decimal


def _round_down_to_step(value: Decimal, step: Decimal) -> Decimal:
    if step <= ZERO:
        raise ValueError("quantity step must be positive")

    steps = (value / step).to_integral_value(rounding=ROUND_FLOOR)
    return steps * step


def _rejected(
    reason_code: str,
    risk_budget: Decimal,
    effective_risk_per_unit: Decimal,
) -> SizingResult:
    return SizingResult(
        approved=False,
        reason_code=reason_code,
        quantity=ZERO,
        planned_risk=ZERO,
        position_notional=ZERO,
        risk_budget=risk_budget,
        effective_risk_per_unit=effective_risk_per_unit,
    )


def calculate_position_size(data: SizingInput) -> SizingResult:
    if any(
        value <= ZERO
        for value in (
            data.equity,
            data.risk_fraction,
            data.entry_price,
            data.stop_price,
            data.contract_multiplier,
            data.quote_to_account_fx,
            data.quantity_step,
        )
    ) or data.risk_fraction >= 1:
        return _rejected("INVALID_INPUT", ZERO, ZERO)

    stop_distance = abs(data.entry_price - data.stop_price)

    if stop_distance == ZERO:
        return _rejected("ZERO_STOP_DISTANCE", ZERO, ZERO)

    risk_budget = data.equity * data.risk_fraction

    effective_risk_per_unit = (
        stop_distance * data.contract_multiplier
        + data.round_trip_cost_per_unit
    ) * data.quote_to_account_fx

    if effective_risk_per_unit <= ZERO:
        return _rejected(
            "INVALID_EFFECTIVE_RISK",
            risk_budget,
            effective_risk_per_unit,
        )

    effective_risk_budget = min(
        risk_budget,
        data.available_portfolio_risk,
        data.available_group_risk,
        data.available_daily_risk,
        data.available_weekly_risk,
    )

    if effective_risk_budget <= ZERO:
        return _rejected(
            "NO_AVAILABLE_RISK_BUDGET",
            risk_budget,
            effective_risk_per_unit,
        )

    raw_quantity = effective_risk_budget / effective_risk_per_unit

    notional_budget = min(
        data.max_position_notional,
        data.available_notional_budget,
    )

    if notional_budget <= ZERO:
        return _rejected(
            "NO_AVAILABLE_NOTIONAL_BUDGET",
            risk_budget,
            effective_risk_per_unit,
        )

    notional_per_unit = (
        data.entry_price
        * data.contract_multiplier
        * data.quote_to_account_fx
    )

    if notional_per_unit <= ZERO:
        return _rejected(
            "INVALID_NOTIONAL",
            risk_budget,
            effective_risk_per_unit,
        )

    raw_quantity = min(
        raw_quantity,
        notional_budget / notional_per_unit,
    )

    quantity = _round_down_to_step(raw_quantity, data.quantity_step)

    if quantity < data.minimum_quantity:
        return _rejected(
            "BELOW_MINIMUM_QUANTITY",
            risk_budget,
            effective_risk_per_unit,
        )

    position_notional = quantity * notional_per_unit

    if position_notional < data.minimum_notional:
        return _rejected(
            "BELOW_MINIMUM_NOTIONAL",
            risk_budget,
            effective_risk_per_unit,
        )

    planned_risk = quantity * effective_risk_per_unit

    return SizingResult(
        approved=True,
        reason_code="APPROVED",
        quantity=quantity,
        planned_risk=planned_risk,
        position_notional=position_notional,
        risk_budget=effective_risk_budget,
        effective_risk_per_unit=effective_risk_per_unit,
    )
```

### Required integration safeguards

- Convert venue precision rules into `Decimal` values.
- Refresh equity immediately before risk approval.
- Recalculate after a materially different fill price.
- Verify that the protective stop quantity matches the filled quantity.
- Reject the trade if the minimum order quantity risks more than the approved budget.
- Include contract expiry and margin checks outside this sizing function.
- Unit-test zero, negative and boundary inputs.
- Property-test that approved planned risk never exceeds the effective risk budget.

## 6.4 Worked Example — BTC Paper Trade

This is an arithmetic example only. Prices are illustrative and are not market quotations or trade recommendations.

Assumptions:

```text
Paper capital:                  ₹1,00,000
Risk per trade:                 0.50%
BTC entry price:                ₹85,00,000 per BTC
ATR:                            ₹1,70,000
ATR multiplier:                 2.0
Estimated round-trip cost:      ₹1,000 per BTC
Quantity step:                  0.00001 BTC
```

Risk budget:

```text
Risk budget = ₹1,00,000 × 0.005
            = ₹500
```

Stop distance:

```text
Stop distance = ₹1,70,000 × 2.0
              = ₹3,40,000
```

Long stop price:

```text
Stop price = ₹85,00,000 - ₹3,40,000
           = ₹81,60,000
```

Effective risk per BTC:

```text
Effective risk per BTC =
    ₹3,40,000 + ₹1,000
    = ₹3,41,000
```

Raw quantity:

```text
Quantity = ₹500 / ₹3,41,000
         = 0.00146628 BTC
```

Rounded down to the quantity step:

```text
Approved quantity = 0.00146 BTC
```

Position notional:

```text
Notional = 0.00146 × ₹85,00,000
         = ₹12,410
```

Planned risk after rounding:

```text
Planned risk = 0.00146 × ₹3,41,000
             = ₹497.86
```

Result:

| Item | Value |
|---|---:|
| Paper capital | ₹1,00,000 |
| Risk budget | ₹500 |
| Entry price | ₹85,00,000 |
| Stop price | ₹81,60,000 |
| Stop distance | ₹3,40,000 |
| Approved quantity | 0.00146 BTC |
| Position notional | ₹12,410 |
| Planned risk | ₹497.86 |
| Planned risk as capital percentage | 0.49786% |

The position notional is ₹12,410, but the planned loss at the stop is approximately ₹498 before gap and additional slippage effects.

If the venue minimum quantity were 0.001 BTC, the trade could proceed under these assumptions. If the minimum quantity were 0.01 BTC, the trade would have to be rejected because the minimum position would exceed the risk budget.

## 6.5 Worked Example — MCX Gold Paper Trade

This example uses simplified contract assumptions to demonstrate the arithmetic. Actual MCX contract specifications, margins, lot sizes, tick values and charges must be verified from current exchange and broker documentation before implementation.

Assumptions:

```text
Paper capital:                  ₹1,00,000
Risk per trade:                 0.50%
Illustrative gold price:        ₹7,800 per gram
Contract quantity:              100 grams per lot
Contract multiplier:            100
ATR:                            ₹45 per gram
ATR multiplier:                 2.0
Estimated round-trip cost:      ₹250 per lot
```

Risk budget:

```text
Risk budget = ₹1,00,000 × 0.005
            = ₹500
```

Stop distance per gram:

```text
Stop distance = ₹45 × 2.0
              = ₹90 per gram
```

Illustrative long stop:

```text
Stop price = ₹7,800 - ₹90
           = ₹7,710 per gram
```

Loss per lot before costs:

```text
Loss per lot = ₹90 × 100
             = ₹9,000
```

Effective risk per lot:

```text
Effective risk per lot = ₹9,000 + ₹250
                       = ₹9,250
```

Raw lots:

```text
Lots = ₹500 / ₹9,250
     = 0.054 lots
```

Futures contracts cannot be divided into fractional lots under this example. Rounding down produces:

```text
Approved lots = 0
```

Therefore, the trade must be rejected.

| Item | Value |
|---|---:|
| Paper capital | ₹1,00,000 |
| Risk budget | ₹500 |
| Illustrative entry | ₹7,800 per gram |
| Illustrative stop | ₹7,710 per gram |
| Stop distance | ₹90 per gram |
| Contract quantity | 100 grams |
| Risk per lot including estimated costs | ₹9,250 |
| Raw lots | 0.054 |
| Approved lots | 0 |
| Decision | Reject trade |

This demonstrates a critical capital constraint: a futures contract may be too large for a ₹1,00,000 account at a 0.50% risk limit.

The correct response is not to increase risk until one lot fits. The correct responses are to:

- Use a smaller eligible contract if available and suitable.
- Use paper trading.
- Increase capital only if the loss is affordable and the system has passed its gates.
- Reject the trade.

Margin availability does not make a trade risk-appropriate. A broker may permit a position whose stop loss exceeds the trader's risk budget.

## 6.6 Interactive Position-Size Calculator Specification

The research interface should include a calculator with the following inputs:

- Capital.
- Risk percentage.
- Entry price.
- Stop price or ATR and multiplier.
- Contract multiplier.
- Estimated round-trip cost.
- Quantity step.
- Minimum quantity.
- Maximum notional.

Outputs:

- Risk budget.
- Stop distance.
- Effective risk per unit.
- Raw quantity.
- Rounded quantity.
- Position notional.
- Planned risk.
- Approval or rejection reason.

**Position-size calculator**
Illustrative arithmetic only. Prices and costs are assumptions, not market data or recommendations.

Defaults shown: Capital ₹1,00,000; Risk per trade 0.50%; Entry price ₹85,00,000; ATR ₹1,70,000; ATR multiplier 2.0; Round-trip cost per unit ₹1,000; Contract multiplier 1; Quantity step 0.00001; Minimum quantity 0.0001; Maximum notional ₹25,000.

Outputs: Risk budget ₹500; Stop distance ₹3,40,000; Effective risk per unit ₹3,41,000; Rounded quantity 0.00146; Position notional ₹12,410; Planned risk ₹497.86; Planned risk as percentage of capital 0.4979%; Status: Approved under the supplied assumptions.

The calculator must use the same sizing logic as the production risk engine. A separate spreadsheet formula that diverges from production code creates false confidence.

## 6.7 Ninety-Day Research Roadmap

### Days 1–7: System specification

Objectives:

- Define instruments and venues.
- Document strategy hypotheses.
- Define risk limits.
- Specify order and position states.
- Design database schema.
- Define paper and live environment separation.

Deliverables:

- Architecture document.
- Risk policy.
- Data dictionary.
- Threat and failure model.
- Test plan.

Gate:

- No strategy code proceeds without documented invalidation, stop logic and cost assumptions.

### Weeks 2–3: Backtest harness

Objectives:

- Build historical data ingestion.
- Implement candle construction.
- Implement event-driven backtesting.
- Add fees, spread and slippage.
- Add tax and withholding cash-flow modelling where relevant.
- Implement performance reporting.

Deliverables:

- Reproducible backtest runner.
- Configuration-versioned experiments.
- Unit tests for sizing and accounting.
- Out-of-sample evaluation.

Gate:

- Strategy must remain plausible under adverse cost assumptions.

### Weeks 4–6: Paper trading

Objectives:

- Connect live market data.
- Run simulated execution.
- Validate signal timing.
- Test alerts and reconciliation.
- Measure simulated slippage.
- Review every rejected and filled order.

Deliverables:

- Paper-trading ledger.
- Incident log.
- Daily reconciliation reports.
- Updated execution assumptions.

Gate:

- No unresolved reconciliation or risk-control defects.

### Weeks 7–10: Extended paper or tiny live preparation

Objectives:

- Continue paper trading if evidence is insufficient.
- Complete exchange or broker testnet validation.
- Test restart recovery.
- Test kill switch.
- Validate tax and accounting exports.
- Prepare tiny-live capital limits if all gates pass.

Deliverables:

- Operational runbook.
- Emergency procedures.
- Pre-live checklist.
- Live-risk approval record.

Gate:

- Tiny live trading is permitted only if paper results, operational tests and regulatory checks pass.

### Weeks 11–13: Evaluation

Objectives:

- Compare live or paper results with research assumptions.
- Analyse drawdown, slippage and rejected trades.
- Review tax and accounting records.
- Decide whether to continue, revise or stop.

Deliverables:

- Ninety-day evaluation report.
- Updated risk assessment.
- Capital decision record.

Gate:

- Capital may increase only if predefined performance, drawdown and operational criteria are met.

### Evaluation gates before capital increase

Capital must not increase unless:

1. The minimum paper or tiny-live period is complete.
2. The minimum trade count is reached.
3. Maximum drawdown remained within the approved limit.
4. Actual slippage remained within tolerance.
5. Fees did not invalidate expectancy.
6. Reconciliation was consistently accurate.
7. No unexplained orders or positions occurred.
8. Kill-switch and recovery tests passed.
9. Tax records reconcile.
10. The strategy was not materially changed without retesting.
11. The operator reviewed all incidents.
12. The increased capital remains affordable to lose.

Failure of any gate means capital stays unchanged or is reduced.

---

# What This Pack Deliberately Does Not Do

This pack does not provide:

- Buy or sell signals.
- A ready-to-trade strategy.
- Entry rules claimed to be profitable.
- Return forecasts.
- Income targets.
- Broker or exchange recommendations.
- Tax or legal advice.
- Assurance that any strategy will survive live markets.

Strategies must come from separate research. Each strategy must define its hypothesis, invalidation conditions, execution assumptions and failure modes. It must then pass the same backtesting, paper-trading, risk, reconciliation and operational gates defined in this document.

A strategy that cannot operate within these controls is not ready for live capital.

---

> **Final disclaimer:** Algorithmic trading involves substantial risk, including the possible loss of all capital allocated to live trading. Backtested and paper-trading results do not guarantee future performance. This document is for engineering research and risk-management design only and must not be treated as personalised financial, tax or legal advice.
