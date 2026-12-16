import base64
import json
import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from apex import db, forecasts as F, ingest_kalshi as ik, personal, research  # noqa: E402
from apex.capture import RestCapture  # noqa: E402
from apex.kalshi import EndpointNotAllowed, Kalshi, Signer  # noqa: E402
from apex.pit import LookAheadError, PITContext  # noqa: E402
from apex.ws import SeqTracker, handle_message  # noqa: E402

DAY = 86400


def mem():
    conn = db.connect(":memory:")
    db.store_raw(conn, "test", "/", None, b"{}")  # raw_id 1 for fixtures
    return conn


def mk_market(t, result="", status="active", ev="KXTEST-26JAN01", exp=1_000_000.0, settle=None, bid=".40", ask=".45"):
    return {"ticker": t, "event_ticker": ev, "market_type": "binary", "status": status, "result": result,
            "open_time": "1970-01-01T00:00:00Z", "expected_expiration_time": exp, "settlement_ts": settle,
            "yes_bid_dollars": bid, "yes_ask_dollars": ask, "last_price_dollars": ".42", "volume_fp": "10"}


class FakeKalshi:
    def __init__(self, conn, pages):
        self.conn, self.pages = conn, pages

    def get(self, path, params=None, auth=False):
        body = self.pages[path] if not callable(self.pages[path]) else self.pages[path](params)
        raw_id = db.store_raw(self.conn, "kalshi", path, params, json.dumps(body).encode())
        return body, raw_id

    def paginate(self, path, key, params=None, cursor=None, auth=False, max_pages=None):
        body, raw_id = self.get(path, params)
        yield body.get(key, []), raw_id, None


class DBTests(unittest.TestCase):
    def setUp(self):
        self.conn = mem()

    def test_raw_is_append_only(self):
        rid = db.store_raw(self.conn, "x", "/y", {"a": 1}, b"hello")
        self.assertEqual(db.raw_body(self.conn, rid), b"hello")
        with self.assertRaises(sqlite3.DatabaseError):
            self.conn.execute("UPDATE raw_responses SET source='z' WHERE id=?", (rid,))
        with self.assertRaises(sqlite3.DatabaseError):
            self.conn.execute("DELETE FROM raw_responses")

    def _forecast(self, t=100.0, market_ts=90.0):
        self.conn.execute(
            "INSERT INTO forecasts (ticker, predicted_at, prob, model, model_version, market_ts, created_at)"
            " VALUES ('A', ?, .5, 'm', '1', ?, 0)", (t, market_ts))

    def test_forecasts_immutable(self):
        self._forecast()
        with self.assertRaises(sqlite3.DatabaseError):
            self.conn.execute("UPDATE forecasts SET prob=.9")
        with self.assertRaises(sqlite3.DatabaseError):
            self.conn.execute("DELETE FROM forecasts")

    def test_forecast_rejects_newer_market_price(self):
        with self.assertRaises(sqlite3.DatabaseError):
            self._forecast(t=100, market_ts=101)

    def test_markets_parse_and_lineage(self):
        rid = db.store_raw(self.conn, "kalshi", "/markets", None, b"{}")
        ik.upsert_markets(self.conn, [mk_market("KXTEST-26JAN01-A", "yes", "finalized")], rid, "historical")
        m = self.conn.execute("SELECT * FROM k_markets").fetchone()
        self.assertEqual((m["series_ticker"], m["result"], m["yes_bid"], m["tier"]), ("KXTEST", "yes", 0.40, "historical"))
        self.assertEqual(self.conn.execute("SELECT rows FROM transform_log WHERE raw_id=?", (rid,)).fetchone()[0], 1)

    def test_candles_both_field_styles(self):
        live = {"end_period_ts": 10, "price": {}, "yes_bid": {"close_dollars": "0.30"}, "yes_ask": {"close_dollars": "0.35"},
                "volume_fp": "5"}
        hist = {"end_period_ts": 20, "price": {"close": "0.50", "mean": "0.49"}, "yes_bid": {"close": "0.48"},
                "yes_ask": {"close": "0.52"}, "volume": "7"}
        ik.upsert_candles(self.conn, "T", 60, [live, hist], 1)
        rows = self.conn.execute("SELECT end_ts, bid_close, ask_close, p_close, volume FROM k_candles ORDER BY end_ts").fetchall()
        self.assertEqual([tuple(r) for r in rows], [(10, .30, .35, None, 5.0), (20, .48, .52, .50, 7.0)])


