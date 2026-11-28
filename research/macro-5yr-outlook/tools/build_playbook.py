#!/usr/bin/env python3
"""Build the capitalization playbook PDF from live model files plus a dated content file.
    python3 tools/build_playbook.py tools/content/playbook_2026-11-28.html
Content file: <meta name="report_date|report_date_long|pdf_name|header"> and <section data-block="NAME"> blocks:
  cover_sub, objective, objective_conclusion, structure, schema_note, ledger_reading, protocol, clocks_intro,
  sleeve_rows, heat_note, sizing_rows, sizing_path, rules, caveat
"""
import importlib.util, html, json, re, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(REPO / "tools"))
from report_common import CSS, render_pdf
def esc(s): return html.escape(str(s), quote=False)
content_path = Path(sys.argv[1]) if len(sys.argv) > 1 else sorted((REPO / "tools" / "content").glob("playbook_*.html"))[-1]
raw = content_path.read_text()
META = dict(re.findall(r'<meta name="([^"]+)" content="([^"]*)"', raw))
BLOCKS = {m.group(1): m.group(2).strip() for m in re.finditer(r'<section data-block="([^"]+)">(.*?)</section>', raw, re.S)}
B = lambda k, d="": BLOCKS.get(k, d)
DATE = META.get("report_date", "2026-11-28"); DATE_LONG = META.get("report_date_long", DATE)
PDF = REPO / META.get("pdf_name", f"BDCR_Capitalization_Playbook_{DATE}.pdf")
pay = json.loads((REPO / "tools" / "out" / "payoff_rows.json").read_text()); rows = pay["rows"]; plans = pay.get("plans", [])
HZ = json.loads((REPO / "hazard_curve.json").read_text()); S = lambda c, k="s_post": HZ["curves"][c]["summary"][k]
lspec = importlib.util.spec_from_file_location("ll", REPO / "liability_ledger.py"); ll = importlib.util.module_from_spec(lspec); lspec.loader.exec_module(ll)
v6 = (REPO / "v6/report_v6.md").read_text()
mm = re.search(r"## 3\. Entry-offset heatmap.*?\n\n(\|.*?)\n\n", v6, re.S)
def md_table(md):
    lines = [l for l in md.strip().splitlines() if l.startswith("|")]
    head = [c.strip() for c in lines[0].strip("|").split("|")]; body = [[c.strip() for c in l.strip("|").split("|")] for l in lines[2:]]
    return "<table><thead><tr>" + "".join(f"<th>{esc(h)}</th>" for h in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td class='c'>{esc(c)}</td>" for c in r) + "</tr>" for r in body) + "</tbody></table>"
heat = md_table(mm.group(1)) if mm else "<p>(heatmap not found)</p>"
pay_rows = "".join(f"<tr><td>{esc(r['label'])}</td><td class='c'>{r['cost']:.2f}%</td><td class='c'>{r['ev']:.2f}x</td><td class='c'>{100*r['p0']:.0f}%</td><td class='c'>{100*r['p5']:.0f}%</td><td class='c'>{100*r['p10']:.1f}%</td><td class='c'><b>{100*r['p20']:.1f}%</b></td><td class='c'>{r['q90']:.1f}x</td><td class='c'>{r['q99']:.1f}x</td></tr>" for r in rows[:16])
plan_rows = "".join(f"<tr><td>{esc(p['t1'])} ({100*p['f1']:.0f}%) → {esc(p['t2'])} ({100*p['f2']:.0f}%)</td><td class='c'><b>{100*p['p_target']:.1f}%</b></td><td class='c'>${p['median']:,.0f}</td><td class='c'>{100*p['p_lose_half']:.0f}%</td><td class='c'>{100*p['p_ruin90']:.0f}%</td></tr>" for p in plans)
led_rows = "".join(f"<tr><td><b>{esc(l.entity)}</b></td><td class='c'><b>{l.hertz_score}</b></td><td>{esc(l.due)}</td><td>{esc(l.missed)}</td><td>{esc(l.forbearance)} → <b>{esc(l.expiry)}</b></td><td>{esc(l.consequence)}</td><td>{esc(l.put_market)}</td><td>{esc(l.next_check)}</td></tr>" for l in sorted(ll.LEDGER, key=lambda x: -x.hertz_score))
protocol = ll.render().split("## Search protocol — where the dates live (run weekly)")[1].strip()
_num = re.compile(r"^\d+\.\s*")
def _proto_item(p):
    return f"<li>{esc(_num.sub('', p))}</li>" if _num.match(p) else f"<p>{esc(p)}</p>"
proto_html = "".join(_proto_item(p) for p in protocol.split("\n") if p.strip())

DOC = f"""<!doctype html><html><head><meta charset="utf-8"><title>BDCR Capitalization Playbook</title><style>{CSS}</style></head><body>
<div class="cover"><div>
<p class="eyebrow">BDCR-26 / BDCR-27 · Companion document</p>
<h1>Capitalizing on the Downturn: the Hertz Pattern as a Science</h1>
<p class="sub">How to turn a dated liability into a dated trade, what today's ledger contains, and what the models say about a $50,000 stake and a $1,000,000 target. {B('cover_sub')}</p>
</div><div class="meta">OBJECTIVE · time the crash and express it in puts<br>METHOD · liability-event ledger · scenario put model · v6 historical replay · BDCR-27 hazard curves<br>AS OF · {esc(DATE_LONG)}<br>STATUS · Analytical framework. Not investment advice. Every price and probability here is soft; the dates are the product.</div></div>

<section>
<p class="eyebrow">1 · The objective in numbers</p>
<h2>Twenty times on a whole stake is not what index puts do; it is what a dated, unpriced default does</h2>
{B('objective')}
<table><thead><tr><th>Structure</th><th class="c">Cost</th><th class="c">EV</th><th class="c">P0</th><th class="c">≥5×</th><th class="c">≥10×</th><th class="c">≥20×</th><th class="c">q90</th><th class="c">q99</th></tr></thead><tbody>{pay_rows}</tbody></table>
<h3>Sequential plans, $50,000 to $1,000,000</h3>
<table><thead><tr><th>Plan (tranche 1 → tranche 2, share of capital)</th><th class="c">P(reach $1M)</th><th class="c">Median end</th><th class="c">P(lose half)</th><th class="c">P(lose 90%)</th></tr></thead><tbody>{plan_rows}</tbody></table>
{B('objective_conclusion')}
<div class="callout">{B('structure')}</div>
</section>

<section>
<p class="eyebrow">2 · The Hertz pattern as a schema</p>
<h2>Nine fields, one date</h2>
<p>Hertz, April to May 2020: an operating-lease payment due April 27 was missed; the miss was, by the documents, an amortization event on the vehicle-financing notes on May 5; lenders and noteholders signed waiver and forbearance agreements on May 4; those agreements expired May 22; with no refinancing available in a shut rental market, the company filed on the expiry date. The tradable edge was not "Hertz is levered." It was knowing the obligation, the cash, and the expiry.</p>
<table><thead><tr><th>Field</th><th>Hertz 2020</th><th>Question to answer for any candidate</th></tr></thead><tbody>
<tr><td>Obligation</td><td>operating-lease payment to HVF II</td><td>What exactly is due, under which document?</td></tr>
<tr><td>Amount</td><td>~$400M/month plus ABS amortization</td><td>How much, versus cash on hand?</td></tr>
<tr><td>Due date</td><td>April 27, 2020</td><td>The first date the arithmetic is tested.</td></tr>
<tr><td>Missed / technical default</td><td>Yes, April 27</td><td>Has it already been missed, or a covenant tripped?</td></tr>
<tr><td>Grace / cure</td><td>none effective; miss = amortization event May 5</td><td>How many days before the miss becomes an event of default?</td></tr>
<tr><td>Forbearance</td><td>lenders and noteholders, May 4</td><td>Who granted the extension, and what did they get for it?</td></tr>
<tr><td><b>Expiry</b></td><td><b>May 22, 2020</b></td><td><b>The date. This is the trade.</b></td></tr>
<tr><td>Consequence</td><td>enforcement against the fleet; Chapter 11 on the expiry date</td><td>What happens automatically if nothing changes?</td></tr>
<tr><td>Liquidity vs obligation</td><td>~$1B cash vs ~$17B vehicle debt, collateral falling, revenue −70%</td><td>Is a solution plausible inside the window?</td></tr>
<tr><td>Put market</td><td>HTZ puts liquid; IV rose above 150% after April 27</td><td>Is there a liquid instrument, and what is priced?</td></tr>
</tbody></table>
<p><b>Score (0 to 10):</b> dated obligation 2 · already missed 2 · forbearance with an expiry 2 · consequence defined 1 · liquidity short 2 · liquid puts 1. {B('schema_note')}</p>
</section>

<section>
<p class="eyebrow">3 · The live ledger, {esc(DATE_LONG)}</p>
{B('ledger_h2', '<h2>What the ledger holds</h2>')}
<table><thead><tr><th>Entity</th><th class="c">Score</th><th>The date</th><th>Missed / technical default</th><th>Forbearance and expiry</th><th>Consequence</th><th>Expression</th><th>Next check</th></tr></thead><tbody>{led_rows}</tbody></table>
<div class="callout">{B('ledger_reading')}</div>
<h3>Search protocol: where the dates live</h3>
{proto_html}
</section>

<section>
<p class="eyebrow">4 · Structure by clock</p>
<h2>Match the tenor to the clock, the strike to the mechanism, and the size to the zero rate</h2>
<p>The timing engine's clocks: correction (10%) modal <b>{S('correction')['modal_label']}</b>, interval {S('correction')['p10']} to {S('correction')['p90']}; bear market (20%) modal <b>{S('bear')['modal_label']}</b>, interval {S('bear')['p10']} to {S('bear')['p90']}; systemic crash (25% with transmission) modal <b>{S('systemic')['modal_label']}</b>, interval {S('systemic')['p10']} to {S('systemic')['p90']}, confidence {HZ['confidence']}. {B('clocks_intro')}</p>
<table><thead><tr><th>Sleeve</th><th>Clock</th><th>Tenor</th><th>Instruments (from the models)</th><th>What the record says it earns</th><th>Rule</th></tr></thead><tbody>{B('sleeve_rows')}</tbody></table>
<h3>v6 entry-offset heatmap (median multiple by months before the peak, crash episodes pooled)</h3>
{heat}
{B('heat_note')}
</section>

<section>
<p class="eyebrow">5 · Sizing from $50,000</p>
<h2>A ladder, not a bet</h2>
<table><thead><tr><th>Sleeve</th><th class="c">Allocation</th><th>When</th><th>What</th><th>Stop / roll</th></tr></thead><tbody>{B('sizing_rows')}</tbody></table>
{B('sizing_path')}
</section>

<section>
<p class="eyebrow">6 · Execution rules</p>
<h2>What to verify before every ticket</h2>
{B('rules')}
<div class="callout">{B('caveat', '<p><b>This is an analytical framework, not investment advice.</b> The probabilities are model outputs from a scenario simulation and a small historical sample; nothing here accounts for personal circumstances, tax position or risk tolerance. Buying options can lose the entire premium.</p>')}</div>
</section>
</body></html>"""
out_dir = REPO / "tools" / "out"; out_dir.mkdir(parents=True, exist_ok=True)
out_html = out_dir / f"playbook_{DATE}.html"; out_html.write_text(DOC)
render_pdf(out_html, PDF, META.get("header", f"BDCR · Capitalization Playbook · {DATE_LONG} · Not investment advice"))
print("playbook PDF written", PDF)
