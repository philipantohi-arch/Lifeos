"""Static HTML dashboards (one self-contained file, inline SVG, light + dark, hover tooltips,
a table view under every chart). Built entirely from the research module."""
from __future__ import annotations

import html
import json
import time
from datetime import datetime, timezone

from . import personal, research

CSS = """
:root{color-scheme:light;--surface:#ffffff;--surface-2:#f6f6f4;--text:#191919;--text-2:#666666;--grid:#e4e4e2;
--s1:#257de0;--s2:#f47230;--s3:#00b894;--good:#0aac23;--warn:#fbb315;--crit:#dc3c3d;--border:#e1e1de}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark;--surface:#191919;--surface-2:#222221;
--text:#efefef;--text-2:#9c9c9c;--grid:#333332;--s1:#338ced;--s2:#e76624;--s3:#00a888;--border:#333332}}
:root[data-theme="dark"]{color-scheme:dark;--surface:#191919;--surface-2:#222221;--text:#efefef;--text-2:#9c9c9c;
--grid:#333332;--s1:#338ced;--s2:#e76624;--s3:#00a888;--border:#333332}
*{box-sizing:border-box}body{margin:0;background:var(--surface);color:var(--text);
font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
main{max-width:1120px;margin:0 auto;padding:24px 16px 64px}h1{font-size:22px;margin:0 0 4px}
h2{font-size:17px;margin:40px 0 4px}p.sub{color:var(--text-2);margin:0 0 16px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:16px 0}
.tile{background:var(--surface-2);border-radius:10px;padding:12px 14px}.tile .v{font-size:22px;font-weight:600}
.tile .l{color:var(--text-2);font-size:12px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,460px),1fr));gap:20px}
.card{border:1px solid var(--border);border-radius:10px;padding:14px}.card h3{font-size:14px;margin:0 0 2px}
.card .note{color:var(--text-2);font-size:12px;margin:0 0 8px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:12.5px;font-variant-numeric:tabular-nums}
th,td{padding:5px 8px;border-bottom:1px solid var(--border);text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left}th{color:var(--text-2);font-weight:500}
details{margin-top:6px}summary{cursor:pointer;color:var(--text-2);font-size:12px}
svg text{fill:var(--text-2);font-size:11px}svg .axis{stroke:var(--grid)}svg .lbl{fill:var(--text);font-size:11px}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--text-2);margin:4px 0}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}
.bar{display:flex;align-items:center;gap:6px}.bar span.t{display:inline-block;height:8px;border-radius:4px;background:var(--s1)}
.st{font-size:12px;white-space:nowrap}.st.ok::before{content:"● ";color:var(--good)}.st.stale::before{content:"▲ ";color:var(--warn)}
.st.err::before{content:"■ ";color:var(--crit)}.empty{color:var(--text-2);font-style:italic;padding:12px 0}
#tip{position:fixed;pointer-events:none;background:var(--text);color:var(--surface);padding:6px 8px;border-radius:6px;
font-size:12px;opacity:0;transition:opacity .08s;z-index:9;max-width:280px}
.hit{fill:transparent;cursor:crosshair}
"""

JS = """
const tip=document.getElementById('tip');
document.querySelectorAll('[data-tip]').forEach(el=>{
 el.addEventListener('mousemove',e=>{tip.innerHTML=el.dataset.tip;tip.style.opacity=1;
  tip.style.left=Math.min(e.clientX+12,innerWidth-290)+'px';tip.style.top=(e.clientY+12)+'px'});
 el.addEventListener('mouseleave',()=>tip.style.opacity=0)});
"""

SERIES = ["var(--s1)", "var(--s2)", "var(--s3)"]


def esc(v) -> str:
    return html.escape("" if v is None else str(v))


def fmt(v, d=4):
    if v is None:
        return "–"
    if isinstance(v, float):
        return f"{v:.{d}f}"
    if isinstance(v, int):
        return f"{v:,}"
    return esc(v)


