<!-- Generated with ChatGPT (GPT-6.2, thinking effort High — top model on the Plus account, confirmed in picker) on 5 Dec 2026. India compliance addendum for the crypto & gold trading bot build. Verify time-sensitive regulatory facts against official sources (FIU-IND, SEBI, Income Tax) and confirm tax position with a CA before live trading. ChatGPT chat: https://chatgpt.com/c/6b13c94a-0b14-83ec-a174-24ab6bada84c -->

# India Compliance Addendum — Crypto & Gold Trading Bot

**Jurisdiction:** India  
**Applicable to:** Individual developer and retail algorithmic trader resident in India  
**Regulatory review date:** 5 December 2026  
**Project scope:** Crypto spot trading and domestic gold derivatives through Indian platforms, with backtesting and paper trading preceding any live deployment.

**Tax note:** A Chartered Accountant (CA) experienced in Virtual Digital Assets (VDAs) and commodity derivatives should confirm the tax position before live trading and annual return filing.

> **Important legislative update:** The Income-tax Act, 2025 came into effect on 1 April 2026, replacing the Income-tax Act, 1961. This document references familiar provisions such as Sections 115BBH and 194S alongside their successor provisions. Tax forms and reporting requirements must be selected according to the applicable tax year.

---

## 1. Legal Frame — PMLA / FIU Registration

### 1.1 Regulatory foundation

On 7 March 2023, the Ministry of Finance issued notification S.O. 1072(E) bringing specified Virtual Digital Asset activities within the scope of the Prevention of Money Laundering Act, 2002 (PMLA).

The covered activities include:

- Exchange between VDAs and fiat currencies.
- Exchange between different VDAs.
- Transfer of VDAs.
- Safekeeping or administration of VDAs and instruments enabling control over them.
- Participation in financial services connected with the issuance and sale of VDAs.

Virtual Digital Asset Service Providers (VDA SPs) serving the Indian market, whether incorporated in India or overseas, are required to register with the Financial Intelligence Unit – India (FIU-IND) as reporting entities and comply with applicable PMLA obligations. [Press Information Bureau]

### 1.2 What FIU-IND registration requires

| Requirement | Description |
|---|---|
| KYC | Customer identity verification and applicable customer due diligence. |
| AML | Anti-money-laundering controls and transaction monitoring. |
| CFT | Controls against financing of terrorism. |
| Suspicious transaction reporting | Submission of applicable Suspicious Transaction Reports (STRs) to FIU-IND. |
| Record retention | Preservation of transaction and customer identification records for applicable statutory periods. |
| Compliance personnel | Appointment of a Principal Officer and Designated Director, as applicable. |
| Risk assessment | Assessment of customer, jurisdiction, product and transaction risks. |
| Transfer traceability | Collection and transmission of required originator and beneficiary information for applicable VDA transfers. |

FIU-IND published revised registration requirements on 15 September 2025 and updated its VDA AML/CFT guidelines on 8 January 2026. Verify the current position before onboarding an exchange. [fiuindia.gov.in]

Official source: FIU-IND — Guidelines, circulars and downloads

### 1.3 What registration means for the trader

For this bot, the compliant exchange-based route is to use a currently FIU-IND-registered service provider that accepts Indian residents, supports the intended trading activity and provides transparent domestic payment and tax-reporting arrangements.

However, FIU registration must not be confused with:

- An RBI banking licence.
- SEBI recognition as a stock exchange.
- Government approval of a cryptocurrency.
- Deposit insurance or investor compensation.
- Certification of exchange solvency or cybersecurity.
- Blanket permission to offer leveraged derivatives or other financial products.

FIU registration concerns AML/CFT compliance. It does not establish that every product offered by a registered entity is permissible for every Indian resident.

An individual trading exclusively with personal funds does not ordinarily become a VDA service provider merely by automating personal trades. Operating an exchange, providing custody, executing transactions for customers or managing third-party funds could create separate regulatory obligations.

### 1.4 Risks of non-FIU offshore platforms

#### Enforcement timeline

| Date | Regulatory development |
|---|---|
| 7 March 2023 | Specified VDA service activities brought under PMLA. |
| 28 December 2023 | FIU-IND issued compliance show-cause notices to nine offshore VDA service providers and requested URL blocking. |
| January 2024 | Access restrictions and app removals affected several targeted offshore exchanges. |
| 11 March 2025 | A parliamentary reply reported that blocking directions had been issued for 17 offshore VDA mobile applications. |
| 15 September 2025 | FIU-IND issued revised VDA service provider registration requirements. |
| 8 January 2026 | Updated VDA AML/CFT guidelines published. |
| 9 September 2026 | FIU-IND announced further non-compliance notices against 15 VDA service providers under Section 13 of PMLA. |

The nine platforms identified in the December 2023 enforcement action included Binance, KuCoin, Huobi, Kraken, Gate.io, Bittrex, Bitstamp, MEXC Global and Bitfinex. Subsequent registration or enforcement developments may have changed individual platform statuses; the historical notice is not a current blacklist. [Press Information Bureau]

#### Principal risks

| Risk | Implication for the bot |
|---|---|
| Website and API blocking | Interrupted connectivity can prevent order cancellation, position closure or withdrawals. |
| FEMA exposure | Funding overseas margin accounts and using unauthorised forex or derivative platforms can contravene foreign exchange restrictions. |
| TDS non-compliance | Where withholding is legally required, failure to deduct or deposit tax can attract interest, penalties and other consequences. |
| Income underreporting | Offshore profits do not become exempt from Indian taxation merely because they remain outside India. |
| Frozen funds | Withdrawals may be suspended following enforcement, insolvency, cybersecurity incidents or compliance investigations. |
| Limited legal recourse | Offshore jurisdiction and contractual arrangements can make recovery difficult and expensive. |
| Inadequate records | Missing contract notes, tax statements and reliable execution records complicate tax compliance. |

The RBI clarified on 3 February 2022 that remittances for overseas exchange or counterparty margins are not permitted under the Liberalised Remittance Scheme (LRS). It also requires permitted electronic forex transactions to use authorised platforms or recognised stock exchanges, subject to applicable conditions. [Reserve Bank of India]

Failure by an offshore exchange to deduct TDS is not automatically proof that its customer has committed tax evasion. The liability depends on the transaction, counterparty, residency, withholding obligation and the customer's reporting conduct.

Similarly, offshore customers are not necessarily deprived of every legal remedy, but they generally lack the standard investor-protection mechanisms associated with Indian recognised stock exchanges.

**Bot policy:** Exclude offshore exchanges, offshore margin accounts, unverified payment intermediaries and any platform requiring circumvention of Indian access restrictions.

### 1.5 How to verify FIU-IND registration

There is an important distinction between FIU-IND's internal registration database and publicly available government records.

In its response to Lok Sabha Unstarred Question No. 5805, dated 30 March 2026, the Ministry of Finance confirmed that:

- 54 VDA service providers were registered with FIU-IND as of 9 March 2026.
- Annexure I of the parliamentary response identifies those entities.
- FIU-IND does not maintain a publicly accessible registration portal for general consumer verification.

The parliamentary annexure is therefore an authoritative dated reference, rather than a continuously updated public register. [Digital Sansad]

Verification procedure:

1. Obtain the platform's full registered legal entity name.
2. Cross-check that entity against Annexure I of the parliamentary response.
3. Request documentary evidence of its current FIU-IND registration.
4. Check recent FIU-IND and Ministry of Finance enforcement announcements.
5. Verify its Indian corporate registration through the Ministry of Corporate Affairs.
6. Confirm that the contracting entity, deposit beneficiary and entity issuing tax statements are consistent.
7. Record the verification date and supporting documents in the bot's compliance repository.

Official verification sources:

- Lok Sabha Question No. 5805 — Registered VDA Service Providers, Annexure I
- FIU-IND
- Press Information Bureau
- Ministry of Corporate Affairs

### 1.6 Indian crypto exchanges suitable for bot integration

All five platforms below appear in the official parliamentary list of FIU-IND-registered entities as of 9 March 2026. Their registration status on the precise deployment date must be reconfirmed. API capabilities have been checked against available platform documentation, but authenticated execution and withdrawals have not been independently tested. [Digital Sansad]

