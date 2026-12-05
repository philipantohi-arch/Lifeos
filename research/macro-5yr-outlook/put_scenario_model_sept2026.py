#!/usr/bin/env python3
"""
Scenario-weighted put-strategy model v4 — inputs refreshed 2026-12-03 (S&P 7,408, 10Y 5.07%, 30Y 5.42%, VIX 18.4 after 35.9 on Nov 20, 2Y 4.86%, 3m 4.33%;
NVDA 151 after a 47.5% drawdown, PLTR 184, MU ~720, ORCL ~105-109, HYG ~76.3, QQQ ~669, CRWV ~51; weights 24/19/23/18/11/5 (post-audit); tenors re-based: Mar-27 = 4m, Jun-27 = 7m, Dec-27 = 13m, Jun-28 = 19m, Dec-28 = 24m;
crash-start windows re-based to a December-2026 origin; the '[B]' Burry-replica rows are retired because Burry exited his Nasdaq puts on Nov 20 and is 'almost entirely long').
Prior refresh 2026-10-02 (S&P 7,726, 10Y 5.29%, 30Y 5.645%, VIX 15.52, MOVE 108, 2Y 4.84%, 3m 4.09%).
Prior refresh 2026-09-28 (S&P 7,743, 10Y 5.17-5.23%, 30Y 5.56%, VIX 14.87).
Prior refresh 2026-09-22 (S&P 7,776, 10Y 4.96%, VIX 14.25, 3m bill 4.17%).
SPX 7,786 (record), VIX 14.25, SPX skew at 1-yr lows, r~4.0%.
Verified IVs: ORCL 30d ATM ~70 (IVR 62), CRWV 3m ~81, NVDA ~43 (into Aug-26
earnings), PLTR ~55 (post-crush est), HYG ~10, SPX long-dated ~17.5-19.5 (est
from curve; agent-computed 7m 10%OTM cost 1.12-1.50% of spot cross-checks).

Scenario probabilities: BDCR-26 post-adversarial map, timing refreshed for
Aug-2026 confirmations (private-credit gates CROSSED, first negative payroll,
Fed = hike risk, Iran war-risk premium 7.5-10% of hull, QRA coupon bump
deferred to early 2027). NOT INVESTMENT ADVICE — analytical exercise.
"""

import math, random
from dataclasses import dataclass, field

random.seed(27)
N_PATHS = 12000
RISK_FREE = 0.046   # 2Y 4.90% / 3m ~4.2% blend for 4-22m tenors (was 0.044)
HORIZON = 24

@dataclass
class Und:
    name: str
    div: float
    beta: float
    idio: float
    iv: dict
    floor: float = 1.0
    exit_trig: float = 0.22
    crash_iv: float = 0.40

U = {
 "SPX":  Und("SPX 7408", 0.0110, 1.00, 0.000, {4:.19,7:.20,13:.21,19:.215,24:.22}, crash_iv=.34),
 "QQQ":  Und("QQQ ~669", 0.005,  1.35, 0.010, {4:.25,7:.255,13:.26,19:.265,24:.27}, crash_iv=.42),
 "SOXX": Und("SOXX ~450 (E)", 0.005, 1.80, 0.020, {4:.40,7:.40,13:.40,19:.40,24:.40}, crash_iv=.52),
 "NVDA": Und("NVDA 151", 0.000,  2.00, 0.045, {4:.58,7:.56,13:.54,19:.52,24:.50}, floor=.45, crash_iv=.72),
 "ORCL": Und("ORCL ~107", 0.013,  1.70, 0.050, {4:.72,7:.70,13:.66,19:.64,24:.62}, floor=.45, crash_iv=.85),
 "PLTR": Und("PLTR 184", 0.000,  2.20, 0.060, {4:.62,7:.62,13:.62,19:.62,24:.62}, floor=.35, crash_iv=.90),
 "CRWV": Und("CRWV ~51", 0.000,  2.50, 0.090, {4:.95,7:.95,13:.95,19:.95,24:.95}, floor=.10, crash_iv=1.20),
 "HYG":  Und("HYG 76.3", 0.058,  0.35, 0.004, {4:.10,7:.105,13:.11,19:.115,24:.12}, exit_trig=.08, crash_iv=.22),
 "VRT":  Und("VRT ~230 (E)",  0.001,  1.90, 0.050, {7:.60,13:.58,19:.56,24:.54}, floor=.45, crash_iv=.75),
 "DLR":  Und("DLR ~175 (E)",  0.036,  0.90, 0.020, {7:.27,13:.27,19:.28,24:.28}, exit_trig=.18, crash_iv=.40),
}

@dataclass
class Sc:
    name: str; prob: float; drift: float; vol: float
    cp: float; cstart: tuple; cdepth: tuple; clen: tuple
    meltup: float; recov: float; corr: tuple = None