def table(headers: list[str], rows: list[list]) -> str:
    h = "".join(f"<th>{esc(x)}</th>" for x in headers)
    b = "".join("<tr>" + "".join(f"<td>{c if isinstance(c, str) and c.startswith('<') else fmt(c)}</td>"
                                 for c in r) + "</tr>" for r in rows)
    return f'<div class="scroll"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def line_chart(series: dict[str, list[tuple[float, float, str]]], x_label: str, y_label: str,
               w=520, h=260, x_domain=None, y_domain=None, diagonal=False, x_ticks=None, x_fmt=None) -> str:
    """series: name -> [(x, y, tooltip)]. <=3 series, legend + table view supplied by caller."""
    pts = [p for s in series.values() for p in s]
    if not pts:
        return '<div class="empty">No data yet.</div>'
    ml, mr, mt, mb = 48, 12, 10, 34
    x0, x1 = x_domain or (min(p[0] for p in pts), max(p[0] for p in pts))
    y0, y1 = y_domain or (min(p[1] for p in pts), max(p[1] for p in pts))
    if x1 == x0:
        x1 = x0 + 1
    if y1 == y0:
        y1 = y0 + 1e-3
    pad = (y1 - y0) * 0.08 if not y_domain else 0
    y0, y1 = y0 - pad, y1 + pad
    X = lambda x: ml + (x - x0) / (x1 - x0) * (w - ml - mr)
    Y = lambda y: h - mb - (y - y0) / (y1 - y0) * (h - mt - mb)
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w*1.15:.0f}px" role="img" aria-label="{esc(y_label)} by {esc(x_label)}">']
    for i in range(5):
        yv = y0 + (y1 - y0) * i / 4
        out.append(f'<line class="axis" x1="{ml}" x2="{w-mr}" y1="{Y(yv):.1f}" y2="{Y(yv):.1f}"/>'
                   f'<text x="{ml-6}" y="{Y(yv)+4:.1f}" text-anchor="end">{_tick(yv, y1 - y0)}</text>')
    for xv in x_ticks or [x0 + (x1 - x0) * i / 4 for i in range(5)]:
        out.append(f'<text x="{X(xv):.1f}" y="{h-mb+16}" text-anchor="middle">{esc(x_fmt(xv) if x_fmt else f"{xv:.3g}")}</text>')
    out.append(f'<text x="{(ml+w-mr)/2}" y="{h-4}" text-anchor="middle">{esc(x_label)}</text>')
    if diagonal:
        out.append(f'<line x1="{X(max(x0,y0)):.1f}" y1="{Y(max(x0,y0)):.1f}" x2="{X(min(x1,y1)):.1f}" '
                   f'y2="{Y(min(x1,y1)):.1f}" stroke="var(--text-2)" stroke-dasharray="4 4" stroke-width="1"/>')
    for i, (name, ps) in enumerate(series.items()):
        col = SERIES[i % 3]
        ps = sorted(ps)
        if len(ps) > 1:
            d = " ".join(f"{'M' if j == 0 else 'L'}{X(x):.1f},{Y(y):.1f}" for j, (x, y, _) in enumerate(ps))
            out.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round"/>')
        for x, y, t in ps:
            out.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="4" fill="{col}" stroke="var(--surface)" stroke-width="2"/>'
                       f'<circle class="hit" cx="{X(x):.1f}" cy="{Y(y):.1f}" r="11" data-tip="{esc("<b>" + esc(name) + "</b><br>" + t)}"/>')
    out.append("</svg>")
    return "".join(out)


def bars(rows: list[tuple[str, float, str]], w=520, fmt_v=lambda v: f"{v:.4f}") -> str:
    if not rows:
        return '<div class="empty">No data yet.</div>'
    bh, gap, ml = 18, 8, 150
    h = len(rows) * (bh + gap) + 4
    vmax = max(r[1] for r in rows) or 1
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w*1.15:.0f}px" role="img">']
    for i, (label, v, t) in enumerate(rows):
        y = i * (bh + gap)
        bw = max(2, (w - ml - 70) * v / vmax)
        out.append(f'<text class="lbl" x="{ml-8}" y="{y+bh/2+4}" text-anchor="end">{esc(label[:22])}</text>'
                   f'<rect x="{ml}" y="{y}" width="{bw:.1f}" height="{bh}" rx="4" fill="var(--s1)"/>'
                   f'<text x="{ml+bw+6:.1f}" y="{y+bh/2+4}">{esc(fmt_v(v))}</text>'
                   f'<rect class="hit" x="0" y="{y}" width="{w}" height="{bh}" data-tip="{esc(t)}"/>')
    out.append("</svg>")
    return "".join(out)


def _tick(v: float, span: float) -> str:
    d = 0 if span >= 5 else 2 if span >= .05 else 3 if span >= .005 else 4
    s = f"{v:.{d}f}"
    return "0" if float(s) == 0 else s


def legend(names: list[str]) -> str:
    return '<div class="legend">' + "".join(f'<span><i style="background:{SERIES[i % 3]}"></i>{esc(n)}</span>'
                                            for i, n in enumerate(names)) + "</div>"


