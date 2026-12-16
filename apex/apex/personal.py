"""Personal trading history: orders, fills, positions, settlements, fees, balance.

Two import paths, both raw-first:
  * API  (run on your own machine): KALSHI_PROD_KEY_ID + KALSHI_PROD_KEY_FILE env vars point at
    your key file. Only read-only portfolio endpoints are called. No key material is stored.
  * CSV  (no keys at all): the account-history export from kalshi.com. Column names are matched
    flexibly; the original file bytes are kept in raw_responses for audit.

Only trading fields are kept. Names, emails, addresses, bank details are never requested or stored.
"""
from __future__ import annotations

import csv
import io
import time

from . import db
from .ingest_kalshi import V, ts
from .kalshi import Kalshi


def money(d: dict, key: str) -> float | None:
    """Prefer '<key>_dollars' (dollar string); fall back to '<key>' in integer cents."""
    v = d.get(f"{key}_dollars")
    if v not in (None, ""):
        return float(v)
    v = d.get(key)
    return None if v in (None, "") else float(v) / 100.0


def count(d: dict, key: str) -> float | None:
    v = d.get(f"{key}_fp", d.get(key))
    return None if v in (None, "") else float(v)


def _fill(conn, f: dict, raw_id: int):
    side = f.get("side")
    price = money(f, "yes_price") if side == "yes" else money(f, "no_price")
    conn.execute("INSERT OR REPLACE INTO p_fills VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                 (f.get("fill_id") or f.get("trade_id"), f.get("order_id"), f.get("ticker") or f.get("market_ticker"),
                  side, f.get("action"), price, count(f, "count"), int(bool(f.get("is_taker"))),
                  money(f, "fee_cost"), ts(f.get("created_time")), raw_id))


def _order(conn, o: dict, raw_id: int):
    side = o.get("side")
    price = money(o, "yes_price") if side == "yes" else money(o, "no_price")
    fees = sum(x for x in (money(o, "taker_fees"), money(o, "maker_fees")) if x is not None) or None
    conn.execute("INSERT OR REPLACE INTO p_orders VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                 (o.get("order_id"), o.get("ticker"), side, o.get("action"), o.get("type"), o.get("status"),
                  price, count(o, "initial_count"), count(o, "fill_count"), count(o, "remaining_count"),
                  ts(o.get("created_time")), ts(o.get("last_update_time")), fees, raw_id))


def _settlement(conn, s: dict, raw_id: int):
    conn.execute("INSERT OR REPLACE INTO p_settlements VALUES (?,?,?,?,?,?,?,?,?,?)",
                 (s.get("ticker"), ts(s.get("settled_time")), s.get("market_result"),
                  count(s, "yes_count"), count(s, "no_count"), money(s, "yes_total_cost"),
                  money(s, "no_total_cost"), money(s, "revenue"), money(s, "fee_cost"), raw_id))


def import_api(conn, k: Kalshi, log=print) -> dict:
    out = {}
    jobs = [("/portfolio/fills", "fills", _fill), ("/historical/fills", "fills", _fill),
            ("/portfolio/orders", "orders", _order), ("/historical/orders", "orders", _order),
            ("/portfolio/settlements", "settlements", _settlement)]
    for path, key, fn in jobs:
        n = 0
        for items, raw_id, _ in k.paginate(path, key, {"limit": 200}, auth=True):
            for it in items:
                fn(conn, it, raw_id)
            db.log_transform(conn, raw_id, f"p:{key}", V, len(items))
            n += len(items)
        out[path] = n
        conn.commit()
    snap = time.time()
    for items, raw_id, _ in k.paginate("/portfolio/positions", "market_positions", {"limit": 200}, auth=True):
        for p in items:
            conn.execute("INSERT OR REPLACE INTO p_positions VALUES (?,?,?,?,?,?,?)",
                         (snap, p.get("ticker"), count(p, "position"), money(p, "market_exposure"),
                          money(p, "realized_pnl"), money(p, "fees_paid"), raw_id))
    bal, raw_id = k.get("/portfolio/balance", auth=True)
    conn.execute("INSERT OR REPLACE INTO p_balance VALUES (?,?,?,?)",
                 (snap, money(bal, "balance"), money(bal, "portfolio_value"), raw_id))
    conn.commit()
    if log:
        log(f"imported: {out}")
    return out


