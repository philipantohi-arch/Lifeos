#!/usr/bin/env python3
"""
BDCR-27 Crash-Timing Engine  (v0.2.1, 2026-12-03; first run v0.2 2026-09-28; audited 2026-12-03)
=================================================

Response to two memos received 2026-09-28: "BDCR Crash-Timing Engine: Red-Team
Analysis, Counterpoints & Proposed Next-Generation Model" (v0.1) and "Dalio's
Methodology & BDCR 2.0" (v0.2). v0.2 adds, from the second memo: an explicitly
encoded Dalio decision tree with pass/fail per node (§2b); three reflexivity
loops with one-year gains (§2c); a fifth engine for market plumbing and a
private-credit sequence chain (§2); +200bp, asset-value and financing-
availability stresses in the funding-gap test (§4); mechanism-filtered
analogue matching (§8); a backtest layer that tests pre-specified mechanism
rules in and out of sample against the base rate, with nothing fitted (§8b);
and confidence defined as stability across model specifications (§10b).

The memo's central criticism is accepted: BDCR-26 answers "how dangerous is the
environment" and only asserts "when". This module sits ON TOP of the unchanged
32-indicator composite (which is retained as the STRUCTURAL REGIME layer, one of
three) and adds what the memo asked for, in the order it asked for it:

  §1  Causal-factor model      - 9 latent factors, de-duplicated (memo #2)
  §2  Four crash engines       - A sovereign, B AI capital cycle, C private
                                 credit, D consumer; each with first-crack stage,
                                 reflexivity gain, distance-to-crack (memo #4, #8,
                                 #9, #10, #19)
  §3  Liability maturity clock - quarterly refinancing/funding wall (memo #3, #22, #24)
  §4  AI funding-gap test      - required funding - FCF - equity - debt capacity,
                                 stressed (memo #3 hard cash-flow test)
  §5  Sovereign debt engine    - marginal refinancing rate, Treasury-demand clearing
                                 model, buyers'-strike detector, failed-rescue
                                 counter, policy-exhaustion clock (memo #11-#15)
  §6  Cross-market confirmation - 3-of-5 domain rule (memo #16)
  §7  Market internals layer   - breadth / leadership / vol / liquidity / positioning (memo #7)
  §8  Historical analogue engine - state-vector nearest neighbours + DTW on the
                                 1871-2023 Shiller monthly record; empirical
                                 time-to-drawdown hazard (memo #18)
  §9  Network centrality       - who is central, who is closest to failure (memo #20)
  §10 Monthly hazard model     - P(crash in month t | no crash before t) for three
                                 separate clocks (correction -10%, bear -20%,
                                 systemic -25% + transmission), with the election
                                 calendar as a POLICY-SUPPRESSION MODIFIER, not a
                                 timing input (memo #5, #6, #17, #21)
  §11 Dashboard                - the memo's §28 output, plus the three-date output (§27)

Evidence hierarchy (memo #25): every input carries a tier tag T1..T5. Hazard
contributions are weighted 1.0 / 0.8 / 0.5 / 0.3 / 0.1 by tier, so narrative
inputs (T5) cannot move the hazard curve on their own.

Forecast vs trade timing (memo #21): this module outputs the hazard curve only.
put_scenario_model_sept2026.py and v6/ are the trade-timing layer and read this
module's output through hazard_curve.json if they want to; they never write to it.

Data honesty: the environment that built this cannot reach FRED, TreasuryDirect,
EDGAR, Bloomberg or any licensed maturity database. Every dollar figure in the
liability clock is tagged VERIFIED (from a dated primary/secondary source already
in the research record), ESTIMATE (order-of-magnitude from public reporting) or
PLACEHOLDER (a slot that must be filled from primary sources before the clock is
trusted). The clock's STRUCTURE is the deliverable; its numbers are a first fill.

The October-2027 judgment forecast is treated exactly as the memo proposes: as a
PRIOR. The engine reports the prior curve, the engine curve and the blended
posterior separately, and states how many independent clocks currently converge.

Run:  python3 bdcr27_timing_engine.py      (writes hazard_report.md, hazard_curve.json)
"""
from __future__ import annotations
import json, math, sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bdcr26  # the structural layer (unchanged)

TODAY = date(2026, 12, 3)
T0 = date(2026, 12, 1)        # month 0 of the hazard model (was Oct 2026 in the Oct-2 run; re-based Dec 3, see prior_curve)
TIER_W = {1: 1.0, 2: 0.8, 3: 0.5, 4: 0.3, 5: 0.1}

def month_add(d: date, n: int) -> date:
    y, m = divmod(d.month - 1 + n, 12)
    return date(d.year + y, m + 1, 1)

def mlabel(d: date) -> str:
    return d.strftime("%b %Y")

# ======================================================================
# §1  CAUSAL-FACTOR MODEL (memo #2): collapse 32 observables into 9 latent factors
# ======================================================================
# Aggregation inside a factor is 0.6*max + 0.4*mean of member scores, not a sum,
# so five symptoms of one sovereign-funding shock count roughly once.
FACTORS = {
    "Sovereign funding":      (["Net interest / federal revenue", "Deficit % of GDP", "Debt held by public % GDP",
                                "r-minus-g on federal debt", "10Y term premium", "Auction stress composite",
                                "Foreign official demand", "30Y yield stress level"], 18),
    "Monetary constraint":    (["Core PCE y/y", "Inflation expectations (survey vs market)", "Fed independence stress",
                                "Monetization & real-rate stance (Stage-5 GATE)"], 12),
    "Equity valuation/speculation": (["Shiller CAPE", "Equity risk premium", "Top-10 S&P concentration",
                                      "Retail froth (margin debt + 0DTE)"], 12),
    "AI capital cycle":       (["AI capex-to-revenue gap", "Circular / vendor-financed revenue share",
                                "Net investment / GDP (capital-cycle position)", "Forensic first-credit-event tripwires"], 14),
    "Private/corporate credit": (["Credit complacency/stress (two-sided)", "Debt/SPV-financed share of AI capex"], 10),
    "Household leverage":     (["Card + auto 90+ delinquency transitions", "Utilization / maxed-out / min-pay share",
                                "Subprime auto 60+ (Fitch ABS index)", "Student loan 90+ share",
                                "Household debt service ratio", "Subprime lender defaults / funding stress"], 12),
    "External/global funding": (["External conflict index", "Reserve erosion & gold signal",
                                 "China / global contagion index"], 10),
    "Political/institutional": (["Internal disorder index"], 6),
    # Liquidity / plumbing has NO indicator in BDCR-26 (a gap the memo is right about):
    # it is scored from the engine inputs in §7 and inserted here.
    "Liquidity/plumbing":     ([], 6),
}

def factor_scores(liquidity_score: float) -> dict:
    byname = {i.name: i for i in bdcr26.INDICATORS}
    out = {}
    for f, (members, w) in FACTORS.items():
        if not members:
            out[f] = dict(score=liquidity_score, weight=w, members=[]); continue
        s = [byname[m].score for m in members]
        out[f] = dict(score=0.6 * max(s) + 0.4 * sum(s) / len(s), weight=w,
                      members=[(m, byname[m].score) for m in members])
    return out

def systemic_vulnerability(fs: dict) -> float:
    return 100 * sum(v["score"] * v["weight"] for v in fs.values()) / (3 * sum(v["weight"] for v in fs.values()))

# ======================================================================
# §7  MARKET INTERNALS (memo #7) - inputs as of 2026-09-28, tier-tagged
# ======================================================================
@dataclass
class Obs:
    name: str; value: str; score: float; tier: int; note: str = ""   # score 0..1 = stress

INTERNALS = [  # as of 2026-12-03 (V = FMP/primary data; R = sweep)
    Obs("Breadth: new lows vs new highs", "Nov 20 AI liquidation: lows swamped highs (counts pending the market sweep); by Dec 3 the Dow is -4.3% from its Nov 4 record and the R2K -2.7% while NDX is ~-10% and semis far below -- the Oct-2 'lows > highs with NDX at a record' divergence inverted into 'leaders broken, rest corrected less'", 0.55, 2, "mkt sweep"),
    Obs("Breadth: % above 200dma / 50dma", "pending (mkt sweep); the Dow/R2K recovered more than the S&P (-5.3%) from the Nov 20 low, which implies participation broadened in the rebound; 0.5 is a placeholder pending data", 0.5, 2, ""),
    Obs("Leadership: equal-weight vs cap-weight", "Dow 51,083 (Dec 3) vs record 53,356 (Nov 4), -4.3%; R2K 2,778 (+7.6% from the Nov 20 low, -2.7% from Nov 4); S&P 7,408 (-5.3% from the Oct 6 record 7,818.93); NVDA -37% from its Oct 6 peak: rotation OUT of AI leadership into everything else (V)", 0.5, 2, "distribution pattern: leaders break first"),
    Obs("Leadership: semis / memory", "NVDA $239.24 (Oct 6) -> $125.53 (Nov 20, -47.5%) -> $150.94 (Dec 3) through the Huang resignation (Nov 12) and reinstatement (Nov 23) (V); MU ~$1,097 -> <$600 -> ~$650-700, SK hynix -45% (R); Polymarket 'AI bubble burst in 2026' 8% -> 62% (Nov 22) -> 17%", 0.9, 2, "reversal CONFIRMED"),
    Obs("Volatility: VIX / VVIX", "VIX 35.89 close Nov 20 (highest since Apr-25), 28.2 Nov 5, 28.3 Nov 25, 18.4 Dec 3 (V): spike-and-collapse regime; realised 1m vol ~25", 0.55, 2, "equity vol has woken up and gone back to sleep twice"),
    Obs("Volatility: MOVE", "113.6 (Oct 5, 2026 high) -> ~93-98 through November (97.5 Nov 25) (R); the 10Y round-tripped 5.36 -> 4.85 -> 5.07 inside seven weeks", 0.5, 2, "bond vol elevated, no longer leading"),
    Obs("Stock-bond correlation", "NEGATIVE in the selloffs: 10Y -19bp Oct 22 and 5.15 -> 4.85 (Nov 13-25) as the S&P fell 11.5% -- bonds hedged equities again (V); but Dec 1-2 the 10Y jumped to 5.07 with stocks flat on hike pricing (V)", 0.35, 2, "hedge works in a growth scare, not in an inflation scare"),
    Obs("Liquidity: Treasury depth / repo / SRF", "SOFR spiked to 3.97% (IORB+7) around Oct 30-Nov 5 on settlements, back to 3.90 by Nov 13; SRF ~$5M; ON RRP ~$0.4B; refunding settlement Nov 16 clean; no fails spike; buyback OFFERS collapsed (Nov 17 $4.55B vs $6B cap) = dealers do not need the exit (R)", 0.3, 2, ""),
    Obs("Positioning: CTAs / dealer gamma", "after an 11.5% correction the systematic community is modelled flat-to-short with re-leveraging triggers above ~7,450-7,500 (E); dealer gamma pending (mkt sweep); Oct 2 'asymmetric to the upside' resolved as a sell programme Nov 5-20", 0.5, 3, "fuel for a squeeze, then air pocket"),
    Obs("Positioning: margin debt", "Aug $1.45T record (+37% y/y); Sept/Oct FINRA prints pending (mkt sweep); Arini's $800M forced sale on prime-broker margin calls (Oct 30, V) was the cycle's first margin-call liquidation; Fed FSR (Nov 13): hedge-fund leverage highest since 2013 (R)", 0.65, 2, "FINRA"),
    Obs("Positioning: pension / blackout", "buyback window open since ~Oct 13; quarter-end Dec 31 rebalance = equity BUY after a down quarter (E); Dec 18 quad witching; Jan 1 BDC windows", 0.3, 3, "supply supportive into year-end"),
]

def internals_score() -> float:
    w = [TIER_W[o.tier] for o in INTERNALS]
    return 100 * sum(o.score * wi for o, wi in zip(INTERNALS, w)) / sum(w)

# ======================================================================
# §5  SOVEREIGN DEBT ENGINE (memo #11-#15)
# ======================================================================
SOV = dict(   # all $T unless noted; tags in comments (Dec-3 values)
    marketable_debt=29.8,          # ESTIMATE (Debt to the Penny ~$38.5T gross; marketable ~$29.5-30T)
    reprice_within_1y_share=0.33,  # VERIFIED (bdcr26 r-g note)
    avg_coupon=0.0345,             # ESTIMATE (3.41% Jul-26 verified; drifting up ~1bp/month on rollover)
    marginal_rate=0.049,           # VERIFIED-ish: Nov 27 closes 2Y 4.70 / 10Y 4.93 / 30Y 5.31 (was 5.1% on Sep 25-28 levels)
    deficit_fy26=2.2,              # next-12-month deficit: FY26 final $1.99T (V, MTS); Oct-26 $409B (CBO) -> FY27 run-rate ~$2.1-2.3T (E)
    net_interest_fy26=1.052,       # VERIFIED (FY26 MTS)
    revenue_fy26=5.403,            # VERIFIED (FY26 MTS)
    ngdp=31.6, ngdp_growth=0.050,  # ESTIMATE (Q3 current-dollar GDP +5.6% saar; y/y ~5%)
    avg_maturity_yrs=5.9,          # ESTIMATE (Treasury ~71-72 months)
    # Treasury-demand clearing model (memo #12), next-12m flows, $T, ESTIMATE unless noted
    required_absorption=None,      # computed = deficit + Fed runoff (0 if RMPs bills-only net +)
    fed_net=0.0,                   # VERIFIED: reserve-management purchases at zero since Aug 14, scheduled zero through Dec 11; reinvestment only
    banks=0.30, mmf=0.55, foreign_official=-0.10, foreign_private=0.35,   # ESTIMATE (TIC Sept: official holdings -$80.9B, Japan 5th straight cut, China lowest since 2008; private +$148B LT purchases)
    yield_per_T_residual=0.0025,   # ESTIMATE: +25bp per $1T of residual private absorption (Greenwood-Vayanos scale)
)