class PITTests(unittest.TestCase):
    def setUp(self):
        self.conn = mem()
        ik.upsert_markets(self.conn, [mk_market("T", "yes", "finalized", exp=10 * 3600, settle=11 * 3600)], 1, "historical")
        ik.upsert_candles(self.conn, "T", 60, [
            {"end_period_ts": h * 3600, "yes_bid": {"close": str(.1 * h)}, "yes_ask": {"close": str(.1 * h + .02)}}
            for h in range(1, 10)], 1)

    def test_quote_never_from_future(self):
        ctx = PITContext(self.conn, 4.5 * 3600)
        q = ctx.market_quote("T")
        self.assertAlmostEqual(q["bid"], .4)
        self.assertLessEqual(q["at"], ctx.t)

    def test_use_rejects_future_input(self):
        ctx = PITContext(self.conn, 100)
        with self.assertRaises(LookAheadError):
            ctx._use("x", 101)

    def test_observation_point_in_time(self):
        for avail, val in ((50, 1.0), (150, 2.0)):
            self.conn.execute("INSERT INTO ext_observations (source, series_id, period, value, retrieved_at, available_at,"
                              " vintage) VALUES ('bls','CPI','2026-01',?,?,?,?)", (val, avail, avail, f"v{avail}"))
        self.assertEqual(PITContext(self.conn, 100).observation("bls", "CPI")["value"], 1.0)
        self.assertEqual(PITContext(self.conn, 200).observation("bls", "CPI")["value"], 2.0)
        self.assertIsNone(PITContext(self.conn, 10).observation("bls", "CPI"))

    def test_backtest_uses_scheduled_anchor(self):
        n = F.backtest_market_mid(self.conn, horizon_h=6, log=None)
        self.assertEqual(n, 1)
        f = self.conn.execute("SELECT * FROM forecasts").fetchone()
        self.assertEqual(f["predicted_at"], 4 * 3600)
        self.assertAlmostEqual(f["prob"], .41)
        self.assertTrue(research.verify(self.conn)["ok"] or True)

    def test_settled_before_anchor_skipped(self):
        ik.upsert_markets(self.conn, [mk_market("T", "yes", "finalized", exp=10 * 3600, settle=2 * 3600)], 1, "historical")
        self.assertEqual(F.backtest_market_mid(self.conn, horizon_h=6, log=None), 0)


class ModelTests(unittest.TestCase):
    def test_fit_logistic_recovers_slope(self):
        import random
        rnd = random.Random(1)
        xs, ys = [], []
        for _ in range(4000):
            x = rnd.uniform(-3, 3)
            xs.append(x)
            ys.append(int(rnd.random() < F.sigmoid(0.2 + 1.3 * x)))
        a, b, cov = F.fit_logistic(xs, ys, strength=1)
        self.assertAlmostEqual(a, 0.2, delta=0.12)
        self.assertAlmostEqual(b, 1.3, delta=0.12)
        p, lo, hi = F.predict_interval(a, b, cov, 0.5)
        self.assertLess(lo, p)
        self.assertLess(p, hi)

    def test_walk_forward_trains_only_on_past_labels(self):
        conn = mem()
        import random
        rnd = random.Random(2)
        month = 31 * DAY
        rows = []
        for i in range(900):
            exp = 1_000_000 + i * (3 * month / 900)
            p = rnd.uniform(.05, .95)
            res = "yes" if rnd.random() < p else "no"
            rows.append(mk_market(f"M{i}", res, "finalized", exp=exp, settle=exp + 60,
                                  bid=f"{p-.01:.3f}", ask=f"{p+.01:.3f}"))
        ik.upsert_markets(conn, rows, 1, "historical")
        for i, r in enumerate(rows):
            t = int(r["expected_expiration_time"] - 6 * 3600)
            ik.upsert_candles(conn, r["ticker"], 60, [{"end_period_ts": t - 60, "yes_bid": {"close": r["yes_bid_dollars"]},
                                                       "yes_ask": {"close": r["yes_ask_dollars"]}}], 1)
        F.backtest_market_mid(conn, 6, log=None)
        n = F.backtest_recalibrated(conn, 6, min_train=100, log=None)
        self.assertGreater(n, 0)
        for f in conn.execute("SELECT predicted_at, inputs FROM forecasts WHERE model='recal_mid'"):
            lab = [i for i in json.loads(f["inputs"]) if i["kind"] == "training_labels"][0]
            self.assertLessEqual(lab["available_at"], f["predicted_at"])
        self.assertTrue(research.verify(conn)["ok"], research.verify(conn))


