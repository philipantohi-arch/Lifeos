"""Point-in-time data access: the only sanctioned way to build forecast features.

Every accessor takes the prediction timestamp `t` and can only return facts whose
`available_at` (or candle end / trade time / capture time) is <= t. A PITContext records each
input it hands out, so the forecast row stores exactly what was known and when.
"""
from __future__ import annotations

import hashlib
import json


class LookAheadError(AssertionError):
    pass


class PITContext:
    def __init__(self, conn, t: float):
        self.conn, self.t = conn, float(t)
        self.inputs: list[dict] = []

    def _use(self, kind: str, available_at: float, **data):
        if available_at is None or available_at > self.t:
            raise LookAheadError(f"{kind} available at {available_at} > prediction time {self.t}")
        self.inputs.append({"kind": kind, "available_at": available_at, **data})

    # ------------------------------------------------------------ Kalshi prices
    def market_quote(self, ticker: str, period: int = 60, max_age: float = 6 * 3600) -> dict | None:
        """Latest observed quote at or before t (hourly candle close, or a captured book snapshot)."""
        c = self.conn.execute(
            "SELECT end_ts, bid_close, ask_close, p_close, volume FROM k_candles"
            " WHERE ticker=? AND period_min=? AND end_ts<=? ORDER BY end_ts DESC LIMIT 1",
            (ticker, period, self.t)).fetchone()
        b = self.conn.execute(
            "SELECT captured_at, best_yes_bid, best_no_bid FROM k_book_snapshots"
            " WHERE ticker=? AND captured_at<=? ORDER BY captured_at DESC LIMIT 1", (ticker, self.t)).fetchone()
        best = None
        if c and c["bid_close"] is not None and c["ask_close"] is not None:
            best = {"at": float(c["end_ts"]), "bid": c["bid_close"], "ask": c["ask_close"],
                    "last": c["p_close"], "src": "candle"}
        if b and b["best_yes_bid"] is not None and b["best_no_bid"] is not None and \
                (best is None or b["captured_at"] > best["at"]):
            best = {"at": b["captured_at"], "bid": b["best_yes_bid"], "ask": round(1 - b["best_no_bid"], 4),
                    "last": None, "src": "book"}
        if best is None or self.t - best["at"] > max_age:
            return None
        if not (0 < best["bid"] < best["ask"] <= 1):  # empty or crossed book: no usable quote
            return None
        best["mid"] = (best["bid"] + best["ask"]) / 2
        self._use("kalshi_quote", best["at"], ticker=ticker, **{k: best[k] for k in ("bid", "ask", "src")})
        return best

    def price_at_offsets(self, ticker: str, hours: list[float]) -> dict[float, float | None]:
        out = {}
        for h in hours:
            r = self.conn.execute(
                "SELECT end_ts, bid_close, ask_close FROM k_candles WHERE ticker=? AND period_min=60"
                " AND end_ts<=? ORDER BY end_ts DESC LIMIT 1", (ticker, self.t - h * 3600)).fetchone()
            if r and r["bid_close"] and r["ask_close"] and r["bid_close"] < r["ask_close"]:
                self._use("kalshi_candle", float(r["end_ts"]), ticker=ticker, offset_h=h)
                out[h] = (r["bid_close"] + r["ask_close"]) / 2
            else:
                out[h] = None
        return out

    # ------------------------------------------------------------ external
    def observation(self, source: str, series_id: str) -> dict | None:
        r = self.conn.execute(
            "SELECT * FROM ext_observations WHERE source=? AND series_id=? AND available_at<=?"
            " ORDER BY period DESC, available_at DESC LIMIT 1", (source, series_id, self.t)).fetchone()
        if not r:
            return None
        self._use("observation", r["available_at"], source=source, series_id=series_id, period=r["period"],
                  value=r["value"], vintage=r["vintage"], id=r["id"])
        return dict(r)

    def ext_price(self, source: str, market_id: str, outcome: str, max_age: float = 3 * 3600) -> dict | None:
        r = self.conn.execute(
            "SELECT * FROM ext_market_prices WHERE source=? AND market_id=? AND outcome=? AND available_at<=?"
            " ORDER BY available_at DESC LIMIT 1", (source, market_id, outcome, self.t)).fetchone()
        if not r or self.t - r["available_at"] > max_age:
            return None
        self._use("ext_price", r["available_at"], source=source, market_id=market_id, outcome=outcome,
                  prob=r["prob"], id=r["id"])
        return dict(r)

    def documents(self, source: str, since: float, kind: str | None = None) -> list[dict]:
        q = "SELECT * FROM ext_documents WHERE source=? AND available_at<=? AND available_at>=?"
        args = [source, self.t, since]
        if kind:
            q += " AND kind=?"
            args.append(kind)
        rows = [dict(r) for r in self.conn.execute(q + " ORDER BY available_at", args)]
        for r in rows:
            self._use("document", r["available_at"], source=source, doc_id=r["doc_id"])
        return rows

    def settled_before(self, where: str = "1=1", args: tuple = ()) -> list:
        """Outcomes known at t (settlement strictly before t) - the only legal training labels."""
        return self.conn.execute(
            f"SELECT * FROM k_markets WHERE result IN ('yes','no') AND settlement_ts < ? AND {where}",
            (self.t, *args)).fetchall()

    # ------------------------------------------------------------ record
    def inputs_json(self) -> tuple[str, str]:
        s = json.dumps(self.inputs, sort_keys=True, default=str)
        return s, hashlib.sha256(s.encode()).hexdigest()
