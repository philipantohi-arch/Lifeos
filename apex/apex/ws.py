"""Kalshi websocket capture (requires an API key file on this machine and `pip install websockets`).

Subscribes to orderbook_delta, trade and market_lifecycle_v2 for the given tickers. Every message is
stored raw (source='kalshi_ws') with its receive time before parsing. Book deltas keep the
exchange's sid/seq; a gap in seq for a subscription is logged and forces a REST re-snapshot.
"""
from __future__ import annotations

import asyncio
import json
import time

from . import db
from .ingest_kalshi import V, ts
from .kalshi import PROD, Signer, num

WS_URL = "wss://api.elections.kalshi.com/trade-api/ws/v2"
WS_PATH = "/trade-api/ws/v2"


class SeqTracker:
    """Detects gaps in per-subscription sequence numbers."""

    def __init__(self):
        self.last: dict[int, int] = {}

    def check(self, sid: int, seq: int) -> bool:
        prev = self.last.get(sid)
        self.last[sid] = seq
        return prev is None or seq == prev + 1


def handle_message(conn, raw: str | bytes, tracker: SeqTracker, received_at: float | None = None) -> dict:
    received_at = received_at or time.time()
    body = raw.encode() if isinstance(raw, str) else raw
    msg = json.loads(body)
    typ = msg.get("type", "")
    raw_id = db.store_raw(conn, "kalshi_ws", typ or "unknown", {"sid": msg.get("sid")}, body, None, received_at)
    m, sid, seq = msg.get("msg") or {}, msg.get("sid"), msg.get("seq")
    gap = False
    if seq is not None and sid is not None:
        gap = not tracker.check(sid, seq)
    if typ == "orderbook_snapshot":
        yes = [[num(p), num(q)] for p, q in m.get("yes_dollars_fp", m.get("yes_dollars", m.get("yes", [])))]
        no = [[num(p), num(q)] for p, q in m.get("no_dollars_fp", m.get("no_dollars", m.get("no", [])))]
        conn.execute(
            "INSERT INTO k_book_snapshots (ticker, captured_at, seq, seq_source, yes_levels, no_levels,"
            " best_yes_bid, best_no_bid, yes_depth, no_depth, raw_id) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (m.get("market_ticker"), received_at, seq, "ws", json.dumps(yes), json.dumps(no),
             max((p for p, _ in yes), default=None), max((p for p, _ in no), default=None),
             sum(q for _, q in yes), sum(q for _, q in no), raw_id))
    elif typ == "orderbook_delta":
        price = num(m.get("price_dollars", m.get("price")))
        if price is not None and price > 1:
            price /= 100
        conn.execute("INSERT INTO k_book_deltas (ticker, received_at, sid, seq, side, price, delta, raw_id)"
                     " VALUES (?,?,?,?,?,?,?,?)",
                     (m.get("market_ticker"), received_at, sid, seq, m.get("side"), price,
                      num(m.get("delta_fp", m.get("delta"))), raw_id))
    elif typ == "trade":
        yp = num(m.get("yes_price_dollars", m.get("yes_price")))
        if yp is not None and yp > 1:
            yp /= 100
        conn.execute("INSERT OR IGNORE INTO k_trades VALUES (?,?,?,?,?,?,?,?)",
                     (m.get("trade_id"), m.get("market_ticker"), ts(m.get("ts")) or received_at, yp,
                      num(m.get("count_fp", m.get("count"))), m.get("taker_side"), 0, raw_id))
    elif typ.startswith("market_lifecycle"):
        conn.execute("INSERT INTO k_market_log (ticker, observed_at, seq, kind, status, result, raw_id)"
                     " VALUES (?,?,?,?,?,?,?)",
                     (m.get("market_ticker"), received_at, seq, "status", m.get("event_type"),
                      m.get("result"), raw_id))
    db.log_transform(conn, raw_id, f"ws:{typ}", V, 1)
    return {"type": typ, "gap": gap, "ticker": m.get("market_ticker")}


async def run(conn, signer: Signer, tickers: list[str], on_gap=None, log=print):
    import websockets  # optional dependency
    channels = ["orderbook_delta", "trade", "market_lifecycle_v2"]
    tracker = SeqTracker()
    backoff = 1
    while True:
        try:
            headers = signer.headers("GET", WS_PATH)
            async with websockets.connect(WS_URL, additional_headers=headers, ping_interval=10) as ws:
                await ws.send(json.dumps({"id": 1, "cmd": "subscribe",
                                          "params": {"channels": channels, "market_tickers": tickers}}))
                backoff, n = 1, 0
                async for raw in ws:
                    r = handle_message(conn, raw, tracker)
                    n += 1
                    if r["gap"]:
                        log(f"  ! seq gap on {r['ticker']}; re-snapshot")
                        if on_gap:
                            on_gap(r["ticker"])
                    if n % 200 == 0:
                        conn.commit()
        except Exception as e:  # reconnect forever
            conn.commit()
            log(f"  ws disconnected: {e}; reconnecting in {backoff}s")
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60)