# ------------------------------------------------------------------ CSV export
ALIASES = {
    "ticker": ["ticker", "market_ticker", "market ticker", "contract", "market"],
    "side": ["side", "position", "direction"],
    "action": ["action", "type", "buy/sell"],
    "count": ["count", "contracts", "quantity", "qty", "shares"],
    "price": ["price", "avg price", "average price", "price (cents)", "yes price"],
    "fee": ["fee", "fees", "fee_cost", "trading fees"],
    "time": ["created_time", "time", "date", "timestamp", "created", "trade date"],
    "id": ["fill_id", "trade_id", "id", "order_id"],
}


def _col(header: list[str], name: str) -> int | None:
    low = [h.strip().lower() for h in header]
    for alias in ALIASES[name]:
        if alias in low:
            return low.index(alias)
    return None


def _price(v: str) -> float | None:
    v = (v or "").replace("$", "").replace("¢", "").strip()
    if not v:
        return None
    p = float(v)
    return p / 100 if p > 1 else p


def _time(v: str) -> float | None:
    v = (v or "").strip()
    if not v:
        return None
    try:
        return ts(v)
    except ValueError:
        from datetime import datetime
        for fmt in ("%m/%d/%Y %H:%M", "%m/%d/%Y %I:%M %p", "%m/%d/%Y", "%Y-%m-%d %H:%M:%S"):
            try:
                return datetime.strptime(v, fmt).timestamp()
            except ValueError:
                continue
    return None


def import_csv(conn, path: str, log=print) -> int:
    data = open(path, "rb").read()
    raw_id = db.store_raw(conn, "kalshi_csv", path.rsplit("/", 1)[-1], None, data, None)
    rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig"))))
    if not rows:
        return 0
    header, body = rows[0], rows[1:]
    idx = {k: _col(header, k) for k in ALIASES}
    if idx["ticker"] is None:
        raise ValueError(f"no ticker column found in {header}")
    g = lambda r, k: r[idx[k]] if idx[k] is not None and idx[k] < len(r) else ""
    n = 0
    for i, r in enumerate(body):
        if not any(r):
            continue
        fid = g(r, "id") or f"csv:{raw_id}:{i}"
        conn.execute("INSERT OR REPLACE INTO p_fills VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                     (fid, None, g(r, "ticker"), (g(r, "side") or "").lower() or None,
                      (g(r, "action") or "").lower() or None, _price(g(r, "price")),
                      float(g(r, "count") or 0) or None, None,
                      abs(float(g(r, "fee").replace("$", "") or 0)) if g(r, "fee") else None,
                      _time(g(r, "time")), raw_id))
        n += 1
    db.log_transform(conn, raw_id, "p:csv_fills", V, n)
    conn.commit()
    if log:
        unmatched = [k for k, v in idx.items() if v is None]
        log(f"imported {n} rows from {path}" + (f" (no column for: {', '.join(unmatched)})" if unmatched else ""))
    return n


def performance(conn) -> dict:
    """Per-market realized results from settlements (authoritative) plus fill-level fees."""
    rows = conn.execute("""
        SELECT s.ticker, s.result, s.revenue, COALESCE(s.yes_cost,0)+COALESCE(s.no_cost,0) AS cost,
               COALESCE(s.fee,0) AS fee, m.series_ticker, ser.category
        FROM p_settlements s LEFT JOIN k_markets m ON m.ticker=s.ticker
        LEFT JOIN k_series ser ON ser.ticker=m.series_ticker""").fetchall()
    out = {"markets": len(rows), "wins": 0, "cost": 0.0, "revenue": 0.0, "fees": 0.0, "by_category": {}}
    for r in rows:
        pnl = (r["revenue"] or 0) - r["cost"] - r["fee"]
        out["wins"] += pnl > 0
        out["cost"] += r["cost"]
        out["revenue"] += r["revenue"] or 0
        out["fees"] += r["fee"]
        c = out["by_category"].setdefault(r["category"] or "unknown", {"n": 0, "pnl": 0.0, "cost": 0.0})
        c["n"] += 1
        c["pnl"] += pnl
        c["cost"] += r["cost"]
    out["net_pnl"] = out["revenue"] - out["cost"] - out["fees"]
    out["roi"] = out["net_pnl"] / out["cost"] if out["cost"] else None
    return out