def sovereign_engine() -> dict:
    s = SOV
    reprice = s["marketable_debt"] * s["reprice_within_1y_share"] + s["deficit_fy26"]
    interest_step = reprice * (s["marginal_rate"] - s["avg_coupon"])         # $T/yr of extra interest from one year of rollover
    req = s["deficit_fy26"] + max(0.0, -s["fed_net"])
    demand = s["banks"] + s["mmf"] + s["foreign_official"] + s["foreign_private"] + max(0.0, s["fed_net"])
    residual = req - demand
    req_yield_premium = residual * s["yield_per_T_residual"] * 100  # bp... (0.0025*100 = 0.25 -> in pct pts)
    # reflexivity loop gain (memo #19): dyield -> dinterest -> ddeficit -> dissuance -> dyield, per year
    gain = (reprice * 0.01) * s["yield_per_T_residual"] / 0.01   # 1pp yield -> $ interest -> yield again, in pp per pp
    r_minus_g_marginal = s["marginal_rate"] - s["ngdp_growth"]
    return dict(reprice_T=reprice, interest_step_T=interest_step, interest_over_revenue=s["net_interest_fy26"] / s["revenue_fy26"],
                required_absorption_T=req, identified_demand_T=demand, residual_T=residual,
                required_yield_premium_pp=residual * s["yield_per_T_residual"] * 100,  # percentage points (0.75T x 25bp/T = 0.19pp)
                loop_gain=gain, r_minus_g_marginal=r_minus_g_marginal)

# Buyers'-strike detector (memo #13): last six coupon auctions in the record, tier 1/2 data
AUCTIONS = [  # (date, tenor, tail_bp (+ = tailed), btc, indirect %, dealer %, note) -- the last ten coupon auctions (Dec-3 run, audited)
    # Sept record retained in the Oct-2 file history: 5Y Sep 23 tail 3.1bp/BTC 2.21 and 7Y Sep 24 ~3bp were the cycle's weakest sales.
    ("2026-10-07", "10Y", -1.7, 2.77, 80.3, 2.5, "stop-through 1.7bp at 5.300% (highest 10Y stop since 2000); BTC 2.77, indirects 80.3%, dealers 2.5% (V): demand clears at the price"),
    ("2026-10-08", "30Y", +0.1, 2.54, 71.0, 6.7, "5.618% on the screws (highest since 2000); BTC 2.54 vs 2.41 prior-6 avg; indirects 70-72% (V)"),
    ("2026-10-21", "20Y", +0.9, 2.73, 58.2, 10.3, "5.469% (record 20Y stop); tail 0.9bp; indirects 58.2% (R)"),
    ("2026-10-27", "5Y", +0.4, 2.33, 60.0, 10.6, "4.845%; tail 0.4bp; BTC 2.33 (R)"),
    ("2026-11-09", "3Y", +0.5, 2.53, 55.5, 9.5, "4.627%; tail 0.5bp; BTC 2.53 weakest since Aug-25; indirects 55.5% (15-month low), directs record 35% (V)"),
    ("2026-11-10", "10Y", +1.0, 2.46, 61.2, 9.8, "5.020%, 5% coupon (highest since 2006); tail 1.0bp = largest since Feb; indirects 61.2% lowest since Oct-23; directs 29% highest since 2013 (V)"),
    ("2026-11-12", "30Y", +0.4, 2.36, 68.1, 11.4, "5.441% vs WI 5.437; BTC 2.36 vs 2.44 six-auction avg; dealers 11.4% (V)"),
    ("2026-11-18", "20Y", 0.0, 2.63, 60.2, 13.1, "5.459% on the screws; BTC 2.63 = average; dealers 13.1% (V)"),
    ("2026-11-24", "5Y", +0.3, 2.37, 54.3, 11.0, "4.719%; tail ~0.3bp (R, single source; continues the 5Y serial-tail streak); indirects 54.3% (R); 2Y Nov 23 4.700%/2.65 (R)"),
    ("2026-11-25", "7Y", +1.0, 2.43, 58.2, 11.0, "4.708% vs WI 4.698 (~1bp tail, R); BTC 2.43; indirects 58.2% (R); dealer share NF (11.0 E)"),
]

def buyers_strike() -> dict:
    flags = 0; n = 0; detail = []
    for d, t, tail, btc, ind, dl, note in AUCTIONS:
        if tail is None: detail.append((d, t, "NF")); continue
        n += 1; f = 0
        if tail >= 1.0: f += 1
        if btc is not None and btc < 2.3: f += 1
        if ind is not None and ind < 60: f += 1
        if dl is not None and dl > 12: f += 1
        flags += f; detail.append((d, t, f))
    # 0..1: persistent deterioration = flags per auction / 4, requiring >=2 auctions with >=2 flags
    multi = sum(1 for _, _, f in detail if isinstance(f, int) and f >= 2)
    score = min(1.0, (flags / max(n, 1)) / 4 + 0.15 * multi)
    return dict(score=score, flags=flags, auctions=n, multi_flag_auctions=multi, detail=detail,
                verdict="persistent" if multi >= 3 else "emerging" if multi == 2 else "noise")

# Failed-rescue counter (memo #15): Treasury long-end buybacks as a time series
RESCUES = [  # (date, size_cap $B, filled $B, sessions until the pre-op yield level is regained/exceeded, initial move bp)
    # Convention (Dec-3 audit): pre-op level = the prior session's close of the op's tenor bucket (30Y for 10-20Y and 20-30Y ops, 10Y for 7-10Y ops);
    # 'regained' = a close at or above it; counts are actual sessions from the verified Treasury par table, censored at the last verified close (Dec 2) where not regained.
    ("2026-08-19", 4.0, 4.0, 4, -6, "retraced 'within sessions' (Sep-10 note); sessions ESTIMATE"),
    ("2026-09-10", 6.0, 5.19, 6, -6, "pre-op level regained on session 6 (VERIFIED, Sep-22 note)"),
    ("2026-09-24", 6.0, 4.08, 2, -3, "30Y 5.44-5.50 pre-op -> 5.56 on session +2 (VERIFIED intraday)"),
    ("2026-10-01", 6.0, 6.0, 2, -2, "10-20Y op: FULL $6B of $46.4B offered (7.7x) in two 2041-42 issues at 67-76c; 30Y 5.632 pre-op -> 5.613 -> ~5.63 on session +2 (V). Note: the Oct 1 long-end bid was partly French haven flow, not the buyback"),
    ("2026-10-06", 6.0, 6.0, 1, -1, "20-30Y op: ~$10.7B offered, $6B taken; 30Y 5.659 pre-op -> 5.67 close Oct 7 (the cycle high) = regained next session (R)"),
    ("2026-10-08", 6.0, 6.0, 37, -5, "20-30Y op: $14.9B offered, 10 of 34 issues; pre-op (Oct 7 close) 5.67 -> 5.60 -> 5.43 by Oct 15 -> 5.31 Oct 30: NOT regained through Dec 2 (37 sessions, censored; V). The rally was the Oct 22 AI-equity flight to safety and the post-FOMC bid, not the op; scored as held"),
    ("2026-10-15", 6.0, 6.0, 33, -3, "10-20Y op: $40.8B offered, 3 of 42 issues; pre-op (Oct 14 close) 5.52 -> 5.43 -> 5.48 Oct 19 -> 5.29 Oct 22: NOT regained through Dec 2 (33 sessions, censored; V); scored as held"),
    ("2026-10-27", 6.0, 6.0, 1, -2, "20-30Y op: $10.7B offered (1.8x); 30Y ~5.32 pre-op -> ~5.37 on FOMC day Oct 28 = regained next session (R)"),
    ("2026-11-04", 6.0, 6.0, 4, -3, "10-20Y op (QRA day): $39.6B offered, 82% of the take one Nov-2041 bond; pre-op (Nov 3 close) 5.32 -> 5.28 -> 5.25/5.26 -> 5.35 on Nov 10 (October CPI) = regained on session 4 (V): FAILED"),
    ("2026-11-17", 6.0, 1.18, 11, 0, "20-30Y op: only $4.55B offered, $1.18B taken (20% of the cap), smallest since the expansion; pre-op (Nov 16 close) 5.46 -> 5.46 -> 5.41, 5.40, 5.31, 5.29, 5.30, 5.24 ... 5.42 Dec 2: NOT regained through Dec 2 (11 sessions, censored; V). Holders no longer need the exit at 5.4% -- the op was unnecessary rather than failed"),
    ("2026-11-19", 4.0, 0.254, 8, -1, "7-10Y op: $3.08B offered, $254M taken (6%); pre-op (Nov 18 close) 10Y 5.07 -> 5.04 -> 4.92 next day on the Nov 20 AI selloff -> 4.85 Nov 25 -> 5.07 Dec 2 = regained on session 8 (V): held past the five-session test"),
]

def failed_rescue() -> dict:
    """A rescue 'fails' if the pre-op yield level is regained within 5 sessions. Score (v0.2.1, Dec 3): the SHARE of
    the last eight operations that failed (the Oct-2 formula, 0.25 x count, was written for a four-item list and
    saturates once the list is long) plus 0.25 if the latest half-life is shorter than the one before. Range 0..1."""
    rec = RESCUES[-8:]
    hl = [r[3] for r in rec]
    fill = [r[2] / r[1] for r in rec]
    failed = sum(1 for h in hl if h <= 5)
    return dict(half_lives=hl, fill_ratios=fill, decaying=hl[-1] < hl[-2] and fill[-1] < fill[-2],
                count_failed=failed, n=len(rec), score=min(1.0, failed / len(rec) + (0.25 if hl[-1] < hl[-2] else 0)))

# Policy-exhaustion clock (memo #14): capacity REMAINING, 0..100 per arm (judgment on tier-2/3 data)
POLICY = {
    "Fed rate room":        (50, 3, "3.75-4.00% going to 4.00-4.25 on Dec 9 (99% priced) with Logan/Musalem signalling 2+ more; core PCE 3.3 (rising 3 months), headline 3.8, PPI 6.5% y/y: more rate to cut in a crisis, but every cut below ~3.3% is the Burns move; the hike cycle resumed on data"),
    "Fed balance sheet/QE": (30, 3, "QE into 3.3% core with the balance-sheet task force (recommendations Q1-27) leaning SMALLER and shorter; RMPs zero since Aug 14, reinvestment only"),
    "Treasury buybacks":    (30, 2, "envelope lifted to $70B/qtr at the Nov 4 QRA (from $38B) but the Nov 17 and Nov 19 ops drew only $4.6B and $3.1B of offers: the tool exists, the market stopped needing it once the 30Y fell to 5.3"),
    "Fiscal impulse":       (12, 2, "FY26 deficit $1.99T (6.2-6.5% GDP), October $409B, interest $1.05T; Democrats take Congress Jan 3; CR expires Dec 11 with no deal: gridlock, no impulse without the bond market's consent"),
    "Foreign demand":       (20, 2, "TIC Sept: foreign official -$80.9B, Japan 5th straight cut, China lowest since 2008; private foreigners still buyers (+$148B LT) at a price; yen at 160 keeps Japanese sales intervention-driven"),
    "Political capacity":   (25, 4, "Democratic sweep Nov 3; lame-duck Congress; Dec 11 funding fight tied to Iran-war money; approval mid-30s; the administration lost its legislative arm and the Fed is hiking against its wishes"),
}

def policy_capacity() -> float:
    w = [TIER_W[t] for _, (_, t, _) in POLICY.items()]
    return sum(v * wi for (_, (v, _, _)), wi in zip(POLICY.items(), w)) / sum(w)

