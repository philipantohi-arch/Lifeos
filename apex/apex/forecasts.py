"""Forecast database writers and baseline models.

record() is the only writer. Rows are immutable (DB triggers) and every input is checked against
the prediction timestamp. A new model version writes new rows; old predictions are never touched.

Backtest anchoring (look-ahead control)
  A backtest forecast for market m is made at  T = anchor(m) - horizon  where anchor is
  m.expected_expiration_ts, a time fixed when the market was listed (not its actual settlement
  time, which would leak when the event happened). Markets already settled by T are skipped,
  which is itself information available at T.

Walk-forward models
  Recalibration models are refit per calendar month using only markets that settled before
  (month_start - horizon), so every training label was public before every prediction it feeds.
"""
from __future__ import annotations

import math
import time
from datetime import datetime, timezone

from .pit import LookAheadError, PITContext


def record(conn, ctx: PITContext, ticker: str, prob: float, model: str, version: str,
           lo: float | None = None, hi: float | None = None, quote: dict | None = None,
           mode: str = "live") -> int | None:
    if not 0 <= prob <= 1:
        raise ValueError("prob out of range")
    for i in ctx.inputs:
        if i["available_at"] > ctx.t:
            raise LookAheadError(i)
    if mode == "live" and ctx.t > time.time() + 1:
        raise LookAheadError("live forecast cannot be dated in the future")
    inputs, digest = ctx.inputs_json()
    cur = conn.execute(
        "INSERT OR IGNORE INTO forecasts (ticker, predicted_at, prob, prob_lo, prob_hi, model, model_version,"
        " mode, market_bid, market_ask, market_mid, market_ts, inputs, inputs_sha256, created_at)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (ticker, ctx.t, prob, lo, hi, model, version, mode,
         quote and quote["bid"], quote and quote["ask"], quote and quote["mid"], quote and quote["at"],
         inputs, digest, time.time()))
    return cur.lastrowid if cur.rowcount else None


