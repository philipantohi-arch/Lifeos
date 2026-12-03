# Liability-Event Ledger — Hertz-pattern candidates, 2026-12-03 (v0.2; first edition 2026-09-28)

Schema per entry: obligation · amount · due · missed? · grace · forbearance (who) · **expiry (the date)** · automatic consequence · liquidity vs obligation · put market. Hertz-likeness score /10 = dated obligation 2 + already missed 2 + forbearance with expiry 2 + consequence defined 1 + liquidity short 2 + tradable puts 1. Car-Mart completed the pattern on Nov 24 and is retained as a resolved calibration case.

| Entity | Score | The date | Missed / technical default | Forbearance & expiry | Consequence on expiry | Expression | Next check |
|---|---:|---|---|---|---|---|---|
| **HERTZ (2020) — calibration template** | 10 | 2020-04-27 | YES — missed Apr 27, 2020 | lenders + ABS noteholders: waiver and forbearance agreements signed May 4, 2020 → **2020-05-22** | on expiry, noteholders could enforce against the fleet; no refinancing available in a shut rental market -> Chapter 11 filed on the expiry date | HTZ listed puts, liquid; IV >150% after Apr 27 (the trade was cheapest BEFORE the missed payment was public) | n/a |
| **America's Car-Mart (CRMT) — RESOLVED: filed Nov 24, 2026** | 9 | rolling waiver expiries Sep 4 -> Sep 11 -> Sep 25 -> Oct 1 -> Oct 8 -> Oct 15 -> Oct 22 -> Nov 4 -> Nov 12 -> Nov 16 -> Nov 18 -> Nov 22 (V) | YES — in technical default since the June 2026 covenant breach; lenders accelerated $311.6M at the petition (V) | Silver Point lender group: FOURTEEN consecutive short waivers (V) → **2026-11-22 (final; petition Nov 24)** | acceleration -> Chapter 11 (S.D. Tex., Judge Lopez, Nov 24): prepackaged 363 sale to Cardinal Asset Holdings (Superior Auto affiliate) ~$370M incl. ~$328M debt rollover; $125M DIP ($60M new money at SOFR+10.50%); ACM Auto Trust securitizations NOT debtors (servicing continues); trade paid in full; equity ~wiped (V) | options now dead (delisted). CALIBRATION: the equity was $4-6 at the sixth extension (Oct 8) and ~$0.18 after the petition -- the pattern paid, but through the EQUITY (short/puts thin), exactly as the Sep-28 entry warned | Dec 7 bid-protection hearing; Dec 17 bid deadline; Dec 22 auction; Dec 29 combined sale/plan hearing; ABS trust reports (any servicer-termination or early-amortization notice = the contagion signal, NF so far) |
| **Optimum / CSC Holdings (OPTU, ex-Altice USA) — NEW** | 9 | 2026-11-16 and 2026-12-01 (R) | YES — both coupons unpaid inside their 30-day grace periods (R, three secondary sources) | no signed forbearance found; an ad hoc creditor steering committee is negotiating; Apollo/Oaktree fraudulent-transfer suit pending (R) → **~2026-12-16 (first grace expiry, E); ~2026-12-31 (second)** | event of default -> acceleration -> the pre-arranged Chapter 11 handover to Apollo/Oaktree/JPMorgan reported after Drahi dropped a ~$3B equity ask (Oct 30-31) (R) | OPTU listed puts exist (legacy Altice USA chain) but the equity is already a stub -- the Hertz edge is in the dated grace expiry, not in the direction; the cleanest expression is the bonds, which retail cannot short | Dec 16 (first grace expiry): payment, forbearance agreement (8-K Item 1.01) or Item 2.04 acceleration notice |
| **Oracle — Project Jupiter (New Mexico, OpenAI capacity)** | 8 | rent commencement tied to 2028 power; force-majeure deferral up to ~1,095 days possible (R) | CONTRACTUAL: Oracle invoked FORCE MAJEURE Sep 24, 2026 (V, Bloomberg); no payment default; a Nov 22 secondary source frames it as a precautionary lease notice (R) | Blue Owl/STACK: 'fully aligned... financial commitments unchanged' (V) = a forbearance in substance; project lenders' response NF; no 8-K Item 1.01/2.04 found → **NF — the lease/loan documents' cure period and the lenders' waiver expiry remain the dates to find; FQ2 FY27 (~Dec 14, unconfirmed) is the next disclosure point** | if lenders do not waive: project-loan default -> Blue Owl equity impaired -> Oracle's RPO partially unbacked; if they waive: rent deferred into 2028-30 (E). MARKET VERDICT MEANWHILE: 5Y CDS 288 (Oct 15) -> 356 record (Nov 24-25, V); bond spreads +178bp median in three months vs +15-18 for peers (Reuters, Dec 2, V); ORCL 52-week low $99.34 (Nov 25) | ORCL listed puts, deep and liquid; IV ~65-75 (E) after a 65% drawdown from the peak -- the Dec-27 15%-OTM costs ~14% of spot in the model and the Jun-27 85/60 spread ~6%; OWL (Blue Owl) puts liquid, lower IV | ~Dec 14 Oracle FQ2 (RPO, uncommenced leases, guarantees, Jupiter language); any 8-K; Jupiter loan quotes; Blue Owl Q4 marks (Feb) |
| **Non-traded BDCs / private-credit funds (BCRED, OBDC, HLEND, ADS, ASIF, OTIC, OCIC)** | 8 | Jan 1, 2027 (Q4 windows; OCIC tender filed Nov 25, OTIC December, Cliffwater closed Dec 1); then Apr 1 | GATES = the forbearance, for a third straight quarter: Oct 1 window BCRED ~10% requested / 49.9% of tendered paid ($2.13B); OTIC 39.0% (UP); OCIC 16.8%; ADS 14.7%; ASIF 13.1%; HLEND 11.5%; industry filled ~47% (V/R) | the funds themselves, by gating; sponsors (Blue Owl, Blackstone, Ares, Apollo) → **2027-01-01 (second gate wave); results disclosed in the first two weeks of January** | sustained gates -> secondary discounts (Cox discounted tenders already) -> fundraising stops (Stanger: redemptions exceeded new capital by $4.1B in Q3) -> forced sales -> marks -> insurer/pension writedowns (the Tier-1 event the credit indicator waits for) | listed proxies: OWL (~$9, -34% in the window; the most concentrated node), ARCC, OBDC, BXSL, KKR/APO/BX. Puts liquid on the managers; IV moderate (35-50, E) | Jan 1-15: OTIC/OCIC/BCRED/HLEND/ADS Q4 tender results (requests vs 5%); any NEW gate or cap cut; Fitch December default print (~Dec 16); Q4 BDC marks (Feb) |
| **US Treasury — long-end clearing (not a default; a forced-action clock)** | 7 | Dec 8-9 (FOMC +25bp ~95% priced); Dec 9 (buyback op); Dec 11 (CR expiry; shutdown ~20% priced); Feb 3, 2027 (QRA) | the sovereign 'missed payment' analog -- a buyback that fails to hold -- has FADED: the Oct 8 and Oct 15 ops held (the 30Y fell from 5.67 to 5.24 on the AI flight-to-safety), and by Nov 17 holders stopped using the exit ($4.55B offered vs a $6B cap, $1.18B taken; Nov 19: $254M of $4B) (V) | Treasury ($70B/qtr liquidity envelope, $6B long-end caps unchanged at the Nov 4 QRA; 'at least' dropped from the coupon guidance = cuts possible in 2027) and the Fed (none: RMPs zero through Dec 11, task force Q1-27) → **2027-02-03 (next refunding; the next chance to change coupon sizes)** | a tailed 10/30Y (>=4bp, cover <2.2), a buyback cap raised above $6B, or Fed duration purchases = the auction-stress / Monetization-Gate triggers; the 10Y back above 5% (5.07 Dec 2) on the HIKE path is the current channel, not a buyers' strike (Oct 7 10Y stopped through 1.7bp with 80% indirects) | TLT/TBT and long-bond futures options: liquid; index puts (SPX/XSP) for the equity transmission | Dec 9 FOMC statement/dots/balance-sheet language and the 20-30Y op; Dec 11 CR; Dec 17 Oct TIC; Feb 3 QRA sizes |
| **OpenAI (private) — via ORCL / SoftBank / MSFT / NVDA / CRWV** | 7 | round close: SLIPPED (no date); IPO pushed to H1 2027 (R) | the first 'miss' of this chain: the round-closing date slipped and the size was cut -- exactly the event the Sep-28 entry said would convert this into a Hertz pattern (R) | investors (UAE funds leading) given more time; vendors (NVDA/ORCL/MSFT/CRWV) carry the commitments meanwhile; SoftBank's final $10B funded Oct 1 (V) → **NF — the round's final close; Oracle FQ2 (~Dec 14) and SoftBank Q3 (Feb 2027) are the disclosure points** | if the round does not close or shrinks again: Oracle RPO, Microsoft's Azure commitment, Nvidia's 12GW commitments and CoreWeave's contracts rest on it (V, deck); Microsoft already winding down an Oracle lease (R) | no direct puts; ORCL (largest single dependency; CDS 356), SoftBank 9984 JP (US access limited), CRWV ($51; bonds ~16%), NVDA (least sensitive; DSO 63.7 days = the vendor-finance tell) | FT/Bloomberg on the round close; Oracle FQ2; any compute-contract amendment; Anthropic (ANT $118, +42% from IPO) as the comparable the round is priced against |
| **Mercer International (MERC) — small, dated** | 7 | 2026-10-01 (missed); 2026-12-30 (extended grace) | YES — coupon missed Oct 1 (R, single sweep source) | bondholders (ad hoc group, E) → **2026-12-30** | event of default -> acceleration -> Chapter 11 or exchange (E); a Nasdaq delisting record dated Nov 20 is in the filing data (cause NF) | MERC options thin; equity a stub | Dec 30 grace expiry; any Item 1.01 forbearance / Item 2.04 acceleration 8-K |
| **CoreWeave (CRWV) — GPU-collateralized delayed-draw term loans** | 5 | amortization monthly/quarterly per DDTL schedules (NF exact); 10-Q covenant disclosures | no missed payment in the record; Q3 (Nov 10) missed the -$1.18 GAAP EPS consensus; 2028 profitability target (R) | none needed yet → **NF — the DDTL collateral-coverage test dates and the 2027 maturities remain the dates to find; Form 144 insider sale notice Dec 1** | collateral-coverage breach -> mandatory prepayment / cash sweep -> equity value to lenders (E); the collateral (GPU rentals) is still RISING in price (B200 >=$9/hr), which is why the chain has not snapped | CRWV puts liquid; IV ~90-100 (E) -> expensive; the Dec-27 70/25 spread costs ~15% of spot for ~1.1x EV in the model | 10-Q covenant disclosures; any DDTL amendment 8-K; Core Scientific merger status; Q4 print (Feb) |
| **Credit Acceptance (CACC) / subprime auto ABS** | 4 | ABS trigger tests monthly; Q4 print late Jan 2027; 8-K Dec 1 (event Nov 24, content NF) | no missed payment; a provision and a forecast cut | n/a → **NF — first ABS deal to hit a CNL trigger is the date** | trigger breach -> early amortization -> the originator loses funding (the Tricolor path, V); Car-Mart's trusts were ring-fenced and kept servicing -- no trust-level event yet (NF) | CACC puts moderately liquid; IV ~45-55 (E) | monthly ABS servicer reports; Fitch Oct/Nov index (prime 60+ vs 0.6%); the Dec 1 8-K; Q4 results |
| **Anthropic (ANT) — lock-up clock (event clock, not a liability)** | 4 | ~2027-05-18 (180 days after listing, E); Nasdaq-100 inclusion priced 92% by Dec 31 (E) | n/a — broke issue Nov 24 ($73.85 low), then $118 on Dec 3 (+42% from IPO; cap ~$1.62T) (V) | n/a → **~2027-05-18 (E)** | lock-up expiry = supply; index inclusion = demand; the OpenAI round is priced against this comparable | ANT options (listed within days of the IPO, E); the cleanest single-name expression of 'AI equity' since NVDA fell | lock-up terms from the 424B4; Form 4 insider sales (Nov 23, Dec 1); Q4 revenue (market-implied ~$21.5B) |
| **Micron / DRAM-NAND contract pricing (capital-cycle tell, not a liability)** | 4 | 2026-12-17 | n/a | n/a → **n/a** | a DRAM contract-price rollover confirmed by two producers = a forensic tripwire confirmation (engine B) and the start of the capital-cycle down-leg. FIRST CRACK: the November NAND contract (128Gb MLC) fell 8% to $28.20, the first decline in 23 months (R, DRAMeXchange); DRAM/HBM still rising (Micron HBM deals past 2031 at floor prices; most 2027 HBM contracted) | MU puts very liquid; IV elevated (E ~55); MU ~$1,097 (Oct 2) -> <$600 (Nov 20) -> $732 (Dec 1); Goldman upgraded to Buy Dec 3; SOXX/SMH puts liquid | Dec 17 4:30pm ET call: DRAM contract pricing for 1Q27, HBM, capex; TrendForce 1Q27 |
| **SoftBank (9984 JP) — OpenAI funding chain** | 3 | coupon dates semi-annual (E); margin-loan LTV test continuous | no | n/a → **NF** | if OpenAI's round fails or marks down: SoftBank's stake marks -> bond spreads -> Arm margin loan (E); Jul-Sep net loss ~¥1.1T (R) | 9984 puts (Tokyo) — poor access for US retail; proxy: ARM puts (liquid) | SoftBank Q3 (Feb 2027); OpenAI round close; Arm margin-loan disclosures |

