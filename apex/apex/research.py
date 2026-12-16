"""Research analytics over the APEX database. All analyses read forecasts/prices recorded at a
point in time; outcome labels are joined only for scoring.

  coverage()            markets / settled / with candles / with trades per category; source freshness
  calibration()         reliability of exchange prices (and every model) by probability bucket
  accuracy()            Brier & log loss: model vs exchange, by category, by month (model improvement)
  chrono_split_eval()   chronological train/test of a price recalibration (out-of-sample inefficiency)
  liquidity()           spread and volume vs forecast error
  pre_resolution()      how much information is priced at 48/24/6/1 hours before expiry
  related_contracts()   mutually exclusive events whose quotes sum away from $1 (after fees)
  event_study()         price moves of a category around external publications (e.g. Fed releases)
  independent_vs_exchange()  independent forecasts vs exchange price, scored where resolved
  verify()              integrity: raw checksums, lineage, look-ahead, immutability
"""
from __future__ import annotations

import hashlib
import json
import math
import time
import zlib
from datetime import datetime, timezone

from .forecasts import fit_logistic, logit, sigmoid

BUCKETS = [0, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95, 1.0001]


def _wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return None, None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def _ll(p: float, y: int) -> float:
    p = min(max(p, 1e-4), 1 - 1e-4)
    return -(y * math.log(p) + (1 - y) * math.log(1 - p))


# ------------------------------------------------------------------ coverage
def coverage(conn) -> dict:
    cats = conn.execute("""
      SELECT COALESCE(s.category,'(unknown series)') AS category, COUNT(*) AS markets,
             SUM(m.result IN ('yes','no')) AS settled,
             SUM(EXISTS (SELECT 1 FROM k_candles c WHERE c.ticker=m.ticker)) AS with_candles,
             SUM(EXISTS (SELECT 1 FROM k_trades t WHERE t.ticker=m.ticker)) AS with_trades,
             MIN(m.open_ts) AS first_open, MAX(m.close_ts) AS last_close
      FROM k_markets m LEFT JOIN k_series s ON s.ticker=m.series_ticker
      WHERE m.is_mve=0 GROUP BY 1 ORDER BY markets DESC""").fetchall()
    sources = conn.execute("""
      SELECT source, COUNT(*) AS responses, SUM(LENGTH(body)) AS bytes, MAX(fetched_at) AS last_fetch,
             SUM(http_status >= 400) AS errors FROM raw_responses GROUP BY source ORDER BY responses DESC""").fetchall()
    ext = conn.execute("""
      SELECT source, COUNT(*) AS rows, MAX(available_at) AS newest, MIN(available_at) AS oldest,
             SUM(published_at IS NULL) AS no_pub_ts FROM (
        SELECT source, available_at, published_at FROM ext_observations
        UNION ALL SELECT source, available_at, published_at FROM ext_documents
        UNION ALL SELECT source, available_at, observed_at FROM ext_market_prices) GROUP BY source""").fetchall()
    totals = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in (
        "k_series", "k_events", "k_markets", "k_candles", "k_trades", "k_book_snapshots", "k_book_deltas",
        "k_market_log", "ext_observations", "ext_documents", "ext_market_prices", "forecasts",
        "p_fills", "p_orders", "p_settlements", "raw_responses", "transform_log")}
    cut = conn.execute("SELECT body FROM raw_responses WHERE endpoint='/historical/cutoff'"
                       " ORDER BY id DESC LIMIT 1").fetchone()
    return {"categories": [dict(r) for r in cats], "raw_sources": [dict(r) for r in sources],
            "external": [dict(r) for r in ext], "totals": totals,
            "historical_cutoff": json.loads(zlib.decompress(cut[0])) if cut else None}


# ------------------------------------------------------------------ scoring
def _scored(conn, model: str | None = None, mode: str | None = None):
    q = "SELECT * FROM forecast_scores WHERE outcome IS NOT NULL"
    args = []
    if model:
        q += " AND model=?"
        args.append(model)
    if mode:
        q += " AND mode=?"
        args.append(mode)
    return conn.execute(q + " ORDER BY predicted_at", args).fetchall()