# ------------------------------------------------------------------ math
def logit(p: float) -> float:
    p = min(max(p, 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def sigmoid(x: float) -> float:
    return 1 / (1 + math.exp(-x)) if x > -700 else 0.0


def fit_logistic(xs: list[float], ys: list[int], prior: tuple[float, float] = (0.0, 1.0),
                 strength: float = 20.0, iters: int = 30):
    """y ~ sigmoid(a + b*x) with a Gaussian prior centered on `prior` (ridge toward identity).
    Returns (a, b, cov) where cov is the 2x2 posterior covariance (inverse Hessian)."""
    a, b = prior
    h = [[0.0, 0.0], [0.0, 0.0]]
    for _ in range(iters):
        g0 = -strength * (a - prior[0])
        g1 = -strength * (b - prior[1])
        h = [[strength, 0.0], [0.0, strength]]
        for x, y in zip(xs, ys):
            p = sigmoid(a + b * x)
            w = p * (1 - p)
            g0 += y - p
            g1 += (y - p) * x
            h[0][0] += w
            h[0][1] += w * x
            h[1][1] += w * x * x
        h[1][0] = h[0][1]
        det = h[0][0] * h[1][1] - h[0][1] ** 2
        if det <= 0:
            break
        da = (h[1][1] * g0 - h[0][1] * g1) / det
        db = (-h[1][0] * g0 + h[0][0] * g1) / det
        a, b = a + da, b + db
        if abs(da) + abs(db) < 1e-8:
            break
    det = h[0][0] * h[1][1] - h[0][1] ** 2
    cov = [[h[1][1] / det, -h[0][1] / det], [-h[1][0] / det, h[0][0] / det]] if det > 0 else None
    return a, b, cov


def predict_interval(a, b, cov, x, z=1.645):
    eta = a + b * x
    if not cov:
        return sigmoid(eta), None, None
    var = cov[0][0] + 2 * x * cov[0][1] + x * x * cov[1][1]
    se = math.sqrt(max(var, 0))
    return sigmoid(eta), sigmoid(eta - z * se), sigmoid(eta + z * se)


# ------------------------------------------------------------------ backtests
def _candidates(conn, where: str, args: tuple):
    return conn.execute(
        f"SELECT m.ticker, m.expected_expiration_ts, m.settlement_ts, m.series_ticker, s.category"
        f" FROM k_markets m LEFT JOIN k_series s ON s.ticker=m.series_ticker"
        f" WHERE m.result IN ('yes','no') AND m.expected_expiration_ts IS NOT NULL AND m.is_mve=0"
        f" AND EXISTS (SELECT 1 FROM k_candles c WHERE c.ticker=m.ticker AND c.period_min=60) AND {where}"
        f" ORDER BY m.expected_expiration_ts", args).fetchall()


def backtest_market_mid(conn, horizon_h: float = 6, where: str = "1=1", args: tuple = (), log=print) -> int:
    """Baseline 'the exchange is right': prob = mid quote at T. Model market_mid v1."""
    n = 0
    for m in _candidates(conn, where, args):
        t = m["expected_expiration_ts"] - horizon_h * 3600
        if m["settlement_ts"] <= t:
            continue
        ctx = PITContext(conn, t)
        q = ctx.market_quote(m["ticker"])
        if not q:
            continue
        n += bool(record(conn, ctx, m["ticker"], q["mid"], "market_mid", f"1:h{horizon_h:g}",
                         q["bid"], q["ask"], q, mode="backtest"))
    conn.commit()
    if log:
        log(f"market_mid h={horizon_h}: {n} new backtest forecasts")
    return n


def backtest_recalibrated(conn, horizon_h: float = 6, where: str = "1=1", args: tuple = (),
                          min_train: int = 200, log=print) -> int:
    """Walk-forward per-category logit recalibration of the exchange mid. Model recal_mid v1."""
    version = f"1:h{horizon_h:g}"
    base = f"market_mid"
    rows = conn.execute(
        "SELECT f.ticker, f.predicted_at, f.market_mid, f.market_bid, f.market_ask, f.market_ts, f.inputs,"
        " m.result, m.settlement_ts, s.category FROM forecasts f JOIN k_markets m ON m.ticker=f.ticker"
        " LEFT JOIN k_series s ON s.ticker=m.series_ticker"
        " WHERE f.model=? AND f.model_version=? AND f.mode='backtest' ORDER BY f.predicted_at",
        (base, version)).fetchall()
    months: dict[str, list] = {}
    for r in rows:
        key = datetime.fromtimestamp(r["predicted_at"], timezone.utc).strftime("%Y-%m")
        months.setdefault(key, []).append(r)
    n = 0
    for key in sorted(months):
        month_start = datetime.strptime(key, "%Y-%m").replace(tzinfo=timezone.utc).timestamp()
        cutoff = month_start - horizon_h * 3600
        train = [r for r in rows if r["settlement_ts"] < cutoff and r["predicted_at"] < cutoff]
        if len(train) < min_train:
            continue
        xs = [logit(r["market_mid"]) for r in train]
        ys = [int(r["result"] == "yes") for r in train]
        ga, gb, gcov = fit_logistic(xs, ys)
        cat_fit: dict = {}
        for r in months[key]:
            if r["predicted_at"] < cutoff:
                continue
            cat = r["category"] or "unknown"
            if cat not in cat_fit:
                tr = [(logit(t["market_mid"]), int(t["result"] == "yes")) for t in train
                      if (t["category"] or "unknown") == cat]
                cat_fit[cat] = fit_logistic([x for x, _ in tr], [y for _, y in tr], prior=(ga, gb), strength=50) \
                    if len(tr) >= 30 else (ga, gb, gcov)
            a, b, cov = cat_fit[cat]
            p, lo, hi = predict_interval(a, b, cov, logit(r["market_mid"]))
            ctx = PITContext(conn, r["predicted_at"])
            ctx.inputs = [{"kind": "kalshi_quote", "available_at": r["market_ts"], "ticker": r["ticker"],
                           "mid": r["market_mid"]},
                          {"kind": "training_labels", "available_at": cutoff, "n": len(train),
                           "category": cat, "a": round(a, 4), "b": round(b, 4)}]
            q = {"bid": r["market_bid"], "ask": r["market_ask"], "mid": r["market_mid"], "at": r["market_ts"]}
            n += bool(record(conn, ctx, r["ticker"], p, "recal_mid", version, lo, hi, q, mode="backtest"))
    conn.commit()
    if log:
        log(f"recal_mid h={horizon_h}: {n} new backtest forecasts")
    return n


# ------------------------------------------------------------------ live forecasts
def live_sportsbook(conn, league: str = "nba", log=print) -> int:
    """Live forecast for Kalshi game markets = de-vigged sportsbook consensus, matched by date+team.
    Model sportsbook_devig v1. Requires a fresh `apex ext sportsbooks` run and live market quotes."""
    series = {"nba": "KXNBAGAME", "ncaab": "KXNCAAMBGAME", "nfl": "KXNFLGAME", "nhl": "KXNHLGAME",
              "ncaaf": "KXNCAAFGAME"}[league]
    now = time.time()
    books = conn.execute(
        "SELECT market_id, outcome, prob, meta, available_at FROM ext_market_prices"
        " WHERE source='sportsbook_consensus' AND available_at > ? AND json_extract(meta,'$.league')=?",
        (now - 3 * 3600, league)).fetchall()
    import json as _j
    by_team: dict[tuple[str, str], dict] = {}
    for b in books:
        meta = _j.loads(b["meta"])
        start = datetime.fromisoformat(meta["start"].replace("Z", "+00:00"))
        by_team[(start.strftime("%y%b%d").upper(), b["outcome"])] = dict(b)
    n = 0
    for m in conn.execute("SELECT ticker, event_ticker FROM k_markets WHERE series_ticker=? AND status='active'",
                          (series,)):
        ev = m["event_ticker"].split("-")[1]  # 26DEC20PHXMEM
        team = m["ticker"].rsplit("-", 1)[1]
        # Kalshi event dates are US-local; sportsbook start is UTC: try same and previous day
        date_code = ev[:7]
        hit = by_team.get((date_code, team))
        if hit is None:
            # UTC start may be the next calendar day for evening US games
            d = datetime.strptime(date_code, "%y%b%d")
            nxt = (d.replace(tzinfo=timezone.utc).timestamp() + 86400)
            hit = by_team.get((datetime.fromtimestamp(nxt, timezone.utc).strftime("%y%b%d").upper(), team))
        if hit is None:
            continue
        ctx = PITContext(conn, now)
        ctx._use("ext_price", hit["available_at"], source="sportsbook_consensus", market_id=hit["market_id"],
                 outcome=team, prob=hit["prob"])
        q = ctx.market_quote(m["ticker"], max_age=3600)
        n += bool(record(conn, ctx, m["ticker"], hit["prob"], "sportsbook_devig", "1", quote=q, mode="live"))
    conn.commit()
    if log:
        log(f"sportsbook_devig ({league}): {n} live forecasts")
    return n