## Detail

### HERTZ (2020) — calibration template — Hertz score 10/10  (historical, V)

- Obligation: operating-lease payment to the vehicle-financing vehicle (HVF II)
- Amount: ~$400M/month lease + ABS amortization
- Due: 2020-04-27
- Missed: YES — missed Apr 27, 2020
- Grace: none effective: missed payment = amortization event on the ABS notes (May 5)
- Forbearance: lenders + ABS noteholders: waiver and forbearance agreements signed May 4, 2020
- **Expiry: 2020-05-22**
- Consequence: on expiry, noteholders could enforce against the fleet; no refinancing available in a shut rental market -> Chapter 11 filed on the expiry date
- Liquidity: cash ~$1B vs ~$17B of vehicle debt with collateral values falling 20-30%; revenue -70%
- Put market: HTZ listed puts, liquid; IV >150% after Apr 27 (the trade was cheapest BEFORE the missed payment was public)
- Rubric: {'dated': 2, 'missed': 2, 'forbearance': 2, 'consequence': 1, 'liquidity': 2, 'puts': 1}
- Next check: n/a
- Note: The lesson: the tradable edge was knowing (a) the obligation date, (b) that the cash was not there, (c) the expiry of the waiver. Price followed the calendar.

### America's Car-Mart (CRMT) — RESOLVED: filed Nov 24, 2026 — Hertz score 9/10  (V throughout; RESOLVED)