# ======================================================================
# §3  LIABILITY MATURITY CLOCK (memo #3, #22, #24) - $B per quarter that must be
#     refinanced or newly funded. Tags: V = verified in the record, E = estimate,
#     P = placeholder to be filled from primary sources.
# ======================================================================
Q = ["2026Q4", "2027Q1", "2027Q2", "2027Q3", "2027Q4", "2028Q1", "2028Q2", "2028Q3", "2028Q4"]
CLOCK = {
    # cohort: (amounts by quarter, tag, source note)
    "Hyperscaler bond issuance need":   ([70, 100, 105, 105, 110, 110, 110, 110, 110], "E",
        "GS: ~$250B 2026 / ~$400-420B 2027 hyperscaler bonds (Sep-16/22 notes); 2028 held flat"),
    "Oracle external funding (capex - OCF)": ([16, 16, 16, 17, 17, 17, 17, 17, 17], "E",
        "FY27 capex $90-95B, FCF guide -$42B; $20B raised Nov 2 (86.2M shares at $116 + $10B notes 7.0-8.65%, V) covers ~2 quarters; pledged <=$20B more through FY30; CDS ~356"),
    "OpenAI funding need":              ([10, 15, 15, 20, 20, 30, 30, 35, 35], "E",
        "deck: FCF -$278B 2026-30, cash out by 2028; SoftBank $10B funded Oct 1 (V); late-Oct round cut $30B -> $20B at ~$1.25T with <50% committed (R); IPO 2027 at the earliest"),
    "Neocloud / GPU-collateral debt (CRWV, NBIS, xAI SPV)": ([4, 5, 6, 8, 8, 10, 10, 10, 10], "E",
        "CRWV $4.2B convert (V), DDTL amortization schedules, xAI $12.5B SPV debt (V); maturities NF -> profile assumed"),
    "Project-level DC debt (Jupiter, Hyperion, Meta ladder)": ([5, 8, 10, 10, 12, 12, 12, 12, 12], "E",
        "Jupiter $18B (V, in distress), Digital Drive 9.25% (V), CleanSpark 8.25% (V); construction-draw profile assumed"),
    "Private-credit BDC redemptions (gated 5%/qtr)": ([25, 25, 25, 25, 25, 25, 25, 25, 25], "E",
        "all perpetual BDCs capped 5%/qtr (V); Oct 1 window: requests ~10-39% of NAV, ~47% filled industry-wide, $5.1B unmet (R); Jan 1 window next"),
    "BDC / private-credit fund unsecured maturities": ([5, 8, 10, 8, 10, 12, 12, 12, 12], "P",
        "PLACEHOLDER: fill from BDC 10-Ks; OBDC/BCRED/ARCC ladders"),
    "Leveraged loans maturing":         ([25, 35, 40, 45, 50, 70, 75, 80, 80], "E",
        "US LL maturity wall ~$150B 2027 / ~$300B 2028 (E, general market data; fill from PitchBook/LCD)"),
    "CRE / CMBS maturities":            ([220, 225, 225, 225, 225, 210, 210, 210, 210], "E",
        "MBA ~$900B/yr 2026-27 (E); office share the stressed slice"),
    "Subprime auto / BHPH facilities":  ([1.5, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0], "V/E",
        "Car-Mart FILED Nov 24 after 14 waivers ($300M TL defaulted; 363 sale ~$370M; ABS trusts outside the case) (V); CACC $410.9M provision; ABS BB spreads NF"),
    "Treasury coupon + bill rollover (repricing)": ([2400, 2450, 2450, 2500, 2500, 2550, 2550, 2600, 2600], "E",
        "~33% of ~$29.5T reprices within 12m (V) + $2.1T deficit (V) -> ~$11.8T/yr, spread evenly"),
}

def clock_table() -> list:
    rows = []
    for name, (amts, tag, src) in CLOCK.items():
        rows.append((name, amts, tag, src))
    tot_private = [sum(a[i] for n, (a, t, s) in CLOCK.items() if not n.startswith("Treasury") and not n.startswith("CRE")) for i in range(len(Q))]
    return rows, tot_private

# ======================================================================
# §4  AI FUNDING-GAP TEST (memo #3): 12-month forward, $B, with stresses
# ======================================================================
AI = dict(   # Dec-3 fill
    capex_big4_2026=700, capex_big4_2027=900,          # 2026: MSFT CY26 trimmed to ~$170B (V), others unchanged (E ~$700B); 2027 E: Meta >$225B (S&P), Moody's ~$1T incl. Oracle/neoclouds
    ocf_big4=480,                                       # E (Q3 group OCF $199B/qtr annualises ~$800B incl. non-AI; the AI-attributable share kept at the Sep basis)
    other_uses_big4=180,                                # E: buybacks/dividends/leases/other
    openai_need=60, oracle_need=55, neocloud_need=35,   # E: Oracle's $20B Nov-2 raise covers ~2 quarters; neoclouds (CRWV/APLD/IREN/Nebius) needs rising
    equity_available=150,                               # E: OpenAI $20B round (cut from $30B, <50% committed), Anthropic IPO proceeds (NF), Oracle $9.9B equity (V), converts
    debt_capacity_base=480,                             # E: AA OAS at a 3-yr max, DC loans selling at mid-80s, Oct HY primary -60% -> capacity marked down from $520B
    genai_revenue=280,                                  # E: Anthropic ~$80B+ annualised (market-implied), OpenAI ~$40B+, cloud AI run-rates; was $235B
)

def funding_gap(rate_shock_bp=0, revenue_shock=0.0, spread_shock_bp=0, util_shock=0.0,
                asset_value_shock=0.0, financing_avail=1.0) -> dict:
    """Memo (Dalio/BDCR 2.0 §10): stress +100bp, +200bp, revenue, utilization, monetization, financing
    availability and asset values. asset_value_shock cuts GPU/DC collateral values -> collateral-based
    debt capacity (assumed 35% of debt capacity is collateral-dependent); financing_avail scales the
    whole debt channel (a 30% cut = the IG/private window half-closing)."""
    a = AI
    rev_hit = a["genai_revenue"] * revenue_shock                              # lost revenue -> lost OCF (1:1 at margin)
    ocf = a["ocf_big4"] - rev_hit - a["ocf_big4"] * 0.15 * util_shock           # utilization hit flows to margin
    fcf_after_capex = ocf - a["capex_big4_2027"] - a["other_uses_big4"]
    required = -fcf_after_capex + a["openai_need"] + a["oracle_need"] + a["neocloud_need"]
    debt_cap = a["debt_capacity_base"] * (1 - 0.0015 * (rate_shock_bp + spread_shock_bp))  # E: capacity shrinks 15% per 100bp
    debt_cap *= (1 - 0.35 * asset_value_shock) * financing_avail
    gap = required - a["equity_available"] - debt_cap
    coverage = (a["equity_available"] + debt_cap) / max(required, 1)
    return dict(required=required, equity=a["equity_available"], debt_capacity=debt_cap, gap=gap, coverage=coverage)

# ======================================================================
# §2b  DALIO DECISION TREE (BDCR 2.0 memo §5): explicit, encoded conditions, tested not asserted
# ======================================================================
# Each node: (condition as written BEFORE looking, measurable variable, current reading, tier, passes?)
DECISION_TREE = [
    ("Debt rising faster than income", "federal debt growth vs nominal GDP growth (y/y)", "debt +~7% (FY26 deficit $1.99T) vs NGDP +6.0% y/y (Q3, BEA, V): debt still faster", 4, True),
    ("Debt service becoming restrictive", "net interest / revenue >= 18% OR marginal r - g > 0", "~19.5% (R: $1,052B headline / $5,403B, gross-vs-net unresolved; the band-3 floor of $972B is robust on run-rates); marginal r-g at the 10Y 5.07 vs NGDP +6.0% = -0.9pp (V) -- the node passes on the interest clause", 2, True),
    ("Monetary policy unable to fully offset", "Fed constrained by inflation: core PCE >= 3% with headline >3% while policy is restrictive; real EFFR > 0", "core PCE 3.3% (Oct, up three straight months), headline 3.8%, PPI 6.5% y/y; the Fed is HIKING (Dec 9 at ~95%, 2+ more signalled); real EFFR +0.6 (V)", 2, True),
    ("Credit contraction", "HY OAS > 400 OR bank C&I standards tightening > +20 net OR private-credit gates AND defaults > 6%", "HY 377 (Nov 26; no); SLOOS +1.7 net (no); gates + Fitch 6.2% (headline) defaults = YES on the third clause. CORRECTION: the Oct-2 run marked this node False on a 'private only' reading that the written condition does not contain; the written OR is met (and has been since Sep 30), so the tree stage was understated by one node in the Oct-2 run", 2, True),
    ("Spending deterioration", "real retail sales < 0 y/y OR claims > 260K OR saving rate < 4.0% on the BEA-revised series (re-based Oct 2; a two-consecutive-months qualifier applies from the next review)", "retail +6.8% y/y nominal (~+2.8% real); claims 181K; saving rate 3.8% in SEPTEMBER (<4.0 on the re-based series, V): the node PASSES under the Oct-2 single-month wording (audit: the two-month qualifier added in the draft was a re-anchoring in the benefiting update); the October print (Nov 25 release) was not retrieved; Cyber Week +9.9% and Conference Board 103.3 say the deterioration is in saving, not spending", 2, True),
    ("Deleveraging regime", "household or corporate debt/GDP falling with defaults rising", "no", 2, False),
]

def tree_stage() -> dict:
    stage = 0
    for i, (_, _, _, _, ok) in enumerate(DECISION_TREE):
        if ok: stage = i + 1
        else: break
    return dict(stage=stage, of=len(DECISION_TREE), next_node=DECISION_TREE[stage][0] if stage < len(DECISION_TREE) else None)

# ======================================================================
# §2c  REFLEXIVITY LOOPS (BDCR 2.0 memo §13): three loops, each with an estimated one-year gain
# ======================================================================
def loops(sov: dict) -> list:
    """gain = fraction of an initial shock that returns to its origin within ~1 year; >1 = explosive,
    0.3-1 = self-reinforcing, <0.3 = damped. Inputs tagged in notes."""
    # Loop 1 sovereign: yield -> interest -> deficit -> issuance -> yield (computed in sovereign_engine)
    l1 = sov["loop_gain"]
    # Loop 2 credit: losses -> lending down -> activity down -> defaults up. E: each 1pp of PC default ->
    # ~2% less private-credit origination -> ~0.05pp of GDP -> ~0.1pp more defaults (Fitch/loan-loss elasticities, E)
    l2 = 0.10 + 0.15 * (1 if DOMAINS["Credit stress"][0] >= 1 else 0.5)
    # Loop 3 collateral: prices -> collateral -> margin -> forced selling -> prices. E: margin debt $1.45T record,
    # CTA sell branch engaged, buyback bid absent -> a 10% fall triggers ~$100-200B of mechanical selling ~ 0.3-0.5 of the move
    l3 = 0.35 + 0.15 * (INTERNALS[9].score) + 0.10 * (INTERNALS[8].score)
    return [("Sovereign: yield -> interest -> deficit -> issuance -> yield", l1, "damped within a year; compounds into the 2028-29 interest step-up (V inputs)"),
            ("Credit: losses -> lending -> activity -> defaults", l2, "live in private credit; HY 348 after a 377 peak, IG 94, SLOOS +1.7 net -- the bank channel is not yet tightening (E)"),
            ("Collateral: prices -> collateral -> margin -> forced selling -> prices", l3, "margin debt record, CTA down-tape branch engaged, corporate buyback window reopened mid-October: the strongest loop today (E)")]

# ======================================================================
# §8b  BACKTEST LAYER (BDCR 2.0 memo §4-§6): pre-specified mechanism rules tested on 1881-2023,
#      in-sample vs out-of-sample, against the unconditional base rate. No parameter is fitted.
# ======================================================================
RULES = {  # written before looking at outcomes; the current state satisfies all three
    "R1 no-cushion valuation":  "CAPE >= 25 AND (E/P - 10Y) <= +0.5pp",
    "R2 rate shock into richness": "CAPE >= 25 AND 12-month change in 10Y >= +0.75pp",
    "R3 top formation":          "R1 AND 12-month return >= +10% AND realized vol rising vs 6 months earlier",
}

def backtest():
    try:
        import numpy as np, pandas as pd
        from v6.data.loaders import build_all
        m = build_all(verbose=False)["monthly"].copy()
    except Exception as e:  # pragma: no cover
        return dict(ok=False, error=str(e))
    m = m[(m.index >= "1881-01-01") & (m.index <= "2023-06-01")]
    p = m["price"]; m["ret12"] = p.pct_change(12); m["dy10"] = m["gs10"].diff(12) * 100
    m["rvol"] = np.log(p).diff().rolling(12).std() * math.sqrt(12) * 100
    m["erp_pp"] = (m["ep"] - m["gs10"]) * 100
    r1 = (m["cape"] >= 25) & (m["erp_pp"] <= 0.5)
    r2 = (m["cape"] >= 25) & (m["dy10"] >= 0.75)
    r3 = r1 & (m["ret12"] >= 0.10) & (m["rvol"] > m["rvol"].shift(6))
    states = {"R1 no-cushion valuation": r1, "R2 rate shock into richness": r2, "R3 top formation": r3, "R1 AND R2 (today)": r1 & r2, "ALL months (base rate)": pd.Series(True, index=m.index)}
    prices = p.to_numpy(); n = len(prices)
    def hit(i, dd, horizon):
        hi = prices[i]
        for j in range(i + 1, min(n, i + horizon + 1)):
            hi = max(hi, prices[j])
            if prices[j] <= hi * (1 - dd): return True
        return False
    out = {}; split = pd.Timestamp("1960-01-01")
    for name, s in states.items():
        idx = [i for i, ok in enumerate(s.fillna(False).to_numpy()) if ok and i < n - 36]
        row = dict(n=len(idx))
        for lab, sel in (("all", idx), ("pre-1960", [i for i in idx if m.index[i] < split]), ("post-1960", [i for i in idx if m.index[i] >= split])):
            if not sel: row[lab] = None; continue
            row[lab] = {f"{int(dd*100)}%/{h}m": sum(hit(i, dd, h) for i in sel) / len(sel) for dd, h in ((.10, 12), (.20, 24), (.25, 36))}
            row[lab]["n"] = len(sel)
        out[name] = row
    # first/last months in the today-state, for the record
    today_state = m.index[(r1 & r2).fillna(False).to_numpy()]
    episodes = []
    if len(today_state):
        start = prev = today_state[0]
        for d in today_state[1:]:
            if (d - prev).days > 100: episodes.append((str(start.date()), str(prev.date()))); start = d
            prev = d
        episodes.append((str(start.date()), str(prev.date())))
    return dict(ok=True, table=out, episodes=episodes)

