#!/usr/bin/env python3
"""Generate the artifact's Crash-Timing Engine panel from hazard_curve.json (numbers) + fixed prose.
Usage: python3 tools/gen_engine_section.py [out_path]   (default: tools/out/engine_section.html)
Kept in the repo so a scratchpad wipe cannot lose it."""
import json, html, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "tools" / "out" / "engine_section.html"
hz = json.loads((REPO / "hazard_curve.json").read_text())
D = hz["dashboard"]; C = hz["curves"]; S = lambda c, k="s_post": C[c]["summary"][k]
conf = hz["confirmation"]; st = hz["stability"]; dt = hz["decision_tree"]; bt = hz["backtest"]; net = hz["network"]
E = {e["key"]: e for e in hz["engines"]}
def bk(c): return " / ".join(f"{100*v:.0f}%" for v in S(c)["buckets"].values())
def esc(x): return html.escape(str(x), quote=False)
n_eng = len(hz["engines"]); asof = hz.get("as_of", "")

sysc = C["systemic"]; months = sysc["months"]; post = sysc["pdf_post"]
surv = 1.0; prior = []
for h in sysc["prior"]: prior.append(surv * h); surv *= (1 - h)
W, Hh, L, B, T = 960, 260, 44, 40, 16; n = len(months); bw = (W - L - 10) / n; ymax = max(max(post), max(prior)) * 1.15
def y(v): return T + (Hh - T - B) * (1 - v / ymax)
parts = [f'<svg viewBox="0 0 {W} {Hh}" width="100%" style="max-width:{W}px;font-family:inherit;" role="img" aria-label="Monthly systemic crash hazard, posterior bars and prior line">']
for g in (0.02, 0.04, 0.06):
    if g < ymax: parts.append(f'<line x1="{L}" x2="{W-10}" y1="{y(g):.1f}" y2="{y(g):.1f}" stroke="currentColor" stroke-opacity=".15"/><text x="{L-6}" y="{y(g)+4:.1f}" font-size="11" text-anchor="end" fill="currentColor" fill-opacity=".7">{g*100:.0f}%</text>')
pk = post.index(max(post))
for i, v in enumerate(post):
    x = L + i * bw
    parts.append(f'<rect x="{x+1:.1f}" y="{y(v):.1f}" width="{bw-2:.1f}" height="{y(0)-y(v):.1f}" style="fill:var(--critical);" fill-opacity="{0.95 if i==pk else 0.55}"><title>{months[i]}: {100*v:.1f}% posterior</title></rect>')
pts = " ".join(f"{L+i*bw+bw/2:.1f},{y(v):.1f}" for i, v in enumerate(prior))
parts.append(f'<polyline points="{pts}" fill="none" stroke="currentColor" stroke-width="1.5" stroke-dasharray="4 3" stroke-opacity=".8"/>')
for i in range(0, n, 3): parts.append(f'<text x="{L+i*bw+bw/2:.1f}" y="{Hh-B+16}" font-size="11" text-anchor="middle" fill="currentColor" fill-opacity=".75">{months[i]}</text>')
parts.append(f'<text x="{W-10}" y="{T-2}" font-size="11" text-anchor="end" fill="currentColor" fill-opacity=".75">bars = posterior start probability · dashed = judgment prior</text></svg>')
svg = "".join(parts)

