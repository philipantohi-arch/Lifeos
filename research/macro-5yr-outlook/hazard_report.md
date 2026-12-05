# BDCR-27 Crash-Timing Engine — run 2026-12-03 (v0.2.1; first run 2026-09-28)

Response to the red-team memo. The 32-indicator composite is retained as the *structural* layer; everything below is new. Tags: T1 direct, T2 near-direct, T3 leading, T4 structural, T5 narrative (memo §25). Dollar figures: V verified in the record, E estimate, P placeholder.

## 0. Dashboard (memo §28)

| Metric | Value |
|---|---:|
| Systemic vulnerability (structural, de-duplicated) | 74.8 |
| BDCR-26 additive composite (for reference) | 69.3 |
| Transmission stress | 58.7 |
| Policy capacity remaining | 26.2 |
| Reflexivity | 25.9 |
| Liquidity stress | 38.3 |
| Credit deterioration | 83.3 |
| Market internals | 51.7 |
| Catalyst proximity | 100.0 |

**Crash hazard (systemic, ≥25% with financial transmission), posterior = prior blended with engine at λ=0.68, × policy-suppression modifier:**

| Window | Probability |
|---|---:|
| next 3m | 6.2% |
| 3-6m | 6.1% |
| 6-12m | 18.8% |
| 12-18m | 12.6% |
| 18-24m | 5.1% |
| 24-36m | 9.6% |
| 36-month cumulative | 58% |