def card(title: str, note: str, body: str, tbl: str = "") -> str:
    det = f"<details><summary>Table view</summary>{tbl}</details>" if tbl else ""
    return f'<div class="card"><h3>{esc(title)}</h3><p class="note">{note}</p>{body}{det}</div>'


def _dt(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M") if t else "–"


def build(conn, out_path: str) -> str:
    rep = research.full_report(conn)
    cov, acc = rep["coverage"], rep["accuracy"]
    tot = cov["totals"]
    now = time.time()
    parts = [f"<!doctype html><html lang=en><head><meta charset=utf-8>"
             f"<meta name=viewport content='width=device-width,initial-scale=1'><title>APEX research database</title>"
             f"<style>{CSS}</style></head><body><main>"
             f"<h1>APEX research database</h1><p class=sub>Generated {_dt(now)} UTC · Kalshi historical cutoff "
             f"{esc((cov.get('historical_cutoff') or {}).get('market_settled_ts', '–'))} · research only, no trading</p>"]

    # ---------------------------------------------------------------- coverage
    tiles = [("Kalshi series", tot["k_series"]), ("Markets", tot["k_markets"]), ("Hourly/daily candles", tot["k_candles"]),
             ("Trades", tot["k_trades"]), ("Book snapshots", tot["k_book_snapshots"]),
             ("External rows", tot["ext_observations"] + tot["ext_documents"] + tot["ext_market_prices"]),
             ("Forecasts", tot["forecasts"]), ("Raw responses", tot["raw_responses"])]
    parts.append("<h2>Historical market coverage</h2><p class=sub>Non-combo markets in the database, by Kalshi category.</p>")
    parts.append('<div class="tiles">' + "".join(f'<div class="tile"><div class="v">{v:,}</div><div class="l">{esc(l)}</div></div>'
                                                 for l, v in tiles) + "</div>")
    cats = cov["categories"]
    crow = []
    for c in cats:
        pct = (c["with_candles"] or 0) / c["settled"] if c["settled"] else 0
        crow.append([c["category"], c["markets"], c["settled"] or 0, c["with_candles"] or 0, c["with_trades"] or 0,
                     f'<span class="bar"><span class="t" style="width:{pct*80:.0f}px"></span>{pct:.0%}</span>',
                     _dt(c["first_open"])[:10], _dt(c["last_close"])[:10]])
    parts.append(card("Markets by category", "Completeness = share of settled markets with price history.",
                      table(["Category", "Markets", "Settled", "With candles", "With trades", "Completeness",
                             "First open", "Last close"], crow)))

    # ---------------------------------------------------------------- completeness / freshness
    parts.append("<h2>Data completeness and freshness</h2><p class=sub>Every source, raw-first. "
                 "Stale = nothing new in 24 hours; error = failed responses on record.</p>")
    srows = []
    for s in cov["raw_sources"]:
        age = now - (s["last_fetch"] or 0)
        cls = "err" if s["errors"] else ("stale" if age > 86400 else "ok")
        lab = f"{s['errors']} errors" if s["errors"] else ("stale" if cls == "stale" else "fresh")
        srows.append([s["source"], s["responses"], f"{(s['bytes'] or 0)/1e6:.1f} MB", _dt(s["last_fetch"]),
                      f'<span class="st {cls}">{lab}</span>'])
    erows = [[e["source"], e["rows"], _dt(e["oldest"]), _dt(e["newest"]), e["no_pub_ts"]] for e in cov["external"]]
    parts.append('<div class="grid2">' +
                 card("Raw responses by source", "Bytes are compressed.", table(
                     ["Source", "Responses", "Stored", "Last fetch (UTC)", "Status"], srows)) +
                 card("External data", "available_at is the point-in-time key; rows without a publisher timestamp "
                      "count as known only from retrieval.", table(
                     ["Source", "Rows", "Oldest available", "Newest available", "No publish time"], erows)) + "</div>")

    # ---------------------------------------------------------------- accuracy
    parts.append("<h2>Forecasting accuracy</h2><p class=sub>Resolved forecasts only. Brier: lower is better; "
                 "skill &gt; 0 means better than the exchange price at the same moment.</p>")
    cal = {}
    shown = [mv for mv in sorted({(r["model"], r["version"]) for r in acc["by_model"]}) if mv[1].endswith("h6")][:3] \
        or sorted({(r["model"], r["version"]) for r in acc["by_model"]})[:3]
    for model, ver in shown:
        bins = research.calibration(conn, model, ver)["all"] if research.calibration(conn, model, ver) else []
        cal[f"{model} v{ver}"] = [(b["mean_prob"], b["freq"], f"forecast {b['mean_prob']:.2f} → won {b['freq']:.2f}"
                                   f"<br>n={b['n']:,} (95% CI {b['ci_lo']:.2f}–{b['ci_hi']:.2f})") for b in bins]
    cal_tbl = table(["Series", "Mean forecast", "Observed", "n"],
                    [[k, x, y, t.split("n=")[1].split(" ")[0]] for k, v in cal.items() for x, y, t in v])
    mrows = [[r["model"], r["version"], r["key"], r["n"], r["brier"], r["market_brier"], r["brier_skill_vs_market"],
              r["log_loss"], r["hit_rate"]] for r in acc["by_model"]]
    parts.append('<div class="grid2">' +
                 card("Calibration (reliability)", "Points on the dashed line are perfectly calibrated.",
                      legend(list(cal)) + line_chart(cal, "forecast probability", "observed frequency",
                                                     x_domain=(0, 1), y_domain=(0, 1), diagonal=True), cal_tbl) +
                 card("Models vs the exchange", "Same markets, same timestamps.",
                      table(["Model", "Version", "Mode", "n", "Brier", "Market Brier", "Skill", "Log loss", "Hit rate"],
                            mrows)) + "</div>")

    # ---------------------------------------------------------------- categories
    parts.append("<h2>Category-level performance</h2><p class=sub>Out-of-sample test: a recalibration fit on the "
                 "earliest 70% of forecasts, scored on the latest 30% (chronological, with a label gap).</p>")
    cs = rep["chrono_split"]
    cs_rows = [[c, r["train_n"], r["test_n"], r["slope"], r["slope_se"], r["market_brier_test"], r["recal_brier_test"],
                r["improvement"], r["reading"]] for c, r in (cs.get("by_category") or {}).items()]
    cat_rows = [[r["key"], r["model"], r["version"], r["n"], r["brier"], r["market_brier"], r["brier_skill_vs_market"]]
                for r in acc["by_category"]]
    vers = sorted({r["version"] for r in acc["by_category"] if r["model"] == "market_mid"})
    main_ver = "1:h6" if "1:h6" in vers else (vers[0] if vers else None)
    bar_rows = [(r["key"], r["brier"], f"{r['key']}<br>Brier {r['brier']:.4f}, n={r['n']:,}")
                for r in acc["by_category"] if r["model"] == "market_mid" and r["version"] == main_ver and r["n"] >= 30]
    parts.append('<div class="grid2">' +
                 card("Exchange accuracy by category", f"Brier score of the Kalshi mid-price {esc((main_ver or '').split(':h')[-1])}h "
                      "before scheduled expiry (lower is better).",
                      bars(sorted(bar_rows, key=lambda r: r[1])), table(
                          ["Category", "Model", "Version", "n", "Brier", "Market Brier", "Skill"], cat_rows)) +
                 card("Price-bias test (out of sample)", "Logit slope of outcomes on price. Above 1: favourites under-priced. Below 1: favourites "
                      "over-priced (longshots under-priced). Gain = Brier improvement on unseen later data.",
                      table(["Category", "Train", "Test", "Slope", "SE", "Mkt Brier", "Recal Brier", "Gain", "Reading"],
                            cs_rows) if cs_rows else f'<div class="empty">{esc(cs.get("note", "Not enough data yet."))}</div>')
                 + "</div>")

    # ---------------------------------------------------------------- inefficiencies
    parts.append("<h2>Historical market inefficiencies</h2><p class=sub>Leads to investigate, not proven edges.</p>")
    pr = [r for r in rep["pre_resolution"] if r["brier"] is not None]
    pr_series = {"Kalshi mid": [(-r["hours_before"], r["brier"], f"{r['hours_before']}h before expiry<br>Brier "
                                                                  f"{r['brier']:.4f}, n={r['n']:,}") for r in pr]}
    liq = rep["liquidity"]
    rc = rep["related_contracts"]
    parts.append('<div class="grid2">' +
                 card("How fast prices converge", "Brier of the same markets at each offset before scheduled expiry.",
                      line_chart(pr_series, "hours before expiry", "Brier",
                                 x_ticks=[-r["hours_before"] for r in pr], x_fmt=lambda v: f"{-v:g}h"),
                      table(["Hours before", "n", "Brier"], [[r["hours_before"], r["n"], r["brier"]] for r in pr])) +
                 card("Spread vs accuracy", "Wider quoted spreads (thinner liquidity) vs the mid's error.",
                      bars([(f"spread {r['spread_lo']:.2f}–{r['spread_hi']:.2f}", r["brier"],
                             f"n={r['n']:,}<br>Brier {r['brier']:.4f}") for r in liq]),
                      table(["Spread band", "n", "Brier", "Mean |error|"],
                            [[f"{r['spread_lo']:.2f}–{r['spread_hi']:.2f}", r["n"], r["brier"], r["mean_abs_err"]]
                             for r in liq])) + "</div>")
    es = rep["event_study_fed"]
    parts.append('<div class="grid2" style="margin-top:20px">' +
                 card("Related contracts that don't sum to $1", "Mutually exclusive events at the quoted top of book, "
                      "after taker fees. Sizes can be tiny.",
                      table(["Event", "Legs", "Σ YES ask", "Σ YES bid", "Buy-all edge", "Sell-all edge"],
                            [[r["event"], r["legs"], r["sum_yes_ask"], r["sum_yes_bid"], r["edge_buy_all_yes"],
                              r["edge_sell_all_yes"]] for r in rc[:15]]) if rc else
                      '<div class="empty">No gaps in the latest captured quotes.</div>') +
                 card("Reaction to Federal Reserve releases", f"{es['documents']} releases; mean absolute move of "
                      "Economics markets after publication.",
                      table(["Hours after", "n", "Mean |move|"],
                            [[w["hours_after"], w["n"], w["mean_abs_move"]] for w in es["windows"]])) + "</div>")

    # ---------------------------------------------------------------- trading
    perf = personal.performance(conn)
    parts.append("<h2>Trading performance</h2><p class=sub>Your Kalshi history (imported read-only).</p>")
    if perf["markets"]:
        parts.append('<div class="tiles">' + "".join(
            f'<div class="tile"><div class="v">{v}</div><div class="l">{l}</div></div>' for l, v in [
                ("Settled markets", f"{perf['markets']:,}"), ("Winning markets", f"{perf['wins']:,}"),
                ("Net P&amp;L", f"${perf['net_pnl']:,.2f}"), ("Fees", f"${perf['fees']:,.2f}"),
                ("ROI", f"{perf['roi']:.1%}" if perf["roi"] is not None else "–")]) + "</div>")
        parts.append(card("By category", "", table(["Category", "Markets", "Net P&L", "Cost", "ROI"], [
            [c, v["n"], f"${v['pnl']:,.2f}", f"${v['cost']:,.2f}", f"{v['pnl']/v['cost']:.1%}" if v["cost"] else "–"]
            for c, v in sorted(perf["by_category"].items(), key=lambda kv: -kv[1]["n"])])))
    else:
        parts.append('<div class="card"><div class="empty">No account history imported yet. Run '
                     '<code>apex personal csv your_export.csv</code> or, on your own machine with a key file, '
                     '<code>apex personal api</code>.</div></div>')

    # ---------------------------------------------------------------- improvement
    parts.append("<h2>Model improvement over time</h2><p class=sub>Monthly Brier skill vs the exchange "
                 "(above 0 = beat the market that month).</p>")
    monthly: dict = {}
    for r in acc["by_month"]:
        if r["model"] == "market_mid" or r["brier_skill_vs_market"] is None:
            continue
        x = datetime.strptime(r["key"], "%Y-%m").replace(tzinfo=timezone.utc).timestamp()
        monthly.setdefault(f"{r['model']} v{r['version']}", []).append(
            (x, r["brier_skill_vs_market"], f"{r['key']}<br>skill {r['brier_skill_vs_market']:+.4f}, n={r['n']:,}"))
    monthly = dict(list(monthly.items())[:3])
    xs = sorted({p[0] for v in monthly.values() for p in v})
    if len(xs) < 2:
        monthly = {}
    ticks = xs[:: max(1, len(xs) // 6)] if xs else None
    parts.append(card("Brier skill by month", "Walk-forward: each month's model is fit only on earlier outcomes.",
                      (legend(list(monthly)) if monthly else '<div class="empty">Needs at least two months of resolved '
                       'walk-forward forecasts; keeps filling in as backfill and live capture continue.</div>') +
                      (line_chart(monthly, "month", "skill", x_ticks=ticks,
                                                         x_fmt=lambda v: datetime.fromtimestamp(v, timezone.utc).strftime("%b %y")) if monthly else ""),
                      table(["Model", "Month", "Skill"], [[k, t.split("<br>")[0], y] for k, v in monthly.items()
                                                          for _, y, t in v])))
    parts.append(f'</main><div id="tip"></div><script>{JS}</script></body></html>')
    page = "".join(parts)
    with open(out_path, "w") as fh:
        fh.write(page)
    return page