def calibration(conn, model: str = "market_mid", version: str | None = None, by_category=False) -> dict:
    rows = [r for r in _scored(conn, model) if version is None or r["model_version"] == version]
    groups: dict[str, list] = {}
    for r in rows:
        groups.setdefault(r["category"] or "unknown" if by_category else "all", []).append(r)
    out = {}
    for g, rs in groups.items():
        bins = []
        for lo, hi in zip(BUCKETS, BUCKETS[1:]):
            b = [r for r in rs if lo <= r["prob"] < hi]
            if not b:
                continue
            k = sum(int(r["outcome"]) for r in b)
            wl, wh = _wilson(k, len(b))
            bins.append({"lo": lo, "hi": min(hi, 1), "n": len(b), "mean_prob": sum(r["prob"] for r in b) / len(b),
                         "freq": k / len(b), "ci_lo": wl, "ci_hi": wh})
        out[g] = bins
    return out


def accuracy(conn) -> dict:
    rows = _scored(conn)
    out: dict = {"by_model": [], "by_category": [], "by_month": []}
    agg: dict = {}
    for r in rows:
        y = int(r["outcome"])
        keys = [("by_model", (r["model"], r["model_version"], r["mode"])),
                ("by_category", (r["model"], r["model_version"], r["category"] or "unknown")),
                ("by_month", (r["model"], r["model_version"],
                              datetime.fromtimestamp(r["predicted_at"], timezone.utc).strftime("%Y-%m")))]
        for kind, key in keys:
            a = agg.setdefault((kind, key), {"n": 0, "brier": 0.0, "mkt_brier": 0.0, "ll": 0.0, "mkt_ll": 0.0,
                                             "mkt_n": 0, "hits": 0})
            a["n"] += 1
            a["brier"] += r["brier"]
            a["ll"] += _ll(r["prob"], y)
            a["hits"] += (r["prob"] >= .5) == bool(y)
            if r["market_brier"] is not None:
                a["mkt_n"] += 1
                a["mkt_brier"] += r["market_brier"]
                a["mkt_ll"] += _ll(r["market_mid"], y)
    for (kind, key), a in agg.items():
        n, mn = a["n"], max(a["mkt_n"], 1)
        rec = {"model": key[0], "version": key[1], "key": key[2], "n": n,
               "brier": a["brier"] / n, "market_brier": a["mkt_brier"] / mn if a["mkt_n"] else None,
               "log_loss": a["ll"] / n, "market_log_loss": a["mkt_ll"] / mn if a["mkt_n"] else None,
               "hit_rate": a["hits"] / n}
        rec["brier_skill_vs_market"] = (1 - rec["brier"] / rec["market_brier"]) if rec["market_brier"] else None
        out[kind].append(rec)
    for v in out.values():
        v.sort(key=lambda r: (r["model"], str(r["version"]), str(r["key"])))
    return out


def chrono_split_eval(conn, version: str = "1:h6", train_frac: float = 0.7) -> dict:
    """Fit a logit recalibration on the earliest 70% (by prediction time), test on the latest 30%.
    The gap rule drops test rows predicted before the last training label was public."""
    rows = [r for r in _scored(conn, "market_mid") if r["model_version"] == version and r["mode"] == "backtest"]
    if len(rows) < 100:
        return {"n": len(rows), "note": "not enough resolved backtest forecasts"}
    cut = int(len(rows) * train_frac)
    train, test = rows[:cut], rows[cut:]
    last_label = max(r["settlement_ts"] for r in train)
    test = [r for r in test if r["predicted_at"] > last_label]
    out = {"train_n": len(train), "test_n": len(test), "by_category": {}}
    cats = sorted({r["category"] or "unknown" for r in rows})
    for cat in ["ALL"] + cats:
        tr = [r for r in train if cat == "ALL" or (r["category"] or "unknown") == cat]
        te = [r for r in test if cat == "ALL" or (r["category"] or "unknown") == cat]
        if len(tr) < 50 or len(te) < 30:
            continue
        a, b, cov = fit_logistic([logit(r["market_mid"]) for r in tr], [int(r["outcome"]) for r in tr])
        mb = sum((r["market_mid"] - r["outcome"]) ** 2 for r in te) / len(te)
        rb = sum((sigmoid(a + b * logit(r["market_mid"])) - r["outcome"]) ** 2 for r in te) / len(te)
        se_b = math.sqrt(cov[1][1]) if cov else None
        out["by_category"][cat] = {
            "train_n": len(tr), "test_n": len(te), "intercept": a, "slope": b, "slope_se": se_b,
            "market_brier_test": mb, "recal_brier_test": rb, "improvement": mb - rb,
            "reading": ("favourites under-priced / longshots over-priced" if b > 1 else
                        "favourites over-priced / longshots under-priced") +
                       (" (significant)" if se_b and abs(b - 1) > 2 * se_b else " (not significant)")}
    return out