eng_rows = "".join(f'<tr><td><b>{e["key"]} · {esc(e["name"])}</b></td><td class="num">Stage {e["stage"]}: {esc(e["stage_name"])}</td><td class="num">{e["reflexivity"]:.2f}</td><td class="num">{e["coverage"]:.2f}</td><td class="num">{e["tier1"]} / {e["tier2"]}</td><td class="num">{esc(e["clock"])}</td></tr>' for e in hz["engines"])
tree_rows = "".join(f'<tr><td>{i+1}. {esc(nd["node"])}</td><td class="num">{esc(nd["variable"])}</td><td class="num">{esc(nd["reading"])}</td><td><span class="chip {"c3" if nd["passes"] else "c0"}">{"YES" if nd["passes"] else "no"}</span></td></tr>' for i, nd in enumerate(dt["nodes"]))
loop_rows = "".join(f'<tr><td>{esc(l["loop"])}</td><td class="num"><b>{l["gain"]:.2f}</b></td><td class="num">{esc(l["note"])}</td></tr>' for l in hz["loops"])
gap_rows = "".join(f'<tr><td>{esc(k)}</td><td class="num">{g["required"]:,.0f}</td><td class="num">{g["debt_capacity"]:,.0f}</td><td class="num">{g["gap"]:,.0f}</td><td class="num"><b>{g["coverage"]:.2f}</b></td></tr>' for k, g in hz["funding_gap"].items())
an_rows = "".join(f'<tr><td>{r["date"][:7]}</td><td class="num">{r["cape"]}</td><td class="num">{r["t10"] if r["t10"] is not None else "&gt;36"}</td><td class="num">{r["t20"] if r["t20"] is not None else "&gt;36"}</td><td class="num">{r["t25"] if r["t25"] is not None else "&gt;36"}</td></tr>' for r in hz["analogue"]["matches"][:10])
def btrow(name, row):
    a = row["all"]; pre = row.get("pre-1960"); post_ = row.get("post-1960")
    f = lambda d, k: f"{100*d[k]:.0f}%" if d else "–"
    return f'<tr><td>{esc(name)}</td><td class="num">{row["n"]}</td><td class="num">{f(a,"10%/12m")}</td><td class="num">{f(a,"20%/24m")}</td><td class="num"><b>{f(a,"25%/36m")}</b></td><td class="num">{pre["n"] if pre else 0}: {f(pre,"25%/36m")}</td><td class="num">{post_["n"] if post_ else 0}: {f(post_,"25%/36m")}</td></tr>'
bt_rows = "".join(btrow(k, v) for k, v in bt["table"].items()) if bt.get("ok") else ""
sov = hz["sovereign"]
chart_only = ", ".join(r["date"][:7] for r in (hz.get("analogue_chart_only") or {}).get("matches", [])[:8])