# ======================================================================
# §2  FOUR CRASH ENGINES (memo #4, #8-#10, #19)
# ======================================================================
CHAIN = ["vulnerable borrower", "missed payment / covenant breach / force majeure", "lender concern (CDS, marks)",
         "credit-spread widening", "funding contraction (gates, failed syndication)", "forced selling", "deleveraging", "equity crash"]
# BDCR 2.0 memo §12: market plumbing has its own chain (macro stress -> market crash)
PLUMB_CHAIN = ["Treasury liquidity thinning", "repo / funding-spread stress", "dealer balance-sheet constraint",
               "volatility regime shift", "margin requirements rising", "forced liquidation", "correlation-1 selling", "equity crash"]
# BDCR 2.0 memo §11: private credit has its own sequence
PC_CHAIN = ["fundraising slows", "underwriting deteriorates", "NAV marks questioned", "defaults rise", "redemption requests rise",
            "gates", "forced sales", "bank / insurer losses"]

@dataclass
class Engine:
    key: str; name: str
    stage: int                 # index into CHAIN: the CURRENT-STATE reading on Tier-1/2 evidence, not a ratchet -- a stage steps back when its markers fade (A, Dec 3); B's stage-4 anchor is the OpenAI round shortfall (T2) with the DC-loan sales and the October HY-primary slump
    stage_evidence: str
    reflexivity: float         # 0..1 self-reinforcement score
    reflex_note: str
    coverage: float            # refinancing coverage = available funding / required (>=1 ok)
    tier1: int; tier2: int     # counts of direct / near-direct evidence items
    clock_peaks: list          # [(months_from_now, width_months, weight)] where pressure becomes unavoidable
    clock_note: str
    hazard_scale: float        # peak monthly hazard contribution to the SYSTEMIC clock if fully confirmed
    chain: list = field(default_factory=lambda: CHAIN)

def engines(sov: dict, bs: dict, fr: dict, gap: dict, lp: list | None = None) -> list:
    l3 = lp[2][1] if lp else 0.5
    return [
        Engine("E", "Market plumbing", 3,
               "VOLATILITY REGIME SHIFT CONFIRMED: VIX 35.89 (Nov 20), 28.2/28.3 on Nov 5/25 (T1 price data); HY +53bp in one week (T2); 10Y -30bp in two weeks then +22bp in two sessions (T2); SOFR spike to IORB+7 Oct 30-Nov 5, faded (T2); Arini $800M+ margin-call liquidation Oct 30 (T2: first forced liquidation of the cycle, one fund); Fed FSR: hedge-fund leverage highest since 2013 (T3). Absent: broad margin increases, fails, SRF draws, correlation-1 selling (the Dow fell 9.8% peak-to-trough but recovered faster than the index).",
               min(1.0, l3), "collateral loop engaged in the AI names (NVDA -47% peak-to-trough with record volume Nov 23) but not index-wide; the rest of the market absorbed the rotation",
               1.0, 1, 4, [(0.5, 1.0, 0.30), (2, 1.5, 0.30), (10, 6, 0.40)],
               "Dec 9 FOMC hike + 20-30Y buyback -> Dec 18 quad witching and year-end funding -> Feb 3 QRA; thereafter whenever a second 10% leg meets the collateral loop",
               0.020, chain=PLUMB_CHAIN),
        Engine("A", "Sovereign / bond-market", 3,
               "30Y cycle-high close 5.67 (Oct 7) with Kim-Wright term premium >=1.0 in early October (T1); Sept TIC foreign official -$80.9B, China lowest since 2008 (T1); November refunding: serial small tails with indirects at 15-month / 3-year lows (T1); 10Y back to 5.07 on Dec 2 as the Fed hikes (T1). AGAINST: Oct 7-8 auctions cleared at the highs; the 30Y fell to 5.24 on flight-to-safety; buyback offers collapsed (holders no longer need the exit); QRA kept coupons unchanged. Stage 4 markers of Oct 2 (holders exiting through the backstop) faded, so the chain reading steps back to 3.",
               min(1.0, 0.45 + 0.5 * fr["score"]), f"loop gain {sov['loop_gain']:.2f} pp/pp per year (damped, cumulative); rescue failures {fr['count_failed']} of the last {fr['n']} ops; the Fed's hike path has replaced term premium as the driver",
               1.0 / max(1e-6, 1 + max(0.0, sov["residual_T"]) / 2.0),
               3, 3, [(0.3, 0.8, 0.25), (2, 1.5, 0.35), (10, 5, 0.40)],
               "Dec 9 FOMC (+25bp, 2+ more signalled) -> Dec 11 CR -> Feb 3 QRA with Q1-27 borrowing $800B and 'at least' dropped from guidance -> H2-27 rollover at 5%+ and the FY27 interest step-up",
               0.030),
        Engine("B", "AI capital cycle", 4,
               "FUNDING CONTRACTION markers appeared: OpenAI cut its round $30B -> $20B at ~$1.25T with <50% committed (T2); Oracle forced into $20B of equity and 7.0-8.65% notes (T1, Nov 2) with CDS at a record ~356 and bond spreads +178bp in three months (T2); ING's $500M data-centre loan auction drew muted bids, HSBC sold DC paper in the mid-80s (T2); October HY primary -60% with pulled deals (T2); Microsoft non-renewal of Oracle AI-cloud capacity (T2); NVDA Nov 17 balance sheet (10-Q not yet on EDGAR, due Dec 4): A/R $81.0B = DSO 63.7 days, inventory $39.7B (T1); CoreWeave 2032s <80c, CDS ~1,200 (T2); Anthropic priced $83 and broke issue in four sessions (T1 market event); MU/SK hynix -40-45% without a confirmed DRAM rollover (T2); Micron FY27 capex >$40B, B200 rentals RISING (T3 against). Still absent: a default, an SPV impairment, a capex cut.",
               0.70, "the equity leg ran first (NVDA -47%, ORCL -65% from peak): collateral values for GPU-backed and vendor-financed paper are now marked; capex -> revenue coverage ~36-41% (genAI revenue ~$260-300B on ~$725B of capex; gap ~$465B); prepayment financing in revenue (ASC 606) and the OpenAI-Oracle-SoftBank triangle = A->B->A loop live",
               gap["coverage"], 3, 7, [(0.5, 1.0, 0.25), (3, 2, 0.35), (9, 5, 0.40)],
               "Dec 9-10 Broadcom, ~Dec 15 Oracle FQ2 (Jupiter cure/waiver), Dec 17 Micron (DRAM rollover test) -> Jan 1 BDC windows + late-Jan hyperscaler 2027 capex guides + OpenAI round close (Q1-27) -> H2-27 write-off window",
               0.032),
        Engine("C", "Private credit", 5,
               "PC sequence still at 'gates' (stage 5 of 7): Oct 1 windows all capped at 5% (BCRED ~10% requested / 49.9% filled; OTIC 39%; OCIC 16.8%; ADS 14.7%; HLEND 11.5%), industry filled ~47%, $5.1B unmet (T2); Fitch PC default 6.2% (T2); KBRA MM default 3.9% record (T2); Q3 marks: BCRED NAV five straight declines, BXSL dividend cut $0.77 -> $0.60 and $231M realised loss, ARCC/FSK/GSBD/KBDC non-accruals up (T2); FS KKR cut to BB+ by Fitch (T1, dated Apr 9); ICMB below 150% asset coverage -> merger at 90% of NAV (T2, micro-cap); OWL ~$9 (-34% in the window) (T2). NOT reached: fund-level forced sales, insurer/pension writedown (T1 absent), large-BDC covenant breach.",
               0.55, "gates -> NAV doubt -> redemptions -> gates: loop live but capped by the 5% structure; listed BDCs at 77% of NAV = the market's own mark; Jan 1 is the next test",
               0.85, 1, 6, [(1, 1.0, 0.30), (4, 3, 0.30), (12, 5, 0.40)],
               "Jan 1 Q4 windows (second gate wave) -> Q1-27 BDC 10-Ks and the Fitch December print -> 2027 BDC unsecured maturities (placeholder)",
               0.022, chain=PC_CHAIN),
        Engine("D", "Consumer / recession", 2,
               "LENDER CONCERN with a labour REBOUND: America's Car-Mart filed Chapter 11 Nov 24 after 14 waivers (T1); CACC Q3 loss, $410.9M provision, forecast cut $291M (T2); Fitch subprime 60+ 6.23% (T2), prime 0.49% contained (T2, stale); NY Fed Q3 card transition 6.87% flat (T2); saving rate 3.8% Sept (T2, below the re-based 4.0 line); real wages ~-0.9% (T2). AGAINST: payrolls +165K with +84K revisions, UR 4.1, claims 189K, hires 3.4%, Q3 GDP 4.3%, Conference Board 103.3, retail control +0.6 (T2) -- the Oct-2 'labor turned' read was revised away.",
               0.30, "delinquency -> tighter credit -> spending -> jobs: not self-reinforcing while claims <230K and payrolls run +100K; the income side re-accelerated",
               1.05, 1, 3, [(7, 4, 0.5), (14, 6, 0.5)],
               "the Dec 9 hike + 7.3% mortgages + 3.3% core PCE transmit on a 6-9 month lag -> Q3-Q4 2027 (pushed back from Q1-Q2 on the October labour revisions)",
               0.018),
    ]

# ======================================================================
# §6  CROSS-MARKET CONFIRMATION (memo #16): 3 of 5 domains, consecutive observations
# ======================================================================
DOMAINS = {  # (confirmed 0/0.5/1, tier, evidence) -- Dec 3
    "Treasury stress":        (0.5, 1, "RETREATED to partial: 30Y 5.67 (Oct 7 cycle high) -> 5.24 (Nov 25) -> 5.42 (Dec 2); 10Y 5.36 intraday -> 4.85 -> 5.07; Kim-Wright term premium 1.10 -> 0.89; MOVE 113.6 -> ~97; Oct 7-8 auctions cleared AT the highs; November refunding tailed 0.4-1.0bp with indirects at multi-year lows; TIC Sept official -$80.9B; buyback offers collapsed (V/R). Stress is latent (10Y back above 5% on the hike path), not acute"),
    "Credit stress":          (1.0, 1, "CONFIRMED: FRED HY 352-377 for nine straight closes (Nov 19 - Dec 1; 348 Dec 2), the week to Nov 20 +53bp = 2026's largest; CCC 1,417 = 3-yr max, single-B 413, IG 99; Oracle 5Y CDS record ~356 with bond spreads +178bp in 3 months; CoreWeave 2032s <80c / CDS ~1,200; Fitch PC default 6.2%; October HY primary -60% m/m with >$5B of deals pulled; loans <80c 8% of the index; Arini forced sale; Optimum skipped a coupon (V/R)"),
    "Equity breadth":         (0.5, 2, "PARTIAL: the index event is confirmed -- S&P -11.6% close-to-close (7,818.93 Oct 6 -> 6,910.39 Nov 20), NDX ~-10% at Dec 3, semis far worse (NVDA -47.5%, MU -40%), VIX 35.89 (V) -- but this domain is BREADTH, and the participation statistics (new lows vs highs, % above the 200dma) are pending; the same vendor series shows the Dow -9.8% peak-to-trough (record 53,356 Nov 4) and -4.3% at Dec 3, R2K -2.7%: the broad market corrected 4-5%, the leaders 10-47%. Scored 0.5 until the participation data arrive (audit, Dec 3)"),
    "Funding/plumbing stress": (0.25, 2, "PARTIAL/EPISODIC: SOFR 3.97% (IORB+7) Oct 30 - Nov 5 then back to 3.90; SRF ~$5M; no fails spike; refunding settlement clean; but the first margin-call liquidation (Arini, $800M+) and a VIX-36 day happened (V/R)"),
    "Real-economy deterioration": (0.25, 2, "REVERSED since Oct 2: payrolls +165K (Oct) with +84K revisions, UR 4.1, claims 189K (4-month low), continuing 1.697M, Q3 GDP 4.3%, Conference Board 103.3 (highest since Jan-25), retail control +0.6 (V); against: real wages ~-0.9% y/y, saving 3.8% (Sept), core PCE 3.3 and rising, Car-Mart Ch.11, CACC loss/provision, mortgage 7.2-7.3%"),
}