def liquidity(conn) -> list[dict]:
    rows = _scored(conn, "market_mid")
    bands = [(0, .02), (.02, .05), (.05, .10), (.10, 1.01)]
    out = []
    for lo, hi in bands:
        b = [r for r in rows if r["market_ask"] is not None and lo <= r["market_ask"] - r["market_bid"] < hi]
        if b:
            out.append({"spread_lo": lo, "spread_hi": hi, "n": len(b),
                        "brier": sum(r["brier"] for r in b) / len(b),
                        "mean_abs_err": sum(abs(r["prob"] - r["outcome"]) for r in b) / len(b)})
    return out


def pre_resolution(conn, offsets=(48, 24, 12, 6, 3, 1)) -> list[dict]:
    """Brier of the exchange mid at fixed offsets before the scheduled expiry, same markets for all."""
    rows = conn.execute("""SELECT ticker, expected_expiration_ts AS ex, settlement_ts AS st, result FROM k_markets
                           WHERE result IN ('yes','no') AND expected_expiration_ts IS NOT NULL AND is_mve=0
                           AND EXISTS (SELECT 1 FROM k_candles c WHERE c.ticker=k_markets.ticker AND period_min=60)
                           LIMIT 20000""").fetchall()
    per = {h: [] for h in offsets}
    for m in rows:
        mids = {}
        for h in offsets:
            t = m["ex"] - h * 3600
            if m["st"] <= t:
                break
            c = conn.execute("SELECT bid_close b, ask_close a FROM k_candles WHERE ticker=? AND period_min=60"
                             " AND end_ts<=? AND end_ts>? ORDER BY end_ts DESC LIMIT 1",
                             (m["ticker"], t, t - 6 * 3600)).fetchone()
            if not c or c["b"] is None or c["a"] is None or not 0 < c["b"] < c["a"]:
                break
            mids[h] = (c["b"] + c["a"]) / 2
        if len(mids) == len(offsets):
            y = m["result"] == "yes"
            for h, p in mids.items():
                per[h].append((p - y) ** 2)
    return [{"hours_before": h, "n": len(v), "brier": sum(v) / len(v) if v else None} for h, v in per.items()]


def kalshi_fee(p: float, contracts: float = 1, rate: float = 0.07) -> float:
    return math.ceil(rate * contracts * p * (1 - p) * 100) / 100


def related_contracts(conn, min_gap: float = 0.0) -> list[dict]:
    """Mutually exclusive events (exactly one YES): sum of YES asks < $1 or sum of YES bids > $1."""
    out = []
    evs = conn.execute("""SELECT e.event_ticker, e.title, COUNT(*) n, SUM(m.yes_ask) sa, SUM(m.yes_bid) sb,
                          SUM(m.yes_ask IS NULL OR m.yes_ask<=0) missing
                          FROM k_events e JOIN k_markets m ON m.event_ticker=e.event_ticker
                          WHERE e.mutually_exclusive=1 AND m.status='active'
                          GROUP BY e.event_ticker HAVING n>=2""").fetchall()
    for e in evs:
        if e["missing"]:
            continue
        legs = conn.execute("SELECT ticker, yes_bid, yes_ask FROM k_markets WHERE event_ticker=? AND status='active'",
                            (e["event_ticker"],)).fetchall()
        fee_buy = sum(kalshi_fee(l["yes_ask"]) for l in legs)
        fee_sell = sum(kalshi_fee(l["yes_bid"] or 0) for l in legs)
        buy_all = 1 - e["sa"] - fee_buy
        sell_all = (e["sb"] or 0) - 1 - fee_sell
        if max(buy_all, sell_all) > min_gap:
            out.append({"event": e["event_ticker"], "title": e["title"], "legs": e["n"],
                        "sum_yes_ask": round(e["sa"], 4), "sum_yes_bid": round(e["sb"] or 0, 4),
                        "edge_buy_all_yes": round(buy_all, 4), "edge_sell_all_yes": round(sell_all, 4)})
    # quoted top-of-book only: sizes can be tiny; treat as leads to verify, not free money
    return sorted(out, key=lambda r: -max(r["edge_buy_all_yes"], r["edge_sell_all_yes"]))


