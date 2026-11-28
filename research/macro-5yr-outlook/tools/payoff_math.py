#!/usr/bin/env python3
"""$50k -> $1M payoff math through the scenario put model (no new assumptions).
Adds P(>=5x/10x/20x) and quantiles per structure, and a two-tranche sequential plan simulation.
Usage: python3 tools/payoff_math.py  -> writes tools/out/payoff_rows.json and prints tables."""
import importlib.util, random, json
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "tools" / "out"; OUT.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location("pm", REPO / "put_scenario_model_sept2026.py"); pm = importlib.util.module_from_spec(spec); spec.loader.exec_module(pm)
random.seed(7); N = 8000

def eval_full(st, scs, use_exit=True, n=N):
    u = pm.U[st.und]; iv = u.iv[st.em]; S0 = 100.0; K = st.k * 100; T0 = st.em / 12
    cost = pm.bsput(S0, K, T0, pm.RISK_FREE, u.div, iv)
    if st.klo: cost -= pm.bsput(S0, st.klo * 100, T0, pm.RISK_FREE, u.div, iv * 1.06)
    cost = max(cost, 0.03); mults = []
    for _ in range(n):
        r0, acc = random.random(), 0
        for s in scs:
            acc += s.prob
            if r0 <= acc: sc = s; break
        idx = pm.index_path(sc)
        up = pm.name_path(u, idx, sc) if st.und not in ("SPX",) else idx
        if st.und in ("QQQ", "SOXX", "HYG", "DLR"):
            up = [v ** u.beta if v < 1 else v ** (u.beta * 0.8) if v > 1 else v for v in idx]
        pay = None
        if use_exit:
            for t in range(1, st.em + 1):
                S = up[t] * 100
                if S <= (1 - u.exit_trig) * 100:
                    rem = max(T0 - t / 12, 0); v = pm.bsput(S, K, rem, pm.RISK_FREE, u.div, u.crash_iv)
                    if st.klo:
                        v -= pm.bsput(S, st.klo * 100, rem, pm.RISK_FREE, u.div, u.crash_iv * 1.06); v = min(v, (st.k - st.klo) * 100)
                    pay = max(v, 0); break
        if pay is None:
            S = up[st.em] * 100; pay = max(K - S, 0) - (max(st.klo * 100 - S, 0) if st.klo else 0)
        mults.append(pay / cost)
    return cost, mults

scs = pm.scenarios("base"); rows = []
for st in pm.STRATS:
    cost, m = eval_full(st, scs); m.sort(); n = len(m); q = lambda p: m[min(n - 1, int(p * n))]
    rows.append(dict(label=st.label, cost=cost, ev=sum(m) / n, p0=sum(1 for x in m if x < .01) / n, p3=sum(1 for x in m if x >= 3) / n,
                     p5=sum(1 for x in m if x >= 5) / n, p10=sum(1 for x in m if x >= 10) / n, p20=sum(1 for x in m if x >= 20) / n,
                     q90=q(.9), q99=q(.99), mx=m[-1], mults=m))
rows.sort(key=lambda r: -r["p20"])
print(f"{'structure':<36}{'cost%':>7}{'EV':>6}{'P0':>6}{'>=5x':>6}{'>=10x':>7}{'>=20x':>7}{'q90':>6}{'q99':>6}{'max':>6}")
for r in rows: print(f"{r['label']:<36}{r['cost']:>6.2f}%{r['ev']:>6.2f}{r['p0']:>6.0%}{r['p5']:>6.0%}{r['p10']:>7.1%}{r['p20']:>7.1%}{r['q90']:>6.1f}{r['q99']:>6.1f}{r['mx']:>6.0f}")

def plan(t1_label, t2_label, f1=0.5, f2=1.0, stake=50_000, target=1_000_000, trials=20000):
    m1 = next(r for r in rows if r["label"] == t1_label)["mults"]; m2 = next(r for r in rows if r["label"] == t2_label)["mults"]
    hits = 0; ends = []
    for _ in range(trials):
        cap = stake; g1 = random.choice(m1); cap = cap * (1 - f1) + cap * f1 * g1
        g2 = random.choice(m2); cap = cap * (1 - f2) + cap * f2 * g2
        ends.append(cap); hits += cap >= target
    ends.sort()
    return dict(t1=t1_label, t2=t2_label, f1=f1, f2=f2, p_target=hits / trials, median=ends[trials // 2], p_lose_half=sum(1 for e in ends if e < stake / 2) / trials, p_ruin90=sum(1 for e in ends if e < stake * 0.1) / trials)
plans = []
print("\nSequential plans ($50k -> $1M):")
for t1, t2, f1, f2 in [("SPX Mar-27 10% OTM", "SPX Dec-27 10% OTM", 0.5, 1.0), ("SPX Mar-27 10% OTM", "QQQ Dec-27 10% OTM", 0.5, 1.0),
                       ("[B] SOXX Mar-27 p~425 (23% OTM)", "SPX Jun-28 10% OTM", 0.5, 1.0), ("SPX Mar-27 90/75 spread", "SPX Dec-27 10% OTM", 0.5, 1.0),
                       ("[B] NVDA Jun-27 p~105 (53% OTM)", "SPX Jun-28 10% OTM", 0.3, 1.0), ("SPX Dec-27 10% OTM", "SPX Jun-28 10% OTM", 1.0, 1.0)]:
    try: p = plan(t1, t2, f1, f2)
    except StopIteration: continue
    plans.append(p)
    print(f"  T1 {t1:<34} f={f1:.0%}  ->  T2 {t2:<22} f={f2:.0%} | P(>=$1M) {p['p_target']:.1%} | median end ${p['median']:,.0f} | P(<half) {p['p_lose_half']:.0%} | P(<10%) {p['p_ruin90']:.0%}")
json.dump({"rows": [{k: v for k, v in r.items() if k != "mults"} for r in rows], "plans": plans}, open(OUT / "payoff_rows.json", "w"), indent=1)
print("written", OUT / "payoff_rows.json")