def confirmation() -> dict:
    n = sum(v[0] for v in DOMAINS.values())
    full = sum(1 for v in DOMAINS.values() if v[0] >= 1)
    return dict(count=n, full=full, met=full >= 3, gate=min(1.0, 0.35 + 0.65 * n / 5))

# ======================================================================
# §8  HISTORICAL ANALOGUE ENGINE (memo #18): Shiller monthly 1881-2023
# ======================================================================
def analogue_engine(k=20, mechanism=True):
    """mechanism=True (BDCR 2.0 memo §6, §15): candidates must satisfy at least one of the pre-specified
    mechanism rules (R1 no-cushion valuation, R2 rate shock into richness) at the match date, so matches
    share the transmission mechanism and not merely the chart shape."""
    try:
        import numpy as np, pandas as pd
        from v6.data.loaders import build_all
        m = build_all(verbose=False)["monthly"].copy()
    except Exception as e:  # pragma: no cover
        return dict(ok=False, error=str(e))
    m = m[m.index >= "1881-01-01"]
    p = m["price"]
    m["ret12"] = p.pct_change(12)
    m["dy10"] = m["gs10"].diff(12) * 100
    m["rvol"] = np.log(p).diff().rolling(12).std() * math.sqrt(12) * 100
    m["capez"] = (m["cape"] - m["cape"].rolling(240, min_periods=60).mean()) / m["cape"].rolling(240, min_periods=60).std()
    m["erp_pp"] = m["erp"] * 100
    m["cape_lvl"] = m["cape"]          # LEVEL as well as z-score: the memo asks for level AND trajectory matches
    feats = ["capez", "cape_lvl", "ret12", "dy10", "rvol", "erp_pp"]
    hist = m.dropna(subset=feats + ["price"]).loc[:"2023-06-01"]
    X = hist[feats].to_numpy(); mu, sd = X.mean(0), X.std(0)
    Z = (X - mu) / sd
    # trajectory: t-12, t-6, t-3, t
    lags = [12, 6, 3, 0]
    idx = {d: i for i, d in enumerate(hist.index)}
    # current state (2026-12-03), ESTIMATE where marked in the report: CAPE ~37.5 (multpl.com, the declared series: 36.44 at ~7,200 scaled to 7,408; 39.2 on the Oct-26 earnings vintage),
    # 12m return ~+8% (S&P 7,408 vs ~6,850 a year ago, E), 10Y +0.9pp y/y (5.07 vs ~4.15), realised 12m vol ~15%, ERP ~+0.3pp (refreshed earnings basis)
    cur_now = dict(capez=(37.5 - hist["cape"].iloc[-240:].mean()) / hist["cape"].iloc[-240:].std(), cape_lvl=37.5, ret12=0.08, dy10=0.9, rvol=15.0, erp_pp=0.3)
    cur_traj = {12: dict(capez=None, cape_lvl=38.0, ret12=0.16, dy10=-0.3, rvol=14.0, erp_pp=0.2),
                6:  dict(capez=None, cape_lvl=39.5, ret12=0.12, dy10=0.6, rvol=15.0, erp_pp=0.0),
                3:  dict(capez=None, cape_lvl=40.5, ret12=0.17, dy10=0.9, rvol=13.0, erp_pp=-0.5),
                0:  cur_now}
    for L in (12, 6, 3): cur_traj[L]["capez"] = cur_now["capez"] - (0.05 * L / 12)
    def zvec(dct): return (np.array([dct[f] for f in feats]) - mu) / sd
    cur = np.stack([zvec(cur_traj[L]) for L in lags])            # 4 x 5
    # forward outcomes: months until drawdown >= 10/20/25% from running max after t (within 36m)
    prices = hist["price"].to_numpy(); n = len(prices)
    def t_to_dd(i, dd):
        hi = prices[i]
        for j in range(i + 1, min(n, i + 37)):
            hi = max(hi, prices[j])
            if prices[j] <= hi * (1 - dd): return j - i
        return None
    erp_raw = ((hist["ep"] - hist["gs10"]) * 100).to_numpy(); cape_raw = hist["cape"].to_numpy(); dy_raw = hist["dy10"].to_numpy()
    mech = [(cape_raw[i] >= 25 and (erp_raw[i] <= 0.5 or dy_raw[i] >= 0.75)) for i in range(n)]
    cands = []
    for i in range(12, n - 36):
        if mechanism and not mech[i]: continue
        traj = np.stack([Z[i - L] for L in lags])
        d_pt = np.linalg.norm(traj - cur, axis=1).mean()
        # cheap DTW over the 4-point trajectories
        A, B = traj, cur; D = np.full((5, 5), np.inf); D[0, 0] = 0
        for a in range(1, 5):
            for b in range(1, 5):
                c = np.linalg.norm(A[a - 1] - B[b - 1]); D[a, b] = c + min(D[a - 1, b], D[a, b - 1], D[a - 1, b - 1])
        cands.append((0.5 * d_pt + 0.5 * D[4, 4] / 4, i))
    cands.sort()
    # de-cluster: keep one per 18-month window
    keep = []
    for d, i in cands:
        if all(abs(i - j) > 18 for _, j in keep): keep.append((d, i))
        if len(keep) >= k: break
    rows = []
    for d, i in keep:
        rows.append(dict(date=str(hist.index[i].date()), dist=round(float(d), 2), cape=round(float(hist["cape"].iloc[i]), 1),
                         t10=t_to_dd(i, .10), t20=t_to_dd(i, .20), t25=t_to_dd(i, .25)))
    # empirical hazard by 6-month bucket for the 25% clock (censored at 36m)
    buckets = [(0, 6), (6, 12), (12, 18), (18, 24), (24, 36)]
    haz = {}
    for dd_key in ("t10", "t20", "t25"):
        at_risk = len(rows); out = []
        for lo, hi_ in buckets:
            ev = sum(1 for r in rows if r[dd_key] is not None and lo < r[dd_key] <= hi_)
            out.append((f"{lo}-{hi_}m", ev, at_risk, ev / at_risk if at_risk else 0)); at_risk -= ev
        haz[dd_key] = out
    return dict(ok=True, n_hist=int(n), n_mech=int(sum(mech)), mechanism=mechanism, k=k, matches=rows, hazard=haz, feats=feats, cur=cur_now)

# ======================================================================
# §9  NETWORK CENTRALITY (memo #20)
# ======================================================================
NODES = ["Treasury", "Fed", "Banks", "MMFs", "Private credit/BDCs", "Blue Owl", "Hyperscalers", "Oracle", "OpenAI",
         "Nvidia", "CoreWeave/neoclouds", "Memory/semis", "Consumers", "Housing", "Foreign reserve mgrs", "Japan (JGB/yen)",
         "Equities", "Corporate debt/IG"]
EDGES = [  # (from, to, weight) funding / guarantee / demand dependence
    ("Treasury", "Banks", .6), ("Treasury", "MMFs", .8), ("Treasury", "Foreign reserve mgrs", .7), ("Treasury", "Fed", .5),
    ("Treasury", "Japan (JGB/yen)", .5), ("Fed", "Banks", .6), ("Banks", "Private credit/BDCs", .6), ("Banks", "Consumers", .5),
    ("Banks", "Housing", .5), ("Private credit/BDCs", "Blue Owl", .8), ("Blue Owl", "Oracle", .7), ("Blue Owl", "Hyperscalers", .5),
    ("Blue Owl", "CoreWeave/neoclouds", .6), ("Hyperscalers", "Corporate debt/IG", .9), ("Oracle", "Corporate debt/IG", .8),
    ("Oracle", "OpenAI", .9), ("OpenAI", "Nvidia", .8), ("Nvidia", "OpenAI", .6), ("Nvidia", "CoreWeave/neoclouds", .7),
    ("Nvidia", "Memory/semis", .7), ("Hyperscalers", "Nvidia", .8), ("Hyperscalers", "Equities", .9), ("Nvidia", "Equities", .9),
    ("Equities", "Consumers", .6), ("Consumers", "Banks", .5), ("Housing", "Consumers", .4), ("Japan (JGB/yen)", "Treasury", .6),
    ("Foreign reserve mgrs", "Treasury", .6), ("Corporate debt/IG", "Private credit/BDCs", .4), ("MMFs", "Treasury", .7),
    ("Equities", "Treasury", .3), ("Memory/semis", "Equities", .5), ("CoreWeave/neoclouds", "Private credit/BDCs", .6),
]
DTD = {  # distance-to-default proxy 0..1 (1 = failing), tier-tagged judgment on record evidence (Dec 3)
    "Oracle": (0.70, 2), "OpenAI": (0.60, 2), "CoreWeave/neoclouds": (0.68, 2), "Blue Owl": (0.50, 2), "Private credit/BDCs": (0.50, 2),
    "Treasury": (0.32, 1), "Japan (JGB/yen)": (0.40, 2), "Consumers": (0.28, 3), "Housing": (0.20, 3), "Memory/semis": (0.40, 3),
    "Hyperscalers": (0.25, 2), "Nvidia": (0.22, 2), "Banks": (0.12, 2), "MMFs": (0.05, 2), "Fed": (0.10, 3),
    "Foreign reserve mgrs": (0.25, 2), "Equities": (0.45, 3), "Corporate debt/IG": (0.28, 2),
}

def network() -> dict:
    import numpy as np
    ix = {n: i for i, n in enumerate(NODES)}; A = np.zeros((len(NODES), len(NODES)))
    for a, b, w in EDGES: A[ix[a], ix[b]] += w; A[ix[b], ix[a]] += 0.5 * w
    v = np.ones(len(NODES));
    for _ in range(200): v = A @ v; v /= np.linalg.norm(v)
    cent = {n: float(v[ix[n]]) for n in NODES}
    mx = max(cent.values()); cent = {n: c / mx for n, c in cent.items()}
    risk = {n: cent[n] * DTD[n][0] for n in NODES}
    return dict(centrality=cent, dtd=DTD, systemic_risk=risk,
                most_central=max(cent, key=cent.get), closest_to_failure=max(DTD, key=lambda n: DTD[n][0]),
                highest_systemic=max(risk, key=risk.get))

# ======================================================================
# §10  MONTHLY HAZARD MODEL (memo #17): three clocks, prior vs engine vs posterior
# ======================================================================
H = 36  # months
# The judgment prior, re-stated on the T0 = Dec 2026 base (Dec-3 re-score). Rule: the prior is the Oct-2 judgment
# CONDITIONED on what has been observed since (no systemic crash, no bear market and no >=10% S&P close-to-close
# correction between Oct 2 and Dec 3 -- the Oct-Nov 2026 mass is removed and the remainder renormalised by the
# survival probability), then adjusted only where the Dec-3 log says so. Spans are (first month, last month+1,
# mass) on the new base: month 0 = Dec 2026, 7 = Jul 2027, 19 = Jul 2028, 36 = Dec 2029. 'peak' is the modal
# month the judgment intends (systemic: Oct 2027 = month 10), applied as a triangular weight inside the buckets.
# NOTE (red-team finding, retained): the original prior put 8% in the ~5 weeks before Nov 4 2026, a higher
# single-month density than any month of the modal bucket, so 'October 2027' was a modal-BUCKET claim; that
# mass has now simply expired unused, which is the honest outcome of that finding.
PRIOR = {
    # systemic: Oct-2 buckets 8 / 14 / 38 / 21 / none 19 -> conditional on survival through Nov 2026. The expired mass is the
    # pre-Nov-4 bucket (8) plus November's share of the Nov-26..Jun-27 bucket (14/8 = 1.75): remaining 90.25 ->
    # Dec-26..Jun-27 13.6 | Jul-27..Jun-28 42.1 | Jul-28..end-2029 23.3 | none 21.1. AUDIT (Dec 3): the draft lifted H1-2027
    # to 18 on the AI engine's own funding-contraction evidence and then blended with the engine, which counted that
    # evidence twice; the PURE conditional is used. The last span ends at month 36 so the in-horizon prior carries the
    # stated 79%. Modal month October 2027 unchanged.
    "systemic":   dict(spans=[(0, 7, .136), (7, 19, .421), (19, 36, .233)], peak=10, gain=0.9),
    # bear (>=20%): Oct-2 shape 7 / 19 / 38 / 16 (total .80) conditioned on no bear through Nov 2026 with November's share
    # of the second bucket (19/8 = 2.4) also expired: remaining 90.6 -> 18.3 / 41.9 / 17.7, none 19.9
    "bear":       dict(spans=[(0, 7, .183), (7, 19, .419), (19, 36, .177)], peak=9, gain=0.7),
    # correction (>=10% S&P): the Oct-2 correction clock FIRED -- S&P 500 7,818.93 (Oct 6 record close) -> 6,910.39 (Nov 20),
    # -11.6% close-to-close (FMP index history, V). The clock below is therefore a NEW clock: the next >=10% decline from the
    # running high set after Nov 20 (7,408 on Dec 3). Judgment: front-loaded, because realised vol (VIX 35.9) and the AI
    # repricing make a second leg likelier than a quiet grind; 36m total 0.85.
    "correction": dict(spans=[(0, 3, .30), (3, 9, .30), (9, 36, .25)], peak=None, gain=0.0),
}