def scenarios(mode="base"):
    if mode == "base":       # post-adversarial map, Aug-2026 timing refresh
        p = dict(mu=.24, rp=.19, ab=.23, sw=.18, es=.11, fr=.05)   # Dec 3, post-audit (draft .25/.17/.24/.18/.11/.05; Oct 2: .26/.20/.18/.19/.12/.05)
    elif mode == "bear":     # pre-adversarial synthesis weights
        p = dict(mu=.30, rp=.22, ab=.17, sw=.15, es=.13, fr=.03)
    elif mode == "benign":   # market-implied-ish: crash mass halved
        p = dict(mu=.45, rp=.12, ab=.10, sw=.06, es=.25, fr=.02)
    return [
        Sc("Muddle",     p['mu'], .004, .035, 0.0, (0,0), (0,0), (0,0), 0, .008, corr=(.65,.12,.30)),
        Sc("Repression", p['rp'], .002, .040, 1.0, (3,11), (.20,.28), (4,7), .002, .012),   # windows re-based Dec 3 (origin Dec 2026; were 5-13 / 5-14 / 2-14 / 15-24 from Oct 2)
        Sc("AI Bust",    p['ab'], .000, .045, 1.0, (3,12), (.35,.45), (5,9), .008, .010),
        Sc("SecondWave", p['sw'], .000, .045, 1.0, (1,12), (.30,.40), (2,4), .006, .004),
        Sc("Escape",     p['es'], .009, .030, 0.0, (0,0), (0,0), (0,0), 0, 0, corr=(.5,.10,.15)),
        Sc("Fracture",   p['fr'], -.001, .050, 1.0, (13,24), (.40,.55), (2,5), 0, .002),
    ]

def index_path(sc):
    path = [1.0]; lvl = 1.0
    crash = random.random() < sc.cp
    cs = random.uniform(*sc.cstart) if crash else 1e9
    cd = random.uniform(*sc.cdepth) if crash else 0
    cl = random.uniform(*sc.clen) if crash else 1
    corr, cos, cod, col = False, 1e9, 0, 3.0
    if sc.corr and random.random() < sc.corr[0]:
        corr, cos, cod = True, random.uniform(2,18), random.uniform(sc.corr[1], sc.corr[2])
    for t in range(1, HORIZON+1):
        z = random.gauss(0, sc.vol)
        if crash and cs <= t < cs+cl:
            lvl *= (1-cd)**(1/cl) * math.exp(random.gauss(0, sc.vol*1.8))
        elif crash and t >= cs+cl:
            lvl *= math.exp(sc.recov + random.gauss(0, sc.vol*1.2))
        elif corr and cos <= t < cos+col:
            lvl *= (1-cod)**(1/col) * math.exp(random.gauss(0, sc.vol*1.5))
        elif corr and cos+col <= t < cos+col+6:
            lvl *= math.exp(.012 + z)
        else:
            lvl *= math.exp(sc.drift + (sc.meltup if crash and t < cs else 0) + z)
        path.append(lvl)
    return path

def name_path(u, idx, sc):
    out = [1.0]
    for t in range(1, len(idx)):
        r = math.log(idx[t]/idx[t-1])
        amp = u.beta if r < 0 else max(1.0, u.beta*0.8)
        out.append(out[-1]*math.exp(r*amp + random.gauss(0, u.idio)))
    if sc.name in ("AI Bust","Fracture") and u.floor < 1.0:
        tt = min(range(len(idx)), key=lambda t: idx[t])
        if idx[tt] < 0.75:
            target = u.floor * random.uniform(0.8, 1.3)
            sc_f = min(1.0, target / max(out[tt], 1e-9))
            out = [o*(sc_f**(t/max(tt,1)) if t <= tt else sc_f) for t,o in enumerate(out)]
    return out

def phi(x): return .5*(1+math.erf(x/math.sqrt(2)))
def bsput(S,K,T,r,q,iv):
    if T <= 0: return max(K-S,0)
    d1 = (math.log(S/K)+(r-q+.5*iv*iv)*T)/(iv*math.sqrt(T))
    return K*math.exp(-r*T)*phi(-(d1-iv*math.sqrt(T))) - S*math.exp(-q*T)*phi(-d1)

@dataclass
class St:
    label: str; und: str; em: int; k: float; klo: float = None; burry: bool = False

def eval_st(st, scs, n=N_PATHS, use_exit=True):
    u = U[st.und]; iv = u.iv[st.em]; S0 = 100.0; K = st.k*100; T0 = st.em/12
    cost = bsput(S0,K,T0,RISK_FREE,u.div,iv)
    if st.klo: cost -= bsput(S0,st.klo*100,T0,RISK_FREE,u.div,iv*1.06)
    if cost <= 0.03: cost = max(cost, 0.03)
    pays, scpay = [], {s.name: [] for s in scs}
    for _ in range(n):
        r0, acc = random.random(), 0
        for s in scs:
            acc += s.prob
            if r0 <= acc: sc = s; break
        idx = index_path(sc)
        up = name_path(u, idx, sc) if st.und not in ("SPX",) else idx
        if st.und in ("QQQ","SOXX","HYG","DLR") :
            up = [v**u.beta if v < 1 else v**(u.beta*0.8) if v>1 else v for v in idx]
        pay = None
        if use_exit:
            for t in range(1, st.em+1):
                S = up[t]*100
                if S <= (1-u.exit_trig)*100:
                    rem = max(T0 - t/12, 0)
                    v = bsput(S,K,rem,RISK_FREE,u.div,u.crash_iv)
                    if st.klo:
                        v -= bsput(S,st.klo*100,rem,RISK_FREE,u.div,u.crash_iv*1.06)
                        v = min(v,(st.k-st.klo)*100)
                    pay = max(v,0); break
        if pay is None:
            S = up[st.em]*100
            pay = max(K-S,0) - (max(st.klo*100-S,0) if st.klo else 0)
        pays.append(pay); scpay[sc.name].append(pay)
    ev = sum(pays)/len(pays)
    return dict(label=st.label, burry=st.burry, cost=cost, ev=ev/cost,
                pz=sum(1 for p in pays if p < .01*cost)/len(pays),
                p3=sum(1 for p in pays if p >= 3*cost)/len(pays),
                p10=sum(1 for p in pays if p >= 10*cost)/len(pays),
                cond={k:(sum(v)/len(v)/cost if v else 0) for k,v in scpay.items()})