- **Current modal month: Oct 2027**  (prior: Oct 2027; engine alone: Jan 2027)
- **80% timing interval: Feb 2027 – Apr 2029**
- **Confidence: MEDIUM** (cross-market confirmation 1 of 5 domains fully confirmed, 2.5 weighted; independent clocks converging on H2-2027/H1-2028: 5 of 5)
- First-crack candidate node: **Oracle** (distance-to-default proxy 0.70); most central node: **Nvidia**; highest centrality × fragility: **OpenAI**
- Primary transmission: engine B (AI capital cycle), furthest along its chain on Tier-1 evidence (stage 4: *funding contraction (gates, failed syndication)*)
- Confidence decomposition: specification stability 87% of 162 specs keep the modal month within ±2 months (modal distribution {'Oct 2027': 120, 'Sep 2027': 21, 'Jul 2027': 12, 'Jan 2027': 9}); cross-market confirmation 1/3 required; combined score 0.60 → **MEDIUM** (continuity: the Oct-2 run scored 0.83 → HIGH with 100% stability; the Dec-3 draft before the audit 0.76 → HIGH; the audit's partial equity-breadth domain is what moves the label)
- Key clock: the Treasury rollover (~$12.0T over the next 12 months repricing from 3.45% toward 4.9%) and the Q1–Q2 2027 AI funding need (Oracle FY27 + OpenAI round); see §3.

### Three-date output (memo §27)

| Clock | Modal month | 80% interval | 36-month cumulative |
|---|---|---|---:|
| A — First crack (Tier-1 credit/liquidity event) | **Dec 2026 – Feb 2027** (Dec 9 FOMC + buyback; Dec 11 CR; ~Dec 15 Oracle FQ2 / Jupiter; Dec 17 Micron; Jan 1 BDC windows; late-Jan 2027 capex guides; Feb 3 QRA) | Dec 2026 – Apr 2027 | n/a (event, not index) |
| Correction (≥10%) | **Dec 2026** | Dec 2026 – Apr 2028 | 85% |
| B — Bear market (≥20%) | **Sep 2027** | Feb 2027 – Mar 2029 | 58% |
| C — Systemic crash (≥25% + transmission) | **Oct 2027** | Feb 2027 – Apr 2029 | 58% |

Moves earlier if: an AI-chain credit event (a neocloud or Oracle-linked default, an SPV impairment, a Jupiter lender enforcement), a hyperscaler 2027 capex guide CUT in late January, a Jan 1 BDC window with a new gate or a fund-level forced sale, or the confirmation count reaching 3 of 5 for two consecutive observations (plumbing or the real economy joining credit and equities). Moves later if: HY OAS re-tightens below 320 and holds; the 30Y closes <5.30% for five sessions on a growth scare the Fed accommodates; the Jan 1 requests fall at every flagship fund; Micron confirms rising DRAM contract prices into 1Q27; the AI funding-gap coverage ratio rises above 1.2 on new equity.

## 1. Causal-factor model (memo #2)

Nine latent factors; within-factor aggregation is 0.6·max + 0.4·mean, so several symptoms of one shock count roughly once. De-duplicated systemic vulnerability **74.8** vs the additive composite 69.3.

| Factor | Weight | Score /3 | Members (score) |
|---|---:|---:|---|
| Sovereign funding | 18 | 2.60 | Net interest / federal revenue (3), Deficit % of GDP (2), Debt held by public % GDP (2), r-minus-g on federal debt (0), 10Y term premium (2), Auction stress composite (2), Foreign official demand (2), 30Y yield stress level (3) |
| Monetary constraint | 12 | 1.90 | Core PCE y/y (2), Inflation expectations (survey vs market) (2), Fed independence stress (2), Monetization & real-rate stance (Stage-5 GATE) (1) |
| Equity valuation/speculation | 12 | 2.80 | Shiller CAPE (2), Equity risk premium (2), Top-10 S&P concentration (3), Retail froth (margin debt + 0DTE) (3) |
| AI capital cycle | 14 | 2.90 | AI capex-to-revenue gap (2), Circular / vendor-financed revenue share (3), Net investment / GDP (capital-cycle position) (3), Forensic first-credit-event tripwires (3) |
| Private/corporate credit | 10 | 2.00 | Credit complacency/stress (two-sided) (2), Debt/SPV-financed share of AI capex (2) |
| Household leverage | 12 | 1.80 | Card + auto 90+ delinquency transitions (2), Utilization / maxed-out / min-pay share (2), Subprime auto 60+ (Fitch ABS index) (2), Student loan 90+ share (2), Household debt service ratio (0), Subprime lender defaults / funding stress (1) |
| External/global funding | 10 | 2.00 | External conflict index (2), Reserve erosion & gold signal (2), China / global contagion index (2) |
| Political/institutional | 6 | 2.00 | Internal disorder index (2) |
| Liquidity/plumbing | 6 | 1.15 | engine inputs (MOVE, stock-bond corr, plumbing) — no BDCR-26 indicator exists; gap accepted |

## 2. Four crash engines (memo #4, #8–#10, #19)

| Engine | Chain stage reached (T1/T2 evidence) | Reflexivity | Refi coverage | T1 / T2 items | Clock |
|---|---|---:|---:|---|---|
| E — Market plumbing | 3: volatility regime shift — VOLATILITY REGIME SHIFT CONFIRMED: VIX 35.89 (Nov 20), 28.2/28.3 on Nov 5/25 (T1 price data); HY +53bp in one week (T2); 10Y -30bp in two weeks then +22bp in two sessions (T2); SOFR spike to IORB+7 Oct 30-Nov 5, faded (T2); Arini $800M+ margin-call liquidation Oct 30 (T2: first forced liquidation of the cycle, one fund); Fed FSR: hedge-fund leverage highest since 2013 (T3). Absent: broad margin increases, fails, SRF draws, correlation-1 selling (the Dow fell 9.8% peak-to-trough but recovered faster than the index). | 0.50 (collateral loop engaged in the AI names (NVDA -47% peak-to-trough with record volume Nov 23) but not index-wide; the rest of the market absorbed the rotation) | 1.00 | 1 / 4 | Dec 9 FOMC hike + 20-30Y buyback -> Dec 18 quad witching and year-end funding -> Feb 3 QRA; thereafter whenever a second 10% leg meets the collateral loop |
| A — Sovereign / bond-market | 3: credit-spread widening — 30Y cycle-high close 5.67 (Oct 7) with Kim-Wright term premium >=1.0 in early October (T1); Sept TIC foreign official -$80.9B, China lowest since 2008 (T1); November refunding: serial small tails with indirects at 15-month / 3-year lows (T1); 10Y back to 5.07 on Dec 2 as the Fed hikes (T1). AGAINST: Oct 7-8 auctions cleared at the highs; the 30Y fell to 5.24 on flight-to-safety; buyback offers collapsed (holders no longer need the exit); QRA kept coupons unchanged. Stage 4 markers of Oct 2 (holders exiting through the backstop) faded, so the chain reading steps back to 3. | 0.82 (loop gain 0.03 pp/pp per year (damped, cumulative); rescue failures 4 of the last 8 ops; the Fed's hike path has replaced term premium as the driver) | 0.65 | 3 / 3 | Dec 9 FOMC (+25bp, 2+ more signalled) -> Dec 11 CR -> Feb 3 QRA with Q1-27 borrowing $800B and 'at least' dropped from guidance -> H2-27 rollover at 5%+ and the FY27 interest step-up |
| B — AI capital cycle | 4: funding contraction (gates, failed syndication) — FUNDING CONTRACTION markers appeared: OpenAI cut its round $30B -> $20B at ~$1.25T with <50% committed (T2); Oracle forced into $20B of equity and 7.0-8.65% notes (T1, Nov 2) with CDS at a record ~356 and bond spreads +178bp in three months (T2); ING's $500M data-centre loan auction drew muted bids, HSBC sold DC paper in the mid-80s (T2); October HY primary -60% with pulled deals (T2); Microsoft non-renewal of Oracle AI-cloud capacity (T2); NVDA Nov 17 balance sheet (10-Q not yet on EDGAR, due Dec 4): A/R $81.0B = DSO 63.7 days, inventory $39.7B (T1); CoreWeave 2032s <80c, CDS ~1,200 (T2); Anthropic priced $83 and broke issue in four sessions (T1 market event); MU/SK hynix -40-45% without a confirmed DRAM rollover (T2); Micron FY27 capex >$40B, B200 rentals RISING (T3 against). Still absent: a default, an SPV impairment, a capex cut. | 0.70 (the equity leg ran first (NVDA -47%, ORCL -65% from peak): collateral values for GPU-backed and vendor-financed paper are now marked; capex -> revenue coverage ~36-41% (genAI revenue ~$260-300B on ~$725B of capex; gap ~$465B); prepayment financing in revenue (ASC 606) and the OpenAI-Oracle-SoftBank triangle = A->B->A loop live) | 0.84 | 3 / 7 | Dec 9-10 Broadcom, ~Dec 15 Oracle FQ2 (Jupiter cure/waiver), Dec 17 Micron (DRAM rollover test) -> Jan 1 BDC windows + late-Jan hyperscaler 2027 capex guides + OpenAI round close (Q1-27) -> H2-27 write-off window |
| C — Private credit | 5: gates — PC sequence still at 'gates' (stage 5 of 7): Oct 1 windows all capped at 5% (BCRED ~10% requested / 49.9% filled; OTIC 39%; OCIC 16.8%; ADS 14.7%; HLEND 11.5%), industry filled ~47%, $5.1B unmet (T2); Fitch PC default 6.2% (T2); KBRA MM default 3.9% record (T2); Q3 marks: BCRED NAV five straight declines, BXSL dividend cut $0.77 -> $0.60 and $231M realised loss, ARCC/FSK/GSBD/KBDC non-accruals up (T2); FS KKR cut to BB+ by Fitch (T1, dated Apr 9); ICMB below 150% asset coverage -> merger at 90% of NAV (T2, micro-cap); OWL ~$9 (-34% in the window) (T2). NOT reached: fund-level forced sales, insurer/pension writedown (T1 absent), large-BDC covenant breach. | 0.55 (gates -> NAV doubt -> redemptions -> gates: loop live but capped by the 5% structure; listed BDCs at 77% of NAV = the market's own mark; Jan 1 is the next test) | 0.85 | 1 / 6 | Jan 1 Q4 windows (second gate wave) -> Q1-27 BDC 10-Ks and the Fitch December print -> 2027 BDC unsecured maturities (placeholder) |
| D — Consumer / recession | 2: lender concern (CDS, marks) — LENDER CONCERN with a labour REBOUND: America's Car-Mart filed Chapter 11 Nov 24 after 14 waivers (T1); CACC Q3 loss, $410.9M provision, forecast cut $291M (T2); Fitch subprime 60+ 6.23% (T2), prime 0.49% contained (T2, stale); NY Fed Q3 card transition 6.87% flat (T2); saving rate 3.8% Sept (T2, below the re-based 4.0 line); real wages ~-0.9% (T2). AGAINST: payrolls +165K with +84K revisions, UR 4.1, claims 189K, hires 3.4%, Q3 GDP 4.3%, Conference Board 103.3, retail control +0.6 (T2) -- the Oct-2 'labor turned' read was revised away. | 0.30 (delinquency -> tighter credit -> spending -> jobs: not self-reinforcing while claims <230K and payrolls run +100K; the income side re-accelerated) | 1.05 | 1 / 3 | the Dec 9 hike + 7.3% mortgages + 3.3% core PCE transmit on a 6-9 month lag -> Q3-Q4 2027 (pushed back from Q1-Q2 on the October labour revisions) |

Reading (Dec 3): the AI capital-cycle engine (B) has overtaken the sovereign engine (A) on both chain stage and Tier-1 evidence -- the equity leg (NVDA -47%, ORCL -65% from peak), Oracle's forced $20B raise, Nvidia's 63.7-day DSO and $39.7B inventory, the OpenAI round cut and the failed data-centre loan auctions are a funding contraction without a default. Engine A stepped back from stage 4 to 3 as the long end rallied and buyback offers dried up, though the 10Y is back above 5% on the Fed's hike path. Engine C is still at 'gates' with Jan 1 the test. Engine D's clock moved LATER on the October labour revisions despite Car-Mart's filing. Engine E recorded the volatility regime shift (VIX 35.9) and the first margin-call liquidation but no plumbing failure. The hazard curve is a union of the five.

### 2b. Dalio decision tree (BDCR 2.0 memo §5) — encoded conditions, current pass/fail

| # | Node | Condition (specified before looking) | Reading | Tier | Passes |
|---|---|---|---|:---:|:---:|
| 1 | Debt rising faster than income | federal debt growth vs nominal GDP growth (y/y) | debt +~7% (FY26 deficit $1.99T) vs NGDP +6.0% y/y (Q3, BEA, V): debt still faster | T4 | YES |
| 2 | Debt service becoming restrictive | net interest / revenue >= 18% OR marginal r - g > 0 | ~19.5% (R: $1,052B headline / $5,403B, gross-vs-net unresolved; the band-3 floor of $972B is robust on run-rates); marginal r-g at the 10Y 5.07 vs NGDP +6.0% = -0.9pp (V) -- the node passes on the interest clause | T2 | YES |
| 3 | Monetary policy unable to fully offset | Fed constrained by inflation: core PCE >= 3% with headline >3% while policy is restrictive; real EFFR > 0 | core PCE 3.3% (Oct, up three straight months), headline 3.8%, PPI 6.5% y/y; the Fed is HIKING (Dec 9 at ~95%, 2+ more signalled); real EFFR +0.6 (V) | T2 | YES |
| 4 | Credit contraction | HY OAS > 400 OR bank C&I standards tightening > +20 net OR private-credit gates AND defaults > 6% | HY 377 (Nov 26; no); SLOOS +1.7 net (no); gates + Fitch 6.2% (headline) defaults = YES on the third clause. CORRECTION: the Oct-2 run marked this node False on a 'private only' reading that the written condition does not contain; the written OR is met (and has been since Sep 30), so the tree stage was understated by one node in the Oct-2 run | T2 | YES |
| 5 | Spending deterioration | real retail sales < 0 y/y OR claims > 260K OR saving rate < 4.0% on the BEA-revised series (re-based Oct 2; a two-consecutive-months qualifier applies from the next review) | retail +6.8% y/y nominal (~+2.8% real); claims 181K; saving rate 3.8% in SEPTEMBER (<4.0 on the re-based series, V): the node PASSES under the Oct-2 single-month wording (audit: the two-month qualifier added in the draft was a re-anchoring in the benefiting update); the October print (Nov 25 release) was not retrieved; Cyber Week +9.9% and Conference Board 103.3 say the deterioration is in saving, not spending | T2 | YES |
| 6 | Deleveraging regime | household or corporate debt/GDP falling with defaults rising | no | T2 | no |

Tree stage **5 of 6**: the system stops at **Deleveraging regime**. The credit-contraction node now PASSES on its private-credit clause (gates with Fitch defaults above 6%), a correction of the Oct-2 encoding; the spending node turns on the saving rate (3.8% in September against the 4.0% re-based line) and the October print, with claims (189K) and real retail sales both still benign. Deleveraging has not begun.

### 2c. Reflexivity loops (BDCR 2.0 memo §13) — one-year gain of each loop

| Loop | Gain | Note |
|---|---:|---|
| Sovereign: yield -> interest -> deficit -> issuance -> yield | 0.03 | damped within a year; compounds into the 2028-29 interest step-up (V inputs) |
| Credit: losses -> lending -> activity -> defaults | 0.25 | live in private credit; HY 348 after a 377 peak, IG 94, SLOOS +1.7 net -- the bank channel is not yet tightening (E) |
| Collateral: prices -> collateral -> margin -> forced selling -> prices | 0.50 | margin debt record, CTA down-tape branch engaged, corporate buyback window reopened mid-October: the strongest loop today (E) |

Gain scale: >1 explosive, 0.3–1 self-reinforcing, <0.3 damped. The collateral loop is the only one in the self-reinforcing band today; the sovereign loop is damped on a one-year horizon but compounds.

## 3. Liability maturity clock (memo #3, #22, #24) — $B per quarter

| Cohort | 2026Q4 | 2027Q1 | 2027Q2 | 2027Q3 | 2027Q4 | 2028Q1 | 2028Q2 | 2028Q3 | 2028Q4 | Tag | Source |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| Hyperscaler bond issuance need | 70 | 100 | 105 | 105 | 110 | 110 | 110 | 110 | 110 | E | GS: ~$250B 2026 / ~$400-420B 2027 hyperscaler bonds (Sep-16/22 notes); 2028 held flat |
| Oracle external funding (capex - OCF) | 16 | 16 | 16 | 17 | 17 | 17 | 17 | 17 | 17 | E | FY27 capex $90-95B, FCF guide -$42B; $20B raised Nov 2 (86.2M shares at $116 + $10B notes 7.0-8.65%, V) covers ~2 quarters; pledged <=$20B more through FY30; CDS ~356 |
| OpenAI funding need | 10 | 15 | 15 | 20 | 20 | 30 | 30 | 35 | 35 | E | deck: FCF -$278B 2026-30, cash out by 2028; SoftBank $10B funded Oct 1 (V); late-Oct round cut $30B -> $20B at ~$1.25T with <50% committed (R); IPO 2027 at the earliest |
| Neocloud / GPU-collateral debt (CRWV, NBIS, xAI SPV) | 4.0 | 5.0 | 6.0 | 8.0 | 8.0 | 10 | 10 | 10 | 10 | E | CRWV $4.2B convert (V), DDTL amortization schedules, xAI $12.5B SPV debt (V); maturities NF -> profile assumed |
| Project-level DC debt (Jupiter, Hyperion, Meta ladder) | 5.0 | 8.0 | 10 | 10 | 12 | 12 | 12 | 12 | 12 | E | Jupiter $18B (V, in distress), Digital Drive 9.25% (V), CleanSpark 8.25% (V); construction-draw profile assumed |
| Private-credit BDC redemptions (gated 5%/qtr) | 25 | 25 | 25 | 25 | 25 | 25 | 25 | 25 | 25 | E | all perpetual BDCs capped 5%/qtr (V); Oct 1 window: requests ~10-39% of NAV, ~47% filled industry-wide, $5.1B unmet (R); Jan 1 window next |
| BDC / private-credit fund unsecured maturities | 5.0 | 8.0 | 10 | 8.0 | 10 | 12 | 12 | 12 | 12 | P | PLACEHOLDER: fill from BDC 10-Ks; OBDC/BCRED/ARCC ladders |
| Leveraged loans maturing | 25 | 35 | 40 | 45 | 50 | 70 | 75 | 80 | 80 | E | US LL maturity wall ~$150B 2027 / ~$300B 2028 (E, general market data; fill from PitchBook/LCD) |
| CRE / CMBS maturities | 220 | 225 | 225 | 225 | 225 | 210 | 210 | 210 | 210 | E | MBA ~$900B/yr 2026-27 (E); office share the stressed slice |
| Subprime auto / BHPH facilities | 1.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | V/E | Car-Mart FILED Nov 24 after 14 waivers ($300M TL defaulted; 363 sale ~$370M; ABS trusts outside the case) (V); CACC $410.9M provision; ABS BB spreads NF |
| Treasury coupon + bill rollover (repricing) | 2,400 | 2,450 | 2,450 | 2,500 | 2,500 | 2,550 | 2,550 | 2,600 | 2,600 | E | ~33% of ~$29.5T reprices within 12m (V) + $2.1T deficit (V) -> ~$11.8T/yr, spread evenly |
| **Private/AI/credit total (ex-Treasury, ex-CRE)** | **162** | **213** | **228** | **239** | **253** | **287** | **292** | **302** | **302** | | |

The wall is back-loaded: the private/AI/credit funding need rises from ~$162B in 2026Q4 to ~$302B a quarter by 2028 while the cheapest source (hyperscaler IG at ~115bp over) is the one whose spread is widening deal by deal. PLACEHOLDER rows must be filled from 10-Ks before the clock is used for dates finer than a quarter.

## 4. AI funding-gap test (memo #3) — next 12 months, $B

| Case | Required external funding | Equity available | Debt capacity | Gap | Coverage |
|---|---:|---:|---:|---:|---:|
| base | 750 | 150 | 480 | 120 | 0.84 |
| rates +100bp | 750 | 150 | 408 | 192 | 0.74 |
| rates +200bp | 750 | 150 | 336 | 264 | 0.65 |
| AI revenue -30% | 834 | 150 | 480 | 204 | 0.76 |
| spreads +150bp | 750 | 150 | 372 | 228 | 0.70 |
| utilization -20% | 764 | 150 | 480 | 134 | 0.82 |
| asset values -25% (GPU/DC collateral) | 750 | 150 | 438 | 162 | 0.78 |
| financing window half-closed (-30%) | 750 | 150 | 336 | 264 | 0.65 |
| all: +100bp, rev -30%, spreads +150, util -20% | 848 | 150 | 300 | 398 | 0.53 |
| severe: +200bp, rev -30%, assets -25%, financing -30% | 834 | 150 | 215 | 469 | 0.44 |

Base case: the complex funds itself only because the IG market is assumed to absorb ~$480B (marked down from $520B on the November repricing); coverage falls below 1.0 under any single stress. The measurable clock is the IG/private spread on AI paper and the hyperscalers' 2027 capex guides in late January, not the capex number itself.

## 5. Sovereign engine (memo #11–#15)

- Repricing in the next 12 months: **$12.0T** (33% of marketable debt + deficit) at a marginal rate ~4.9% vs average coupon 3.45% → extra interest **$174B/yr** from one year of rollover; net interest / revenue 19.5%; marginal r−g **+-0.1pp** (the average-coupon r−g is still negative: the memo's point exactly).
- Treasury-demand clearing (FY27, $T): required absorption 2.20 − identified demand 1.10 = residual **1.10T** for price-sensitive domestic private buyers → required yield premium ≈ **+28bp** at 25bp/$T (E). All demand inputs are estimates; the structure is the deliverable.
- Reflexivity loop (yield → interest → deficit → issuance → yield): gain **0.03 pp per pp per year** — damped within a year, but it compounds and is the loop the 2028–29 interest step-up feeds.
- Buyers'-strike detector: score 0.32, verdict **noise** (1 of 10 scored auctions with ≥2 stress flags). Serial small tails with eroding indirect shares; no auction near the failed-adjacent definition.
- Failed-rescue counter: half-lives [2, 1, 37, 33, 1, 4, 11, 8] sessions, fill ratios [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.2, 0.06]; **decaying = True**. Reading: 4 of the last 8 operations saw the pre-op yield regained within five sessions (convention in the RESCUES table); the last two were under-offered, which the counter reads as held, not as success.
- Policy-exhaustion clock: **26 / 100 capacity remaining** (tier-weighted): Fed rate room 50; Fed balance sheet/QE 30; Treasury buybacks 30; Fiscal impulse 12; Foreign demand 20; Political capacity 25.

## 6. Cross-market confirmation (memo #16)

| Domain | Confirmed | Evidence |
|---|:---:|---|
| Treasury stress | PARTIAL | RETREATED to partial: 30Y 5.67 (Oct 7 cycle high) -> 5.24 (Nov 25) -> 5.42 (Dec 2); 10Y 5.36 intraday -> 4.85 -> 5.07; Kim-Wright term premium 1.10 -> 0.89; MOVE 113.6 -> ~97; Oct 7-8 auctions cleared AT the highs; November refunding tailed 0.4-1.0bp with indirects at multi-year lows; TIC Sept official -$80.9B; buyback offers collapsed (V/R). Stress is latent (10Y back above 5% on the hike path), not acute |
| Credit stress | YES | CONFIRMED: FRED HY 352-377 for nine straight closes (Nov 19 - Dec 1; 348 Dec 2), the week to Nov 20 +53bp = 2026's largest; CCC 1,417 = 3-yr max, single-B 413, IG 99; Oracle 5Y CDS record ~356 with bond spreads +178bp in 3 months; CoreWeave 2032s <80c / CDS ~1,200; Fitch PC default 6.2%; October HY primary -60% m/m with >$5B of deals pulled; loans <80c 8% of the index; Arini forced sale; Optimum skipped a coupon (V/R) |
| Equity breadth | PARTIAL | PARTIAL: the index event is confirmed -- S&P -11.6% close-to-close (7,818.93 Oct 6 -> 6,910.39 Nov 20), NDX ~-10% at Dec 3, semis far worse (NVDA -47.5%, MU -40%), VIX 35.89 (V) -- but this domain is BREADTH, and the participation statistics (new lows vs highs, % above the 200dma) are pending; the same vendor series shows the Dow -9.8% peak-to-trough (record 53,356 Nov 4) and -4.3% at Dec 3, R2K -2.7%: the broad market corrected 4-5%, the leaders 10-47%. Scored 0.5 until the participation data arrive (audit, Dec 3) |
| Funding/plumbing stress | PARTIAL | PARTIAL/EPISODIC: SOFR 3.97% (IORB+7) Oct 30 - Nov 5 then back to 3.90; SRF ~$5M; no fails spike; refunding settlement clean; but the first margin-call liquidation (Arini, $800M+) and a VIX-36 day happened (V/R) |
| Real-economy deterioration | PARTIAL | REVERSED since Oct 2: payrolls +165K (Oct) with +84K revisions, UR 4.1, claims 189K (4-month low), continuing 1.697M, Q3 GDP 4.3%, Conference Board 103.3 (highest since Jan-25), retail control +0.6 (V); against: real wages ~-0.9% y/y, saving 3.8% (Sept), core PCE 3.3 and rising, Car-Mart Ch.11, CACC loss/provision, mortgage 7.2-7.3% |

**1 of 5 fully confirmed** (2.5 weighted). The 3-of-5 rule is NOT met: the systemic-clock hazard is gated to 68% of its unconfirmed value. This is why the near-term systemic hazard stays low while the correction hazard is high.

## 7. Market internals (memo #7)

| Signal | Reading | Stress 0–1 | Tier |
|---|---|---:|:---:|
| Breadth: new lows vs new highs | Nov 20 AI liquidation: lows swamped highs (counts pending the market sweep); by Dec 3 the Dow is -4.3% from its Nov 4 record and the R2K -2.7% while NDX is ~-10% and semis far below -- the Oct-2 'lows > highs with NDX at a record' divergence inverted into 'leaders broken, rest corrected less' | 0.6 | T2 |
| Breadth: % above 200dma / 50dma | pending (mkt sweep); the Dow/R2K recovered more than the S&P (-5.3%) from the Nov 20 low, which implies participation broadened in the rebound; 0.5 is a placeholder pending data | 0.5 | T2 |
| Leadership: equal-weight vs cap-weight | Dow 51,083 (Dec 3) vs record 53,356 (Nov 4), -4.3%; R2K 2,778 (+7.6% from the Nov 20 low, -2.7% from Nov 4); S&P 7,408 (-5.3% from the Oct 6 record 7,818.93); NVDA -37% from its Oct 6 peak: rotation OUT of AI leadership into everything else (V) | 0.5 | T2 |
| Leadership: semis / memory | NVDA $239.24 (Oct 6) -> $125.53 (Nov 20, -47.5%) -> $150.94 (Dec 3) through the Huang resignation (Nov 12) and reinstatement (Nov 23) (V); MU ~$1,097 -> <$600 -> ~$650-700, SK hynix -45% (R); Polymarket 'AI bubble burst in 2026' 8% -> 62% (Nov 22) -> 17% | 0.9 | T2 |
| Volatility: VIX / VVIX | VIX 35.89 close Nov 20 (highest since Apr-25), 28.2 Nov 5, 28.3 Nov 25, 18.4 Dec 3 (V): spike-and-collapse regime; realised 1m vol ~25 | 0.6 | T2 |
| Volatility: MOVE | 113.6 (Oct 5, 2026 high) -> ~93-98 through November (97.5 Nov 25) (R); the 10Y round-tripped 5.36 -> 4.85 -> 5.07 inside seven weeks | 0.5 | T2 |
| Stock-bond correlation | NEGATIVE in the selloffs: 10Y -19bp Oct 22 and 5.15 -> 4.85 (Nov 13-25) as the S&P fell 11.5% -- bonds hedged equities again (V); but Dec 1-2 the 10Y jumped to 5.07 with stocks flat on hike pricing (V) | 0.3 | T2 |
| Liquidity: Treasury depth / repo / SRF | SOFR spiked to 3.97% (IORB+7) around Oct 30-Nov 5 on settlements, back to 3.90 by Nov 13; SRF ~$5M; ON RRP ~$0.4B; refunding settlement Nov 16 clean; no fails spike; buyback OFFERS collapsed (Nov 17 $4.55B vs $6B cap) = dealers do not need the exit (R) | 0.3 | T2 |
| Positioning: CTAs / dealer gamma | after an 11.5% correction the systematic community is modelled flat-to-short with re-leveraging triggers above ~7,450-7,500 (E); dealer gamma pending (mkt sweep); Oct 2 'asymmetric to the upside' resolved as a sell programme Nov 5-20 | 0.5 | T3 |
| Positioning: margin debt | Aug $1.45T record (+37% y/y); Sept/Oct FINRA prints pending (mkt sweep); Arini's $800M forced sale on prime-broker margin calls (Oct 30, V) was the cycle's first margin-call liquidation; Fed FSR (Nov 13): hedge-fund leverage highest since 2013 (R) | 0.7 | T2 |
| Positioning: pension / blackout | buyback window open since ~Oct 13; quarter-end Dec 31 rebalance = equity BUY after a down quarter (E); Dec 18 quad witching; Jan 1 BDC windows | 0.3 | T3 |

Internals score **52 / 100**: bond volatility and positioning are stressed, equity volatility is not — the transition signal is half-formed.

## 8. Historical analogue engine (memo #18)

State vector ['capez', 'cape_lvl', 'ret12', 'dy10', 'rvol', 'erp_pp'] at t, t−3, t−6, t−12 (CAPE z-score vs 20-yr mean, CAPE level, 12-month return, 12-month change in the 10-year, realized 12-month vol, ERP) over the Shiller monthly record 1881–2023 (1651 months); distance = ½ point distance + ½ DTW over the trajectory; 20 nearest, de-clustered at 18 months. Current-state inputs are ESTIMATES (Dec 3: 12m return +8%, 10Y +0.9pp, CAPE ~37.5, ERP +0.3; three months ago +17%, +0.9pp, 40.5, −0.5). VIX is not used (unavailable before 1990); pre-1982 episodes are therefore included.

| Match date | Distance | CAPE | Months to −10% | to −20% | to −25% |
|---|---:|---:|---:|---:|---:|
| 2000-02-01 | 1.16 | 42.2 | 10 | 13 | 19 |
| 1997-05-01 | 2.01 | 29.9 | 16 | >36 | >36 |
| 2018-11-01 | 2.07 | 30.2 | 16 | >36 | >36 |
| 2002-06-01 | 2.57 | 26.4 | 1 | >36 | >36 |
| 2006-05-01 | 2.73 | 25.6 | 20 | 28 | 29 |
| 2004-06-01 | 2.74 | 26.4 | >36 | >36 | >36 |
| 2007-12-01 | 2.81 | 26.0 | 3 | 10 | 10 |

Empirical hazard from the matches (events / at-risk per bucket):

| Bucket | −10% | −20% | −25% |
|---|---|---|---|
| 0-6m | 2/7 = 29% | 0/7 = 0% | 0/7 = 0% |
| 6-12m | 1/5 = 20% | 1/7 = 14% | 1/7 = 14% |
| 12-18m | 2/4 = 50% | 1/6 = 17% | 0/6 = 0% |
| 18-24m | 1/2 = 50% | 0/5 = 0% | 1/6 = 17% |
| 24-36m | 0/1 = 0% | 1/5 = 20% | 1/5 = 20% |

Mechanism filter ON: candidates restricted to the 111 months (of 1651) that satisfy rule R1 or R2 at the match date, so matches share the transmission mechanism, not just the chart (BDCR 2.0 memo §6, §15). Small-sample caveat: twenty matched months, many from the same few regimes. The analogue hazard enters the engine curve at 30% weight.

Chart-only matching (no mechanism filter), for comparison — the memo warns against exactly this: 2000-02, 1997-05, 2018-11, 1966-04, 1929-10, 2004-07, 2002-06, 1902-05, 2006-02, 1968-07.

### 8b. Backtest of pre-specified mechanism rules (BDCR 2.0 memo §4–§6)

Rules written before looking at outcomes: **R1 no-cushion valuation** = CAPE >= 25 AND (E/P - 10Y) <= +0.5pp; **R2 rate shock into richness** = CAPE >= 25 AND 12-month change in 10Y >= +0.75pp; **R3 top formation** = R1 AND 12-month return >= +10% AND realized vol rising vs 6 months earlier. Today satisfies R1, R2 and R3. Outcome = a drawdown of the stated size from the running high within the stated horizon, measured on Shiller monthly prices 1881–2023. In-sample / out-of-sample split at 1960.

| State | n | P(−10% in 12m) | P(−20% in 24m) | P(−25% in 36m) | pre-1960: n, −25%/36m | post-1960: n, −25%/36m |
|---|---:|---:|---:|---:|---|---|
| R1 no-cushion valuation | 89 | 51% | 47% | 52% | 0, 0% | 89, 52% |
| R2 rate shock into richness | 17 | 41% | 53% | 59% | 0, 0% | 17, 59% |
| R3 top formation | 29 | 28% | 17% | 31% | 0, 0% | 29, 31% |
| R1 AND R2 (today) | 12 | 50% | 75% | 75% | 0, 0% | 12, 75% |
| ALL months (base rate) | 1674 | 38% | 29% | 32% | 948, 37% | 726, 24% |

Episodes in today's state (R1 AND R2): [('1997-01-01', '1997-01-01'), ('1999-09-01', '2000-05-01'), ('2004-05-01', '2004-06-01')]. Read the lift, not the level: the rules were specified from the mechanism (no cushion + rate shock into richness), not tuned, and the question is whether the conditional rates beat the base rate in BOTH halves of the sample. Where they do, the mechanism has historical support; where the post-1960 sample is a handful of months, the test is inconclusive and says so.

## 9. Network centrality (memo #20)

| Node | Centrality | Distance-to-default proxy | Centrality × fragility |
|---|---:|---:|---:|
| OpenAI | 0.66 | 0.60 (T2) | 0.39 |
| Oracle | 0.54 | 0.70 (T2) | 0.38 |
| Blue Owl | 0.58 | 0.50 (T2) | 0.29 |
| Equities | 0.61 | 0.45 (T3) | 0.27 |
| CoreWeave/neoclouds | 0.36 | 0.68 (T2) | 0.25 |
| Hyperscalers | 0.90 | 0.25 (T2) | 0.22 |
| Nvidia | 1.00 | 0.22 (T2) | 0.22 |
| Treasury | 0.58 | 0.32 (T1) | 0.19 |
| Private credit/BDCs | 0.37 | 0.50 (T2) | 0.18 |
| Memory/semis | 0.32 | 0.40 (T3) | 0.13 |
| Corporate debt/IG | 0.37 | 0.28 (T2) | 0.10 |
| Japan (JGB/yen) | 0.24 | 0.40 (T2) | 0.10 |
| Foreign reserve mgrs | 0.27 | 0.25 (T2) | 0.07 |
| Consumers | 0.21 | 0.28 (T3) | 0.06 |
| Banks | 0.32 | 0.12 (T2) | 0.04 |
| Fed | 0.16 | 0.10 (T3) | 0.02 |
| Housing | 0.08 | 0.20 (T3) | 0.02 |
| MMFs | 0.31 | 0.05 (T2) | 0.02 |

## 10. Hazard curves (memo #17) — monthly P(crash in t | none before t)

| Month | Correction prior | Correction post | Bear prior | Bear post | Systemic prior | Systemic engine | Systemic post | Suppression |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Dec 2026 | 10.0 | 9.2 | 2.1 | 2.2 | 1.5 | 2.6 | 2.0 | 0.90 |
| Jan 2027 | 11.1 | 9.8 | 2.2 | 2.3 | 1.5 | 2.8 | 2.1 | 0.90 |
| Feb 2027 | 12.5 | 10.7 | 2.4 | 2.5 | 1.5 | 2.6 | 2.2 | 1.00 |
| Mar 2027 | 7.1 | 8.6 | 2.7 | 2.5 | 1.7 | 2.4 | 2.2 | 1.00 |
| Apr 2027 | 7.7 | 9.0 | 2.9 | 2.5 | 2.0 | 2.2 | 2.2 | 1.00 |
| May 2027 | 8.3 | 9.0 | 3.2 | 2.6 | 2.2 | 2.1 | 2.2 | 1.00 |
| Jun 2027 | 9.1 | 8.9 | 3.6 | 3.2 | 2.4 | 2.9 | 2.9 | 1.00 |
| Jul 2027 | 10.0 | 9.4 | 5.2 | 3.8 | 4.8 | 2.9 | 3.7 | 1.00 |
| Aug 2027 | 11.1 | 10.0 | 5.8 | 4.1 | 5.4 | 3.0 | 4.0 | 1.00 |
| Sep 2027 | 2.3 | 7.0 | 6.5 | 4.3 | 6.1 | 3.0 | 4.2 | 1.00 |
| Oct 2027 | 2.4 | 7.0 | 6.6 | 4.3 | 6.9 | 3.0 | 4.5 | 1.00 |
| Nov 2027 | 2.4 | 6.8 | 6.7 | 4.3 | 7.0 | 2.9 | 4.5 | 1.00 |
| Dec 2027 | 2.5 | 8.1 | 6.8 | 4.3 | 7.0 | 2.0 | 3.8 | 1.00 |
| Jan 2028 | 2.6 | 7.7 | 6.8 | 4.2 | 7.1 | 1.8 | 3.7 | 1.00 |
| Feb 2028 | 2.6 | 7.2 | 6.9 | 4.1 | 7.1 | 1.5 | 3.6 | 1.00 |
| Mar 2028 | 2.7 | 6.7 | 6.8 | 3.9 | 7.0 | 1.3 | 3.4 | 1.00 |
| Apr 2028 | 2.8 | 6.1 | 6.8 | 3.7 | 6.9 | 1.1 | 3.2 | 1.00 |
| May 2028 | 2.8 | 4.2 | 6.7 | 2.7 | 6.7 | 0.8 | 2.3 | 0.80 |
| Jun 2028 | 2.9 | 3.8 | 7.2 | 2.2 | 6.5 | 1.5 | 2.6 | 0.80 |
| Jul 2028 | 3.0 | 3.5 | 2.3 | 0.9 | 2.7 | 1.4 | 1.5 | 0.80 |
| Aug 2028 | 3.1 | 3.3 | 2.4 | 0.8 | 2.8 | 1.2 | 1.4 | 0.80 |
| Sep 2028 | 3.2 | 3.1 | 2.4 | 0.8 | 2.9 | 1.1 | 1.4 | 0.80 |
| Oct 2028 | 3.3 | 2.9 | 2.5 | 0.7 | 3.0 | 1.1 | 1.3 | 0.80 |
| Nov 2028 | 3.4 | 2.9 | 2.5 | 0.7 | 3.0 | 1.0 | 1.3 | 0.80 |
| Dec 2028 | 3.5 | 1.4 | 2.6 | 1.3 | 3.1 | 0.6 | 1.5 | 1.00 |
| Jan 2029 | 3.7 | 1.4 | 2.7 | 1.3 | 3.2 | 0.6 | 1.5 | 1.00 |
| Feb 2029 | 3.8 | 1.4 | 2.8 | 1.3 | 3.3 | 0.6 | 1.5 | 1.00 |
| Mar 2029 | 4.0 | 1.4 | 2.8 | 1.4 | 3.5 | 0.6 | 1.6 | 1.00 |
| Apr 2029 | 4.1 | 1.5 | 2.9 | 1.4 | 3.6 | 0.6 | 1.6 | 1.00 |
| May 2029 | 4.3 | 1.5 | 3.0 | 1.4 | 3.7 | 0.6 | 1.7 | 1.00 |
| Jun 2029 | 4.5 | 1.6 | 3.1 | 1.4 | 3.9 | 0.6 | 1.7 | 1.00 |
| Jul 2029 | 4.7 | 1.6 | 3.2 | 1.5 | 4.0 | 0.6 | 1.8 | 1.00 |
| Aug 2029 | 5.0 | 1.7 | 3.3 | 1.5 | 4.2 | 0.6 | 1.8 | 1.00 |
| Sep 2029 | 5.2 | 1.8 | 3.4 | 1.5 | 4.4 | 0.6 | 1.9 | 1.00 |
| Oct 2029 | 5.5 | 1.9 | 3.5 | 1.6 | 4.6 | 0.6 | 1.9 | 1.00 |
| Nov 2029 | 5.8 | 2.0 | 3.7 | 1.6 | 4.8 | 0.6 | 2.0 | 1.00 |

### 10b. Specification stability (BDCR 2.0 memo §16: confidence = stability across specifications)

162 specifications: engine weight λ ±0.15, analogue blend 0.15/0.30/0.45, engine level ×0.7/1.0/1.3, analogue neighbours k = 12/20/30, election deferral on/off. **87%** keep the systemic modal month within ±2 months of the base result. Modal-month distribution: {'Oct 2027': 120, 'Sep 2027': 21, 'Jul 2027': 12, 'Jan 2027': 9}. 10th-percentile start month ranges Apr 2027 – Mar 2027. Confidence score = ½ stability + ½ min(1, confirmed domains / 3) = 0.60 → **MEDIUM**.


## 11. What was adopted, changed, or rejected from the memo

- **Adopted in full:** causal factors (§1); four engines with a first-crack chain, reflexivity gain and coverage ratio (§2); the liability clock (§3, first fill); the hard cash-flow test (§4); marginal-rate sovereign engine, clearing model, buyers'-strike detector, failed-rescue counter, policy-exhaustion clock (§5); 3-of-5 confirmation (§6); internals as a timing layer (§7); analogue engine with trajectory matching (§8); network centrality (§9); a monthly hazard model with three separate clocks (§10); evidence tiers; election calendar demoted to a suppression modifier; forecast separated from trade timing; October 2027 demoted to a prior.
- **Changed:** the 32-indicator composite is *kept*, renamed the structural layer, and reported alongside the de-duplicated vulnerability score rather than replaced — the pre-registered thresholds and amendment log are the audit trail the new engine does not yet have. The hazard model is a Bayesian blend (prior × engine, λ set by confirmation and convergence) rather than a purely statistical survival fit: ten crash episodes cannot support a fitted survival model without a prior, and the memo itself says to treat the current forecast as one.
- **Rejected / deferred:** a fitted survival regression on episode data (N too small; the analogue engine's empirical hazard is used instead); Dynamic Time Warping over 24-month windows (implemented over four trajectory points — longer windows overfit the 1929/2000 shapes); a full maturity database (the environment cannot reach EDGAR/LCD/Bloomberg, so the clock ships with tagged placeholders).
- **What the Dec-3 run says (v0.2.1):** the engine curve now peaks in January 2027 -- the AI capital-cycle engine reached 'funding contraction' with Tier-1 forensics (NVDA DSO 63.7, inventory $39.7B; Oracle's $20B raise at 7-8.65%), credit confirmed (HY 377, CCC 1,417) and the equity leg has already delivered an 11.5% correction -- while the prior, conditioned on survival through November, still centres on October 2027. The posterior modal month stays October 2027 because only two of five domains are fully confirmed (credit, equities) and the real economy went the OTHER way (payrolls +165K, ISM 55, GDP 4.3%), which gates the systemic hazard to about three-quarters of its unconfirmed value (the gate, the interval and the specification counts are reported in §0 and §10b, from the run itself). If plumbing or the real economy joins the confirmed set before the Feb 3 refunding, the modal month moves into H1 2027.