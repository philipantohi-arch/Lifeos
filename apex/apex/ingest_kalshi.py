"""Kalshi historical backfill: series -> events -> markets -> candlesticks -> trades.

Every page is stored raw first (by the Fetcher), then parsed here with a versioned transform
logged in transform_log. Jobs are resumable: cursors are checkpointed in sync_state after each page.
"""
from __future__ import annotations

import json
import time
from datetime import datetime

from . import db
from .kalshi import Kalshi, num

V = "1"  # transform version; bump when parsing logic changes


def ts(v) -> float | None:
    if v in (None, ""):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    return datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()


# ------------------------------------------------------------------ transforms
def upsert_series(conn, items: list[dict], raw_id: int) -> int:
    now = time.time()
    for s in items:
        conn.execute(
            "INSERT INTO k_series VALUES (?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(ticker) DO UPDATE SET"
            " title=excluded.title, category=excluded.category, frequency=excluded.frequency,"
            " tags=excluded.tags, fee_type=excluded.fee_type, fee_multiplier=excluded.fee_multiplier,"
            " settlement_sources=excluded.settlement_sources, contract_url=excluded.contract_url,"
            " raw_id=excluded.raw_id, last_seen=excluded.last_seen",
            (s["ticker"], s.get("title"), s.get("category"), s.get("frequency"),
             json.dumps(s.get("tags") or []), s.get("fee_type"), num(s.get("fee_multiplier")),
             json.dumps(s.get("settlement_sources") or []), s.get("contract_url"), raw_id, now, now))
    db.log_transform(conn, raw_id, "k_series", V, len(items))
    return len(items)


def upsert_events(conn, items: list[dict], raw_id: int) -> int:
    now = time.time()
    for e in items:
        conn.execute(
            "INSERT INTO k_events VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(event_ticker) DO UPDATE SET"
            " title=excluded.title, sub_title=excluded.sub_title, category=excluded.category,"
            " raw_id=excluded.raw_id, last_seen=excluded.last_seen",
            (e["event_ticker"], e.get("series_ticker"), e.get("category"), e.get("title"),
             e.get("sub_title"), int(bool(e.get("mutually_exclusive"))), e.get("strike_date"),
             raw_id, now, now))
    db.log_transform(conn, raw_id, "k_events", V, len(items))
    return len(items)


def market_row(m: dict, tier: str, raw_id: int) -> dict:
    ev = m.get("event_ticker") or ""
    return dict(
        ticker=m["ticker"], event_ticker=ev, series_ticker=ev.split("-")[0] or None,
        market_type=m.get("market_type"), title=m.get("title"), yes_sub_title=m.get("yes_sub_title"),
        no_sub_title=m.get("no_sub_title"), rules_primary=m.get("rules_primary"),
        rules_secondary=m.get("rules_secondary"), strike_type=m.get("strike_type"),
        floor_strike=num(m.get("floor_strike")), cap_strike=num(m.get("cap_strike")),
        created_ts=ts(m.get("created_time")), open_ts=ts(m.get("open_time")),
        close_ts=ts(m.get("close_time")), expected_expiration_ts=ts(m.get("expected_expiration_time")),
        settlement_ts=ts(m.get("settlement_ts")), status=m.get("status"),
        result=m.get("result") or None,
        settlement_value=num(m.get("settlement_value_dollars", m.get("settlement_value"))),
        expiration_value=m.get("expiration_value") or None,
        volume=num(m.get("volume_fp", m.get("volume"))),
        open_interest=num(m.get("open_interest_fp", m.get("open_interest"))),
        last_price=num(m.get("last_price_dollars")), yes_bid=num(m.get("yes_bid_dollars")),
        yes_ask=num(m.get("yes_ask_dollars")),
        is_mve=int(bool(m.get("mve_collection_ticker") or m.get("mve_selected_legs"))),
        tier=tier, raw_id=raw_id)


MARKET_COLS = list(market_row({"ticker": "x"}, "live", 0).keys())


def upsert_markets(conn, items: list[dict], raw_id: int, tier: str) -> int:
    now = time.time()
    cols = MARKET_COLS + ["first_seen", "last_seen"]
    upd = ",".join(f"{c}=excluded.{c}" for c in MARKET_COLS if c != "ticker") + ",last_seen=excluded.last_seen"
    sql = (f"INSERT INTO k_markets ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})"
           f" ON CONFLICT(ticker) DO UPDATE SET {upd}")
    for m in items:
        r = market_row(m, tier, raw_id)
        conn.execute(sql, [r[c] for c in MARKET_COLS] + [now, now])
    db.log_transform(conn, raw_id, f"k_markets:{tier}", V, len(items))
    return len(items)