def prior_curve(clock: str) -> list:
    """The judgment prior as a monthly hazard on the T0 base (see PRIOR)."""
    spec = PRIOR[clock]; pdf = [0.0] * H
    for lo, hi, mass in spec["spans"]:
        per = mass / (hi - lo)
        for t in range(lo, min(hi, H)): pdf[t] += per
    tot = sum(pdf)
    if spec["peak"] is not None:
        w = [1 + spec["gain"] * max(0, 1 - abs(t - spec["peak"]) / 8) for t in range(H)]
        pdf = [p * wt for p, wt in zip(pdf, w)]; s = sum(pdf); pdf = [p * tot / s for p in pdf]
    return pdf_to_hazard(pdf)

def pdf_to_hazard(pdf):
    surv = 1.0; h = []
    for p in pdf:
        h.append(min(0.95, p / surv) if surv > 1e-9 else 0.0); surv -= p
    return h

def hazard_to_pdf(h):
    surv = 1.0; pdf = []
    for x in h: pdf.append(surv * x); surv *= (1 - x)
    return pdf

def suppression(t: int) -> float:
    """Policy-suppression modifier (memo #5): the election calendar lowers OBSERVED hazard by raising
    the probability of intervention; it never moves the fundamental clocks. t = months from T0."""
    d = month_add(T0, t)
    if d < date(2026, 11, 4): return 0.55      # pre-midterm put: tools degraded but still used
    if d < date(2027, 2, 1): return 0.90       # post-election lame-duck: no dated policy put (the Fed is hiking, RMPs zero, buyback offers collapsed); the audit raised this from 0.75 on Dec 3
    if date(2028, 5, 1) <= d < date(2028, 11, 8): return 0.80   # 2028 presidential put (1972 Burns analog)
    return 1.0

def engine_curve(engs: list, conf: dict, analog: dict, clock: str, ablend: float = 0.3, mult: float = 1.0) -> list:
    """Engine-derived monthly hazard. Each engine contributes a Gaussian-in-time hazard around each of its
    clock peaks, scaled by (evidence tier weights x stage reached x reflexivity) and, for the systemic clock,
    by the cross-market confirmation gate. Analogue hazard (empirical) is blended at 30%."""
    scale = {"systemic": 1.0, "bear": 1.6, "correction": 3.2}[clock]
    cur = [0.0] * H
    for e in engs:
        ev = (e.tier1 * TIER_W[1] + e.tier2 * TIER_W[2]) / 4.0          # 4 = "well-evidenced"
        strength = min(1.5, ev) * (0.4 + 0.6 * e.stage / (len(CHAIN) - 1)) * (0.5 + 0.5 * e.reflexivity)
        strength *= 1.0 if e.coverage >= 1 else min(1.6, 1 / max(e.coverage, 0.3))
        for (mu, sd, w) in e.clock_peaks:
            for t in range(H):
                cur[t] += e.hazard_scale * scale * strength * w * math.exp(-0.5 * ((t + 0.5 - mu) / sd) ** 2)
    gate = conf["gate"] if clock == "systemic" else min(1.0, conf["gate"] + 0.25)
    cur = [min(0.6, c * gate) for c in cur]
    # Level from history, shape from the clocks: the engine's 36-month cumulative is calibrated to the
    # analogue engine's empirical cumulative for this clock, then the analogue hazard shape is blended at 30%.
    if analog.get("ok"):
        key = {"systemic": "t25", "bear": "t20", "correction": "t10"}[clock]
        ah = [0.0] * H; surv = 1.0
        for (lab, ev, ar, hz), (lo, hi) in zip(analog["hazard"][key], [(0, 6), (6, 12), (12, 18), (18, 24), (24, 36)]):
            m = 1 - (1 - hz) ** (1 / (hi - lo)) if hz < 1 else 0.5
            for t in range(lo, hi): ah[t] = m
            surv *= (1 - hz)
        target = 1 - surv
        cum_engine = 1 - math.prod(1 - c for c in cur)
        if cum_engine > 1e-6 and target > 1e-6:
            # solve for a multiplier k on the hazard so that the cumulative matches the target (bisection)
            lo_, hi_ = 0.0, 50.0
            for _ in range(60):
                k = 0.5 * (lo_ + hi_)
                if 1 - math.prod(1 - min(0.95, k * c) for c in cur) < target: lo_ = k
                else: hi_ = k
            cur = [min(0.95, k * c) for c in cur]
        cur = [(1 - ablend) * c + ablend * a for c, a in zip(cur, ah)]
    return [min(0.95, mult * c) for c in cur]

def posterior(prior_h, eng_h, lam, use_sup=True):
    """Blend prior and engine hazards, then apply the policy-suppression modifier as a DEFERRAL:
    the mass suppressed inside an election window is pushed into the months after it (proportionally to
    the unsuppressed density there), not destroyed. Interventions buy time; they do not repay debt."""
    blend = [min(0.95, (1 - lam) * p + lam * e) for p, e in zip(prior_h, eng_h)]
    pdf = hazard_to_pdf(blend)
    sup = [suppression(t) if use_sup else 1.0 for t in range(H)]
    pdf_s = [p * s for p, s in zip(pdf, sup)]
    deficit = sum(pdf) - sum(pdf_s)
    free = [i for i in range(H) if sup[i] >= 1.0 and i >= 4]
    wsum = sum(pdf[i] for i in free) or 1.0
    for i in free: pdf_s[i] += deficit * pdf[i] / wsum
    return pdf_to_hazard(pdf_s)

def summarize(h):
    pdf = hazard_to_pdf(h); cum = 0; cdf = []
    for p in pdf: cum += p; cdf.append(cum)
    modal = max(range(H), key=lambda t: pdf[t])
    tot = cdf[-1]
    def q(a):
        target = a * tot
        for t, c in enumerate(cdf):
            if c >= target: return t
        return H - 1
    buckets = [("next 3m", 0, 3), ("3-6m", 3, 6), ("6-12m", 6, 12), ("12-18m", 12, 18), ("18-24m", 18, 24), ("24-36m", 24, 36)]
    b = {lab: sum(pdf[lo:hi]) for lab, lo, hi in buckets}
    return dict(pdf=pdf, cdf=cdf, modal=modal, modal_label=mlabel(month_add(T0, modal)), total=tot,
                p10=mlabel(month_add(T0, q(.10))), p90=mlabel(month_add(T0, q(.90))), buckets=b,
                hazard_modal=max(range(H), key=lambda t: h[t]))

# ======================================================================
# §11  RUN + REPORT
# ======================================================================
def main():
    liq = 100 * sum(o.score * TIER_W[o.tier] for o in INTERNALS if o.name.startswith(("Liquidity", "Volatility: MOVE", "Stock-bond"))) / \
          sum(TIER_W[o.tier] for o in INTERNALS if o.name.startswith(("Liquidity", "Volatility: MOVE", "Stock-bond")))
    fs = factor_scores(liquidity_score=3 * liq / 100)
    sv = systemic_vulnerability(fs)
    sov = sovereign_engine(); bs = buyers_strike(); fr = failed_rescue(); pc = policy_capacity()
    gap0 = funding_gap(); gaps = {
        "base": gap0,
        "rates +100bp": funding_gap(rate_shock_bp=100),
        "rates +200bp": funding_gap(rate_shock_bp=200),
        "AI revenue -30%": funding_gap(revenue_shock=0.30),
        "spreads +150bp": funding_gap(spread_shock_bp=150),
        "utilization -20%": funding_gap(util_shock=0.20),
        "asset values -25% (GPU/DC collateral)": funding_gap(asset_value_shock=0.25),
        "financing window half-closed (-30%)": funding_gap(financing_avail=0.70),
        "all: +100bp, rev -30%, spreads +150, util -20%": funding_gap(100, 0.30, 150, 0.20),
        "severe: +200bp, rev -30%, assets -25%, financing -30%": funding_gap(200, 0.30, 0, 0.0, 0.25, 0.70),
    }
    lp = loops(sov); tree = tree_stage()
    engs = engines(sov, bs, fr, gap0, lp); conf = confirmation(); analog = analogue_engine(); analog_chart = analogue_engine(mechanism=False)
    net = network(); mi = internals_score(); bt = backtest()
    # independent clocks converging on Jul-27..Jul-28: engine peaks with weight >=0.3 inside months 7..19 (T0 = Dec 2026). NOTE (audit): clock_peaks are hand-set, so this count is a model parameter that feeds lambda, not evidence
    converging = sum(1 for e in engs if any(7 <= mu <= 19 and w >= 0.3 for mu, sd, w in e.clock_peaks))   # H2-27..H1-28 on the T0 base
    lam = 0.35 + 0.15 * conf["count"] / 5 + 0.05 * converging       # weight on the engine curve vs the prior
    lam = min(0.7, lam)
    curves = {}
    for clock in ("correction", "bear", "systemic"):
        pr = prior_curve(clock); en = engine_curve(engs, conf, analog, clock); po = posterior(pr, en, lam)
        curves[clock] = dict(prior=pr, engine=en, posterior=po, s_prior=summarize(pr), s_engine=summarize(en), s_post=summarize(po))
    # ---- specification stability (BDCR 2.0 memo §16: confidence = stability across model specifications)
    base_modal = curves["systemic"]["s_post"]["modal"]
    specs = []; analog_k = {12: analogue_engine(k=12), 20: analog, 30: analogue_engine(k=30)}
    for dl in (-0.15, 0.0, 0.15):
        for ab in (0.15, 0.30, 0.45):
            for mult in (0.7, 1.0, 1.3):
                for kk in (12, 20, 30):
                    for us in (True, False):
                        en = engine_curve(engs, conf, analog_k[kk], "systemic", ablend=ab, mult=mult)
                        po = posterior(prior_curve("systemic"), en, min(0.85, max(0.1, lam + dl)), use_sup=us)
                        s = summarize(po); specs.append(dict(dl=dl, ab=ab, mult=mult, k=kk, sup=us, modal=s["modal"], p10=s["p10"], p90=s["p90"], total=s["total"]))
    stab = sum(1 for s in specs if abs(s["modal"] - base_modal) <= 2) / len(specs)
    from collections import Counter
    modal_dist = Counter(mlabel(month_add(T0, s["modal"])) for s in specs)
    conf_score = 0.5 * stab + 0.5 * min(1.0, conf["full"] / 3)
    conf_level = "HIGH" if conf_score >= 0.75 else "MEDIUM" if conf_score >= 0.5 else "LOW"
    n_eng = len(engs)
    trans = 100 * (0.4 * conf["count"] / 5 + 0.3 * max(e.stage for e in engs) / 7 + 0.3 * sum(e.reflexivity for e in engs) / n_eng)
    reflex = 100 * sum(g for _, g, _ in lp) / 3
    credit = 100 * (0.5 * fs["Private/corporate credit"]["score"] / 3 + 0.5 * DOMAINS["Credit stress"][0])
    catalyst = 100 * min(1.0, sum(w * math.exp(-mu / 3) for e in engs for mu, sd, w in e.clock_peaks) / 1.5)
    dash = {
        "Systemic vulnerability (structural, de-duplicated)": sv,
        "BDCR-26 additive composite (for reference)": bdcr26.composite_score(),
        "Transmission stress": trans, "Policy capacity remaining": pc, "Reflexivity": reflex,
        "Liquidity stress": liq, "Credit deterioration": credit, "Market internals": mi, "Catalyst proximity": catalyst,
    }
    out = dict(as_of=str(TODAY), dashboard=dash, factors={k: dict(score=v["score"], weight=v["weight"]) for k, v in fs.items()},
               sovereign=sov, buyers_strike=dict(score=bs["score"], verdict=bs["verdict"]), failed_rescue=fr, policy_capacity=pc,
               funding_gap={k: v for k, v in gaps.items()}, confirmation=conf, converging=converging, lambda_engine=lam,
               engines=[dict(key=e.key, name=e.name, stage=e.stage, stage_name=e.chain[e.stage], reflexivity=e.reflexivity, coverage=e.coverage, tier1=e.tier1, tier2=e.tier2, clock=e.clock_note) for e in engs],
               decision_tree=dict(stage=tree["stage"], of=tree["of"], next_node=tree["next_node"], nodes=[dict(node=n, variable=v, reading=r, tier=t, passes=ok) for n, v, r, t, ok in DECISION_TREE]),
               loops=[dict(loop=n, gain=g, note=nt) for n, g, nt in lp],
               backtest=bt if bt.get("ok") else dict(ok=False),
               analogue_chart_only=dict(matches=analog_chart.get("matches", []), hazard=analog_chart.get("hazard")) if analog_chart.get("ok") else None,
               stability=dict(share_within_2m=stab, n_specs=len(specs), modal_distribution=dict(modal_dist.most_common(8)), conf_score=conf_score,
                              p10_range=(min(s["p10"] for s in specs), max(s["p10"] for s in specs)) if specs else None),
               network=dict(most_central=net["most_central"], closest_to_failure=net["closest_to_failure"], highest_systemic=net["highest_systemic"],
                            centrality=net["centrality"], systemic_risk=net["systemic_risk"]),
               analogue=analog if analog.get("ok") else dict(ok=False),
               curves={c: dict(months=[mlabel(month_add(T0, t)) for t in range(H)],
                               prior=v["prior"], engine=v["engine"], posterior=v["posterior"],
                               summary={k: {kk: vv for kk, vv in v[k].items() if kk not in ("pdf", "cdf")} for k in ("s_prior", "s_engine", "s_post")},
                               pdf_post=v["s_post"]["pdf"]) for c, v in curves.items()},
               confidence=conf_level)
    (HERE / "hazard_curve.json").write_text(json.dumps(out, indent=1, default=float))
    write_report(out, fs, sov, bs, fr, gaps, engs, conf, analog, net, curves, dash, converging, lam, conf_level)
    print_dash(dash, curves, conf, converging, engs, net, conf_level, lam)
    print(f"  Decision tree: stage {tree['stage']} of {tree['of']} (next node: {tree['next_node']})   loops: " + ", ".join(f"{n.split(':')[0]} {g:.2f}" for n, g, _ in lp))
    print(f"  Spec stability: {100*stab:.0f}% of {len(specs)} specifications keep the systemic modal month within ±2 months of {curves['systemic']['s_post']['modal_label']}; modal distribution {dict(modal_dist.most_common(5))}; confidence score {conf_score:.2f}")
    if bt.get("ok"):
        t = bt["table"]; a = t["R1 AND R2 (today)"]["all"]; b = t["ALL months (base rate)"]["all"]
        print(f"  Backtest (today's state R1&R2, n={a['n']}): P(-10% in 12m) {100*a['10%/12m']:.0f}% vs base {100*b['10%/12m']:.0f}% | P(-20% in 24m) {100*a['20%/24m']:.0f}% vs {100*b['20%/24m']:.0f}% | P(-25% in 36m) {100*a['25%/36m']:.0f}% vs {100*b['25%/36m']:.0f}%; episodes {bt['episodes']}")