| Platform | Registered Indian entity | Spot trading API | Bot suitability |
|---|---|---|---|
| CoinDCX | Neblio Technologies Pvt. Ltd. | Available | Primary integration candidate |
| CoinSwitch / CoinSwitchX | Bitcipher Labs LLP / Nextgendev Solutions Pvt. Ltd. | Available through CoinSwitch PRO | Primary integration candidate |
| WazirX | Zanmai Labs Pvt. Ltd. | Available | Conditional; enhanced custody review required |
| ZebPay | Awlencan Innovations India Ltd. | Available | Alternative integration candidate |
| Mudrex | RPFAS Technologies Pvt. Ltd. | Not verified; published authenticated trading API is futures-only | Not suitable for the proposed spot bot at present |

#### CoinDCX

CoinDCX publishes REST and WebSocket API documentation covering market data and authenticated trading operations.

Relevant capabilities include:

- Market data and order books.
- Spot order placement and cancellation.
- Account balance retrieval.
- Order and trade history.
- Python-compatible API integration.

Documentation: docs.coindcx.com [docs.coindcx.com]

Verify current INR trading pairs, API rate limits, withdrawal restrictions, TDS reporting and underlying execution arrangements.

#### CoinSwitch PRO

CoinSwitch PRO provides documented spot trading APIs, including INR and USDT markets.

Its developer documentation includes Python integration examples and separate interfaces for spot and derivatives products. The bot should enable only the spot adapter. [CoinSwitch API Trading]

Documentation: CoinSwitch API Trading

CoinSwitch PRO operates as an aggregation platform. Confirm the underlying execution venues, custody arrangements and contractual counterparty if avoiding offshore infrastructure is a strict project requirement.

#### WazirX

WazirX suffered a major cybersecurity breach on 18 July 2024, involving approximately US$230 million in digital assets. Trading and access to affected funds were substantially disrupted.

Following restructuring proceedings, WazirX resumed trading on 24 October 2025. Its October and November 2026 publications indicate continuing platform operations, and its spot trading API documentation remains available. [WazirX Blog]

The restart does not establish that all historical customer losses have been recovered.

Before considering WazirX, verify:

- Current INR deposit and withdrawal functionality.
- Crypto withdrawal availability.
- Treatment of historical customer claims.
- Custody and security arrangements following restructuring.
- Current API access and tax-reporting facilities.
- Applicable legal entity and customer agreement.

Documentation: docs.wazirx.com

#### ZebPay

ZebPay publishes official spot and futures API documentation. Its spot REST API is documented separately and can be evaluated for execution integration.

Documentation: ZebPay Official API Repository [GitHub]

Verify account-level API eligibility, INR markets, liquidity, fees and tax exports.

#### Mudrex

Mudrex is included in the March 2026 FIU registration list. However, its published API terms explicitly limit authenticated trading functionality to futures trading. The documentation also states that an API sandbox or testnet is not provided. [Terms & Conditions]

Documentation: Mudrex API Documentation

Do not substitute crypto futures for spot trading solely to obtain API access.

### 1.7 Exchange selection requirements

FIU registration is a mandatory onboarding gate, not the complete exchange selection process.

| Evaluation criterion | Requirement |
|---|---|
| FIU registration | Verified |
| Indian contracting entity | Required by project policy |
| Authenticated spot trading API | Required |
| INR deposits and withdrawals | Required |
| Own-name bank settlement | Required |
| TDS reporting | Required |
| Trade-level history export | Required |
| API withdrawal permission | Disabled |
| Order cancellation API | Required |
| Documented rate limits | Required |
| Custody arrangements | Reviewed |
| Underlying execution venues | Reviewed |
| Offshore account requirement | Not permitted |
| Leverage requirement | Not permitted |

CCXT compatibility should be evaluated separately. A platform having a trading API does not guarantee that its current API version is fully supported by CCXT. Where necessary, implement a native Python adapter against official documentation.

---

## 2. "Rise Pay" — Identification

### 2.1 What is Rise Pay?

The most plausible identification in the professional trading context is Rise, operated under the RiseWorks brand at riseworks.io.

Rise is an international payroll, contractor-payment and payout platform supporting fiat and cryptocurrency payments. Its own documentation specifically identifies proprietary trading firms among organisations that may use Rise to pay individuals. [Rise Help Center]

It is important to distinguish receiving a payout through Rise from depositing trading capital into a regulated exchange.

| Service | Actual function | Relevance to this bot |
|---|---|---|
| Rise / RiseWorks | International payroll and contractor payouts, including prop-firm payouts | Potential explanation of the name; not a verified domestic trading on-ramp |
| Razorpay | Merchant payment gateway and business payment infrastructure | Not a general-purpose crypto exchange or retail trading wallet |
| UPI applications | Indian bank-linked payment interfaces | Useful only where supported by the exchange |
| Crypto on-ramp | Conversion of fiat currency into cryptocurrency | Requires relevant regulatory and counterparty verification |
| Self-custody wallet | Storage and transfer of blockchain assets | Not inherently an INR payment or exchange service |
| Exchange wallet | Account balance maintained by a crypto exchange | Relevant when operated by a verified VDA service provider |

Rise's documentation lists INR among its supported local withdrawal currencies. However, INR withdrawal support does not establish FIU-IND registration, RBI authorisation for every activity or permission to fund an offshore trading account. [Rise Help Center]

Official references:

- RiseWorks
- Rise Help Centre
- Razorpay

### 2.2 Is Rise Pay a compliant Indian crypto on-ramp?

No legitimate Indian crypto on-ramp operating under the precise name Rise Pay could be conclusively verified for this research.

RiseWorks is a plausible identification, particularly if the name was encountered in discussions about funded trading accounts or prop-firm payouts. Its use for such payouts does not establish suitability for this bot.

The following have not been independently established:

- The exact service originally referred to as Rise Pay.
- Current FIU-IND registration covering its relevant crypto activities.
- An Indian contracting entity for the proposed trading workflow.
- An authorised domestic mechanism for funding crypto or gold trading accounts.
- Its suitability for Indian resident traders under FEMA.

**Implementation decision:** Do not integrate Rise Pay into the bot's funding or withdrawal architecture without resolving these verification requirements.

A payment intermediary cannot make an otherwise impermissible offshore trading activity compliant merely by converting its proceeds into INR.

### 2.3 Verification checklist for any wallet or on-ramp

| Check | Evidence required |
|---|---|
| Legal identity | Full company name, registered address and contractual entity |
| FIU registration | Current evidence where the service performs covered VDA activities |
| Indian company registration | CIN or LLPIN, where applicable, verified through MCA |
| Payment authorisation | Applicable RBI authorisation or documented regulated banking/payment partner |
| Banking rails | Supported UPI, IMPS, NEFT or RTGS arrangements |
| KYC | Proper identity and PAN verification |
| Deposit beneficiary | Verified entity or officially disclosed payment partner |
| Withdrawal ownership | Withdrawal to the customer's verified own-name bank account |
| Tax reporting | Written explanation of withholding and reporting responsibilities |
| Fees | Published charges and conversion spreads |
| Custody | Clear ownership, custody and asset-recovery terms |
| Grievances | Documented complaint and escalation process |
| Return claims | No guaranteed profits or risk-free trading claims |
| Access method | No requirement to misrepresent residency or bypass restrictions |

Not every wallet requires FIU registration. A purely non-custodial wallet that does not provide covered VDA services is different from a custodial exchange or commercial crypto on-ramp. Assess the activities actually performed.

Official verification sources:

- FIU-IND
- Reserve Bank of India — payment system operators, payment aggregator authorisation and forex alerts.
- National Payments Corporation of India — UPI and participating institutions.
- Ministry of Corporate Affairs — company and LLP master data.

### 2.4 Payment methods used by Indian traders

There is no authoritative public dataset establishing which payment methods professional Indian crypto traders use most frequently. The following are documented and commonly available funding routes, rather than a statistical ranking of trader preferences.

| Method | Function | Auditability | Project policy |
|---|---|---|---|
| NEFT | Direct bank transfer | High | Preferred |
| IMPS | Immediate bank transfer | High | Preferred |
| RTGS | High-value bank transfer, subject to applicable limits | High | Where appropriate |
| UPI | Bank-linked payment | High when paid to a verified exchange beneficiary | Permitted when officially supported |
| Exchange INR wallet | Internal fiat account balance | High if statements are available | Permitted |
| P2P transfer | Direct settlement with another crypto trader | Variable | Excluded by default |
| Self-custody wallet | Blockchain asset custody and transfer | On-chain traceability; identity attribution varies | Separate custody use case |
| Offshore payout wallet | International payment intermediary | Variable | Excluded from trading funding |