- Obligation: $300M first-lien term loan (Silver Point agent; Credit & Guaranty Agreement Oct 30, 2025); covenants and going-concern language
- Amount: $311.6M accelerated (V)
- Due: rolling waiver expiries Sep 4 -> Sep 11 -> Sep 25 -> Oct 1 -> Oct 8 -> Oct 15 -> Oct 22 -> Nov 4 -> Nov 12 -> Nov 16 -> Nov 18 -> Nov 22 (V)
- Missed: YES — in technical default since the June 2026 covenant breach; lenders accelerated $311.6M at the petition (V)
- Grace: none beyond the waivers themselves
- Forbearance: Silver Point lender group: FOURTEEN consecutive short waivers (V)
- **Expiry: 2026-11-22 (final; petition Nov 24)**
- Consequence: acceleration -> Chapter 11 (S.D. Tex., Judge Lopez, Nov 24): prepackaged 363 sale to Cardinal Asset Holdings (Superior Auto affiliate) ~$370M incl. ~$328M debt rollover; $125M DIP ($60M new money at SOFR+10.50%); ACM Auto Trust securitizations NOT debtors (servicing continues); trade paid in full; equity ~wiped (V)
- Liquidity: the sale leaves nothing for equity at the stalking-horse price; shares -50% on filing day to ~$0.18 by Dec 2; Nasdaq suspended trading Dec 2 (V)
- Put market: options now dead (delisted). CALIBRATION: the equity was $4-6 at the sixth extension (Oct 8) and ~$0.18 after the petition -- the pattern paid, but through the EQUITY (short/puts thin), exactly as the Sep-28 entry warned
- Rubric: {'dated': 2, 'missed': 2, 'forbearance': 2, 'consequence': 1, 'liquidity': 2, 'puts': 0}
- Next check: Dec 7 bid-protection hearing; Dec 17 bid deadline; Dec 22 auction; Dec 29 combined sale/plan hearing; ABS trust reports (any servicer-termination or early-amortization notice = the contagion signal, NF so far)
- Note: The second subprime-auto lender failure after Tricolor; moves the BDCR-26 subprime-lender indicator to 2. Its systemic value was always the signal, not the trade: the ABS trusts were ring-fenced and no rating-agency action on them has surfaced.

