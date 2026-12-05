#!/usr/bin/env python3
"""Build the BDCR-26 detailed report PDF from the live model files plus a dated content file.

    python3 tools/build_report.py tools/content/report_2026-11-28.html

Programmatic parts (always current): cover meta, composite/regime, pillar table, all indicators, engine section
(from hazard_curve.json), put-model tables (from the results file named in the content file's meta), ledger table.
Narrative parts come from the content file: an HTML document with <section data-block="NAME"> elements; the
<meta> tags carry report_date, pdf_name, header, put_results, sweeps. Blocks used (all optional):
  cover_sub, exec_kpi_note, exec, probs_note, crash, model_note, weekly, game_theory, election,
  prob_history_rows, prob_reasoning, scenarios, put_h2, put_intro, put_rules, scorecard_rows, ladder_rows,
  method, honesty, gaps, limits
"""
import importlib.util, html, json, re, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(REPO / "tools"))
from report_common import CSS, render_pdf
def esc(s): return html.escape(str(s), quote=False)

content_path = Path(sys.argv[1]) if len(sys.argv) > 1 else sorted((REPO / "tools" / "content").glob("report_*.html"))[-1]
raw = content_path.read_text()
META = dict(re.findall(r'<meta name="([^"]+)" content="([^"]*)"', raw))
BLOCKS = {m.group(1): m.group(2).strip() for m in re.finditer(r'<section data-block="([^"]+)">(.*?)</section>', raw, re.S)}
B = lambda k, default="": BLOCKS.get(k, default)
DATE = META.get("report_date", "2026-11-28"); DATE_LONG = META.get("report_date_long", DATE)
PDF = REPO / META.get("pdf_name", f"BDCR-26_Detailed_Report_{DATE}.pdf")