Payment availability changes with banking partnerships and platform policies. Verify the current deposit instructions within the official exchange application before transferring funds.

CoinDCX, for example, has documented domestic bank-transfer funding methods. [CoinDCX]

### 2.5 P2P trading risks

Peer-to-peer trading introduces materially different compliance and counterparty risks from depositing directly into an exchange.

#### Bank account freezes

An apparently legitimate P2P payment may originate from:

- Cybercrime proceeds.
- Compromised bank accounts.
- Mule accounts.
- Fraudulent payment transactions.
- Funds transferred through multiple intermediary accounts.

When such funds are traced, investigating authorities may direct banks to impose liens or debit restrictions on recipient accounts.

This is not merely a hypothetical risk. Indian High Court proceedings, including an October 2025 Madhya Pradesh High Court matter involving virtual currency traders, document bank account freezes following cybercrime investigations. [mphc.gov.in]

Even an innocent recipient may experience prolonged disruption while ownership and transaction history are investigated.

#### TDS responsibility

In direct P2P transactions involving payment to a resident VDA seller, the buyer may be responsible for deducting and depositing TDS once the applicable statutory conditions are satisfied.

An escrow platform does not automatically assume that obligation.

The buyer may need to obtain the seller's PAN, deduct the appropriate amount, file the prescribed statement and provide the relevant TDS certificate.

#### Additional risks

P2P transactions can also introduce:

- Third-party payment disputes.
- False payment confirmations.
- Identity mismatches.
- Inconsistent cost-basis records.
- Incomplete tax documentation.
- Manual settlement delays that are unsuitable for automated trading.

**Bot policy:** Disable P2P funding and settlement. Do not automate payments between unrelated individuals.

### 2.6 Preferred funding architecture

The withdrawal path should return funds directly from the exchange to the same verified Indian bank account.

Direct bank transfers provide the cleanest audit trail because the funding source, receiving institution, transaction reference, exchange credit, trading activity and withdrawal destination can be reconciled without unrelated individual counterparties.

---

## 3. SEBI Retail Algo-Trading Framework (2025)

### 3.1 Regulatory background

On 4 February 2025, SEBI issued:

Circular No. SEBI/HO/MIRSD/MIRSD-PoD/P/CIR/2025/0000013

Subject: Safer participation of retail investors in Algorithmic trading.

The circular establishes a framework for retail algorithmic trading through stock brokers and recognised exchanges. It enables individual developers to run self-developed trading algorithms subject to exchange and broker controls. [Securities and Exchange Board of India]

### 3.2 Implementation timeline

| Date | Development |
|---|---|
| 4 February 2025 | Original SEBI retail algo framework issued. |
| 5 May 2025 | NSE implementation standards issued through circular NSE/INVG/67858. |
| 6 May 2025 | MCX implementation standards issued through circular MCX/CTCL/235/2025. |
| 1 August 2025 | Originally scheduled implementation date. |
| 29 July 2025 | SEBI extended implementation to 1 October 2025. |
| 30 September 2025 | SEBI issued a phased implementation schedule. |
| 1 October 2025 | Ready brokers permitted to commence implementation. |
| 5 January 2026 | Onboarding restrictions applied to brokers failing prescribed milestones. |
| 1 April 2026 | Framework became applicable to all stock brokers. |
| 30 April 2026 | MCX issued updated operational requirements through circular MCX/CTCL/256/2026. |

As of this document's review date, the framework is operational, not merely a future proposal. [Securities and Exchange Board of India]

### 3.3 What qualifies as algorithmic trading?

An algorithmic trading system uses predefined computational logic to generate or execute trading orders.

For this project, the following are algorithmic activities:

- Automated order placement following indicator signals.
- Programmatic entry and exit decisions.
- Automated position sizing.
- Automated stop-loss management.
- Automatic modification or cancellation of orders.
- Scheduled execution strategies.
- Event-driven execution based on live market data.

A backtesting program that does not submit exchange orders is not live algorithmic execution.

Similarly, market-data analysis without order placement must be distinguished from an authenticated trading API that can submit real orders.

API-originated orders remain subject to applicable identification and control requirements even when submitted by a low-frequency strategy.

### 3.4 Order-rate threshold

Exchange implementation standards establish a threshold of 10 orders per second (OPS) for self-developed retail algorithms.

| Execution rate | Registration treatment |
|---|---|
| Up to and including 10 OPS | Individual self-developed strategy generally does not require separate exchange registration. |
| Above 10 OPS | Strategy must be registered with the relevant exchange through the broker before operating at that rate. |
| Third-party distributed algorithms | Separate provider empanelment and algorithm registration requirements may apply. |

The threshold is an exemption from individual strategy registration, not an exemption from the broader retail algo framework.

Exchange standards apply the threshold within prescribed client, exchange and segment boundaries. Brokers can impose more restrictive account-wide or API-specific limits.

For example, Zerodha's documented API limit is 10 OPS per client trading account. [FAQs]

Bot implementation:

- Set an initial internal limit of 2 order requests per second.
- Count placements, modifications and cancellations conservatively.
- Apply limits across all strategies sharing the account.
- Prevent concurrent workers from bypassing the central rate limiter.
- Respect any stricter endpoint, minute or daily limits.
- Maintain a complete rejected-order log.
- Never distribute traffic across multiple API keys to circumvent limits.

The proposed 2 OPS limit is an engineering choice, not a regulatory requirement.

### 3.5 Static IP requirements

A self-developed retail bot submitting orders through a broker's direct trading API must use the static IP arrangements specified by the broker and exchange.

A suitable architecture consists of:

- A dedicated VPS or fixed-IP internet connection.
- A broker-whitelisted static public IP address.
- Client-specific API credentials.
- Secure authentication and token renewal.
- Two-factor authentication as required.
- Restricted access to the execution environment.
- A controlled backup IP, where the broker permits one.

Static IP requirements can apply even if the bot places fewer than 10 orders per second.

Exchange guidance issued in November 2026 further emphasised that the direct static-IP facility for self-developed algorithms is intended for technically capable retail clients, rather than as a workaround for third-party algo providers. [support.zerodha.com]

A fixed-IP server used transparently for authorised API access is fundamentally different from using a VPN to conceal residency or evade platform restrictions.

### 3.6 Algo approval and broker responsibilities

| Participant | Responsibility |
|---|---|
| Retail developer | Develop and operate the strategy within approved account conditions. |
| Stock broker | Provide controlled API access, authentication, order tagging and risk management. |
| Recognised exchange | Define operational standards, register applicable algorithms and supervise trading activity. |
| Algo provider | Comply with applicable empanelment and registration requirements when supplying algorithms to clients. |

Under the framework, brokers are responsible for implementing appropriate controls over API-originated trading.

These include unique order identification, client authentication, static IP whitelisting, risk checks, audit trails, monitoring and investor grievance handling.

Self-developed strategies exceeding the prescribed threshold must be submitted for exchange registration through the broker. The individual developer should not assume that an API subscription automatically grants such approval.

Commercialising the bot for other traders may introduce further obligations. In particular, third-party black-box algo providers can be subject to Research Analyst registration and additional documentation requirements under the framework. [Securities and Exchange Board of India]

### 3.7 Application to MCX gold

The domestic execution route for gold is through the Multi Commodity Exchange of India (MCX) using an appropriately registered broker with commodity derivatives access.

MCX provides gold futures and options products, including contracts of different lot sizes.

The bot must not treat these instruments as interchangeable with an offshore XAUUSD CFD.

| Characteristic | Offshore XAUUSD CFD | MCX gold futures |
|---|---|---|
| Instrument | Typically an OTC derivative | Exchange-traded futures contract |
| Pricing currency | USD | INR |
| Settlement | Broker-specific | Exchange-defined |
| Expiry | Often rolling or broker-defined | Defined contract expiry |
| Margin | Offshore broker-defined | Exchange and broker requirements |
| Trading hours | Platform-specific | MCX trading sessions |
| Counterparty structure | Offshore broker or provider | Exchange clearing framework |
| Indian regulatory treatment | Significant authorisation and FEMA concerns | Domestic regulated derivatives framework |
| SEBI retail algo framework | Not the applicable domestic broker route | Applicable |