def event_study(conn, doc_source="fed", doc_kind="monetary", category="Economics",
                windows=(1, 6, 24)) -> dict:
    docs = conn.execute("SELECT * FROM ext_documents WHERE source=? AND kind=? AND published_at IS NOT NULL",
                        (doc_source, doc_kind)).fetchall()
    moves = {w: [] for w in windows}
    for d in docs:
        t0 = d["published_at"]
        mkts = conn.execute("""SELECT m.ticker FROM k_markets m JOIN k_series s ON s.ticker=m.series_ticker
                               WHERE s.category=? AND m.open_ts<? AND COALESCE(m.settlement_ts, 9e18)>?""",
                            (category, t0 - 3600, t0 + max(windows) * 3600)).fetchall()
        for m in mkts:
            pre = conn.execute("SELECT bid_close b, ask_close a FROM k_candles WHERE ticker=? AND period_min=60"
                               " AND end_ts<=? ORDER BY end_ts DESC LIMIT 1", (m[0], t0)).fetchone()
            if not pre or not pre["b"] or not pre["a"]:
                continue
            p0 = (pre["b"] + pre["a"]) / 2
            for w in windows:
                post = conn.execute("SELECT bid_close b, ask_close a FROM k_candles WHERE ticker=? AND period_min=60"
                                    " AND end_ts<=? AND end_ts>? ORDER BY end_ts DESC LIMIT 1",
                                    (m[0], t0 + w * 3600, t0)).fetchone()
                if post and post["b"] and post["a"]:
                    moves[w].append(abs((post["b"] + post["a"]) / 2 - p0))
    return {"documents": len(docs), "windows": [
        {"hours_after": w, "n": len(v), "mean_abs_move": sum(v) / len(v) if v else None} for w, v in moves.items()]}


def independent_vs_exchange(conn) -> list[dict]:
    acc = accuracy(conn)["by_model"]
    return [r for r in acc if r["model"] != "market_mid"]


def full_report(conn) -> dict:
    return {"generated_at": time.time(), "coverage": coverage(conn), "accuracy": accuracy(conn),
            "calibration": calibration(conn, by_category=True), "chrono_split": chrono_split_eval(conn),
            "liquidity": liquidity(conn), "pre_resolution": pre_resolution(conn),
            "related_contracts": related_contracts(conn)[:25], "event_study_fed": event_study(conn),
            "independent_vs_exchange": independent_vs_exchange(conn)}


# ------------------------------------------------------------------ integrity
def verify(conn, sample: int = 2000) -> dict:
    issues = []
    bad = 0
    rows = conn.execute("SELECT id, sha256, body FROM raw_responses ORDER BY RANDOM() LIMIT ?", (sample,)).fetchall()
    for r in rows:
        if hashlib.sha256(zlib.decompress(r["body"])).hexdigest() != r["sha256"]:
            bad += 1
    if bad:
        issues.append(f"{bad} raw responses fail checksum")
    orphan = {}
    for t in ("k_markets", "k_candles", "k_trades", "k_book_snapshots", "ext_observations", "ext_documents",
              "ext_market_prices", "p_fills"):
        orphan[t] = conn.execute(f"SELECT COUNT(*) FROM {t} WHERE raw_id IS NULL OR raw_id NOT IN"
                                 f" (SELECT id FROM raw_responses)").fetchone()[0]
        if orphan[t]:
            issues.append(f"{t}: {orphan[t]} rows without raw lineage")
    untracked = conn.execute("SELECT COUNT(*) FROM raw_responses r WHERE http_status < 400 AND source != 'kalshi_ws'"
                             " AND NOT EXISTS (SELECT 1 FROM transform_log t WHERE t.raw_id=r.id)").fetchone()[0]
    lookahead = 0
    for f in conn.execute("SELECT predicted_at, inputs FROM forecasts"):
        for i in json.loads(f["inputs"] or "[]"):
            if i.get("available_at") is not None and i["available_at"] > f["predicted_at"]:
                lookahead += 1
    if lookahead:
        issues.append(f"{lookahead} forecast inputs newer than their prediction time")
    leaked_labels = conn.execute("""SELECT COUNT(*) FROM forecasts f JOIN k_markets m ON m.ticker=f.ticker
                                    WHERE m.settlement_ts IS NOT NULL AND f.predicted_at >= m.settlement_ts""").fetchone()[0]
    if leaked_labels:
        issues.append(f"{leaked_labels} forecasts made after their market settled")
    triggers = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
    need = {"forecasts_no_update", "forecasts_no_delete", "raw_no_update", "raw_no_delete", "forecasts_no_lookahead"}
    if need - triggers:
        issues.append(f"missing immutability triggers: {sorted(need - triggers)}")
    return {"ok": not issues, "issues": issues, "raw_checked": len(rows), "orphans": orphan,
            "raw_without_transform": untracked, "forecasts_checked":
                conn.execute("SELECT COUNT(*) FROM forecasts").fetchone()[0]}