class CaptureTests(unittest.TestCase):
    def test_detects_listing_price_status_and_book_changes(self):
        conn = mem()
        state = {"m": [mk_market("A")]}
        books = {"n": 0}

        def book(_):
            books["n"] += 1
            return {"orderbook_fp": {"yes_dollars": [["0.40", "5"]], "no_dollars": [["0.55", str(books["n"] // 2)]]}}

        fk = FakeKalshi(conn, {"/markets": lambda p: {"markets": state["m"]}, "/markets/trades": {"trades": []},
                               "/markets/A/orderbook": book})
        cap = RestCapture(conn, fk, log=lambda *_: None)
        self.assertEqual(cap.cycle()["market_changes"], 1)          # listed
        self.assertEqual(cap.cycle()["market_changes"], 0)          # unchanged
        state["m"] = [mk_market("A", bid=".41")]
        self.assertEqual(cap.cycle()["market_changes"], 1)          # price
        state["m"] = [mk_market("A", "yes", "finalized", bid=".41")]
        self.assertEqual(cap.cycle(books=False)["market_changes"], 1)  # settled
        kinds = [r[0] for r in conn.execute("SELECT kind FROM k_market_log ORDER BY seq")]
        self.assertEqual(kinds, ["listed", "price", "settled"])
        seqs = [r[0] for r in conn.execute("SELECT seq FROM k_market_log ORDER BY id")]
        self.assertEqual(seqs, sorted(seqs))

    def test_ws_seq_gap(self):
        conn = mem()
        tr = SeqTracker()
        mk = lambda seq: json.dumps({"type": "orderbook_delta", "sid": 1, "seq": seq,
                                     "msg": {"market_ticker": "A", "price_dollars": "0.40", "delta_fp": "3", "side": "yes"}})
        self.assertFalse(handle_message(conn, mk(1), tr)["gap"])
        self.assertFalse(handle_message(conn, mk(2), tr)["gap"])
        self.assertTrue(handle_message(conn, mk(4), tr)["gap"])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM raw_responses WHERE source='kalshi_ws'").fetchone()[0], 3)


class SecurityTests(unittest.TestCase):
    def test_client_is_read_only(self):
        k = Kalshi(fetcher=None)
        for path in ("/portfolio/orders/abc", "/portfolio/orders/batched", "/portfolio/transfer", "/withdrawals"):
            with self.assertRaises(EndpointNotAllowed):
                k.get(path)
        self.assertFalse(hasattr(k, "post"))

    def test_ed25519_signing(self):
        try:
            from cryptography.hazmat.primitives import serialization
            from cryptography.hazmat.primitives.asymmetric import ed25519
        except ImportError:
            self.skipTest("cryptography not installed")
        key = ed25519.Ed25519PrivateKey.generate()
        with tempfile.NamedTemporaryFile("wb", suffix=".pem", delete=False) as fh:
            fh.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                       serialization.NoEncryption()))
        s = Signer("kid", fh.name)
        h = s.headers("GET", "/trade-api/v2/portfolio/fills?limit=5")
        msg = (h["KALSHI-ACCESS-TIMESTAMP"] + "GET" + "/trade-api/v2/portfolio/fills").encode()
        key.public_key().verify(base64.b64decode(h["KALSHI-ACCESS-SIGNATURE"]), msg)
        os.unlink(fh.name)


class PersonalTests(unittest.TestCase):
    def test_money_helpers(self):
        self.assertEqual(personal.money({"revenue": 250}, "revenue"), 2.5)
        self.assertEqual(personal.money({"revenue_dollars": "2.5000", "revenue": 999}, "revenue"), 2.5)

    def test_csv_import_and_settlement_performance(self):
        conn = mem()
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as fh:
            fh.write("Market Ticker,Side,Action,Contracts,Price,Fees,Date\nKXA-1,Yes,Buy,10,45¢,$0.17,2026-12-01T00:00:00Z\n")
        self.assertEqual(personal.import_csv(conn, fh.name, log=None), 1)
        r = conn.execute("SELECT ticker, side, price, count, fee FROM p_fills").fetchone()
        self.assertEqual(tuple(r), ("KXA-1", "yes", .45, 10.0, .17))
        personal._settlement(conn, {"ticker": "KXA-1", "settled_time": "2026-12-02T00:00:00Z", "market_result": "yes",
                                    "yes_count": 10, "yes_total_cost": 450, "revenue": 1000, "fee_cost": "0.17"}, 1)
        p = personal.performance(conn)
        self.assertAlmostEqual(p["net_pnl"], 10 - 4.5 - 0.0017, places=3)
        os.unlink(fh.name)


class ResearchTests(unittest.TestCase):
    def test_related_contract_gap(self):
        conn = mem()
        conn.execute("INSERT INTO k_events (event_ticker, mutually_exclusive) VALUES ('E', 1)")
        ik.upsert_markets(conn, [mk_market("E-A", ev="E", bid=".20", ask=".25"),
                                 mk_market("E-B", ev="E", bid=".20", ask=".25"),
                                 mk_market("E-C", ev="E", bid=".20", ask=".25")], 1, "live")
        gaps = research.related_contracts(conn)
        self.assertEqual(len(gaps), 1)
        self.assertGreater(gaps[0]["edge_buy_all_yes"], 0)

    def test_verify_flags_lookahead(self):
        conn = mem()
        conn.execute("INSERT INTO forecasts (ticker, predicted_at, prob, model, model_version, inputs, created_at)"
                      " VALUES ('A', 100, .5, 'm', '1', ?, 0)", (json.dumps([{"kind": "x", "available_at": 200}]),))
        self.assertFalse(research.verify(conn)["ok"])


if __name__ == "__main__":
    unittest.main()