#### MCX-specific order restrictions

The current MCX technology FAQ references circular MCX/CTCL/256/2026, dated 30 April 2026, under which market orders and Immediate-or-Cancel (IOC) orders are not permitted for algorithmic trading in the commodity segment. [MCXWEB]

This has direct consequences for the execution engine:

- Implement supported limit-order execution.
- Use only broker- and exchange-permitted protective order types.
- Model slippage and rejected orders.
- Account for partial fills and unfilled exits.
- Maintain expiry and compulsory-delivery controls.
- Provide an emergency manual exit procedure through the broker.

A stop-loss instruction does not guarantee execution at the specified price.

Verify current position: MCX — Technology and Services FAQ

### 3.8 Indian broker API options

| Broker | Developer interface | Documentation |
|---|---|---|
| Zerodha | Kite Connect | kite.trade/docs/connect/v3 |
| Upstox | Upstox Developer API | upstox.com/developer/api-documentation |
| Dhan | DhanHQ API | dhanhq.co/docs/v2 |

All three provide developer-facing trading infrastructure. Current documentation addresses static IP or retail algorithmic trading controls. [support.zerodha.com]

Before choosing a broker, verify MCX account eligibility, supported commodity order types, API pricing, order limits, market-data subscriptions and strategy registration support.

### 3.9 Crypto versus domestic exchange algo regulation

| Requirement | Crypto spot on FIU exchange | MCX/NSE trading through Indian broker |
|---|---|---|
| FIU VDA registration | Required for covered service provider | Not the relevant VDA registration requirement |
| PMLA compliance | Applicable | Applicable through relevant financial intermediary obligations |
| SEBI retail algo framework | Generally not applicable to ordinary crypto spot trading | Applicable |
| Static IP | Exchange-specific | Required for applicable direct order APIs |
| 10 OPS registration threshold | Not a universal crypto rule | Applicable under relevant exchange standards |
| Broker/exchange algo tagging | Not the SEBI framework | Applicable |
| VDA-specific taxation | Applicable | Not applicable to ordinary commodity futures |
| Exchange-specific API limits | Applicable | Applicable |
| Investor protection | Limited crypto-specific regulatory protection | Recognised exchange framework |

Do not impose stock-exchange regulatory rules on crypto simply because both systems use APIs. Equally, do not assume that being outside the SEBI retail algo framework means crypto activity is unregulated in every respect.

### 3.10 Practical broker onboarding sequence

1. Open a KYC-compliant account with a SEBI-registered broker.
2. Activate the MCX commodity derivatives segment.
3. Complete applicable financial documentation and risk disclosures.
4. Obtain authorised trading API access.
5. Configure and whitelist a static public IP.
6. Register the application and strategy where required.
7. Implement permitted order types and central rate limiting.
8. Configure maximum position, margin and daily loss controls.
9. Complete applicable broker testing or approval procedures.
10. Run paper trading and reconcile simulated executions.
11. Enable live execution only after the regulatory, technical and operational gates are satisfied.

Official regulatory sources:

- SEBI Circular — 4 February 2025
- SEBI Implementation Extension — 30 September 2025
- NSE Algorithmic Trading Standards
- MCX Circulars and Technology Guidelines

Verify current position before deployment because exchanges may amend operational requirements independently of the original SEBI circular.

---

## 4. Tax

### 4.1 Applicable income-tax legislation

The bot must maintain tax rules by transaction date rather than hardcoding provisions from the Income-tax Act, 1961 indefinitely.

| Provision | Income-tax Act, 1961 | Income-tax Act, 2025 |
|---|---|---|
| VDA income taxation | Section 115BBH | Section 194 |
| VDA withholding tax | Section 194S | Section 393(1), applicable table entry |
| Specified individual/HUF VDA TDS statement | Form 26QE | Form 141, Schedule D |
| Annual tax information | AIS and Form 26AS framework | Evolved Annual Information Statement, Form 168 |
| Applicable period | Through FY 2025–26 | Tax years beginning 1 April 2026 |

Under the new Act, VDA withholding is addressed under Section 393(1), Table Serial No. 8(vi), for the specified individual/HUF reporting route. [wm.incometaxindia.gov.in]

Historical transactions must remain associated with the legislation and forms applicable to their original periods.

### 4.2 Crypto VDA taxation — 30% tax

The VDA taxation regime introduced through the Finance Act, 2022 applies from FY 2022–23.

Income arising from the transfer of VDAs is generally taxed at:

| Component | Rate |
|---|---|
| Base VDA income tax | 30% |
| Health and Education Cess | 4% of applicable income tax and surcharge |
| Effective rate without surcharge | 31.2% |
| Surcharge | Where applicable, based on total income |

The 30% rate is applied to taxable income from VDA transfers, not to total sale proceeds. TDS, by contrast, generally applies to transaction consideration.

#### Deduction restrictions

The statutory regime allows deduction of the cost of acquisition but excludes other expenses and allowances in computing taxable VDA transfer income.

Accordingly, do not assume that the following are deductible:

- Trading fees.
- Exchange subscriptions.
- Internet charges.
- VPS expenses.
- Software subscriptions.
- Bot development costs.
- General business operating expenses.

The treatment of directly attributable acquisition charges should be confirmed rather than automatically included or excluded from the statutory acquisition cost.

Maintain the actual purchase consideration and acquisition-related charges in separate ledger fields.

#### Loss restrictions

- VDA transfer losses cannot be set off against salary.
- VDA transfer losses cannot be set off against ordinary business income.
- VDA transfer losses cannot be set off against MCX gold trading profits.
- VDA losses cannot be carried forward.
- The bot should conservatively assume that losses on individual VDA transfers cannot offset gains on other VDA transfers.

The last point is particularly important for strategy evaluation. Do not use aggregate exchange P&L as the sole taxable-income figure. [115BBH]

### 4.3 Worked example — VDA loss restrictions

Illustrative tax arithmetic only; not a performance forecast.

| Transaction | Acquisition cost | Sale consideration | Gain/loss |
|---|---:|---:|---:|
| BTC trade | ₹1,00,000 | ₹1,20,000 | +₹20,000 |
| ETH trade | ₹1,00,000 | ₹85,000 | −₹15,000 |
| SOL trade | ₹50,000 | ₹55,000 | +₹5,000 |
| Total | ₹2,50,000 | ₹2,60,000 | +₹10,000 |

Economic trading profit before fees: ₹10,000

Under the conservative transaction-level VDA tax treatment:

| Calculation | Amount |
|---|---:|
| Taxable positive gains | ₹25,000 |
| Deductible VDA losses | ₹0 |
| Income tax at 30% | ₹7,500 |
| Cess at 4% | ₹300 |
| Total tax before TDS credit | ₹7,800 |
| Economic profit remaining after tax | ₹2,200 |

This example demonstrates how a strategy with positive aggregate trading P&L can have disproportionately high tax relative to its economic profit.

A strategy that breaks even before tax may still generate a tax liability.

### 4.4 VDA TDS — 1%

Section 194S of the Income-tax Act, 1961 introduced VDA withholding effective 1 July 2022. Its successor provisions continue the withholding mechanism under the Income-tax Act, 2025.

The standard withholding rate is 1% of applicable transfer consideration, subject to statutory thresholds and other applicable provisions.

| Payer category | Annual consideration threshold |
|---|---:|
| Specified person | ₹50,000 |
| Other person | ₹10,000 |

A specified person generally includes an individual or HUF:

- Without income chargeable under the business or profession head; or
- Whose preceding-year business turnover does not exceed ₹1 crore, or professional receipts do not exceed ₹50 lakh.

These thresholds concern withholding obligations, not an exemption from VDA income tax. Exchanges may implement broader operational withholding arrangements. [Etds]

### 4.5 TDS on FIU-registered exchanges

CBDT Circular No. 13 of 2022, dated 22 June 2022, established mechanisms for withholding in exchange-facilitated VDA transactions.

A domestic exchange may handle applicable deduction and deposit obligations under those mechanisms.

Typical operational flow:

```text
VDA sale executed
       ↓
Gross consideration determined
       ↓
Applicable TDS withheld
       ↓
Net proceeds credited to exchange balance
       ↓
Exchange deposits and reports withholding
       ↓
Trader reconciles available tax credit
       ↓
Credit claimed in annual income-tax return
```

FIU registration alone does not establish that a platform correctly handles TDS.

The bot must verify the actual deduction and reporting arrangements, particularly for crypto-to-crypto transactions and aggregated exchange execution. [wm.incometaxindia.gov.in]

TDS is an advance tax credit, not automatically an additional permanent 1% income tax.

Any excess over the final tax liability may be refundable through the income-tax return process, subject to eligibility, verification and assessment.

### 4.6 TDS in P2P and offshore transactions

CBDT Circular No. 14 of 2022, dated 28 June 2022, addresses transactions outside the exchange arrangements covered by Circular No. 13.

Where a buyer pays consideration to a resident seller and the statutory conditions apply, the buyer is responsible for the required withholding unless a valid alternative arrangement applies.

| Requirement | Through 31 March 2026 | From 1 April 2026 |
|---|---|---|
| Specified individual/HUF challan-cum-statement | Form 26QE | Form 141, Schedule D |
| Relevant withholding legislation | Section 194S | Section 393 |
| Seller identification | Required | Required |
| Deposit and reporting | Required | Required |

Under the legacy Form 26QE mechanism, applicable specified persons were required to deposit the tax through the prescribed statement within 30 days after the end of the month in which deduction occurred.

For current transactions, use the deadlines and certificate requirements prescribed under the Income-tax Rules, 2026. Other categories of deductors may require regular TAN-based TDS reporting rather than Form 141. [Government of India]

An offshore exchange not deducting Indian TDS does not automatically mean that every Indian user must file Form 26QE or Form 141. The applicable duty depends on the identity and residency of the counterparty, the transaction structure and the user's role as payer or recipient.

Payments to non-residents can raise different withholding provisions.

This uncertainty is an additional reason to exclude offshore execution from the bot's default architecture.

Official sources:

- Income Tax Department — VDA TDS Guidance
- Income Tax Department — Form 141
- TRACES — Legacy Form 26QE Guidance

### 4.7 High-frequency trading and TDS drag

A 1% deduction on transaction consideration can create significant working-capital pressure even where the strategy generates minimal profit.

#### Fixed arithmetic example

Assume:

- Initial trading capital: ₹1,00,000.
- Completed buy-and-sell cycles per month: 100.
- Average sale consideration per cycle: ₹10,000.
- Applicable TDS on every sale: 1%.
- All transactions are INR-quoted spot trades.
- Trading fees, slippage and price changes are excluded for simplicity.

| Calculation | Amount |
|---|---:|
| Monthly sale consideration | ₹10,00,000 |
| TDS per sale | ₹100 |
| Monthly TDS withheld | ₹10,000 |
| Initial capital | ₹1,00,000 |
| TDS withheld relative to initial capital | 10% |
| Remaining liquid capital, assuming zero trading P&L and no replenishment | ₹90,000 |
| Annual withholding if monthly turnover remains constant | ₹1,20,000 |

Maintaining the same turnover throughout the year may require additional working capital. The annual figure is conditional arithmetic, not a trading forecast.

**Interactive TDS working-capital model** — Illustrative calculator · 1% withholding on each sale. Inputs: Starting capital (₹); Average sale value (₹); Completed trading cycles per month 100 (range 10–1,000). Outputs: Monthly TDS withheld ₹10,000; Percentage of starting capital 10.0%; Monthly sale consideration ₹10,00,000; Annual TDS at constant turnover ₹1,20,000; Remaining liquid capital ₹90,000. Excludes trading profits, losses, fees, reinvestment constraints, tax refunds and crypto-to-crypto withholding.

#### Capital depletion through repeated full-balance turnover

If a bot sells its entire available capital on every cycle, immediately reinvests the remaining proceeds and experiences no price changes or fees:

```text
C_n = C_0 (1 - 0.01)^n
```

Where:

- C_0 = starting liquid capital.
- C_n = remaining liquid capital after n cycles.
- n = number of completed taxable sale cycles.

**Illustrative liquid capital after repeated full-balance sales** — Starting capital ₹1,00,000 · 1% withholding per cycle · zero trading P&L.

Data points (cycles: remaining liquid capital): 0: ₹100K; 10: ₹90.4K; 20: ₹81.8K; 30: ₹74K; 40: ₹66.9K; 50: ₹60.5K; 60: ₹54.7K; 70: ₹49.5K; 80: ₹44.8K; 90: ₹40.5K; 100: ₹36.6K.

Liquid capital after 100 cycles: ₹36,603. Cumulative TDS withheld: ₹63,397.

This is a mechanical cash-flow illustration, not an investment loss or performance prediction. Withholding may subsequently be credited or refunded.

#### Strategy implications

The backtesting engine must incorporate:

- TDS withholding at the applicable transaction event.
- Reduction in immediately reusable capital.
- Trading fees and applicable GST.
- Slippage and spreads.
- Transaction-level taxable gains.
- Non-deductible VDA losses.
- Estimated annual tax liability.
- Delayed availability of potential tax refunds.

The relevant strategy metric is not simply pre-tax profit. The engine must distinguish economic P&L, tax-adjusted P&L and available trading liquidity.

### 4.8 Tax-aware accounting architecture

Maintain separate balances for each of the following:

| Ledger | Purpose |
|---|---|
| Available cash | Immediately reusable INR balance |
| VDA inventory | Asset quantity and acquisition lots |
| Gross realised gains | Positive disposal gains |
| Gross realised losses | Negative disposal gains |
| Trading expenses | Fees, spreads and other economic costs |
| TDS receivable | Withheld tax subject to reconciliation |
| Estimated income-tax liability | Provisional statutory tax calculation |
| Confirmed TDS credit | Amount verified against tax records |
| Tax reserve | Cash set aside for additional tax payments |

A simplified calculation model is:

```python
from decimal import Decimal


VDA_TAX_RATE = Decimal("0.30")
CESS_RATE = Decimal("0.04")
TDS_RATE = Decimal("0.01")
ZERO = Decimal("0")


def calculate_vda_disposal(
    sale_consideration: Decimal,
    acquisition_cost: Decimal,
    economic_fees: Decimal,
    tds_applicable: bool,
) -> dict:
    transfer_gain = sale_consideration - acquisition_cost

    taxable_gain = max(Decimal("0"), transfer_gain)

    economic_pnl = transfer_gain - economic_fees

    estimated_base_tax = taxable_gain * VDA_TAX_RATE

    estimated_tax_with_cess = (
        estimated_base_tax * (Decimal("1") + CESS_RATE)
    )

    tds = (
        sale_consideration * TDS_RATE
        if tds_applicable
        else Decimal("0")
    )

    return {
        "transfer_gain": transfer_gain,
        "taxable_gain": taxable_gain,
        "economic_pnl": economic_pnl,
        "estimated_tax": estimated_tax_with_cess,
        "tds": tds,
        "remaining_liquid_capital": max(
            ZERO,
            sale_consideration - tds,
        ),
    }


def estimate_monthly_tds_drag(
    starting_capital: Decimal,
    average_sale_consideration: Decimal,
    completed_cycles: int,
) -> dict:
    monthly_sale_consideration = (
        average_sale_consideration * Decimal(completed_cycles)
    )

    monthly_tds = monthly_sale_consideration * TDS_RATE

    percentage_of_capital = (
        monthly_tds / starting_capital * Decimal("100")
        if starting_capital
        else ZERO
    )

    annual_tds_at_constant_turnover = monthly_tds * Decimal("12")

    remaining_liquid_capital = max(
        ZERO,
        starting_capital - monthly_tds,
    )

    return {
        "monthly_sale_consideration": monthly_sale_consideration,
        "monthly_tds": monthly_tds,
        "percentage_of_capital": percentage_of_capital,
        "annual_tds_at_constant_turnover": (
            annual_tds_at_constant_turnover
        ),
        "remaining_liquid_capital": remaining_liquid_capital,
    }
```

This is a simplified research model. It excludes surcharge, special withholding circumstances, statutory rounding, non-INR settlement and acquisition-cost attribution complexities.

Actual tax accounting should use exchange-confirmed TDS values and a CA-approved acquisition-lot methodology.

### 4.9 Schedule VDA and income-tax return preparation