def _ohlc(block: dict | None, field: str):
    block = block or {}
    return num(block.get(f"{field}_dollars", block.get(field)))


def upsert_candles(conn, ticker: str, period: int, items: list[dict], raw_id: int) -> int:
    for c in items:
        p, b, a = c.get("price") or {}, c.get("yes_bid") or {}, c.get("yes_ask") or {}
        conn.execute(
            "INSERT OR REPLACE INTO k_candles VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (ticker, period, int(c["end_period_ts"]), _ohlc(p, "open"), _ohlc(p, "high"),
             _ohlc(p, "low"), _ohlc(p, "close"), _ohlc(p, "mean"), _ohlc(b, "close"),
             _ohlc(a, "close"), _ohlc(b, "high"), _ohlc(a, "low"),
             num(c.get("volume_fp", c.get("volume"))),
             num(c.get("open_interest_fp", c.get("open_interest"))), raw_id))
    db.log_transform(conn, raw_id, "k_candles", V, len(items))
    return len(items)


def upsert_trades(conn, items: list[dict], raw_id: int) -> int:
    for t in items:
        conn.execute(
            "INSERT OR IGNORE INTO k_trades VALUES (?,?,?,?,?,?,?,?)",
            (t["trade_id"], t["ticker"], ts(t["created_time"]),
             num(t.get("yes_price_dollars", t.get("yes_price"))),
             num(t.get("count_fp", t.get("count"))), t.get("taker_side"),
             int(bool(t.get("is_block_trade"))), raw_id))
    db.log_transform(conn, raw_id, "k_trades", V, len(items))
    return len(items)


# ------------------------------------------------------------------ jobs
def _run_paged(conn, k: Kalshi, job: str, path: str, key: str, params: dict, handler,
               restart: bool = False, max_pages: int | None = None, log=print) -> int:
    st = db.get_state(conn, job)
    if st and st["done"] and not restart:
        return 0
    cursor = None if restart or not st else st["cursor"]
    total = 0
    for items, raw_id, nxt in k.paginate(path, key, params, cursor=cursor, max_pages=max_pages):
        total += handler(items, raw_id)
        db.set_state(conn, job, nxt, done=nxt is None)
        conn.commit()
    if total and log:
        log(f"  {job}: {total} rows")
    return total


def backfill_series(conn, k: Kalshi, restart=True, log=print) -> int:
    return _run_paged(conn, k, "series", "/series", "series", {"limit": 1000},
                      lambda it, r: upsert_series(conn, it, r), restart=restart, log=log)


def backfill_markets(conn, k: Kalshi, series: str | None = None, include_mve: bool = False,
                     restart: bool = False, max_pages: int | None = None, log=print) -> int:
    """Both partitions. series=None walks every market (MVE combos excluded unless include_mve)."""
    base = {"limit": 1000}
    if series:
        base["series_ticker"] = series
    elif not include_mve:
        base["mve_filter"] = "exclude"
    tag = series or ("all" if include_mve else "all-nomve")
    n = _run_paged(conn, k, f"markets:hist:{tag}", "/historical/markets", "markets", base,
                   lambda it, r: upsert_markets(conn, it, r, "historical"),
                   restart=restart, max_pages=max_pages, log=log)
    # the live partition changes continuously, so it is always re-walked from the start
    n += _run_paged(conn, k, f"markets:live:{tag}", "/markets", "markets", base,
                    lambda it, r: upsert_markets(conn, it, r, "live"),
                    restart=True, max_pages=max_pages, log=log)
    if series:
        _run_paged(conn, k, f"events:{tag}", "/events", "events", {"limit": 200, "series_ticker": series},
                   lambda it, r: upsert_events(conn, it, r), restart=True, log=None)
    conn.commit()
    return n