sec = f'''<!-- ================= CRASH-TIMING ENGINE (RED-TEAM RESPONSE) ================= -->
<section id="timing-engine" style="margin-top:36px;">
  <p class="eyebrow">Crash-Timing Engine v0.2 · response to two memos · re-run {esc(asof)}</p>
  <h2>From "how dangerous" to "what breaks, when": the date is an output, and the current run puts it at {S("systemic")["modal_label"]}</h2>
  <p class="lede">Two memos arrived on September 28: a red-team critique of BDCR-26's timing logic, and a Dalio-methodology note ("BDCR 2.0") on turning the framework into a causal, historically tested, simulation-driven system. Both were accepted. The 32-indicator composite is <em>kept</em> as the structural layer (its pre-registered thresholds are the audit trail), and the engine sits on top: nine de-duplicated causal factors; an explicitly encoded Dalio decision tree; {n_eng} independent crash engines (sovereign, AI capital cycle, private credit, consumer, market plumbing) each with a first-crack chain, a reflexivity gain and a refinancing coverage ratio; a liability maturity clock; a hard AI cash-flow test with eight stresses; a marginal-rate sovereign engine with a Treasury-demand clearing model, buyers'-strike detector, failed-rescue counter and policy-exhaustion clock; three reflexivity loops with measured gains; a 3-of-5 cross-market confirmation rule; a market-internals layer; a mechanism-matched historical analogue engine on the 1881–2023 record; a backtest of pre-specified rules in and out of sample; network centrality; and a monthly hazard model with three separate clocks whose confidence is defined as stability across {st["n_specs"]} model specifications. The election calendar is a <em>deferral</em> modifier on observed hazard, never a timing input. Every input carries an evidence tier; narrative inputs cannot move the curve alone.</p>

  <div class="tiles">
    <div class="tile"><div class="t-label">Systemic vulnerability (de-duplicated)</div><div class="t-value">{D["Systemic vulnerability (structural, de-duplicated)"]:.0f}</div><div class="t-note">9 latent factors; additive composite {D["BDCR-26 additive composite (for reference)"]:.1f} for reference</div></div>
    <div class="tile"><div class="t-label">Transmission stress</div><div class="t-value">{D["Transmission stress"]:.0f}</div><div class="t-note">Confirmation, chain stage reached, reflexivity</div></div>
    <div class="tile"><div class="t-label">Policy capacity remaining</div><div class="t-value">{D["Policy capacity remaining"]:.0f}</div><div class="t-note">Fed rate room, QE, buybacks, fiscal, foreign demand, politics</div></div>
    <div class="tile"><div class="t-label">Reflexivity</div><div class="t-value">{D["Reflexivity"]:.0f}</div><div class="t-note">Mean one-year loop gain: sovereign {hz["loops"][0]["gain"]:.2f}, credit {hz["loops"][1]["gain"]:.2f}, collateral {hz["loops"][2]["gain"]:.2f}</div></div>
    <div class="tile"><div class="t-label">Liquidity stress</div><div class="t-value">{D["Liquidity stress"]:.0f}</div><div class="t-note">Bond vol, stock-bond correlation, plumbing</div></div>
    <div class="tile"><div class="t-label">Credit deterioration</div><div class="t-value">{D["Credit deterioration"]:.0f}</div><div class="t-note">Spread band plus the credit confirmation domain</div></div>
    <div class="tile"><div class="t-label">Market internals</div><div class="t-value">{D["Market internals"]:.0f}</div><div class="t-note">Breadth, leadership, volatility, positioning</div></div>
    <div class="tile"><div class="t-label">Catalyst proximity</div><div class="t-value">{D["Catalyst proximity"]:.0f}</div><div class="t-note">Weighted nearness of the engines' dated clocks</div></div>
  </div>

  <h3>Monthly crash hazard — systemic clock (≥25% with financial transmission)</h3>
  <p class="kicker">Bars: posterior probability the crash <em>starts</em> in each month (prior blended with the engine at λ = {hz["lambda_engine"]:.2f}, election windows applied as deferral). Dashed line: the judgment prior. Engine-only modal month {S("systemic","s_engine")["modal_label"]}; prior {S("systemic","s_prior")["modal_label"]}; posterior <b>{S("systemic")["modal_label"]}</b>.</p>
  <div class="scroll" style="padding:8px 0;">
  {svg}
  </div>
  <div class="scroll">
    <table class="sp">
      <thead><tr><th>Clock</th><th>Modal month</th><th>80% interval</th><th>36-month cumulative</th><th>Next 3m / 3–6m / 6–12m / 12–18m / 18–24m / 24–36m</th></tr></thead>
      <tbody>
        <tr><td><b>Correction</b> (≥10%)</td><td class="num">{S("correction")["modal_label"]}</td><td class="num">{S("correction")["p10"]} – {S("correction")["p90"]}</td><td class="num">{100*S("correction")["total"]:.0f}%</td><td class="num">{bk("correction")}</td></tr>
        <tr><td><b>Date B — Bear market</b> (≥20%)</td><td class="num">{S("bear")["modal_label"]}</td><td class="num">{S("bear")["p10"]} – {S("bear")["p90"]}</td><td class="num">{100*S("bear")["total"]:.0f}%</td><td class="num">{bk("bear")}</td></tr>
        <tr><td><b>Date C — Systemic crash</b> (≥25% + transmission)</td><td class="num"><b>{S("systemic")["modal_label"]}</b></td><td class="num"><b>{S("systemic")["p10"]} – {S("systemic")["p90"]}</b></td><td class="num">{100*S("systemic")["total"]:.0f}%</td><td class="num">{bk("systemic")}</td></tr>
      </tbody>
    </table>
  </div>
  <div class="callout">
    <p><b>Confidence: {hz["confidence"]}</b> (score {st["conf_score"]:.2f} = ½ specification stability + ½ confirmation). Stability: <b>{100*st["share_within_2m"]:.0f}%</b> of {st["n_specs"]} specifications keep the modal month within two months; modal distribution {esc(st["modal_distribution"])}. Cross-market confirmation: <b>{conf["full"]} of 5</b> fully confirmed, so the systemic hazard is gated to {100*conf["gate"]:.0f}% of its unconfirmed value. Independent clocks converging on H2-2027/H1-2028: {hz["converging"]} of {n_eng}. First-crack candidate: <b>{esc(net["closest_to_failure"])}</b>. Most central node: <b>{esc(net["most_central"])}</b>. Highest centrality × fragility: <b>{esc(net["highest_systemic"])}</b>. Primary transmission: <b>engine A, sovereign</b> (stage {E["A"]["stage"]}: {esc(E["A"]["stage_name"])}). Key clock: ~${sov["reprice_T"]:.1f}T of Treasury debt repricing over 12 months, and the Q1–Q2 2027 AI funding need.</p>
  </div>

  <h3>Dalio decision tree — encoded conditions, current pass/fail</h3>
  <div class="scroll"><table class="sp"><thead><tr><th>Node</th><th>Condition (specified before looking)</th><th>Reading</th><th>Passes</th></tr></thead><tbody>{tree_rows}</tbody></table></div>
  <p class="footnote">Tree stage <b>{dt["stage"]} of {dt["of"]}</b>; next node: <b>{esc(dt["next_node"])}</b>.</p>

  <h3>Five crash engines and three reflexivity loops</h3>
  <div class="scroll"><table class="sp"><thead><tr><th>Engine</th><th>Chain stage reached on Tier-1/2 evidence</th><th>Reflexivity</th><th>Refi coverage</th><th>T1 / T2 items</th><th>Clock</th></tr></thead><tbody>{eng_rows}</tbody></table></div>
  <div class="scroll"><table class="sp"><thead><tr><th>Loop</th><th>One-year gain</th><th>Note</th></tr></thead><tbody>{loop_rows}</tbody></table></div>
  <p class="footnote">Gain scale: above 1 explosive, 0.3 to 1 self-reinforcing, below 0.3 damped. The hazard curve is the union of the five engines; the AI engine is not a prerequisite.</p>

  <h3>AI funding-gap test, next 12 months ($B)</h3>
  <div class="scroll"><table class="sp"><thead><tr><th>Case</th><th>Required</th><th>Debt capacity</th><th>Gap</th><th>Coverage</th></tr></thead><tbody>{gap_rows}</tbody></table></div>
  <p class="footnote">Equity available ~$120B in every case. Sovereign engine: ~${sov["reprice_T"]:.1f}T reprices in 12 months, about ${1000*sov["interest_step_T"]:.0f}B a year of added interest; marginal r − g +{100*sov["r_minus_g_marginal"]:.1f}pp; residual private absorption ~${sov["residual_T"]:.2f}T (+{100*sov["required_yield_premium_pp"]:.0f}bp). Buyers'-strike detector: {esc(hz["buyers_strike"]["verdict"]).upper()}. Failed-rescue counter: half-lives {hz["failed_rescue"]["half_lives"]} sessions. Policy-exhaustion clock: {hz["policy_capacity"]:.0f} of 100 remaining.</p>

  <h3>Backtest of pre-specified mechanism rules, 1881–2023</h3>
  <p class="kicker"><b>R1</b> no-cushion valuation (CAPE ≥ 25 and E/P − 10Y ≤ +0.5pp); <b>R2</b> rate shock into richness (CAPE ≥ 25 and 10Y up ≥ 0.75pp in 12 months); <b>R3</b> top formation (R1, 12-month return ≥ 10%, realized vol rising). Nothing fitted; in/out-of-sample split at 1960.</p>
  <div class="scroll"><table class="sp"><thead><tr><th>State</th><th>n months</th><th>P(−10% in 12m)</th><th>P(−20% in 24m)</th><th>P(−25% in 36m)</th><th>pre-1960 n: −25%/36m</th><th>post-1960 n: −25%/36m</th></tr></thead><tbody>{bt_rows}</tbody></table></div>
  <p class="footnote">Episodes in today's joint state: {esc(bt.get("episodes"))}.</p>

  <h3>Mechanism-matched historical analogues</h3>
  <div class="scroll"><table class="sp"><thead><tr><th>Match</th><th>CAPE</th><th>Months to −10%</th><th>to −20%</th><th>to −25%</th></tr></thead><tbody>{an_rows}</tbody></table></div>
  <p class="footnote">Candidates restricted to the {hz["analogue"].get("n_mech")} months satisfying R1 or R2; chart-only matching would have returned {esc(chart_only)}. Full tables in <code>hazard_report.md</code>; module <code>bdcr27_timing_engine.py</code>. Not investment advice.</p>
</section>

'''
OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_text(sec)
print("engine section", len(sec), "chars; modal", S("systemic")["modal_label"], hz["confidence"], "->", OUT)