For returns under the Income-tax Act, 1961, Schedule VDA is used to report applicable VDA transfer transactions.

The bot should generate a transaction-level dataset containing:

| Field | Description |
|---|---|
| Asset identifier | BTC, ETH, SOL or other VDA |
| Acquisition date | Date of original acquisition |
| Transfer date | Date of disposal |
| Quantity | Quantity disposed |
| Acquisition cost | Attributed statutory acquisition cost |
| Transfer consideration | INR value of disposal |
| Income classification | Capital gains or business income, as applicable |
| Taxable gain | Computed under applicable VDA provisions |
| Economic loss | Retained separately for internal records |
| TDS | Tax deducted on the transaction |
| Supporting reference | Exchange order ID and trade ID |

An individual reporting systematic trading as business income would generally evaluate ITR-3 under the legacy return framework. An individual holding VDAs as capital assets without business income may use ITR-2, subject to eligibility.

For Tax Year 2026–27 onwards, verify the notified ITR forms and applicable VDA schedules under the new Act before generating the filing export.

Do not assume that a legacy Schedule VDA spreadsheet will remain compatible indefinitely.

Crypto-to-crypto exchanges can constitute taxable transfers even when no INR is withdrawn. Stablecoins should not be treated as equivalent to Indian rupees for tax accounting.

### 4.10 Gold trading on MCX — income classification

Eligible exchange-traded commodity derivative transactions are generally treated as non-speculative transactions when the statutory conditions are met.

Under the Income-tax Act, 1961, the relevant provision is Section 43(5)(e), covering eligible commodity derivative transactions on recognised exchanges that satisfy the applicable Commodities Transaction Tax (CTT) conditions.

The successor framework is contained in Section 39 of the Income-tax Act, 2025. [43]

A systematic algorithmic gold futures trading operation would ordinarily be evaluated as a business activity.

| Activity | Typical tax classification |
|---|---|
| Systematic MCX gold futures trading | Non-speculative business income, subject to statutory eligibility |
| Systematic eligible MCX gold options trading | Non-speculative business income, subject to statutory eligibility |
| Physical gold purchased as a long-term investment | Capital gains upon disposal |
| Gold held as business inventory | Business income |
| Exchange-traded gold investment products | Capital gains or business income, depending on classification and circumstances |

Holding a futures position for a longer period does not automatically convert it into a capital investment. Classification depends on the instrument, activity, accounting treatment and facts.

### 4.11 Tax rates for MCX gold trading

Unlike VDAs, eligible gold derivative trading profits are not automatically subject to a special flat 30% VDA tax.

For an individual carrying on the activity as a business:

- Taxable profits form part of total business income.
- Applicable individual income-tax slab rates determine taxation.
- Eligible business expenses may be deductible.
- Surcharge and cess apply where relevant.
- Advance tax obligations may arise.

Under the general business-income framework, expenses incurred wholly and exclusively for the business may qualify for deduction, subject to statutory restrictions.

Potential expenses include brokerage, market-data subscriptions, VPS costs, trading software, relevant professional fees and eligible depreciation.

Do not mix crypto-specific non-deductible costs with MCX business expense deductions.

### 4.12 Gold business loss treatment

Eligible non-speculative business losses receive different treatment from VDA losses.

Under the general framework:

- Current-year business losses may generally be set off against eligible other income, excluding salary and other restricted categories.
- Unabsorbed ordinary business losses may generally be carried forward for eight years.
- Timely return filing and other statutory conditions must be satisfied.
- Carried-forward business losses are subject to the permitted future set-off rules.

The bot should maintain distinct business-loss and VDA-loss ledgers. Do not use MCX losses to reduce special-rate VDA income without confirming the applicable statutory treatment.

### 4.13 Brokerage, CTT and GST

MCX trading costs may include:

| Charge | Treatment |
|---|---|
| Brokerage | Broker-specific execution fee |
| Exchange transaction charges | Exchange-prescribed fee |
| CTT | Applicable commodity transaction tax |
| GST | Generally 18% on taxable brokerage and applicable service charges |
| Stamp duty | Applicable statutory levy |
| SEBI and other regulatory charges | Applicable prescribed charges |
| Market-data fees | Subscription or licensing charges |
| Delivery-related charges | Where applicable to physical settlement |

GST on brokerage is distinct from GST on physical gold purchases or delivery.

Use the broker's actual contract notes and charge breakdowns instead of assuming that GST is charged on the full futures contract notional.

Verify current charges through the broker's pricing schedule, MCX circulars and applicable CBIC notifications.

### 4.14 Bookkeeping and tax audit

Frequent commodity derivatives trading may trigger business bookkeeping and tax audit requirements.

Under the general tax audit framework:

| Circumstance | General business turnover threshold |
|---|---:|
| Standard business tax audit threshold | ₹1 crore |
| Enhanced threshold where cash receipts and cash payments each remain within the prescribed 5% limit | ₹10 crore |

Other circumstances, including applicable presumptive taxation provisions and prior tax treatment, may create additional audit obligations.

The familiar provision is Section 44AB of the Income-tax Act, 1961. Use the successor legislation and Income-tax Rules, 2026 for current tax-year reporting.

Derivative turnover for tax audit purposes is not necessarily the gross notional value of futures bought and sold.

Its calculation generally follows the applicable accounting and professional guidance concerning favourable and unfavourable differences, options premiums and other relevant adjustments.

Do not calculate tax audit turnover simply by summing MCX contract values.

Verification sources:

- Income Tax Department — current tax audit provisions and forms.
- Institute of Chartered Accountants of India — current Guidance Note on Tax Audit.

### 4.15 Physical gold and digital gold

| Instrument | General considerations |
|---|---|
| Physical gold | Purchase GST, storage, purity and capital gains treatment |
| Digital gold | Provider custody, contractual ownership and limited regulatory protection |
| Gold ETFs | SEBI-regulated investment products with instrument-specific taxation |
| Sovereign Gold Bonds | Issue-specific availability and applicable redemption/tax rules |
| MCX gold derivatives | Exchange-traded commodity derivatives with margin and expiry obligations |

For ordinary physical gold held as a capital asset, the post-23 July 2024 framework generally uses a holding period exceeding 24 months for long-term classification, with long-term capital gains ordinarily taxed at 12.5% without indexation. Short-term gains generally follow applicable slab rates.

Verify current position and product-specific exceptions under the Income-tax Act, 2025.

Physical gold purchases generally attract 3% GST on the gold value, with separate treatment potentially applying to associated services.

On 8 November 2025, SEBI issued a public caution concerning digital gold products offered by online platforms, distinguishing them from SEBI-regulated gold investment products. [Securities and Exchange Board of India]

Digital gold is not automatically equivalent to an exchange-traded gold security or a VDA merely because ownership is represented electronically.

### 4.16 Offshore XAUUSD and CFD complications

Offshore XAUUSD products are commonly structured as Contracts for Difference (CFDs) rather than ownership of physical gold or domestic exchange-traded futures.

Indian residents face several potential compliance issues:

- Remitting margin to offshore counterparties under LRS is not permitted.
- Forex trading must comply with RBI authorisation and permitted transaction requirements.
- Forex CFD products are not permitted under the RBI's stated framework.
- Offshore broker regulation in another jurisdiction does not establish Indian authorisation.
- Receiving withdrawals through a payment processor does not resolve the underlying FEMA issue.
- Foreign income and foreign asset reporting obligations may apply, depending on income-tax residential status and account structure.
- Using USDT or another cryptocurrency to fund an offshore account does not automatically eliminate FEMA concerns.

The RBI specifically addresses unauthorised trading platforms, margin remittances and CFDs in its official guidance. [Reserve Bank of India]

For a resident and ordinarily resident taxpayer, offshore income is generally relevant to Indian taxation even when retained abroad. Foreign asset disclosures, foreign tax credit and related reporting may also become relevant.

Paying Indian income tax on offshore proceeds does not retrospectively authorise a transaction that contravenes FEMA.

Official sources:

- RBI — Foreign Exchange Transactions FAQ
- RBI — Advisory on Unauthorised Forex Trading Platforms
- RBI — current Alert List, authorised persons and authorised electronic trading platforms.

Absence from the RBI Alert List does not prove that a platform is authorised.

---

## 5. Practical Compliance Checklist for the Bot