def print_dash(dash, curves, conf, converging, engs, net, conf_level, lam):
    print(f"BDCR-27 CRASH-TIMING ENGINE — dashboard as of {TODAY}\n" + "=" * 72)
    for k, v in dash.items(): print(f"  {k:<52} {v:5.1f} / 100")
    sp = curves["systemic"]["s_post"]; sb = curves["bear"]["s_post"]; sc = curves["correction"]["s_post"]
    print("\nCrash hazard (systemic, >=25% + transmission), posterior:")
    for k, v in sp["buckets"].items(): print(f"    {k:<10} {100*v:5.1f}%")
    print(f"  36-month cumulative: {100*sp['total']:.0f}%   modal month: {sp['modal_label']}   80% interval: {sp['p10']} – {sp['p90']}")
    print(f"  prior modal {curves['systemic']['s_prior']['modal_label']} | engine modal {curves['systemic']['s_engine']['modal_label']} | lambda(engine) {lam:.2f}")
    print(f"  Bear (>=20%): modal {sb['modal_label']}, 80% {sb['p10']} – {sb['p90']}, 36m cum {100*sb['total']:.0f}%")
    print(f"  Correction (>=10%): modal {sc['modal_label']}, 80% {sc['p10']} – {sc['p90']}, 36m cum {100*sc['total']:.0f}%")
    print(f"  Confidence: {conf_level}   cross-market confirmation: {conf['full']} of 5 full ({conf['count']:.1f} weighted)   clocks converging on Jul-27..Jul-28 (months 7-19; a model parameter, not evidence): {converging} of {len(engs)}")
    print(f"  First-crack candidate: {net['closest_to_failure']}   most central: {net['most_central']}   highest systemic risk: {net['highest_systemic']}")
    lead = max(engs, key=lambda e: (e.tier1, e.stage))
    print(f"  Primary transmission: engine {lead.key} ({lead.name}) at chain stage {lead.stage} '{lead.chain[lead.stage]}'")