# ---- live model
spec = importlib.util.spec_from_file_location("bdcr26", REPO / "bdcr26.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
comp = m.composite_score(); regime, playbook = m.classify(comp)
pillars = {}
for i in m.INDICATORS: pillars.setdefault(i.pillar, []).append(i)
pillar_rows = "".join(f"<tr><td>{esc(p)}</td><td class='c'>{sum(i.contribution for i in L)}</td><td class='c'>{sum(i.weight*3 for i in L)}</td><td class='c'>{100*sum(i.contribution for i in L)/sum(i.weight*3 for i in L):.0f}%</td></tr>" for p, L in pillars.items())
def first_note(v, n=2):
    parts = [x.strip() for x in v.split(" | ")]
    return " | ".join(parts[:n])
IND_TABLE = ""
for p, L in pillars.items():
    IND_TABLE += f"<tr><td colspan='4' style='background:#f3efe4;font-weight:bold'>{esc(p)}</td></tr>"
    for i in L:
        IND_TABLE += f"<tr><td><b>{esc(i.name)}</b><br><span class='small'>{esc(i.thresholds)}</span></td><td class='small'>{esc(first_note(i.value))}</td><td class='c'>{i.weight}</td><td class='c'><span class='chip s{i.score}'>{i.score}</span></td></tr>"
n3 = sum(1 for i in m.INDICATORS if i.score == 3); n2 = sum(1 for i in m.INDICATORS if i.score == 2)

# ---- engine
HZ = json.loads((REPO / "hazard_curve.json").read_text())
S = lambda c, k="s_post": HZ["curves"][c]["summary"][k]
bk = lambda c: " / ".join(f"{100*v:.0f}%" for v in S(c)["buckets"].values())
dash_rows = "".join(f"<tr><td>{esc(k)}</td><td class='c'><b>{v:.0f}</b></td></tr>" for k, v in HZ["dashboard"].items())
eng_rows = "".join(f"<tr><td><b>{e['key']} · {esc(e['name'])}</b></td><td class='c'>{e['stage']}: {esc(e.get('stage_name',''))}</td><td class='c'>{e['reflexivity']:.2f}</td><td class='c'>{e['coverage']:.2f}</td><td class='c'>{e['tier1']} / {e['tier2']}</td><td>{esc(e['clock'])}</td></tr>" for e in HZ["engines"])
tree_rows = "".join(f"<tr><td>{i+1}. {esc(nd['node'])}</td><td>{esc(nd['variable'])}</td><td>{esc(nd['reading'])}</td><td class='c'>T{nd['tier']}</td><td class='c'><b>{'YES' if nd['passes'] else 'no'}</b></td></tr>" for i, nd in enumerate(HZ["decision_tree"]["nodes"]))
loop_rows = "".join(f"<tr><td>{esc(l['loop'])}</td><td class='c'><b>{l['gain']:.2f}</b></td><td>{esc(l['note'])}</td></tr>" for l in HZ["loops"])
gap_rows = "".join(f"<tr><td>{esc(k)}</td><td class='c'>{g['required']:,.0f}</td><td class='c'>{g['equity']:,.0f}</td><td class='c'>{g['debt_capacity']:,.0f}</td><td class='c'>{g['gap']:,.0f}</td><td class='c'><b>{g['coverage']:.2f}</b></td></tr>" for k, g in HZ["funding_gap"].items())
an_rows = "".join(f"<tr><td>{r['date'][:7]}</td><td class='c'>{r['cape']}</td><td class='c'>{r['t10'] if r['t10'] is not None else '&gt;36'}</td><td class='c'>{r['t20'] if r['t20'] is not None else '&gt;36'}</td><td class='c'>{r['t25'] if r['t25'] is not None else '&gt;36'}</td></tr>" for r in HZ["analogue"]["matches"][:12])
_bt = HZ.get("backtest", {})
def btrow(name, row):
    a = row["all"]; pre = row.get("pre-1960"); post = row.get("post-1960"); f = lambda d, k: f"{100*d[k]:.0f}%" if d else "–"
    return f"<tr><td>{esc(name)}</td><td class='c'>{row['n']}</td><td class='c'>{f(a,'10%/12m')}</td><td class='c'>{f(a,'20%/24m')}</td><td class='c'><b>{f(a,'25%/36m')}</b></td><td class='c'>{pre['n'] if pre else 0}: {f(pre,'25%/36m')}</td><td class='c'>{post['n'] if post else 0}: {f(post,'25%/36m')}</td></tr>"
bt_rows = "".join(btrow(k, v) for k, v in _bt["table"].items()) if _bt.get("ok") else ""
sysc = HZ["curves"]["systemic"]; months = sysc["months"]
haz_rows = "".join(f"<tr><td>{months[t]}</td><td class='c'>{100*HZ['curves']['correction']['posterior'][t]:.1f}</td><td class='c'>{100*HZ['curves']['bear']['posterior'][t]:.1f}</td><td class='c'>{100*sysc['prior'][t]:.1f}</td><td class='c'>{100*sysc['engine'][t]:.1f}</td><td class='c'><b>{100*sysc['posterior'][t]:.1f}</b></td><td class='c'>{100*sysc['pdf_post'][t]:.1f}</td></tr>" for t in range(len(months)))
sov = HZ["sovereign"]; conf = HZ["confirmation"]; st = HZ["stability"]

# ---- put model results
put_rows_exit = put_rows_hold = ""
pr = META.get("put_results")
if pr and (REPO / pr).exists():
    txt = (REPO / pr).read_text(); blocks = txt.split("### ")
    def parse(block):
        rows = []
        for line in block.splitlines()[2:]:
            if not line.strip() or line.startswith("strategy"): continue
            mark = "*" if line.startswith("*") else " "; line = line[1:]
            mm = re.match(r"(.{35})\s*([\d.]+)%\s*([\d.]+)\s*(\d+)%\s*(\d+)%\s*(\d+)%\s+(\S+)", line)
            if mm: rows.append((mark,) + mm.groups())
        return rows
    def put_table(rows):
        out = ""
        for mark, lab, cost, ev, p0, p3, p10, cond in rows:
            sty = " style='background:#f7f1e3'" if mark == "*" else ""
            out += f"<tr{sty}><td>{esc(lab.strip())}</td><td class='c'>{cost}%</td><td class='c'><b>{ev}x</b></td><td class='c'>{p0}%</td><td class='c'>{p3}%</td><td class='c'>{p10}%</td><td class='small'>{esc(cond)}</td></tr>"
        return out
    if len(blocks) >= 3: put_rows_exit, put_rows_hold = put_table(parse(blocks[1])), put_table(parse(blocks[2]))

# ---- ledger
lspec = importlib.util.spec_from_file_location("ll", REPO / "liability_ledger.py"); ll = importlib.util.module_from_spec(lspec); lspec.loader.exec_module(ll)
led_rows = "".join(f"<tr><td><b>{esc(l.entity)}</b></td><td class='c'><b>{l.hertz_score}</b></td><td>{esc(l.due)}</td><td>{esc(l.missed)}</td><td>{esc(l.forbearance)} → <b>{esc(l.expiry)}</b></td><td>{esc(l.consequence)}</td><td>{esc(l.next_check)}</td></tr>" for l in sorted(ll.LEDGER, key=lambda x: -x.hertz_score))

def probbar(ws):
    cols = ["#5b7db1", "#8a6d1f", "#9b1c1c", "#d9a441", "#2f7d4f", "#444"]
    return "<div class='pb'>" + "".join(f"<div style='width:{w}%;background:{c}'>{w if w >= 6 else ''}{'%' if w >= 6 else ''}</div>" for w, c in zip(ws, cols)) + "</div><p class='small'>Muddle · Repression · AI Bust · Second Wave · Escape · Fracture</p>"
PROBS = [int(x) for x in META.get("probs", "26,20,18,19,12,5").split(",")]

DOC = f"""<!doctype html><html><head><meta charset="utf-8"><title>BDCR-26 Detailed Report</title><style>{CSS}</style></head><body>
<div class="cover"><div>
  <p class="eyebrow">BDCR-26 · US Big Debt Cycle Regime Algorithm</p>
  <h1>The Debt Cycle Meets the AI Bubble</h1>
  <p class="sub">A five-year projection for the US economy and markets, the game theory of who keeps it going, and a dated crash forecast. {B('cover_sub')}</p>
</div><div class="meta">
  REPORT DATE · {esc(DATE_LONG)}<br>
  BASELINE · 28 July 2026 · RE-SCORED {esc(META.get('rescored', ''))}<br>
  COMPOSITE · {comp:.1f} / 100 · {esc(regime)}<br>
  METHOD · {esc(META.get('sweeps', ''))} research sweeps, adversarially audited, pre-registered thresholds · timing engine v0.2<br>
  STATUS · Analytical framework. Not investment advice.
</div></div>

<section>
<p class="eyebrow">Contents</p><h2>What is in this report</h2>
<ol class="toc">
  <li>Executive summary: the answer in one page</li>
  <li>The crash forecast: the judgment prior</li>
  <li value="2">A. The crash-timing engine: five engines, three clocks, the hazard curve</li>
  <li>Where the model stands: composite, regime, gates, all {len(m.INDICATORS)} indicators</li>
  <li>What happened since the last edition, pillar by pillar</li>
  <li>The game-theory layer</li>
  <li>The 2028 election objection</li>
  <li>Scenario probabilities: history of every update and the six paths to 2031</li>
  <li>Put-strategy model and the red-team rules</li>
  <li>Liability-event ledger, tripwire scorecard and the catalyst ladder</li>
  <li>Method, honesty notes, known gaps, and limits</li>
</ol>
<h3>How to read the numbers</h3>
<p>The composite is a weighted sum of {len(m.INDICATORS)} indicators, each scored 0 to 3 against thresholds written down before the data arrived. Scores change only when a written threshold is crossed; when a rule needs changing, the amendment is logged and applies prospectively. The scenario probabilities and the judgment timing distribution are labeled as judgment; the timing engine's hazard curve is a model output with a stated confidence. Dates and probabilities are soft; the tripwires are the product.</p>
</section>

<section>
<p class="eyebrow">1 · Executive summary</p>
{B('exec_h2', '<h2>Where things stand</h2>')}
<div class="kpi">
  <div><div class="l">Composite</div><div class="v">{comp:.1f}</div><div class="n">{B('kpi_comp_note')}</div></div>
  <div><div class="l">Regime</div><div class="v">R3 upper</div><div class="n">{esc(regime)}</div></div>
  <div><div class="l">Systemic crash (engine)</div><div class="v">{S('systemic')['modal_label']}</div><div class="n">80% {S('systemic')['p10']} – {S('systemic')['p90']}; confidence {HZ['confidence']}</div></div>
  <div><div class="l">Correction (engine)</div><div class="v">{S('correction')['modal_label']}</div><div class="n">{B('kpi_corr_note')}</div></div>
</div>
{B('exec')}
<h3>Scenario probabilities, {esc(DATE_LONG)}</h3>
{probbar(PROBS)}
{B('probs_note')}
</section>

<section>
<p class="eyebrow">2 · The crash forecast (judgment prior)</p>
{B('crash')}
</section>

<section>
<p class="eyebrow">2A · The crash-timing engine</p>
<h2>Five engines, three clocks, one hazard curve</h2>
<p>The timing engine sits on top of the structural composite. It de-duplicates the indicators into nine causal factors, encodes a Dalio decision tree, runs five independent crash engines (sovereign, AI capital cycle, private credit, consumer, market plumbing) with first-crack chain stages, reflexivity gains and refinancing coverage, tests the AI complex's cash flow under eight stresses, models the Treasury's marginal funding cost and residual demand, requires three of five markets to confirm before a systemic hazard is believed, backtests pre-specified rules on the 1881 to 2023 record, matches historical analogues by mechanism, and produces a monthly hazard curve for three separate clocks. Confidence is defined as stability across {st['n_specs']} specifications. The election calendar is a deferral modifier only.</p>
<h3>Dashboard</h3>
<table><thead><tr><th>Metric</th><th class="c">Value / 100</th></tr></thead><tbody>{dash_rows}</tbody></table>
<h3>The three-date output</h3>
<table><thead><tr><th>Clock</th><th>Modal month</th><th>80% interval</th><th class="c">36-month cumulative</th><th>Next 3m / 3–6m / 6–12m / 12–18m / 18–24m / 24–36m</th></tr></thead><tbody>
<tr><td><b>Correction</b> (10% or more)</td><td>{S('correction')['modal_label']}</td><td>{S('correction')['p10']} – {S('correction')['p90']}</td><td class="c">{100*S('correction')['total']:.0f}%</td><td>{bk('correction')}</td></tr>
<tr><td><b>Bear market</b> (20% or more)</td><td>{S('bear')['modal_label']}</td><td>{S('bear')['p10']} – {S('bear')['p90']}</td><td class="c">{100*S('bear')['total']:.0f}%</td><td>{bk('bear')}</td></tr>
<tr><td><b>Systemic crash</b> (25% or more with transmission)</td><td><b>{S('systemic')['modal_label']}</b></td><td><b>{S('systemic')['p10']} – {S('systemic')['p90']}</b></td><td class="c">{100*S('systemic')['total']:.0f}%</td><td>{bk('systemic')}</td></tr>
</tbody></table>
<div class="callout"><p><b>Confidence: {HZ['confidence']}</b> (score {st['conf_score']:.2f}; stability {100*st['share_within_2m']:.0f}% of {st['n_specs']} specifications; modal distribution {esc(str(st['modal_distribution']))}). Cross-market confirmation {conf['full']} of 5 fully confirmed ({conf['count']:.1f} weighted), gating the systemic hazard to {100*conf['gate']:.0f}% of its unconfirmed value. Clocks converging on H2-2027/H1-2028: {HZ['converging']} of {len(HZ['engines'])}. Engine weight λ = {HZ['lambda_engine']:.2f}. First-crack candidate <b>{esc(HZ['network']['closest_to_failure'])}</b>; most central node <b>{esc(HZ['network']['most_central'])}</b>; highest centrality × fragility <b>{esc(HZ['network']['highest_systemic'])}</b>. Prior modal month {S('systemic','s_prior')['modal_label']}; engine-only {S('systemic','s_engine')['modal_label']}; posterior {S('systemic')['modal_label']}.</p>{B('engine_note')}</div>
<h3>Dalio decision tree</h3>
<table><thead><tr><th>Node</th><th>Condition</th><th>Reading</th><th class="c">Tier</th><th class="c">Passes</th></tr></thead><tbody>{tree_rows}</tbody></table>
<p class="small">Tree stage {HZ['decision_tree']['stage']} of {HZ['decision_tree']['of']}; next node "{esc(HZ['decision_tree']['next_node'])}".</p>
<h3>Five engines</h3>
<table><thead><tr><th>Engine</th><th class="c">Chain stage</th><th class="c">Reflexivity</th><th class="c">Refi coverage</th><th class="c">T1 / T2</th><th>Clock</th></tr></thead><tbody>{eng_rows}</tbody></table>
<h3>Reflexivity loops</h3>
<table><thead><tr><th>Loop</th><th class="c">Gain</th><th>Note</th></tr></thead><tbody>{loop_rows}</tbody></table>
<h3>AI funding-gap test, next 12 months ($B)</h3>
<table><thead><tr><th>Case</th><th class="c">Required</th><th class="c">Equity</th><th class="c">Debt capacity</th><th class="c">Gap</th><th class="c">Coverage</th></tr></thead><tbody>{gap_rows}</tbody></table>
<h3>Sovereign engine</h3>
<ul>
<li>About ${sov['reprice_T']:.1f}T reprices in the next 12 months at ~5.1% against a 3.41% average coupon: ~${1000*sov['interest_step_T']:.0f}B a year of added interest; net interest {100*sov['interest_over_revenue']:.0f}% of revenue; marginal r − g +{100*sov['r_minus_g_marginal']:.1f}pp.</li>
<li>Clearing model: ${sov['required_absorption_T']:.2f}T required, ~${sov['identified_demand_T']:.2f}T identified, residual ~${sov['residual_T']:.2f}T (+{100*sov['required_yield_premium_pp']:.0f}bp at 25bp per trillion). Buyers'-strike detector: {esc(HZ['buyers_strike']['verdict'])}. Failed-rescue counter: half-lives {HZ['failed_rescue']['half_lives']}. Policy capacity {HZ['policy_capacity']:.0f}/100.</li>
</ul>
<h3>Backtest of pre-specified rules, 1881–2023</h3>
<table><thead><tr><th>State</th><th class="c">n</th><th class="c">P(−10% in 12m)</th><th class="c">P(−20% in 24m)</th><th class="c">P(−25% in 36m)</th><th class="c">pre-1960</th><th class="c">post-1960</th></tr></thead><tbody>{bt_rows}</tbody></table>
<h3>Mechanism-matched analogues</h3>
<table><thead><tr><th>Match</th><th class="c">CAPE</th><th class="c">to −10%</th><th class="c">to −20%</th><th class="c">to −25%</th></tr></thead><tbody>{an_rows}</tbody></table>
<h3>Monthly hazard (percent; P(event in month t | none before t))</h3>
<table><thead><tr><th>Month</th><th class="c">Correction</th><th class="c">Bear</th><th class="c">Systemic prior</th><th class="c">Systemic engine</th><th class="c">Systemic posterior</th><th class="c">Start prob.</th></tr></thead><tbody>{haz_rows}</tbody></table>
</section>

<section>
<p class="eyebrow">3 · Where the model stands</p>
<h2>Composite {comp:.1f} of 100 · {esc(regime)}</h2>
<p>The composite equals the weighted sum of the {len(m.INDICATORS)} scores divided by three. Bands are half-open: R3 45 to 70, R4 70 to 85, R5 85 and above. Entering the R4 band does not produce a Regime 4 call unless the Monetization Gate is met (Fed duration purchases, yield caps, or sustained negative real policy rates). Treasury buybacks count toward the 30-year stress indicator but not toward the gate. {n3} indicators sit at 3 and {n2} at 2.</p>
<table><thead><tr><th>Pillar</th><th class="c">Points</th><th class="c">Max</th><th class="c">Share</th></tr></thead><tbody>{pillar_rows}<tr><td><b>Composite</b></td><td class="c"><b>{int(round(comp*3))}</b></td><td class="c"><b>300</b></td><td class="c"><b>{comp:.1f}</b></td></tr></tbody></table>
{B('model_note')}
<h3>All {len(m.INDICATORS)} indicators</h3>
<table class="ind"><thead><tr><th>Indicator and threshold rule</th><th>Current reading (most recent dated notes)</th><th class="c">Weight</th><th class="c">Score</th></tr></thead><tbody>{IND_TABLE}</tbody></table>
<p class="note">Gates: monetization = {'met' if m.MONETIZATION_GATE else 'not met'}; crisis = {'met' if m.CRISIS_GATE else 'not met'}. Playbook for this regime: {esc(playbook)}</p>
</section>

<section>
<p class="eyebrow">4 · What happened since the last edition</p>
{B('weekly')}
</section>

<section>
<p class="eyebrow">5 · The game-theory layer</p>
{B('game_theory')}
</section>

<section>
<p class="eyebrow">6 · The 2028 election objection</p>
{B('election')}
</section>

<section>
<p class="eyebrow">7 · Scenario probabilities and the six paths</p>
<h2>How the weights have moved, and what each path looks like to 2031</h2>
<table><thead><tr><th>Update</th><th class="c">Muddle</th><th class="c">Repression</th><th class="c">AI Bust</th><th class="c">Second Wave</th><th class="c">Escape</th><th class="c">Fracture</th><th>Driver of the change</th></tr></thead><tbody>
{B('prob_history_rows')}
</tbody></table>
{B('prob_reasoning')}
{B('scenarios')}
</section>

<section>
<p class="eyebrow">8 · Put-strategy model</p>
{B('put_h2', '<h2>Scenario-weighted put structures</h2>')}
{B('put_intro')}
<h3>Exit rule on (the realistic case)</h3>
<table><thead><tr><th>Structure</th><th class="c">Cost</th><th class="c">EV</th><th class="c">P0</th><th class="c">≥3×</th><th class="c">≥10×</th><th>By scenario (Mu/Rp/AB/SW/Es/Fr)</th></tr></thead><tbody>{put_rows_exit}</tbody></table>
<h3>Hold to expiry (for comparison)</h3>
<table><thead><tr><th>Structure</th><th class="c">Cost</th><th class="c">EV</th><th class="c">P0</th><th class="c">≥3×</th><th class="c">≥10×</th><th>By scenario</th></tr></thead><tbody>{put_rows_hold}</tbody></table>
{B('put_rules')}
</section>

<section>
<p class="eyebrow">9 · Ledger, tripwires and catalysts</p>
<h2>Liability-event ledger (Hertz pattern), scorecard and the ladder ahead</h2>
<table><thead><tr><th>Entity</th><th class="c">Score</th><th>The date</th><th>Missed / technical default</th><th>Forbearance and expiry</th><th>Consequence</th><th>Next check</th></tr></thead><tbody>{led_rows}</tbody></table>
<h3>Tripwire scorecard</h3>
<table><thead><tr><th>Tripwire</th><th class="c">Status</th><th>Evidence</th></tr></thead><tbody>{B('scorecard_rows')}</tbody></table>
<h3>Catalyst ladder</h3>
<table><thead><tr><th>Date</th><th>Event</th><th>What it decides</th></tr></thead><tbody>{B('ladder_rows')}</tbody></table>
</section>

<section>
<p class="eyebrow">10 · Method, honesty notes, and limits</p>
<h2>How this was built and what it cannot tell you</h2>
{B('method')}
{B('honesty')}
{B('gaps')}
{B('limits')}
<div class="callout"><p><b>This is a scenario-analysis exercise, not investment advice.</b> Five-year macro forecasts have wide error bars by nature. Nothing here accounts for personal circumstances, tax position, or risk tolerance. Ray Dalio's frameworks are used analytically; this document is not affiliated with or endorsed by him. Michael Burry's positions are cited from public filings and reporting.</p></div>
</section>
</body></html>"""
out_dir = REPO / "tools" / "out"; out_dir.mkdir(parents=True, exist_ok=True)
out_html = out_dir / f"report_{DATE}.html"; out_html.write_text(DOC)
render_pdf(out_html, PDF, META.get("header", f"BDCR-26 · The Debt Cycle Meets the AI Bubble · Detailed report, {DATE_LONG} · Not investment advice"))
print("PDF written", PDF)