### 5.1 Master compliance checklist

Pre-deployment compliance checklist — 0/18 completed

1. **Platform verification** — Verify current FIU registration, Indian legal entity, banking partner and intended trading product.
2. **Personal account verification** — Complete KYC, PAN verification and own-name bank account linking.
3. **Broker registration** — Verify SEBI broker registration, MCX membership and commodity segment activation.
4. **Algo onboarding** — Complete applicable API registration, static IP whitelisting and strategy approval.
5. **API credential management** — Use least-privilege API keys, disable withdrawals and maintain credential rotation records.
6. **Trade-level record keeping** — Record every execution, timestamp, asset, quantity, price, fees, TDS and unique identifiers.
7. **Acquisition-cost tracking** — Maintain acquisition lots and a CA-reviewed cost attribution methodology.
8. **Separate accounting** — Maintain independent crypto VDA and MCX commodity business ledgers.
9. **Bank statement discipline** — Use only verified own-name accounts and preserve transaction references.
10. **Monthly reconciliation** — Match exchange trades, balances, deposits, withdrawals, fees and withholding.
11. **Tax credit verification** — Reconcile withholding against Form 26AS/AIS or the applicable successor tax statement.
12. **Tax reserve** — Maintain a separate provision for estimated income tax and advance tax obligations.
13. **Annual VDA reporting** — Generate Schedule VDA or its applicable successor transaction-level export.
14. **Annual CA review** — Complete tax classification, turnover, audit and ITR review before filing.
15. **Bot change log** — Record strategy versions, configuration changes, deployment history and approvals.
16. **Regulatory monitoring** — Review FIU, SEBI, MCX, RBI and income-tax updates quarterly.
17. **Disaster recovery** — Test emergency order cancellation, manual access, credential revocation and data restoration.
18. **Paper trading gate** — Complete backtesting and paper-trading validation before authorising real orders.

### 5.2 Mandatory trade-level database fields

Every execution should produce an immutable or append-only record.

| Database field | Description |
|---|---|
| trade_id | Internal unique trade identifier |
| exchange_trade_id | Exchange-assigned execution identifier |
| exchange_order_id | Exchange-assigned order identifier |
| client_order_id | Bot-generated order identifier |
| venue | Exchange or broker |
| legal_entity | Contracting service provider |
| asset_class | Crypto spot or commodity derivative |
| symbol | Trading pair or contract identifier |
| contract_expiry | Derivative expiry, where applicable |
| side | Buy or sell |
| timestamp_utc | Execution time in UTC |
| timestamp_ist | Execution time in IST |
| quantity | Executed quantity |
| price | Executed unit price |
| quote_currency | INR, USDT or other currency |
| gross_consideration_inr | Gross transaction value in INR |
| fee_amount | Actual fee charged |
| fee_currency | Currency used to pay the fee |
| gst_amount | Applicable GST |
| ctt_amount | Applicable commodity transaction tax |
| tds_amount | Actual withholding |
| tds_currency | Currency in which withholding occurred |
| tds_reference | Tax statement or withholding reference |
| acquisition_lot_id | Relevant acquisition record |
| cost_of_acquisition_inr | Attributed acquisition cost |
| realised_pnl_inr | Economic realised profit/loss |
| taxable_gain_inr | Statutory taxable gain |
| strategy_version | Strategy identifier and version |
| config_hash | Hash of execution configuration |
| api_key_id | Non-secret identifier of credential used |
| algo_registration_id | Applicable exchange algorithm identifier |
| raw_response_hash | Integrity hash of original exchange response |
| reconciliation_status | Pending, matched or exception |

Use fixed-precision decimal arithmetic for financial amounts. Do not rely on binary floating-point values for the statutory tax ledger.

### 5.3 Monthly TDS reconciliation

The following procedure should run after each calendar month.

| Step | Action |
|---:|---|
| 1 | Export complete exchange transaction history. |
| 2 | Export exchange withholding and tax statements. |
| 3 | Reconcile internal trade records against exchange executions. |
| 4 | Calculate aggregate actual TDS withheld. |
| 5 | Separate TDS by deductor and applicable reporting period. |
| 6 | Download available Form 26AS/AIS or applicable successor statement. |
| 7 | Match available credits against exchange statements. |
| 8 | Investigate missing, duplicate or incorrect entries. |
| 9 | Maintain a pending-credit ledger for amounts not yet reported. |
| 10 | Preserve statements and corrective correspondence. |

The applicable tax statement depends on the period:

- FY 2025–26 / AY 2026–27: Legacy Form 26AS and AIS framework.
- Tax Year 2026–27 onwards: Verify current reporting through the evolved Form 168 framework.

TDS credits may appear after the deductor completes periodic statutory reporting. An unmatched entry immediately after month-end does not necessarily indicate non-compliance.

The Income Tax Department confirms that AIS is replaced by the evolved Form 168 for tax years governed by the new Act. [Income Tax Department]

### 5.4 Bank statement reconciliation

Every bank-to-platform movement should have a matching platform ledger entry.

```text
Bank debit
    → Exchange deposit reference
    → Exchange INR credit
    → Trading activity
    → Exchange withdrawal reference
    → Bank credit
```

Store the following for each movement:

| Field | Required record |
|---|---|
| Transaction date | Bank transaction timestamp |
| Amount | INR amount transferred |
| Payment rail | NEFT, IMPS, UPI or RTGS |
| Bank reference | UTR, RRN or equivalent reference |
| Platform reference | Deposit or withdrawal ID |
| Beneficiary | Verified exchange or authorised payment partner |
| Account ownership | Own-name verification |
| Status | Pending, credited, failed or reversed |

Never use personal accounts belonging to relatives, friends, customers or unknown intermediaries to settle trading transactions.

Where the bank permits, a dedicated own-name account for trading activity simplifies bookkeeping.

### 5.5 API key and infrastructure compliance

| Control | Required policy |
|---|---|
| API key permissions | Trading and required read access only |
| Withdrawal permission | Disabled |
| Secret storage | Encrypted secret manager |
| Secret logging | Prohibited |
| IP restrictions | Enabled where supported or required |
| Authentication | Broker/exchange-approved authentication process |
| Credential rotation | Periodic and following suspected compromise |
| Production access | Restricted |
| Test credentials | Separate from production |
| Order authority | Centralised execution service |
| Emergency revocation | Documented and tested |
| Static IP changes | Recorded and approved through broker process |

Maintain API key metadata, not exposed secrets, in the audit system.

Example record:

```yaml
credential:
  key_id: "crypto-prod-001"
  venue: "approved_indian_exchange"
  environment: "production"

  permissions:
    read: true
    trade: true
    withdrawal: false

  ip_whitelisting: true
  created_at: "YYYY-MM-DD"
  last_rotated_at: "YYYY-MM-DD"
  status: "active"
```

### 5.6 Bot change management

Every production strategy modification must be traceable.

```yaml
deployment:
  deployment_id: "DEPLOY-0001"
  strategy_name: "gold_strategy_01"
  strategy_version: "1.2.0"
  git_commit: "commit_hash"
  configuration_hash: "sha256_hash"

  environment: "paper"

  regulatory_controls:
    max_order_requests_per_second: 2
    static_ip_verified: true
    approved_order_types_only: true
    exchange_algo_id: null

  risk_controls:
    position_limit_configured: true
    daily_loss_limit_configured: true
    emergency_stop_enabled: true

  validation:
    backtest_completed: true
    paper_trading_completed: false
    reconciliation_completed: false
    live_execution_approved: false
```

Material strategy modifications may require fresh broker or exchange approval where the strategy is registered. Verify the current approval rules before changing production logic.

Do not silently overwrite historical strategy configurations.

### 5.7 Suggested repository structure

```text
trading-bot/
├── adapters/
│   ├── crypto_spot/
│   └── mcx_broker/
├── execution/
│   ├── order_manager.py
│   ├── rate_limiter.py
│   └── kill_switch.py
├── risk/
│   ├── exposure_limits.py
│   └── margin_monitor.py
├── accounting/
│   ├── trade_ledger.py
│   ├── acquisition_lots.py
│   ├── vda_tax.py
│   ├── commodity_tax.py
│   └── tds_reconciliation.py
├── compliance/
│   ├── approved_venues.yaml
│   ├── regulatory_rules.yaml
│   ├── regulatory_sources.md
│   ├── platform_verifications/
│   ├── broker_approvals/
│   └── quarterly_reviews/
├── audit/
│   ├── order_events/
│   ├── deployment_history/
│   └── reconciliation_reports/
├── reports/
│   ├── monthly/
│   ├── annual/
│   └── tax_exports/
└── tests/
    ├── backtesting/
    ├── paper_trading/
    └── compliance/
```