def backfill_candles(conn, k: Kalshi, ticker: str, period: int = 60, log=None) -> int:
    m = conn.execute("SELECT * FROM k_markets WHERE ticker=?", (ticker,)).fetchone()
    if not m:
        raise KeyError(ticker)
    start = int(m["open_ts"] or m["created_ts"] or 0)
    end = int(min(m["settlement_ts"] or m["close_ts"] or time.time(), time.time()))
    if end <= start:
        return 0
    step = {1: 3 * 86400, 60: 180 * 86400, 1440: 3650 * 86400}[period]  # stay under page limits
    total, s = 0, start
    while s < end:
        e = min(s + step, end)
        params = {"start_ts": s, "end_ts": e, "period_interval": period}
        if m["tier"] == "historical":
            body, raw_id = k.get(f"/historical/markets/{ticker}/candlesticks", params)
        else:
            body, raw_id = k.get(f"/series/{m['series_ticker']}/markets/{ticker}/candlesticks", params)
        total += upsert_candles(conn, ticker, period, body.get("candlesticks") or [], raw_id)
        s = e
    db.set_state(conn, f"candles:{period}:{ticker}", None, done=bool(m["settlement_ts"]))
    conn.commit()
    return total


def backfill_trades(conn, k: Kalshi, ticker: str, max_pages: int | None = None) -> int:
    m = conn.execute("SELECT tier, settlement_ts FROM k_markets WHERE ticker=?", (ticker,)).fetchone()
    path = "/historical/trades" if m and m["tier"] == "historical" else "/markets/trades"
    n = _run_paged(conn, k, f"trades:{ticker}", path, "trades", {"ticker": ticker, "limit": 1000},
                   lambda it, r: upsert_trades(conn, it, r), restart=True, max_pages=max_pages, log=None)
    db.set_state(conn, f"trades:{ticker}", None, done=bool(m and m["settlement_ts"]))
    conn.commit()
    return n


def pending(conn, job_prefix: str, where: str = "1=1", limit: int = 1000) -> list[str]:
    """Settled markets matching `where` with no completed `job_prefix` job yet."""
    rows = conn.execute(
        f"SELECT m.ticker FROM k_markets m WHERE m.result IN ('yes','no') AND {where}"
        f" AND NOT EXISTS (SELECT 1 FROM sync_state s WHERE s.job = ? || m.ticker AND s.done=1)"
        f" ORDER BY m.settlement_ts DESC LIMIT ?", (job_prefix, limit)).fetchall()
    return [r[0] for r in rows]


def _candle_requests(m, period: int) -> list[tuple[str, dict]]:
    start = int(m["open_ts"] or m["created_ts"] or 0)
    end = int(min(m["settlement_ts"] or m["close_ts"] or time.time(), time.time()))
    step = {1: 3 * 86400, 60: 180 * 86400, 1440: 3650 * 86400}[period]
    out, s = [], start
    while s < end:
        e = min(s + step, end)
        path = (f"/historical/markets/{m['ticker']}/candlesticks" if m["tier"] == "historical"
                else f"/series/{m['series_ticker']}/markets/{m['ticker']}/candlesticks")
        out.append((path, {"start_ts": s, "end_ts": e, "period_interval": period}))
        s = e
    return out


def backfill_candles_parallel(conn, base: str, tickers: list[str], period: int = 60, workers: int = 6,
                              log=print) -> int:
    """Same result as backfill_candles, with network fetches in a thread pool. All database
    writes (raw first, then parsed rows) stay on the calling thread."""
    import json as _json
    from concurrent.futures import ThreadPoolExecutor
    from .http import Fetcher

    fetchers = [Fetcher(None, min_interval=0.05) for _ in range(workers)]

    def work(i_m):
        i, m = i_m
        f = fetchers[i % workers]
        res = []
        try:
            for path, params in _candle_requests(m, period):
                t0 = time.time()
                body, _ = f.get("kalshi", base + path, params, store=False)
                res.append((path, params, body, t0))
        except Exception as e:  # leave the market pending; it is retried on the next run
            if log:
                log(f"  ! {m['ticker']}: {str(e)[:120]}")
            return m["ticker"], None
        return m["ticker"], res

    rows = [conn.execute("SELECT * FROM k_markets WHERE ticker=?", (t,)).fetchone() for t in tickers]
    rows = [r for r in rows if r]
    total = done = 0
    with ThreadPoolExecutor(workers) as ex:
        for ticker, res in ex.map(work, enumerate(rows)):
            if res is None:
                continue
            for path, params, body, t0 in res:
                raw_id = db.store_raw(conn, "kalshi", path, params, body, 200, t0)
                total += upsert_candles(conn, ticker, period, _json.loads(body).get("candlesticks") or [], raw_id)
            db.set_state(conn, f"candles:{period}:{ticker}", None, done=True)
            done += 1
            if done % 250 == 0:
                conn.commit()
                if log:
                    log(f"  {done}/{len(rows)} markets, {total} candles")
    conn.commit()
    return total