def write_report(out, fs, sov, bs, fr, gaps, engs, conf, analog, net, curves, dash, converging, lam, conf_level):
    L = []; A = L.append
    A(f"# BDCR-27 Crash-Timing Engine — run {TODAY} (v0.2.1; first run 2026-09-28)\n")
    A("Response to the red-team memo. The 32-indicator composite is retained as the *structural* layer; everything below is new. "
      "Tags: T1 direct, T2 near-direct, T3 leading, T4 structural, T5 narrative (memo §25). Dollar figures: V verified in the record, E estimate, P placeholder.\n")
    A("## 0. Dashboard (memo §28)\n")
    A("| Metric | Value |\n|---|---:|")
    for k, v in dash.items(): A(f"| {k} | {v:.1f} |")
    sp = curves["systemic"]["s_post"]
    A(f"\n**Crash hazard (systemic, ≥25% with financial transmission), posterior = prior blended with engine at λ={lam:.2f}, × policy-suppression modifier:**\n")
    A("| Window | Probability |\n|---|---:|")
    for k, v in sp["buckets"].items(): A(f"| {k} | {100*v:.1f}% |")
    A(f"| 36-month cumulative | {100*sp['total']:.0f}% |")
    A(f"\n- **Current modal month: {sp['modal_label']}**  (prior: {curves['systemic']['s_prior']['modal_label']}; engine alone: {curves['systemic']['s_engine']['modal_label']})")
    A(f"- **80% timing interval: {sp['p10']} – {sp['p90']}**")
    A(f"- **Confidence: {conf_level}** (cross-market confirmation {conf['full']} of 5 domains fully confirmed, {conf['count']:.1f} weighted; independent clocks converging on H2-2027/H1-2028: {converging} of {len(engs)})")
    A(f"- First-crack candidate node: **{net['closest_to_failure']}** (distance-to-default proxy {DTD[net['closest_to_failure']][0]:.2f}); most central node: **{net['most_central']}**; highest centrality × fragility: **{net['highest_systemic']}**")
    lead = max(engs, key=lambda e: e.stage)
    lead = max(engs, key=lambda e: (e.tier1, e.stage))
    A(f"- Primary transmission: engine {lead.key} ({lead.name}), furthest along its chain on Tier-1 evidence (stage {lead.stage}: *{lead.chain[lead.stage]}*)")
    st = out["stability"]
    A(f"- Confidence decomposition: specification stability {100*st['share_within_2m']:.0f}% of {st['n_specs']} specs keep the modal month within ±2 months (modal distribution {st['modal_distribution']}); cross-market confirmation {conf['full']}/3 required; combined score {st['conf_score']:.2f} → **{conf_level}** (continuity: the Oct-2 run scored 0.83 → HIGH with 100% stability; the Dec-3 draft before the audit 0.76 → HIGH; the audit's partial equity-breadth domain is what moves the label)")
    A(f"- Key clock: the Treasury rollover (~${sov['reprice_T']:.1f}T over the next 12 months repricing from {100*SOV['avg_coupon']:.2f}% toward {100*SOV['marginal_rate']:.1f}%) and the Q1–Q2 2027 AI funding need (Oracle FY27 + OpenAI round); see §3.")
    A("\n### Three-date output (memo §27)\n")
    sb = curves["bear"]["s_post"]; sc = curves["correction"]["s_post"]
    A("| Clock | Modal month | 80% interval | 36-month cumulative |\n|---|---|---|---:|")
    A(f"| A — First crack (Tier-1 credit/liquidity event) | **Dec 2026 – Feb 2027** (Dec 9 FOMC + buyback; Dec 11 CR; ~Dec 15 Oracle FQ2 / Jupiter; Dec 17 Micron; Jan 1 BDC windows; late-Jan 2027 capex guides; Feb 3 QRA) | Dec 2026 – Apr 2027 | n/a (event, not index) |")
    A(f"| Correction (≥10%) | **{sc['modal_label']}** | {sc['p10']} – {sc['p90']} | {100*sc['total']:.0f}% |")
    A(f"| B — Bear market (≥20%) | **{sb['modal_label']}** | {sb['p10']} – {sb['p90']} | {100*sb['total']:.0f}% |")
    A(f"| C — Systemic crash (≥25% + transmission) | **{sp['modal_label']}** | {sp['p10']} – {sp['p90']} | {100*sp['total']:.0f}% |")
    A("\nMoves earlier if: an AI-chain credit event (a neocloud or Oracle-linked default, an SPV impairment, a Jupiter lender enforcement), a hyperscaler 2027 capex guide CUT in late January, "
      "a Jan 1 BDC window with a new gate or a fund-level forced sale, or the confirmation count reaching 3 of 5 for two consecutive observations (plumbing or the real economy joining credit and equities). "
      "Moves later if: HY OAS re-tightens below 320 and holds; the 30Y closes <5.30% for five sessions on a growth scare the Fed accommodates; the Jan 1 requests fall at every flagship fund; Micron confirms rising DRAM contract prices into 1Q27; the AI funding-gap coverage ratio rises above 1.2 on new equity.\n")
    A("## 1. Causal-factor model (memo #2)\n")
    A("Nine latent factors; within-factor aggregation is 0.6·max + 0.4·mean, so several symptoms of one shock count roughly once. "
      f"De-duplicated systemic vulnerability **{dash['Systemic vulnerability (structural, de-duplicated)']:.1f}** vs the additive composite {dash['BDCR-26 additive composite (for reference)']:.1f}.\n")
    A("| Factor | Weight | Score /3 | Members (score) |\n|---|---:|---:|---|")
    for k, v in fs.items(): A(f"| {k} | {v['weight']} | {v['score']:.2f} | {', '.join(f'{m} ({s})' for m, s in v['members']) or 'engine inputs (MOVE, stock-bond corr, plumbing) — no BDCR-26 indicator exists; gap accepted'} |")
    A("\n## 2. Four crash engines (memo #4, #8–#10, #19)\n")
    A("| Engine | Chain stage reached (T1/T2 evidence) | Reflexivity | Refi coverage | T1 / T2 items | Clock |\n|---|---|---:|---:|---|---|")
    for e in engs: A(f"| {e.key} — {e.name} | {e.stage}: {e.chain[e.stage]} — {e.stage_evidence} | {e.reflexivity:.2f} ({e.reflex_note}) | {e.coverage:.2f} | {e.tier1} / {e.tier2} | {e.clock_note} |")
    A("\nReading (Dec 3): the AI capital-cycle engine (B) has overtaken the sovereign engine (A) on both chain stage and Tier-1 evidence -- the equity leg (NVDA -47%, ORCL -65% from peak), Oracle's forced $20B raise, Nvidia's 63.7-day DSO and $39.7B inventory, the OpenAI round cut and the failed data-centre loan auctions are a funding contraction without a default. Engine A stepped back from stage 4 to 3 as the long end rallied and buyback offers dried up, though the 10Y is back above 5% on the Fed's hike path. Engine C is still at 'gates' with Jan 1 the test. Engine D's clock moved LATER on the October labour revisions despite Car-Mart's filing. Engine E recorded the volatility regime shift (VIX 35.9) and the first margin-call liquidation but no plumbing failure. The hazard curve is a union of the five.\n")
    dt = out["decision_tree"]
    A("### 2b. Dalio decision tree (BDCR 2.0 memo §5) — encoded conditions, current pass/fail\n")
    A("| # | Node | Condition (specified before looking) | Reading | Tier | Passes |\n|---|---|---|---|:---:|:---:|")
    for i, nd in enumerate(dt["nodes"]): A(f"| {i+1} | {nd['node']} | {nd['variable']} | {nd['reading']} | T{nd['tier']} | {'YES' if nd['passes'] else 'no'} |")
    A(f"\nTree stage **{dt['stage']} of {dt['of']}**: the system stops at **{dt['next_node']}**. The credit-contraction node now PASSES on its private-credit clause (gates with Fitch defaults above 6%), a correction of the Oct-2 encoding; the spending node turns on the saving rate (3.8% in September against the 4.0% re-based line) and the October print, with claims (189K) and real retail sales both still benign. Deleveraging has not begun.\n")
    A("### 2c. Reflexivity loops (BDCR 2.0 memo §13) — one-year gain of each loop\n")
    A("| Loop | Gain | Note |\n|---|---:|---|")
    for l in out["loops"]: A(f"| {l['loop']} | {l['gain']:.2f} | {l['note']} |")
    A("\nGain scale: >1 explosive, 0.3–1 self-reinforcing, <0.3 damped. The collateral loop is the only one in the self-reinforcing band today; the sovereign loop is damped on a one-year horizon but compounds.\n")
    A("## 3. Liability maturity clock (memo #3, #22, #24) — $B per quarter\n")
    rows, totp = clock_table()
    A("| Cohort | " + " | ".join(Q) + " | Tag | Source |\n|---|" + "---:|" * len(Q) + "---|---|")
    for name, amts, tag, src in rows: A(f"| {name} | " + " | ".join(f"{a:,.0f}" if a >= 10 else f"{a:.1f}" for a in amts) + f" | {tag} | {src} |")
    A("| **Private/AI/credit total (ex-Treasury, ex-CRE)** | " + " | ".join(f"**{t:,.0f}**" for t in totp) + " | | |")
    A(f"\nThe wall is back-loaded: the private/AI/credit funding need rises from ~${totp[0]:.0f}B in 2026Q4 to ~${totp[-1]:.0f}B a quarter by 2028 while the cheapest source (hyperscaler IG at ~115bp over) is the one whose spread is widening deal by deal. PLACEHOLDER rows must be filled from 10-Ks before the clock is used for dates finer than a quarter.\n")
    A("## 4. AI funding-gap test (memo #3) — next 12 months, $B\n")
    A("| Case | Required external funding | Equity available | Debt capacity | Gap | Coverage |\n|---|---:|---:|---:|---:|---:|")
    for k, g in gaps.items(): A(f"| {k} | {g['required']:,.0f} | {g['equity']:,.0f} | {g['debt_capacity']:,.0f} | {g['gap']:,.0f} | {g['coverage']:.2f} |")
    A(f"\nBase case: the complex funds itself only because the IG market is assumed to absorb ~${AI['debt_capacity_base']}B (marked down from $520B on the November repricing); coverage falls below 1.0 under any single stress. The measurable clock is the IG/private spread on AI paper and the hyperscalers' 2027 capex guides in late January, not the capex number itself.\n")
    A("## 5. Sovereign engine (memo #11–#15)\n")
    A(f"- Repricing in the next 12 months: **${sov['reprice_T']:.1f}T** (33% of marketable debt + deficit) at a marginal rate ~{100*SOV['marginal_rate']:.1f}% vs average coupon {100*SOV['avg_coupon']:.2f}% → extra interest **${1000*sov['interest_step_T']:.0f}B/yr** from one year of rollover; net interest / revenue {100*sov['interest_over_revenue']:.1f}%; marginal r−g **+{100*sov['r_minus_g_marginal']:.1f}pp** (the average-coupon r−g is still negative: the memo's point exactly).")
    A(f"- Treasury-demand clearing (FY27, $T): required absorption {sov['required_absorption_T']:.2f} − identified demand {sov['identified_demand_T']:.2f} = residual **{sov['residual_T']:.2f}T** for price-sensitive domestic private buyers → required yield premium ≈ **+{100*sov['required_yield_premium_pp']:.0f}bp** at 25bp/$T (E). All demand inputs are estimates; the structure is the deliverable.")
    A(f"- Reflexivity loop (yield → interest → deficit → issuance → yield): gain **{sov['loop_gain']:.2f} pp per pp per year** — damped within a year, but it compounds and is the loop the 2028–29 interest step-up feeds.")
    A(f"- Buyers'-strike detector: score {bs['score']:.2f}, verdict **{bs['verdict']}** ({bs['multi_flag_auctions']} of {bs['auctions']} scored auctions with ≥2 stress flags). Serial small tails with eroding indirect shares; no auction near the failed-adjacent definition.")
    A(f"- Failed-rescue counter: half-lives {fr['half_lives']} sessions, fill ratios {[round(x,2) for x in fr['fill_ratios']]}; **decaying = {fr['decaying']}**. Reading: {fr['count_failed']} of the last {fr['n']} operations saw the pre-op yield regained within five sessions (convention in the RESCUES table); the last two were under-offered, which the counter reads as held, not as success.")
    A(f"- Policy-exhaustion clock: **{policy_capacity():.0f} / 100 capacity remaining** (tier-weighted): " + "; ".join(f"{k} {v}" for k, (v, _, _) in POLICY.items()) + ".")
    A("\n## 6. Cross-market confirmation (memo #16)\n")
    A("| Domain | Confirmed | Evidence |\n|---|:---:|---|")
    for k, (c, t, ev) in DOMAINS.items(): A(f"| {k} | {'YES' if c>=1 else 'PARTIAL' if c>0 else 'no'} | {ev} |")
    A(f"\n**{conf['full']} of 5 fully confirmed** ({conf['count']:.1f} weighted). The 3-of-5 rule is NOT met: the systemic-clock hazard is gated to {100*conf['gate']:.0f}% of its unconfirmed value. This is why the near-term systemic hazard stays low while the correction hazard is high.\n")
    A("## 7. Market internals (memo #7)\n")
    A("| Signal | Reading | Stress 0–1 | Tier |\n|---|---|---:|:---:|")
    for o in INTERNALS: A(f"| {o.name} | {o.value} | {o.score:.1f} | T{o.tier} |")
    A(f"\nInternals score **{dash['Market internals']:.0f} / 100**: bond volatility and positioning are stressed, equity volatility is not — the transition signal is half-formed.\n")
    A("## 8. Historical analogue engine (memo #18)\n")
    if analog.get("ok"):
        A(f"State vector {analog['feats']} at t, t−3, t−6, t−12 (CAPE z-score vs 20-yr mean, CAPE level, 12-month return, 12-month change in the 10-year, realized 12-month vol, ERP) over the Shiller monthly record 1881–2023 ({analog['n_hist']} months); distance = ½ point distance + ½ DTW over the trajectory; {analog['k']} nearest, de-clustered at 18 months. Current-state inputs are ESTIMATES (Dec 3: 12m return +8%, 10Y +0.9pp, CAPE ~37.5, ERP +0.3; three months ago +17%, +0.9pp, 40.5, −0.5). VIX is not used (unavailable before 1990); pre-1982 episodes are therefore included.\n")
        A("| Match date | Distance | CAPE | Months to −10% | to −20% | to −25% |\n|---|---:|---:|---:|---:|---:|")
        for r in analog["matches"]: A(f"| {r['date']} | {r['dist']} | {r['cape']} | {r['t10'] if r['t10'] is not None else '>36'} | {r['t20'] if r['t20'] is not None else '>36'} | {r['t25'] if r['t25'] is not None else '>36'} |")
        A("\nEmpirical hazard from the matches (events / at-risk per bucket):\n")
        A("| Bucket | −10% | −20% | −25% |\n|---|---|---|---|")
        for i, (lab, _, _, _) in enumerate(analog["hazard"]["t10"]):
            r10 = analog["hazard"]["t10"][i]; r20 = analog["hazard"]["t20"][i]; r25 = analog["hazard"]["t25"][i]
            A(f"| {lab} | {r10[1]}/{r10[2]} = {100*r10[3]:.0f}% | {r20[1]}/{r20[2]} = {100*r20[3]:.0f}% | {r25[1]}/{r25[2]} = {100*r25[3]:.0f}% |")
        A(f"\nMechanism filter ON: candidates restricted to the {analog.get('n_mech')} months (of {analog['n_hist']}) that satisfy rule R1 or R2 at the match date, so matches share the transmission mechanism, not just the chart (BDCR 2.0 memo §6, §15). Small-sample caveat: twenty matched months, many from the same few regimes. The analogue hazard enters the engine curve at 30% weight.\n")
        ac = out.get("analogue_chart_only")
        if ac:
            A("Chart-only matching (no mechanism filter), for comparison — the memo warns against exactly this: " + ", ".join(r["date"][:7] for r in ac["matches"][:10]) + ".\n")
    else:
        A(f"Analogue engine unavailable: {analog.get('error')}\n")
    bt = out.get("backtest", {})
    A("### 8b. Backtest of pre-specified mechanism rules (BDCR 2.0 memo §4–§6)\n")
    if bt.get("ok"):
        A("Rules written before looking at outcomes: " + "; ".join(f"**{k}** = {v}" for k, v in RULES.items()) + ". Today satisfies R1, R2 and R3. Outcome = a drawdown of the stated size from the running high within the stated horizon, measured on Shiller monthly prices 1881–2023. In-sample / out-of-sample split at 1960.\n")
        A("| State | n | P(−10% in 12m) | P(−20% in 24m) | P(−25% in 36m) | pre-1960: n, −25%/36m | post-1960: n, −25%/36m |\n|---|---:|---:|---:|---:|---|---|")
        for name, row in bt["table"].items():
            a = row["all"]; pre = row.get("pre-1960"); post = row.get("post-1960")
            A(f"| {name} | {row['n']} | {100*a['10%/12m']:.0f}% | {100*a['20%/24m']:.0f}% | {100*a['25%/36m']:.0f}% | {pre['n'] if pre else 0}, {100*pre['25%/36m']:.0f}% | {post['n'] if post else 0}, {100*post['25%/36m']:.0f}% |" if pre and post else f"| {name} | {row['n']} | {100*a['10%/12m']:.0f}% | {100*a['20%/24m']:.0f}% | {100*a['25%/36m']:.0f}% | {pre['n'] if pre else 0}, {(100*pre['25%/36m']) if pre else 0:.0f}% | {post['n'] if post else 0}, {(100*post['25%/36m']) if post else 0:.0f}% |")
        A(f"\nEpisodes in today's state (R1 AND R2): {bt['episodes']}. Read the lift, not the level: the rules were specified from the mechanism (no cushion + rate shock into richness), not tuned, and the question is whether the conditional rates beat the base rate in BOTH halves of the sample. Where they do, the mechanism has historical support; where the post-1960 sample is a handful of months, the test is inconclusive and says so.\n")
    else:
        A(f"Backtest unavailable: {bt.get('error')}\n")
    A("## 9. Network centrality (memo #20)\n")
    A("| Node | Centrality | Distance-to-default proxy | Centrality × fragility |\n|---|---:|---:|---:|")
    for n in sorted(NODES, key=lambda n: -net["systemic_risk"][n]): A(f"| {n} | {net['centrality'][n]:.2f} | {DTD[n][0]:.2f} (T{DTD[n][1]}) | {net['systemic_risk'][n]:.2f} |")
    A("\n## 10. Hazard curves (memo #17) — monthly P(crash in t | none before t)\n")
    A("| Month | Correction prior | Correction post | Bear prior | Bear post | Systemic prior | Systemic engine | Systemic post | Suppression |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for t in range(H):
        d = month_add(T0, t)
        A(f"| {mlabel(d)} | {100*curves['correction']['prior'][t]:.1f} | {100*curves['correction']['posterior'][t]:.1f} | {100*curves['bear']['prior'][t]:.1f} | {100*curves['bear']['posterior'][t]:.1f} | {100*curves['systemic']['prior'][t]:.1f} | {100*curves['systemic']['engine'][t]:.1f} | {100*curves['systemic']['posterior'][t]:.1f} | {suppression(t):.2f} |")
    st = out["stability"]
    A("\n### 10b. Specification stability (BDCR 2.0 memo §16: confidence = stability across specifications)\n")
    A(f"{st['n_specs']} specifications: engine weight λ ±0.15, analogue blend 0.15/0.30/0.45, engine level ×0.7/1.0/1.3, analogue neighbours k = 12/20/30, election deferral on/off. "
      f"**{100*st['share_within_2m']:.0f}%** keep the systemic modal month within ±2 months of the base result. Modal-month distribution: {st['modal_distribution']}. "
      f"10th-percentile start month ranges {st['p10_range'][0]} – {st['p10_range'][1]}. Confidence score = ½ stability + ½ min(1, confirmed domains / 3) = {st['conf_score']:.2f} → **{conf_level}**.\n")
    A("\n## 11. What was adopted, changed, or rejected from the memo\n")
    A("- **Adopted in full:** causal factors (§1); four engines with a first-crack chain, reflexivity gain and coverage ratio (§2); the liability clock (§3, first fill); the hard cash-flow test (§4); marginal-rate sovereign engine, clearing model, buyers'-strike detector, failed-rescue counter, policy-exhaustion clock (§5); 3-of-5 confirmation (§6); internals as a timing layer (§7); analogue engine with trajectory matching (§8); network centrality (§9); a monthly hazard model with three separate clocks (§10); evidence tiers; election calendar demoted to a suppression modifier; forecast separated from trade timing; October 2027 demoted to a prior.")
    A("- **Changed:** the 32-indicator composite is *kept*, renamed the structural layer, and reported alongside the de-duplicated vulnerability score rather than replaced — the pre-registered thresholds and amendment log are the audit trail the new engine does not yet have. The hazard model is a Bayesian blend (prior × engine, λ set by confirmation and convergence) rather than a purely statistical survival fit: ten crash episodes cannot support a fitted survival model without a prior, and the memo itself says to treat the current forecast as one.")
    A("- **Rejected / deferred:** a fitted survival regression on episode data (N too small; the analogue engine's empirical hazard is used instead); Dynamic Time Warping over 24-month windows (implemented over four trajectory points — longer windows overfit the 1929/2000 shapes); a full maturity database (the environment cannot reach EDGAR/LCD/Bloomberg, so the clock ships with tagged placeholders).")
    A("- **What the Dec-3 run says (v0.2.1):** the engine curve now peaks in January 2027 -- the AI capital-cycle engine reached 'funding contraction' with Tier-1 forensics (NVDA DSO 63.7, inventory $39.7B; Oracle's $20B raise at 7-8.65%), credit confirmed (HY 377, CCC 1,417) and the equity leg has already delivered an 11.5% correction -- while the prior, conditioned on survival through November, still centres on October 2027. The posterior modal month stays October 2027 because only two of five domains are fully confirmed (credit, equities) and the real economy went the OTHER way (payrolls +165K, ISM 55, GDP 4.3%), which gates the systemic hazard to about three-quarters of its unconfirmed value (the gate, the interval and the specification counts are reported in §0 and §10b, from the run itself). If plumbing or the real economy joins the confirmed set before the Feb 3 refunding, the modal month moves into H1 2027.")
    (HERE / "hazard_report.md").write_text("\n".join(L))

if __name__ == "__main__":
    main()