Sensitive account statements, PAN details, KYC documents and API credentials must not be committed to a public Git repository.

Use encrypted private storage with appropriate access controls.

### 5.8 Compliance configuration

```yaml
compliance:
  jurisdiction: IN
  resident_trader: true
  trading_for_own_account_only: true

  deployment:
    mode: paper
    live_trading_enabled: false
    require_explicit_live_approval: true

  crypto:
    market_type: spot
    require_fiu_registration: true
    require_indian_contracting_entity: true
    allow_offshore_exchange_accounts: false
    allow_leverage: false
    allow_p2p_funding: false
    allow_api_withdrawals: false
    require_tds_reconciliation: true

  gold:
    execution_venue: MCX
    require_sebi_registered_broker: true
    require_commodity_segment_activation: true
    require_static_ip: true
    allow_offshore_cfd: false

    order_controls:
      internal_max_order_requests_per_second: 2
      exchange_registration_threshold_ops: 10
      market_orders_enabled: false
      ioc_orders_enabled: false
      require_expiry_management: true

  banking:
    own_name_accounts_only: true
    allowed_payment_rails:
      - NEFT
      - IMPS
      - UPI
      - RTGS

  taxation:
    tax_rules_version: "IN-2026-12"
    vda_base_tax_rate: 0.30
    vda_tds_standard_rate: 0.01
    health_and_education_cess_rate: 0.04

    allow_vda_loss_setoff: false
    allow_vda_loss_carryforward: false

    require_ca_review: true
    require_monthly_reconciliation: true

  review:
    frequency_days: 90
    block_unverified_venues: true
    block_unapproved_live_deployments: true
```

This configuration represents a conservative project policy. It must not be treated as a complete machine-readable statement of Indian law.

Rules that change over time should be versioned with effective dates, source references and the date on which they were verified.

### 5.9 Annual CA review

Before filing the annual income-tax return, prepare the following package for the CA.

| Document | Purpose |
|---|---|
| Annual crypto trade ledger | VDA disposal reporting |
| Acquisition-lot ledger | Statutory cost attribution |
| Crypto gain/loss report | Transaction-level tax calculation |
| Exchange TDS statements | Withholding verification |
| Form 26AS/AIS or Form 168 | Tax credit reconciliation |
| MCX broker contract notes | Commodity derivative transaction evidence |
| MCX annual P&L report | Business income computation |
| Derivatives turnover calculation | Tax audit assessment |
| Business expense ledger | Eligible expense deductions |
| Bank statements | Source and movement of funds |
| Advance tax payment records | Tax liability reconciliation |
| Opening and closing balances | Inventory and account reconciliation |
| Previous return records | Applicable historical tax treatment |

The annual process should establish:

- Correct VDA income classification.
- Applicable income-tax legislation and return forms.
- Transaction-level gains and restricted losses.
- TDS credits and outstanding mismatches.
- MCX business income and expense deductions.
- Applicable tax audit obligations.
- Advance tax payments and remaining liability.
- Relevant loss carry-forward eligibility.
- Accuracy of closing asset inventory and bank balances.

Maintain adequate reserves for advance tax rather than assuming VDA withholding fully settles annual taxation.

### 5.10 Record retention

For internal engineering purposes, maintain financial and compliance records for at least eight completed tax years, subject to confirmation of applicable statutory requirements.

This is a conservative project retention policy, not a universal statutory retention period for all records.

Preserve documents longer where:

- A tax assessment or appeal remains open.
- A bank account freeze remains unresolved.
- A platform insolvency or restructuring claim exists.
- An exchange or broker requests supporting records.
- A regulatory investigation is pending.
- Historical acquisition records remain necessary for assets still held.

### 5.11 Quarterly self-review routine

Run the review every three months, preferably at the end of March, June, September and December.

| Review area | Required action |
|---|---|
| FIU registration | Reconfirm approved crypto venues and check enforcement notices. |
| SEBI rules | Review new algorithmic trading circulars. |
| MCX rules | Check order restrictions, contract specifications and margins. |
| RBI rules | Review forex, LRS and payment-related developments. |
| Income tax | Review Finance Act changes, CBDT circulars and reporting forms. |
| Platform operations | Check withdrawals, custody changes and API availability. |
| Tax reconciliation | Resolve accumulated withholding mismatches. |
| API security | Review permissions, credentials and access logs. |
| Execution controls | Test throttling, order validation and emergency cancellation. |
| Bank trail | Investigate unmatched deposits or withdrawals. |
| Strategy changes | Review production deployments and approval status. |
| Data integrity | Restore backups and verify audit-log completeness. |

Every review should generate a dated report identifying the rule or platform reviewed, source document, previous status, current status, affected components, corrective action and completion status.

### 5.12 Red flags requiring an immediate trading halt

| Red flag | Required response |
|---|---|
| Platform stops deducting legally applicable TDS without explanation | Pause affected trading and obtain written clarification. |
| P2P counterparty requests payment through a third-party account | Reject the transaction. |
| Platform asks the user to use a VPN to bypass Indian restrictions | Stop using the platform. |
| Service guarantees returns or risk-free trading | Reject the service. |
| FIU registration is suspended, withdrawn or cannot be verified | Disable new exposure and assess authorised withdrawal options. |
| Exchange changes its deposit beneficiary without official confirmation | Suspend deposits. |
| Withdrawals become unexpectedly unavailable | Stop increasing exposure and investigate. |
| Broker reports unregistered algorithm activity | Halt automated order placement. |
| Static IP or API authorisation becomes invalid | Disable automated execution until corrected. |
| Bank reports suspicious funds or account restrictions | Stop affected transfers and preserve records. |
| Exchange trade history does not match the internal ledger | Halt affected strategies pending reconciliation. |
| API credentials are compromised | Revoke credentials and activate incident-response procedures. |
| Platform requests false residency or identity information | Reject the service. |
| Service requests seed phrases, private keys or unrestricted withdrawal permissions | Reject access and investigate potential fraud. |

An immediate trading halt should prevent new exposure while preserving the ability to cancel orders, reconcile open positions and execute permitted risk-reducing actions.

A compliance halt must not automatically trigger uncontrolled liquidation.

### 5.13 Final deployment gates

| Gate | Required outcome |
|---|---|
| G1 — Regulatory | Platform, broker and intended instruments verified |
| G2 — Banking | Own-name domestic payment route verified |
| G3 — Tax | CA-reviewed accounting and withholding setup |
| G4 — Security | Credentials, permissions and infrastructure secured |
| G5 — Backtesting | Fees, taxes, withholding and execution constraints modelled |
| G6 — Paper trading | Order lifecycle and reconciliation validated |
| G7 — Risk management | Position limits, margin controls and emergency stop tested |
| G8 — Compliance audit | Outstanding regulatory and accounting exceptions resolved |
| G9 — Live authorisation | Explicit approval required before enabling real-money execution |

Passing these gates establishes operational readiness criteria. It does not establish profitability or eliminate exchange, market, regulatory or execution risks.

### Summary — Compliant Default Stack for India

The compliant default architecture for this bot is a verified FIU-IND-registered Indian exchange with an authenticated spot trading API for crypto, such as CoinDCX or CoinSwitch PRO, and MCX gold derivatives through a SEBI-registered Indian broker such as Zerodha, Upstox or Dhan. Fund both accounts directly from the trader's verified own-name Indian bank account using officially supported domestic payment rails. Exclude offshore exchanges, offshore XAUUSD CFDs, unverified payout wallets and P2P settlement from the default system. Operate the MCX execution engine within the current retail algo-trading framework, including static IP requirements, applicable order-rate limits and permitted order types. Maintain separate crypto and commodity accounting ledgers, model VDA taxation and TDS-related working-capital constraints from the first backtest, and complete testnet or locally simulated paper trading before considering live deployment. Current platform registration, broker permissions and a CA-reviewed tax setup should remain mandatory deployment gates.

---