# ------------------------------------------------------------------ text rendering
def _f(v, d=4):
    return "-" if v is None else (f"{v:.{d}f}" if isinstance(v, float) else str(v))


def render_text(rep: dict) -> str:
    out = []
    cov = rep.get("coverage")
    if cov:
        out.append("COVERAGE")
        out.append("  " + ", ".join(f"{k}={v:,}" for k, v in cov["totals"].items()))
        if cov.get("historical_cutoff"):
            out.append(f"  historical cutoff: {cov['historical_cutoff']}")
        out.append(f"  {'category':28} {'markets':>9} {'settled':>9} {'candles':>9} {'trades':>9}")
        for c in cov["categories"]:
            out.append(f"  {c['category'][:28]:28} {c['markets']:>9,} {c['settled'] or 0:>9,} "
                       f"{c['with_candles'] or 0:>9,} {c['with_trades'] or 0:>9,}")
        out.append("  external sources:")
        for e in cov["external"]:
            out.append(f"    {e['source']:22} rows={e['rows']:>7,}  newest="
                       f"{datetime.fromtimestamp(e['newest'], timezone.utc):%Y-%m-%d %H:%M}Z")
    if "accuracy" in rep:
        out.append("\nACCURACY (resolved forecasts)")
        for r in rep["accuracy"]["by_model"]:
            out.append(f"  {r['model']:18} v{r['version']:8} {r['key']:9} n={r['n']:>6}  brier={_f(r['brier'])}"
                       f"  market={_f(r['market_brier'])}  skill={_f(r['brier_skill_vs_market'])}")
    cs = rep.get("chrono_split")
    if cs and cs.get("by_category"):
        out.append(f"\nOUT-OF-SAMPLE RECALIBRATION (train {cs['train_n']}, test {cs['test_n']}, chronological)")
        for cat, r in cs["by_category"].items():
            out.append(f"  {cat:24} slope={r['slope']:.3f}±{_f(r['slope_se'],3)}  test brier mkt={r['market_brier_test']:.4f}"
                       f" recal={r['recal_brier_test']:.4f}  {r['reading']}")
    if rep.get("pre_resolution"):
        out.append("\nPRICE ACCURACY BEFORE EXPIRY (same markets at each offset)")
        for r in rep["pre_resolution"]:
            out.append(f"  {r['hours_before']:>3}h  n={r['n']:>6}  brier={_f(r['brier'])}")
    if rep.get("liquidity"):
        out.append("\nSPREAD vs ERROR")
        for r in rep["liquidity"]:
            out.append(f"  spread {r['spread_lo']:.2f}-{r['spread_hi']:.2f}  n={r['n']:>6}  brier={r['brier']:.4f}")
    if rep.get("related_contracts") is not None:
        out.append(f"\nRELATED-CONTRACT GAPS (top of book, after fees): {len(rep['related_contracts'])}")
        for r in rep["related_contracts"][:10]:
            out.append(f"  {r['event']:40} legs={r['legs']} sum_ask={r['sum_yes_ask']} sum_bid={r['sum_yes_bid']}"
                       f" buy_all={r['edge_buy_all_yes']:+.3f} sell_all={r['edge_sell_all_yes']:+.3f}")
    if rep.get("event_study_fed"):
        es = rep["event_study_fed"]
        out.append(f"\nFED RELEASE EVENT STUDY ({es['documents']} releases, Economics markets)")
        for w in es["windows"]:
            out.append(f"  +{w['hours_after']}h  n={w['n']}  mean |move|={_f(w['mean_abs_move'])}")
    return "\n".join(out)