STRATS = [
    # ---- Mar-27 (4m): the near sleeve ----
    St("SPX Mar-27 10% OTM",               "SPX", 4, .90),
    St("SPX Mar-27 90/75 spread",          "SPX", 4, .90, .75),
    St("QQQ Mar-27 10% OTM",               "QQQ", 4, .90),
    St("NVDA Mar-27 30% OTM (p~105)",      "NVDA", 4, .70),
    # ---- Jun-27 (7m) ----
    St("SPX Jun-27 10% OTM",               "SPX", 7, .90),
    St("SPX Jun-27 90/75 spread",          "SPX", 7, .90, .75),
    St("QQQ Jun-27 10% OTM",               "QQQ", 7, .90),
    St("SOXX Jun-27 85/60 spread",         "SOXX", 7, .85, .60),
    St("NVDA Jun-27 30% OTM (p~105)",      "NVDA", 7, .70),
    St("ORCL Jun-27 85/60 spread",         "ORCL", 7, .85, .60),
    # ---- Dec-27 (13m): the map-aligned tenor ----
    St("SPX Dec-27 10% OTM",               "SPX", 13, .90),
    St("SPX Dec-27 90/70 spread",          "SPX", 13, .90, .70),
    St("QQQ Dec-27 10% OTM",               "QQQ", 13, .90),
    St("QQQ Dec-27 90/65 spread",          "QQQ", 13, .90, .65),
    St("SOXX Dec-27 85/55 spread",         "SOXX", 13, .85, .55),
    St("NVDA Dec-27 80/45 spread",         "NVDA", 13, .80, .45),
    St("ORCL Dec-27 15% OTM",              "ORCL", 13, .85),
    St("ORCL Dec-27 85/55 spread",         "ORCL", 13, .85, .55),
    St("PLTR Dec-27 25% OTM",              "PLTR", 13, .75),
    St("CRWV Dec-27 70/25 spread",         "CRWV", 13, .70, .25),
    St("VRT Dec-27 85/50 spread",          "VRT", 13, .85, .50),
    St("DLR Dec-27 12% OTM",               "DLR", 13, .88),
    St("HYG Dec-27 5% OTM",                "HYG", 13, .95),
    St("HYG Dec-27 95/87 spread",          "HYG", 13, .95, .87),
    # ---- Jun-28 (19m) ----
    St("SPX Jun-28 10% OTM",               "SPX", 19, .90),
    St("QQQ Jun-28 90/65 spread",          "QQQ", 19, .90, .65),
    St("SOXX Jun-28 85/55 spread",         "SOXX", 19, .85, .55),
    St("ORCL Jun-28 85/55 spread",         "ORCL", 19, .85, .55),
    St("HYG Jun-28 95/85 spread",          "HYG", 19, .95, .85),
    # ---- Dec-28 (24m): max tenor ----
    St("SPX Dec-28 10% OTM",               "SPX", 24, .90),
    St("QQQ Dec-28 90/65 spread",          "QQQ", 24, .90, .65),
]

def run(mode="base", use_exit=True, tag=""):
    scs = scenarios(mode)
    print(f"\n### {tag or mode}  (exit rule: {'on' if use_exit else 'off'})")
    print(f"{'strategy':<36}{'cost%':>7}{'EVx':>6}{'P0':>5}{'>=3x':>6}{'>=10x':>7}  Mu/Rp/AB/SW/Es/Fr")
    rows = [eval_st(s, scs, use_exit=use_exit) for s in STRATS]
    for r in sorted(rows, key=lambda x: -x['ev']):
        c = r['cond']
        cs = "/".join(f"{c[k]:.1f}" for k in ("Muddle","Repression","AI Bust","SecondWave","Escape","Fracture"))
        mark = "*" if r['burry'] else " "
        print(f"{mark}{r['label']:<35}{r['cost']:>6.2f}%{r['ev']:>6.2f}{r['pz']:>5.0%}{r['p3']:>6.0%}{r['p10']:>7.0%}  {cs}")

if __name__ == "__main__":
    run("base", True, "DEC-3: weights per scenarios(), exit rule on")
    run("base", False, "DEC-3: hold-to-expiry")
