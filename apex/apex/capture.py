"""Permanent live data capture.

Two collectors, both raw-first:

1. RestCapture (no credentials needed). Each cycle:
   * markets changed since the last cycle (min_updated_ts) -> new listings, status changes,
     top-of-book / last-price changes, settlements  -> k_market_log (+ k_markets upsert)
   * order-book snapshots for the watched set (changed books only), stamped with a local
     monotonically increasing sequence number (seq_source='local')
   * every trade executed since the last cycle (min_ts) -> k_trades
   REST polling cannot see every intermediate book state; it records every *observed* state.

2. WebSocket capture (apex.ws): every orderbook_delta / trade / market lifecycle message with the
   exchange's own sid + seq. Kalshi requires an API key for websocket connections, so it runs only
   on the machine that holds the key file. Sequence gaps are detected and trigger a re-snapshot.
"""
from __future__ import annotations

import json
import time

from . import db
from .ingest_kalshi import V, market_row, ts, upsert_markets, upsert_trades
from .kalshi import Kalshi, num


def _levels(book: dict, side: str) -> list[list[float]]:
    rows = book.get(f"{side}_dollars") or book.get(side) or []
    out = []
    for p, q in rows:
        p = float(p)
        out.append([p / 100 if p > 1 else p, float(q)])
    return out


class RestCapture:
    def __init__(self, conn, k: Kalshi, watch_series: list[str] | None = None, top_n: int = 200,
                 include_mve: bool = False, log=print):
        self.conn, self.k, self.log = conn, k, log
        self.watch_series, self.top_n, self.include_mve = watch_series, top_n, include_mve
        st = db.get_state(conn, "capture")
        info = json.loads(st["info"]) if st and st["info"] else {}
        self.last_markets_ts = info.get("markets_ts", time.time() - 300)
        self.last_trade_ts = info.get("trade_ts", time.time() - 60)
        self.seq = info.get("seq", 0)
        self._book_sig: dict[str, str] = {}

    # ------------------------------------------------------------ market changes
    def poll_markets(self) -> int:
        start = int(self.last_markets_ts) - 5  # small overlap; dedup via state comparison
        params = {"limit": 1000, "min_updated_ts": start}
        if not self.include_mve:
            params["mve_filter"] = "exclude"
        cycle_ts, changes = time.time(), 0
        for items, raw_id, _ in self.k.paginate("/markets", "markets", params):
            for m in items:
                changes += self._diff(m, raw_id, cycle_ts)
            upsert_markets(self.conn, items, raw_id, "live")
        self.last_markets_ts = cycle_ts
        return changes

    def _diff(self, m: dict, raw_id: int, at: float) -> int:
        new = market_row(m, "live", raw_id)
        old = self.conn.execute("SELECT status, result, yes_bid, yes_ask, last_price FROM k_markets"
                                " WHERE ticker=?", (new["ticker"],)).fetchone()
        kinds = []
        if old is None:
            kinds.append("listed")
        else:
            if old["status"] != new["status"]:
                kinds.append("settled" if new["result"] in ("yes", "no") else "status")
            if (old["yes_bid"], old["yes_ask"], old["last_price"]) != (new["yes_bid"], new["yes_ask"], new["last_price"]):
                kinds.append("price")
        for kind in kinds:
            self.seq += 1
            self.conn.execute(
                "INSERT INTO k_market_log (ticker, observed_at, seq, kind, status, result, yes_bid, yes_ask,"
                " last_price, volume, open_interest, raw_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (new["ticker"], at, self.seq, kind, new["status"], new["result"], new["yes_bid"],
                 new["yes_ask"], new["last_price"], new["volume"], new["open_interest"], raw_id))
        return len(kinds)

    # ------------------------------------------------------------ trades
    def poll_trades(self) -> int:
        start = int(self.last_trade_ts) - 2
        n, newest = 0, self.last_trade_ts
        for items, raw_id, _ in self.k.paginate("/markets/trades", "trades", {"limit": 1000, "min_ts": start}):
            if not self.include_mve:
                items = [t for t in items if not t["ticker"].startswith("KXMVE")]
            n += upsert_trades(self.conn, items, raw_id)
            for t in items:
                newest = max(newest, ts(t["created_time"]))
        self.last_trade_ts = newest
        return n

    # ------------------------------------------------------------ books
    def watched(self) -> list[str]:
        q = "SELECT ticker FROM k_markets WHERE status='active'"
        args: list = []
        if self.watch_series:
            q += f" AND series_ticker IN ({','.join('?' * len(self.watch_series))})"
            args += self.watch_series
        if not self.include_mve:
            q += " AND is_mve=0"
        q += " ORDER BY volume DESC LIMIT ?"
        return [r[0] for r in self.conn.execute(q, args + [self.top_n])]

    def snapshot_book(self, ticker: str) -> bool:
        body, raw_id = self.k.get(f"/markets/{ticker}/orderbook", {"depth": 0})
        book = body.get("orderbook_fp") or body.get("orderbook") or {}
        yes, no = _levels(book, "yes"), _levels(book, "no")
        sig = json.dumps([yes, no])
        if self._book_sig.get(ticker) == sig:
            return False
        self._book_sig[ticker] = sig
        self.seq += 1
        self.conn.execute(
            "INSERT INTO k_book_snapshots (ticker, captured_at, seq, seq_source, yes_levels, no_levels,"
            " best_yes_bid, best_no_bid, yes_depth, no_depth, raw_id) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (ticker, time.time(), self.seq, "local", json.dumps(yes), json.dumps(no),
             max((p for p, _ in yes), default=None), max((p for p, _ in no), default=None),
             sum(q for _, q in yes), sum(q for _, q in no), raw_id))
        db.log_transform(self.conn, raw_id, "k_book_snapshots", V, 1)
        return True

    # ------------------------------------------------------------ loop
    def cycle(self, books: bool = True) -> dict:
        out = {"market_changes": self.poll_markets(), "trades": self.poll_trades(), "books": 0}
        self.conn.commit()
        if books:
            for t in self.watched():
                try:
                    out["books"] += self.snapshot_book(t)
                except Exception as e:  # one bad market must not stop capture
                    self.log(f"  ! book {t}: {e}")
            self.conn.commit()
        db.set_state(self.conn, "capture", None, info={
            "markets_ts": self.last_markets_ts, "trade_ts": self.last_trade_ts, "seq": self.seq})
        self.conn.commit()
        return out

    def run(self, interval: float = 30, book_every: int = 2, cycles: int | None = None):
        i = 0
        while cycles is None or i < cycles:
            t0 = time.time()
            try:
                r = self.cycle(books=(i % book_every == 0))
                self.log(f"[{time.strftime('%H:%M:%S')}] changes={r['market_changes']} "
                         f"trades={r['trades']} books={r['books']}")
            except Exception as e:
                self.log(f"[{time.strftime('%H:%M:%S')}] cycle failed: {e}")
            i += 1
            if cycles is None or i < cycles:
                time.sleep(max(0.0, interval - (time.time() - t0)))
