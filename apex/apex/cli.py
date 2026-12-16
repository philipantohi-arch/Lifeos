"""apex - APEX Research Database command line.

  apex init                               create the database
  apex backfill series                    every Kalshi series (rules, fees, settlement sources)
  apex backfill markets [--series S ...] [--category C ...] [--all]
  apex backfill candles [--series S ...] [--period 60] [--limit N]
  apex backfill trades  [--series S ...] [--limit N]
  apex capture [--interval 30] [--series S ...] [--top 200]     permanent live capture (REST)
  apex capture-ws --tickers T ...         websocket capture (needs key file on this machine)
  apex ext [names ...]                    run external connectors (default: all keyless)
  apex personal api | csv FILE            import your own Kalshi history (read-only)
  apex forecast backtest [--horizon 6]    point-in-time baseline + walk-forward models
  apex forecast live [--league nba]       live sportsbook-consensus forecasts
  apex research [--json]                  inefficiency / calibration / liquidity report
  apex verify                             integrity checks (checksums, lineage, look-ahead)
  apex dashboard [-o apex_dashboard.html] static HTML dashboards
  apex status                             coverage summary

There is no trading command. This package cannot place or cancel orders.
"""
from __future__ import annotations

import argparse
import json
import sys
import time

from . import db
from .http import Fetcher
from .kalshi import DEMO, PROD, Kalshi, Signer

SPORTS_GAME_SERIES = ["KXNBAGAME", "KXNCAAMBGAME", "KXNFLGAME", "KXNHLGAME", "KXNCAAFGAME", "KXMLBGAME"]


def _series_for(conn, args) -> list[str]:
    out = list(args.series or [])
    for cat in getattr(args, "category", None) or []:
        out += [r[0] for r in conn.execute("SELECT ticker FROM k_series WHERE category=?", (cat,))]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="apex", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=str(db.DEFAULT_DB))
    ap.add_argument("--demo", action="store_true", help="use Kalshi demo environment")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    b = sub.add_parser("backfill")
    b.add_argument("what", choices=["series", "markets", "candles", "trades"])
    b.add_argument("--series", nargs="*")
    b.add_argument("--category", nargs="*")
    b.add_argument("--all", action="store_true", help="every non-combo market on the exchange")
    b.add_argument("--include-mve", action="store_true")
    b.add_argument("--period", type=int, default=60, choices=[1, 60, 1440])
    b.add_argument("--limit", type=int, default=5000)
    b.add_argument("--restart", action="store_true")
    c = sub.add_parser("capture")
    c.add_argument("--interval", type=float, default=30)
    c.add_argument("--series", nargs="*")
    c.add_argument("--top", type=int, default=200)
    c.add_argument("--cycles", type=int)
    w = sub.add_parser("capture-ws")
    w.add_argument("--tickers", nargs="+", required=True)
    e = sub.add_parser("ext")
    e.add_argument("names", nargs="*")
    e.add_argument("--league", default="nba")
    p = sub.add_parser("personal")
    p.add_argument("source", choices=["api", "csv", "summary"])
    p.add_argument("file", nargs="?")
    f = sub.add_parser("forecast")
    f.add_argument("what", choices=["backtest", "live"])
    f.add_argument("--horizon", type=float, nargs="*", default=[6.0])
    f.add_argument("--league", default="nba")
    r = sub.add_parser("research")
    r.add_argument("--json", action="store_true")
    sub.add_parser("verify")
    d = sub.add_parser("dashboard")
    d.add_argument("-o", "--out", default="apex_dashboard.html")
    sub.add_parser("status")
    args = ap.parse_args(argv)

    conn = db.connect(args.db)
    fetcher = Fetcher(conn)
    env = "demo" if args.demo else "prod"
    k = Kalshi(fetcher, DEMO if args.demo else PROD, Signer.from_env(env))

    if args.cmd == "init":
        print(f"database ready: {args.db}")
    elif args.cmd == "backfill":
        from . import ingest_kalshi as ik
        print(f"historical cutoff: {k.cutoff()}")  # stored raw; drives the live/historical partition split
        if args.what == "series":
            ik.backfill_series(conn, k)
        elif args.what == "markets":
            if args.all:
                ik.backfill_markets(conn, k, None, include_mve=args.include_mve, restart=args.restart)
            for s in _series_for(conn, args) or ([] if args.all else SPORTS_GAME_SERIES):
                ik.backfill_markets(conn, k, s, restart=args.restart)
        else:
            series = _series_for(conn, args)
            where = "1=1"
            if series:
                where = f"series_ticker IN ({','.join(repr(s) for s in series)})"
            prefix = f"candles:{args.period}:" if args.what == "candles" else "trades:"
            todo = ik.pending(conn, prefix, where, args.limit)
            print(f"{len(todo)} markets to backfill ({args.what})")
            if args.what == "candles":
                n = ik.backfill_candles_parallel(conn, k.base, todo, args.period)
                print(f"done: {len(todo)} markets, {n} candles")
                todo = []
            done = rows = 0
            for t in todo:
                try:
                    rows += (ik.backfill_candles(conn, k, t, args.period) if args.what == "candles"
                             else ik.backfill_trades(conn, k, t))
                except Exception as ex:
                    print(f"  ! {t}: {ex}")
                done += 1
                if done % 100 == 0:
                    print(f"  {done}/{len(todo)} markets, {rows} rows")
            print(f"done: {done} markets, {rows} rows")
    elif args.cmd == "capture":
        from .capture import RestCapture
        RestCapture(conn, k, args.series, args.top).run(args.interval, cycles=args.cycles)
    elif args.cmd == "capture-ws":
        import asyncio
        from . import ws
        if not k.signer:
            sys.exit("websocket capture needs KALSHI_PROD_KEY_ID and KALSHI_PROD_KEY_FILE (a path to your key file)")
        asyncio.run(ws.run(conn, k.signer, args.tickers))
    elif args.cmd == "ext":
        from . import connectors as C
        for name in args.names or C.DEFAULT_RUN:
            try:
                fn = C.REGISTRY[name]
                n = fn(conn, fetcher, league=args.league) if name in ("sportsbooks", "espn") else fn(conn, fetcher)
                print(f"  {name}: {n} rows")
            except Exception as ex:
                print(f"  {name}: FAILED {ex}")
    elif args.cmd == "personal":
        from . import personal
        if args.source == "api":
            if not k.signer:
                sys.exit("set KALSHI_PROD_KEY_ID and KALSHI_PROD_KEY_FILE (path to your key file). "
                         "Never paste the key itself anywhere.")
            personal.import_api(conn, k)
        elif args.source == "csv":
            personal.import_csv(conn, args.file)
        print(json.dumps(personal.performance(conn), indent=2))
    elif args.cmd == "forecast":
        from . import forecasts as F
        if args.what == "backtest":
            for h in args.horizon:
                F.backtest_market_mid(conn, h)
                F.backtest_recalibrated(conn, h)
        else:
            F.live_sportsbook(conn, args.league)
    elif args.cmd == "research":
        from . import research
        rep = research.full_report(conn)
        print(json.dumps(rep, indent=2, default=str) if args.json else research.render_text(rep))
    elif args.cmd == "verify":
        from . import research
        res = research.verify(conn)
        print(json.dumps(res, indent=2))
        sys.exit(0 if res["ok"] else 1)
    elif args.cmd == "dashboard":
        from . import dashboard
        dashboard.build(conn, args.out)
        print(f"wrote {args.out}")
    elif args.cmd == "status":
        from . import research
        print(research.render_text({"coverage": research.coverage(conn)}))


if __name__ == "__main__":
    main()