### Optimum / CSC Holdings (OPTU, ex-Altice USA) — NEW — Hertz score 9/10  (R for the coupons; E for the grace dates; NF for the forbearance terms)

- Obligation: bond coupons: $102.5M due Nov 16 (skipped) and ~$76M due Dec 1 (deferred) on ~$21.8B of funded debt; ~$6.2B of 2027 maturities (R)
- Amount: $102.5M + ~$76M inside 30-day grace periods; $21.8B funded debt (R)
- Due: 2026-11-16 and 2026-12-01 (R)
- Missed: YES — both coupons unpaid inside their 30-day grace periods (R, three secondary sources)
- Grace: 30-day grace on each coupon -> event of default ~Dec 16 and ~Dec 31 absent payment or a deal (E from the indentures' standard terms)
- Forbearance: no signed forbearance found; an ad hoc creditor steering committee is negotiating; Apollo/Oaktree fraudulent-transfer suit pending (R)
- **Expiry: ~2026-12-16 (first grace expiry, E); ~2026-12-31 (second)**
- Consequence: event of default -> acceleration -> the pre-arranged Chapter 11 handover to Apollo/Oaktree/JPMorgan reported after Drahi dropped a ~$3B equity ask (Oct 30-31) (R)
- Liquidity: a cable operator funding ~$22B at junk coupons with a $4B tax claim threatened on bondholders; the question is only the form of the restructuring
- Put market: OPTU listed puts exist (legacy Altice USA chain) but the equity is already a stub -- the Hertz edge is in the dated grace expiry, not in the direction; the cleanest expression is the bonds, which retail cannot short
- Rubric: {'dated': 2, 'missed': 2, 'forbearance': 1, 'consequence': 1, 'liquidity': 2, 'puts': 1}
- Next check: Dec 16 (first grace expiry): payment, forbearance agreement (8-K Item 1.01) or Item 2.04 acceleration notice
- Note: Telecom, not AI: it does not move the AI engine, but it is the most Hertz-shaped chain live today and the next test of whether a $20B+ HY capital structure can be restructured without a market event.

### Oracle — Project Jupiter (New Mexico, OpenAI capacity) — Hertz score 8/10  (V for the event, the raise and the CDS; NF for the cure/waiver dates)

- Obligation: rent under the Jupiter lease to the Blue Owl/STACK vehicle; ~$18B of project loans (~20 banks) backing the campus
- Amount: $165B campus; ~$18B project loans quoted 89-91 in September (V); $3.3B lessor-borrowing guarantee matured Sep-26 (outcome NF)
- Due: rent commencement tied to 2028 power; force-majeure deferral up to ~1,095 days possible (R)
- Missed: CONTRACTUAL: Oracle invoked FORCE MAJEURE Sep 24, 2026 (V, Bloomberg); no payment default; a Nov 22 secondary source frames it as a precautionary lease notice (R)
- Grace: force-majeure clause = the grace period; duration and cure NF
- Forbearance: Blue Owl/STACK: 'fully aligned... financial commitments unchanged' (V) = a forbearance in substance; project lenders' response NF; no 8-K Item 1.01/2.04 found
- **Expiry: NF — the lease/loan documents' cure period and the lenders' waiver expiry remain the dates to find; FQ2 FY27 (~Dec 14, unconfirmed) is the next disclosure point**
- Consequence: if lenders do not waive: project-loan default -> Blue Owl equity impaired -> Oracle's RPO partially unbacked; if they waive: rent deferred into 2028-30 (E). MARKET VERDICT MEANWHILE: 5Y CDS 288 (Oct 15) -> 356 record (Nov 24-25, V); bond spreads +178bp median in three months vs +15-18 for peers (Reuters, Dec 2, V); ORCL 52-week low $99.34 (Nov 25)
- Liquidity: Oracle raised $20B on Nov 2 -- 86.2M shares at $116 (~$9.9B) + $10B of notes 7.000% 2029 to 8.650% 2046 (V) -- and pledged up to $20B more through FY30; borrowings ~$125B (R); Microsoft is not renewing its 2023 AI-compute lease (R, Nov 6); ratings unchanged Baa2 neg / BBB- / BBB; Polymarket junk-by-Jun-27 25.5%
- Put market: ORCL listed puts, deep and liquid; IV ~65-75 (E) after a 65% drawdown from the peak -- the Dec-27 15%-OTM costs ~14% of spot in the model and the Jun-27 85/60 spread ~6%; OWL (Blue Owl) puts liquid, lower IV
- Rubric: {'dated': 1, 'missed': 2, 'forbearance': 1, 'consequence': 1, 'liquidity': 2, 'puts': 1}
- Next check: ~Dec 14 Oracle FQ2 (RPO, uncommenced leases, guarantees, Jupiter language); any 8-K; Jupiter loan quotes; Blue Owl Q4 marks (Feb)
- Note: Still the single most important Tier-1 event in the AI chain, and still missing its date. The market has priced a BB credit (CDS 356) while the agencies hold BBB-; the FQ2 call is the first place the cure/waiver language can surface.

### Non-traded BDCs / private-credit funds (BCRED, OBDC, HLEND, ADS, ASIF, OTIC, OCIC) — Hertz score 8/10  (V for gates and Q3 marks; E for sizes; NF for Jan 1 requests)

- Obligation: quarterly redemption windows; NAV-based gates at 5% of NAV per quarter (V)
- Amount: ~$500B of non-traded BDC/interval AUM (E); 5%/qtr = ~$25B/qtr; Q3 window: $5.1B of requests unmet industry-wide (R)
- Due: Jan 1, 2027 (Q4 windows; OCIC tender filed Nov 25, OTIC December, Cliffwater closed Dec 1); then Apr 1
- Missed: GATES = the forbearance, for a third straight quarter: Oct 1 window BCRED ~10% requested / 49.9% of tendered paid ($2.13B); OTIC 39.0% (UP); OCIC 16.8%; ADS 14.7%; ASIF 13.1%; HLEND 11.5%; industry filled ~47% (V/R)
- Grace: the 5% cap is the structure; no cure
- Forbearance: the funds themselves, by gating; sponsors (Blue Owl, Blackstone, Ares, Apollo)
- **Expiry: 2027-01-01 (second gate wave); results disclosed in the first two weeks of January**
- Consequence: sustained gates -> secondary discounts (Cox discounted tenders already) -> fundraising stops (Stanger: redemptions exceeded new capital by $4.1B in Q3) -> forced sales -> marks -> insurer/pension writedowns (the Tier-1 event the credit indicator waits for)
- Liquidity: Fitch PC default 6.2% (Oct, from the 6.3% record; V); BCRED NAV $23.51 = fifth straight quarterly decline; BXSL dividend reset $0.77 -> $0.60 from 1Q27 after $231M of realised losses; FSK non-accruals 6.4% at cost (BB+ since Apr 9); OTF Signifyd pref to non-accrual + class action; ICMB below asset coverage (contested) -> merger at 90% of NAV; listed BDCs ~77% of NAV = the market's mark
- Put market: listed proxies: OWL (~$9, -34% in the window; the most concentrated node), ARCC, OBDC, BXSL, KKR/APO/BX. Puts liquid on the managers; IV moderate (35-50, E)
- Rubric: {'dated': 2, 'missed': 1, 'forbearance': 2, 'consequence': 1, 'liquidity': 1, 'puts': 1}
- Next check: Jan 1-15: OTIC/OCIC/BCRED/HLEND/ADS Q4 tender results (requests vs 5%); any NEW gate or cap cut; Fitch December default print (~Dec 16); Q4 BDC marks (Feb)
- Note: Structurally the best Hertz analogue in the system: a dated window, a cap already binding, a documented consequence. Q3 requests FELL at every flagship except OTIC -- the second wave is a January question.

### US Treasury — long-end clearing (not a default; a forced-action clock) — Hertz score 7/10  (V for dates)

- Obligation: ~$11.8T repricing over 12 months at ~4.9-5.1% vs a 3.57% average rate (V: fiscaldata Oct); Dec 9 FOMC; Dec 9 20-30Y buyback; Dec 11 CR; Feb 3, 2027 refunding
- Amount: FY27 deficit run-rate ~$2.2T ($404B in October alone, V) + ~$9.7T rollover
- Due: Dec 8-9 (FOMC +25bp ~95% priced); Dec 9 (buyback op); Dec 11 (CR expiry; shutdown ~20% priced); Feb 3, 2027 (QRA)
- Missed: the sovereign 'missed payment' analog -- a buyback that fails to hold -- has FADED: the Oct 8 and Oct 15 ops held (the 30Y fell from 5.67 to 5.24 on the AI flight-to-safety), and by Nov 17 holders stopped using the exit ($4.55B offered vs a $6B cap, $1.18B taken; Nov 19: $254M of $4B) (V)
- Grace: n/a
- Forbearance: Treasury ($70B/qtr liquidity envelope, $6B long-end caps unchanged at the Nov 4 QRA; 'at least' dropped from the coupon guidance = cuts possible in 2027) and the Fed (none: RMPs zero through Dec 11, task force Q1-27)
- **Expiry: 2027-02-03 (next refunding; the next chance to change coupon sizes)**
- Consequence: a tailed 10/30Y (>=4bp, cover <2.2), a buyback cap raised above $6B, or Fed duration purchases = the auction-stress / Monetization-Gate triggers; the 10Y back above 5% (5.07 Dec 2) on the HIKE path is the current channel, not a buyers' strike (Oct 7 10Y stopped through 1.7bp with 80% indirects)
- Liquidity: Sept TIC: official -$80.9B (Japan 5th cut, China lowest since 2008) with private +$148B; the marginal buyer is domestic and price-sensitive (directs a record 35% at the 3Y)
- Put market: TLT/TBT and long-bond futures options: liquid; index puts (SPX/XSP) for the equity transmission
- Rubric: {'dated': 2, 'missed': 1, 'forbearance': 1, 'consequence': 1, 'liquidity': 1, 'puts': 1}
- Next check: Dec 9 FOMC statement/dots/balance-sheet language and the 20-30Y op; Dec 11 CR; Dec 17 Oct TIC; Feb 3 QRA sizes
- Note: The engine's sovereign channel stepped back from stage 4 to 3 this window: the long end rallied for the wrong reason (an equity scare) and is selling off again for the Fed's reason (hikes). The forced-action clock now runs through the Feb 3 refunding.

### OpenAI (private) — via ORCL / SoftBank / MSFT / NVDA / CRWV — Hertz score 7/10  (R for the round; V for CDS/raise amounts; NF for contract terms)

- Obligation: the 2026-27 mega-round and ~$856B of compute commitments through 2030 (V, deck); the next tranche of the round
- Amount: round target cut from $30B (at >=$1.4T) to up to $20B at ~$1.25T with ~$11B committed (R, FT Dec 1); quarterly operating loss ~$13.5B incl. SBC (R)
- Due: round close: SLIPPED (no date); IPO pushed to H1 2027 (R)
- Missed: the first 'miss' of this chain: the round-closing date slipped and the size was cut -- exactly the event the Sep-28 entry said would convert this into a Hertz pattern (R)
- Grace: n/a (equity rounds have no grace period; compute contracts do -- terms NF)
- Forbearance: investors (UAE funds leading) given more time; vendors (NVDA/ORCL/MSFT/CRWV) carry the commitments meanwhile; SoftBank's final $10B funded Oct 1 (V)
- **Expiry: NF — the round's final close; Oracle FQ2 (~Dec 14) and SoftBank Q3 (Feb 2027) are the disclosure points**
- Consequence: if the round does not close or shrinks again: Oracle RPO, Microsoft's Azure commitment, Nvidia's 12GW commitments and CoreWeave's contracts rest on it (V, deck); Microsoft already winding down an Oracle lease (R)
- Liquidity: ~$11B committed against a ~$13.5B quarterly loss; the vendors ARE the liquidity (circular); SoftBank 5Y CDS 466bp (Nov 6, widest since 2022), ¥1.1T quarterly loss, $25B Arm-backed margin loan at 16% LTV (R)
- Put market: no direct puts; ORCL (largest single dependency; CDS 356), SoftBank 9984 JP (US access limited), CRWV ($51; bonds ~16%), NVDA (least sensitive; DSO 63.7 days = the vendor-finance tell)
- Rubric: {'dated': 1, 'missed': 1, 'forbearance': 1, 'consequence': 1, 'liquidity': 2, 'puts': 1}
- Next check: FT/Bloomberg on the round close; Oracle FQ2; any compute-contract amendment; Anthropic (ANT $118, +42% from IPO) as the comparable the round is priced against
- Note: Became a Hertz pattern this window on the 'missed' field: the first dated financing event slipped. Still no instrument on the entity itself.

### Mercer International (MERC) — small, dated — Hertz score 7/10  (R throughout -- verify from the 8-K before acting)

- Obligation: $25.8M bond coupon missed Oct 1 (R); grace extended to Dec 30 (R)
- Amount: $25.8M coupon; pulp producer with a stressed capital structure
- Due: 2026-10-01 (missed); 2026-12-30 (extended grace)
- Missed: YES — coupon missed Oct 1 (R, single sweep source)
- Grace: 30-day grace, extended by bondholders to Dec 30 (R)
- Forbearance: bondholders (ad hoc group, E)
- **Expiry: 2026-12-30**
- Consequence: event of default -> acceleration -> Chapter 11 or exchange (E); a Nasdaq delisting record dated Nov 20 is in the filing data (cause NF)
- Liquidity: cannot pay a $25.8M coupon = the Hertz arithmetic in miniature
- Put market: MERC options thin; equity a stub
- Rubric: {'dated': 2, 'missed': 2, 'forbearance': 1, 'consequence': 1, 'liquidity': 1, 'puts': 0}
- Next check: Dec 30 grace expiry; any Item 1.01 forbearance / Item 2.04 acceleration 8-K
- Note: Included as a pattern specimen, not a trade: too small and too illiquid. It shows the schema is producing dated candidates outside the AI chain.

### CoreWeave (CRWV) — GPU-collateralized delayed-draw term loans — Hertz score 5/10  (V for prices; R for Q3; NF for schedules)

- Obligation: DDTL amortization tied to contracted GPU revenue; $4.2B 2.875% convert (V); unsecured 2031/2032 notes; >$51B of debt and obligations (R, CNBC)
- Amount: ~$50B debt (R); 2032s <80c, yields ~15-16%, CDS ~1,200bp (R, Nov)
- Due: amortization monthly/quarterly per DDTL schedules (NF exact); 10-Q covenant disclosures
- Missed: no missed payment in the record; Q3 (Nov 10) missed the -$1.18 GAAP EPS consensus; 2028 profitability target (R)
- Grace: typical 30-day cure on interest; collateral-coverage tests quarterly (E)
- Forbearance: none needed yet
- **Expiry: NF — the DDTL collateral-coverage test dates and the 2027 maturities remain the dates to find; Form 144 insider sale notice Dec 1**
- Consequence: collateral-coverage breach -> mandatory prepayment / cash sweep -> equity value to lenders (E); the collateral (GPU rentals) is still RISING in price (B200 >=$9/hr), which is why the chain has not snapped
- Liquidity: priced as distressed: bonds ~16%, CDS ~1,200 (R); bankruptcy-by-2027 odds 13.5%, default-before-2028 33% (Polymarket, E); Nvidia CFO endorsement and a $350M Huang-charity pledge lifted the stock in early December (R)
- Put market: CRWV puts liquid; IV ~90-100 (E) -> expensive; the Dec-27 70/25 spread costs ~15% of spot for ~1.1x EV in the model
- Rubric: {'dated': 1, 'missed': 0, 'forbearance': 0, 'consequence': 1, 'liquidity': 2, 'puts': 1}
- Next check: 10-Q covenant disclosures; any DDTL amendment 8-K; Core Scientific merger status; Q4 print (Feb)
- Note: Priced. The Hertz edge requires a date the market has not found; CRWV's dates are in its filings and the CDS says the market has read them. Liquidity moved from 1 to 2 this window on the bond prices.

### Credit Acceptance (CACC) / subprime auto ABS — Hertz score 4/10  (V for Q3; R for ABS; NF for triggers)

- Obligation: $710M 40-AG settlement incl. $634M balance waivers (V); ABS BB-tranche spreads; Fitch subprime 60+ 6.23% (Sep, R)
- Amount: Q3: GAAP net loss $56.6M, provision $410.9M (vs $152M), forecast cut $291M (~2.5%); 2025/26 vintage collections 64.9/65.3% vs 67% initial (V)
- Due: ABS trigger tests monthly; Q4 print late Jan 2027; 8-K Dec 1 (event Nov 24, content NF)
- Missed: no missed payment; a provision and a forecast cut
- Grace: ABS deals: cumulative-net-loss and delinquency triggers (deal-specific, NF)
- Forbearance: n/a
- **Expiry: NF — first ABS deal to hit a CNL trigger is the date**
- Consequence: trigger breach -> early amortization -> the originator loses funding (the Tricolor path, V); Car-Mart's trusts were ring-fenced and kept servicing -- no trust-level event yet (NF)
- Liquidity: FUNDING STILL OPEN: ~$800M of ABS issued in November after the October volatility (R); subprime single-B tranches ~700bp (+170 YTD, R)
- Put market: CACC puts moderately liquid; IV ~45-55 (E)
- Rubric: {'dated': 1, 'missed': 0, 'forbearance': 0, 'consequence': 1, 'liquidity': 1, 'puts': 1}
- Next check: monthly ABS servicer reports; Fitch Oct/Nov index (prime 60+ vs 0.6%); the Dec 1 8-K; Q4 results
- Note: Second-order. The Hertz date here is a trustee report, not a court filing; the system's weakest issuer (Car-Mart) failed without a trust event, which is the benign reading.

### Anthropic (ANT) — lock-up clock (event clock, not a liability) — Hertz score 4/10  (V for prices; E for the lock-up)

- Obligation: IPO priced $83 on Nov 18, listed Nov 19 (Nasdaq: ANT); ~$91.6B raised (R); customary lock-up ~180 days (E; terms NF)
- Amount: n/a
- Due: ~2027-05-18 (180 days after listing, E); Nasdaq-100 inclusion priced 92% by Dec 31 (E)
- Missed: n/a — broke issue Nov 24 ($73.85 low), then $118 on Dec 3 (+42% from IPO; cap ~$1.62T) (V)
- Grace: n/a
- Forbearance: n/a
- **Expiry: ~2027-05-18 (E)**
- Consequence: lock-up expiry = supply; index inclusion = demand; the OpenAI round is priced against this comparable
- Liquidity: n/a
- Put market: ANT options (listed within days of the IPO, E); the cleanest single-name expression of 'AI equity' since NVDA fell
- Rubric: {'dated': 2, 'missed': 0, 'forbearance': 0, 'consequence': 1, 'liquidity': 0, 'puts': 1}
- Next check: lock-up terms from the 424B4; Form 4 insider sales (Nov 23, Dec 1); Q4 revenue (market-implied ~$21.5B)
- Note: An event clock: the biggest IPO of the cycle, a broken issue, then a 60% rally in nine sessions. Its path is the market's live mark on the AI equity leg.

### Micron / DRAM-NAND contract pricing (capital-cycle tell, not a liability) — Hertz score 4/10  (V for the date; R for NAND)

- Obligation: FQ1 FY27 print Dec 17 AMC (V); guide $61.5B / EPS $38.15; consensus $39.37; market-implied GM 85-87.5% (E)
- Amount: n/a
- Due: 2026-12-17
- Missed: n/a
- Grace: n/a
- Forbearance: n/a
- **Expiry: n/a**
- Consequence: a DRAM contract-price rollover confirmed by two producers = a forensic tripwire confirmation (engine B) and the start of the capital-cycle down-leg. FIRST CRACK: the November NAND contract (128Gb MLC) fell 8% to $28.20, the first decline in 23 months (R, DRAMeXchange); DRAM/HBM still rising (Micron HBM deals past 2031 at floor prices; most 2027 HBM contracted)
- Liquidity: n/a
- Put market: MU puts very liquid; IV elevated (E ~55); MU ~$1,097 (Oct 2) -> <$600 (Nov 20) -> $732 (Dec 1); Goldman upgraded to Buy Dec 3; SOXX/SMH puts liquid
- Rubric: {'dated': 2, 'missed': 0, 'forbearance': 0, 'consequence': 1, 'liquidity': 0, 'puts': 1}
- Next check: Dec 17 4:30pm ET call: DRAM contract pricing for 1Q27, HBM, capex; TrendForce 1Q27
- Note: An event clock. The equity already fell 40% without a price rollover; the Dec 17 print decides whether the memory leg is a position unwind or the cycle turning.

### SoftBank (9984 JP) — OpenAI funding chain — Hertz score 3/10  (V for the CDS and bond)

- Obligation: $11.1B junk bond (V) funding the $10B OpenAI tranche Oct 1; $25B Arm-backed margin loan, ~769M shares pledged, LTV 16% vs 25% ceiling (R)
- Amount: $11.1B bond; $64.6B cumulative OpenAI investment (V)
- Due: coupon dates semi-annual (E); margin-loan LTV test continuous
- Missed: no
- Grace: 30-day cure on bonds (E)
- Forbearance: n/a
- **Expiry: NF**
- Consequence: if OpenAI's round fails or marks down: SoftBank's stake marks -> bond spreads -> Arm margin loan (E); Jul-Sep net loss ~¥1.1T (R)
- Liquidity: 5Y CDS 466bp (Nov 6, widest since Oct 2022; implied 5Y PD ~30%) (V); shares -10.8% that day
- Put market: 9984 puts (Tokyo) — poor access for US retail; proxy: ARM puts (liquid)
- Rubric: {'dated': 1, 'missed': 0, 'forbearance': 0, 'consequence': 1, 'liquidity': 1, 'puts': 0}
- Next check: SoftBank Q3 (Feb 2027); OpenAI round close; Arm margin-loan disclosures
- Note: Circular-funding node; expression is indirect. The CDS did the work this window.

## Search protocol — where the dates live (run weekly)

1. **SEC 8-K Item 2.04** "Triggering Events That Accelerate or Increase a Direct Financial Obligation" — the missed-payment / acceleration filing. Item 1.01 for waiver, forbearance and amendment agreements (the expiry date is in the exhibit). Item 2.03 for new obligations.
2. **EDGAR full-text search** (efts): `"forbearance agreement"`, `"waiver" AND "credit agreement" AND "through"` (the date follows "through"), `"going concern"`, `"substantial doubt"`, `"cure period"`, `"amortization event"`, `"rapid amortization"`, `"force majeure"`, `"rent deferral"`, `"payment-in-kind" AND "election"`, `NT 10-Q` / `NT 10-K` (late filings are the Hertz-April-27 of reporting).
3. **ABS trustee / servicer reports** (monthly, on the trustee's site or Bloomberg): cumulative-net-loss and delinquency triggers, early-amortization events, overcollateralization tests. The auto-ABS and data-center-ABS triggers are where Tricolor and the DC paper will show first; Car-Mart's ACM Auto Trusts are the live test.
4. **Indenture mechanics**: 30-day interest grace (bonds), 5-business-day (loans); quarter-end covenant tests reported ~45 days later (10-Q); springing maturities (a 2028 bond that springs to 2027 if the 2027 loan is not refinanced 91 days before) — the springing date is the real date. Optimum's Nov 16 and Dec 1 coupons are running on exactly this clock.
5. **Private credit**: BDC 10-Q/10-K non-accruals and PIK share; quarterly redemption-request disclosures (first two weeks of the quarter); gate press releases; insurer statutory filings (Schedule BA) for private-credit marks.
6. **Project finance / SPVs**: lender syndication status (Bloomberg/LevFin), rent-commencement dates in lease exhibits, completion guarantees and their maturity (Oracle's $3.3B lessor guarantee is this; it was not repeated in the Aug-31 10-Q).
7. **Sovereign**: TreasuryDirect auction results (tail, cover, dealer take), buyback results (fill ratio), QRA (coupon sizes), primary-dealer positioning (NY Fed), fails (DTCC).
8. **Rating actions and CDS**: a downgrade to CCC or a CDS above 1,000bp is the market reading the calendar; the edge is gone by then. The edge is items 1-7 BEFORE item 8.
9. **Balance-sheet feeds**: a 10-Q's balance sheet reaches data vendors on the filing day — Nvidia's receivables ($81.0B) and inventory ($39.7B) were read that way on Dec 3 and moved the forensic indicator; read the balance sheet before the press release's narrative.

Rule from Hertz: buy the puts on the missed payment, not on the filing. On April 27, 2020 the obligation was missed; on May 22 the waiver expired. The cheap entry was the day the obligation was known to be unpayable, which was visible in the March 10-K and the April 8-K, weeks before the price finished moving. Car-Mart repeated the sequence in 2026: the sixth extension (Oct 8) was the signal; the petition (Nov 24) was the confirmation; the equity went from $4-6 to $0.18 between them.