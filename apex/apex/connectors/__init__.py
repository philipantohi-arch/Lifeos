"""External data connectors. Each one stores raw bytes first, then normalized rows with:

  source        attribution (which publisher)
  url           where it came from
  published_at  the publisher's own timestamp, when it provides one
  available_at  earliest moment the fact was knowable = the point-in-time key for features
  vintage       'first_release' | 'latest' (may contain later revisions) | 'forecast' | 'snapshot'

Conservative rule: when a source does not give a trustworthy publication time, or the value may
have been revised since, available_at = retrieved_at. Such rows can feed live forecasts but never
backdated (backtest) features, which keeps revisions and hindsight out of historical research.

Reachable without keys (verified): NWS, BLS, Federal Reserve RSS, SEC EDGAR, Coinbase, ESPN,
Manifold, Polymarket, Action Network sportsbook consensus, GDELT (slow / intermittent).
Needs a key on your machine: FRED/ALFRED (true first-release vintages; env FRED_API_KEY).
No free official API exists for polls; `import_polls_csv` ingests a CSV you supply, with attribution.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from .. import db
from ..ingest_kalshi import ts

V = "1"


def _obs(conn, source, series_id, period, value, unit, published_at, retrieved_at, available_at,
         vintage, url, raw_id, meta=None) -> int:
    cur = conn.execute(
        "INSERT OR IGNORE INTO ext_observations (source, series_id, period, value, unit, published_at,"
        " retrieved_at, available_at, vintage, url, meta, raw_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (source, series_id, period, value, unit, published_at, retrieved_at, available_at, vintage, url,
         json.dumps(meta) if meta else None, raw_id))
    return cur.rowcount


def _doc(conn, source, doc_id, kind, title, url, published_at, retrieved_at, raw_id, meta=None,
         available_at=None) -> int:
    cur = conn.execute(
        "INSERT OR IGNORE INTO ext_documents (source, doc_id, kind, title, url, published_at, retrieved_at,"
        " available_at, meta, raw_id) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (source, doc_id, kind, title, url, published_at, retrieved_at,
         available_at if available_at is not None else (published_at or retrieved_at),
         json.dumps(meta) if meta else None, raw_id))
    return cur.rowcount


def _price(conn, source, market_id, outcome, question, prob, observed_at, raw_id, meta=None) -> None:
    conn.execute("INSERT INTO ext_market_prices (source, market_id, outcome, question, prob, observed_at,"
                 " available_at, meta, raw_id) VALUES (?,?,?,?,?,?,?,?,?)",
                 (source, market_id, outcome, question, prob, observed_at, observed_at,
                  json.dumps(meta) if meta else None, raw_id))


def _finish(conn, raw_id, name, n):
    db.log_transform(conn, raw_id, f"ext:{name}", V, n)
    conn.commit()
    return n


# ------------------------------------------------------------------ weather (NWS)
# Stations Kalshi's daily-high markets settle against (via the NWS Daily Climate Report).
WEATHER_STATIONS = {
    "KNYC": (40.7789, -73.9692), "KMDW": (41.7868, -87.7522), "KMIA": (25.7906, -80.3164),
    "KAUS": (30.1945, -97.6699), "KLAX": (33.9382, -118.3866), "KDEN": (39.8466, -104.6562),
    "KPHL": (39.8683, -75.2311),
}
NWS = "https://api.weather.gov"
NWS_OBS_LAG = 20 * 60  # observations reach the API a few minutes after the reading; be conservative


def nws_observations(conn, f, stations=None, days: int = 7) -> int:
    n = 0
    end = datetime.now(timezone.utc)
    for st in stations or WEATHER_STATIONS:
        url = f"{NWS}/stations/{st}/observations"
        params = {"start": (end - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                  "end": end.strftime("%Y-%m-%dT%H:%M:%SZ")}
        body, raw_id = f.get_json("nws", url, params, headers={"Accept": "application/geo+json"})
        now, k = time.time(), 0
        for feat in body.get("features", []):
            p = feat["properties"]
            t = ts(p.get("timestamp"))
            temp = (p.get("temperature") or {}).get("value")
            if t is None or temp is None:
                continue
            k += _obs(conn, "nws", f"{st}:temp_c", p["timestamp"], temp, "degC", t, now,
                      t + NWS_OBS_LAG, "first_release", url, raw_id)
        n += _finish(conn, raw_id, "nws_obs", k)
    return n


def nws_forecasts(conn, f, stations=None) -> int:
    n = 0
    for st in stations or WEATHER_STATIONS:
        lat, lon = WEATHER_STATIONS[st]
        pt, _ = f.get_json("nws", f"{NWS}/points/{lat},{lon}", headers={"Accept": "application/geo+json"})
        url = pt["properties"]["forecastHourly"]
        body, raw_id = f.get_json("nws", url, headers={"Accept": "application/geo+json"})
        props, now, k = body["properties"], time.time(), 0
        issued = ts(props.get("updateTime") or props.get("generatedAt")) or now
        for per in props.get("periods", []):
            temp = per.get("temperature")
            if temp is None:
                continue
            unit = per.get("temperatureUnit", "F")
            k += _obs(conn, "nws", f"{st}:fcst_hourly_temp_{unit.lower()}", per["startTime"], float(temp),
                      f"deg{unit}", issued, now, max(issued, 0), "forecast", url, raw_id)
        n += _finish(conn, raw_id, "nws_fcst", k)
    return n


# ------------------------------------------------------------------ economics (BLS)
BLS_SERIES = {
    "CUUR0000SA0": "CPI-U all items, NSA", "CUSR0000SA0": "CPI-U all items, SA",
    "CUSR0000SA0L1E": "Core CPI, SA", "LNS14000000": "Unemployment rate, SA",
    "CES0000000001": "Total nonfarm payrolls, SA (thousands)",
}


def bls(conn, f, series=None, start_year=None, end_year=None) -> int:
    series = list(series or BLS_SERIES)
    end_year = end_year or datetime.now().year
    start_year = start_year or end_year - 9
    url = f"https://api.bls.gov/publicAPI/v2/timeseries/data/"
    n = 0
    for sid in series:
        body, raw_id = f.get_json("bls", url + sid, {"startyear": start_year, "endyear": end_year})
        now, k = time.time(), 0
        for s in (body.get("Results") or {}).get("series", []):
            for d in s.get("data", []):
                if not d.get("period", "").startswith("M") or d["period"] == "M13":
                    continue
                try:
                    val = float(d["value"])
                except ValueError:
                    continue
                period = f"{d['year']}-{d['period'][1:]}"
                # BLS returns the latest (possibly revised) value without a release timestamp
                k += _obs(conn, "bls", sid, period, val, None, None, now, now, "latest",
                          url + sid, raw_id, {"preliminary": "P" in (d.get("footnotes") and
                                                                    json.dumps(d["footnotes"]) or "")})
        n += _finish(conn, raw_id, "bls", k)
    return n


def fred(conn, f, series_ids=("CPIAUCSL", "UNRATE", "PAYEMS", "FEDFUNDS", "GDP")) -> int:
    """ALFRED vintages: each value with the date it was first published (true point-in-time)."""
    key = os.environ.get("FRED_API_KEY")
    if not key:
        raise RuntimeError("set FRED_API_KEY (free at fred.stlouisfed.org) to use the FRED/ALFRED connector")
    n = 0
    for sid in series_ids:
        url = "https://api.stlouisfed.org/fred/series/observations"
        params = {"series_id": sid, "api_key": key, "file_type": "json",
                  "realtime_start": "1990-01-01", "realtime_end": "9999-12-31"}
        body, raw_id = f.get_json("fred", url, params, store=False)
        # store raw without the api key in the recorded params
        raw_id = db.store_raw(conn, "fred", url, {k: v for k, v in params.items() if k != "api_key"},
                              json.dumps(body).encode())
        now, k = time.time(), 0
        for o in body.get("observations", []):
            if o.get("value") in (".", None):
                continue
            rt = datetime.fromisoformat(o["realtime_start"]).replace(tzinfo=timezone.utc).timestamp()
            k += _obs(conn, "fred", sid, o["date"], float(o["value"]), None, rt, now, rt + 86400,
                      f"vintage:{o['realtime_start']}", url, raw_id)
        n += _finish(conn, raw_id, "fred", k)
    return n


# ------------------------------------------------------------------ Federal Reserve
FED_FEEDS = {"monetary": "https://www.federalreserve.gov/feeds/press_monetary.xml",
             "all_press": "https://www.federalreserve.gov/feeds/press_all.xml",
             "speeches": "https://www.federalreserve.gov/feeds/speeches.xml"}


def fed(conn, f, feeds=None) -> int:
    n = 0
    for name in feeds or FED_FEEDS:
        url = FED_FEEDS[name]
        body, raw_id = f.get("fed", url)
        root = ET.fromstring(body.decode("utf-8-sig"))
        now, k = time.time(), 0
        for item in root.iter("item"):
            link = (item.findtext("link") or "").strip()
            pub = item.findtext("pubDate")
            pub_ts = parsedate_to_datetime(pub).timestamp() if pub else None
            k += _doc(conn, "fed", link or item.findtext("guid"), name, (item.findtext("title") or "").strip(),
                      link, pub_ts, now, raw_id)
        n += _finish(conn, raw_id, "fed", k)
    return n


# ------------------------------------------------------------------ SEC EDGAR
SEC_CIKS = {"AAPL": "0000320193", "MSFT": "0000789019", "NVDA": "0001045810", "TSLA": "0001318605",
            "AMZN": "0001018724", "GOOGL": "0001652044", "META": "0001326801"}


def sec_filings(conn, f, ciks=None, forms=("10-K", "10-Q", "8-K")) -> int:
    n = 0
    for name, cik in (ciks or SEC_CIKS).items():
        url = f"https://data.sec.gov/submissions/CIK{cik}.json"
        body, raw_id = f.get_json("sec", url)
        r = body.get("filings", {}).get("recent", {})
        now, k = time.time(), 0
        for i, form in enumerate(r.get("form", [])):
            if forms and form not in forms:
                continue
            acc = r["accessionNumber"][i]
            accepted = r.get("acceptanceDateTime", [None] * (i + 1))[i]
            pub = ts(accepted) if accepted else None
            doc_url = (f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}/"
                       f"{r['primaryDocument'][i]}")
            k += _doc(conn, "sec", acc, form, f"{name} {form} {r['reportDate'][i]}", doc_url, pub, now, raw_id,
                      {"ticker": name, "items": r.get("items", [""] * (i + 1))[i],
                       "report_date": r["reportDate"][i]})
        n += _finish(conn, raw_id, "sec", k)
    return n


# ------------------------------------------------------------------ crypto (Coinbase)
def coinbase(conn, f, products=("BTC-USD", "ETH-USD", "SOL-USD"), granularity=3600, days=12) -> int:
    n = 0
    end = int(time.time())
    for prod in products:
        url = f"https://api.exchange.coinbase.com/products/{prod}/candles"
        start = end - days * 86400
        step = granularity * 300  # API returns at most 300 candles per call
        k = 0
        s = start
        while s < end:
            e = min(s + step, end)
            body, raw_id = f.get_json("coinbase", url, {
                "granularity": granularity,
                "start": datetime.fromtimestamp(s, timezone.utc).isoformat(),
                "end": datetime.fromtimestamp(e, timezone.utc).isoformat()})
            now = time.time()
            for t, low, high, op, close, vol in body:
                closes_at = t + granularity
                if closes_at > now:
                    continue  # incomplete candle
                k += _obs(conn, "coinbase", f"{prod}:close_{granularity}s",
                          datetime.fromtimestamp(t, timezone.utc).isoformat(), close, "USD",
                          closes_at, now, closes_at, "first_release", url, raw_id,
                          {"o": op, "h": high, "l": low, "v": vol})
            _finish(conn, raw_id, "coinbase", 0)
            s = e
        n += k
    conn.commit()
    return n


# ------------------------------------------------------------------ news (GDELT)
def gdelt(conn, f, queries=("federal reserve", "inflation", "election poll"), maxrecords=100) -> int:
    n = 0
    for q in queries:
        url = "https://api.gdeltproject.org/api/v2/doc/doc"
        body, raw_id = f.get("gdelt", url, {"query": q, "mode": "artlist", "format": "json",
                                            "maxrecords": maxrecords, "sort": "datedesc"})
        try:
            arts = json.loads(body).get("articles", [])
        except ValueError:
            arts = []
        now, k = time.time(), 0
        for a in arts:
            seen = a.get("seendate")  # 20261216T183000Z = when GDELT first saw it
            pub = datetime.strptime(seen, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).timestamp() if seen else None
            k += _doc(conn, "gdelt", a.get("url"), "news", a.get("title"), a.get("url"), pub, now, raw_id,
                      {"domain": a.get("domain"), "lang": a.get("language"), "query": q})
        n += _finish(conn, raw_id, "gdelt", k)
    return n


# ------------------------------------------------------------------ sports (ESPN results)
ESPN_LEAGUES = {"nba": "basketball/nba", "ncaab": "basketball/mens-college-basketball",
                "nfl": "football/nfl", "ncaaf": "football/college-football", "nhl": "hockey/nhl"}


def espn_scores(conn, f, league="nba", date: str | None = None) -> int:
    url = f"https://site.api.espn.com/apis/site/v2/sports/{ESPN_LEAGUES[league]}/scoreboard"
    params = {"dates": date} if date else None
    body, raw_id = f.get_json("espn", url, params)
    now, k = time.time(), 0
    for ev in body.get("events", []):
        comp = (ev.get("competitions") or [{}])[0]
        status = comp.get("status", {}).get("type", {})
        teams = {c.get("homeAway"): c for c in comp.get("competitors", [])}
        meta = {"league": league, "start": ev.get("date"), "state": status.get("state"),
                "completed": status.get("completed"),
                "home": teams.get("home", {}).get("team", {}).get("abbreviation"),
                "away": teams.get("away", {}).get("team", {}).get("abbreviation"),
                "home_score": teams.get("home", {}).get("score"),
                "away_score": teams.get("away", {}).get("score")}
        # a result is knowable no earlier than when we saw it final (ESPN has no publish stamp)
        doc_id = f"{ev.get('id')}:{status.get('state')}"
        k += _doc(conn, "espn", doc_id, f"{league}_game", ev.get("name"), url, None, now, raw_id, meta)
    return _finish(conn, raw_id, "espn", k)


# ------------------------------------------------------------------ independent prediction markets
def manifold(conn, f, term="", limit=200) -> int:
    url = "https://api.manifold.markets/v0/search-markets"
    body, raw_id = f.get_json("manifold", url, {"term": term, "limit": limit, "filter": "open",
                                                 "sort": "liquidity", "contractType": "BINARY"})
    now = time.time()
    for m in body:
        if m.get("probability") is not None:
            _price(conn, "manifold", m["id"], "YES", m.get("question"), m["probability"], now, raw_id,
                   {"url": m.get("url"), "liquidity": m.get("totalLiquidity"), "close": m.get("closeTime")})
    return _finish(conn, raw_id, "manifold", len(body))


def polymarket(conn, f, limit=500) -> int:
    url = "https://gamma-api.polymarket.com/markets"
    body, raw_id = f.get_json("polymarket", url, {"closed": "false", "active": "true", "limit": limit,
                                                   "order": "volume24hr", "ascending": "false"})
    now, k = time.time(), 0
    for m in body:
        try:
            outs, prices = json.loads(m["outcomes"]), json.loads(m["outcomePrices"])
        except (KeyError, ValueError, TypeError):
            continue
        for o, p in zip(outs, prices):
            _price(conn, "polymarket", m.get("conditionId") or m["id"], o, m.get("question"), float(p), now,
                   raw_id, {"slug": m.get("slug"), "volume24hr": m.get("volume24hr")})
            k += 1
    return _finish(conn, raw_id, "polymarket", k)


def _american_to_prob(odds: float) -> float:
    return 100 / (odds + 100) if odds > 0 else -odds / (-odds + 100)


def sportsbooks(conn, f, league="nba", date: str | None = None) -> int:
    """Consensus sportsbook moneylines (de-vigged) + public ticket/money splits (Action Network)."""
    date = date or datetime.now(timezone(timedelta(hours=-5))).strftime("%Y%m%d")
    url = f"https://api.actionnetwork.com/web/v2/scoreboard/publicbetting/{league}"
    body, raw_id = f.get_json("actionnetwork", url, {"bookIds": 15, "date": date})
    now, k = time.time(), 0
    for g in body.get("games", []):
        teams = {t["id"]: t for t in g.get("teams", [])}
        ml = (((g.get("markets") or {}).get("15") or {}).get("event") or {}).get("moneyline") or []
        if len(ml) != 2 or any(o.get("odds") is None for o in ml):
            continue
        raw_p = [_american_to_prob(o["odds"]) for o in ml]
        tot = sum(raw_p)
        for o, rp in zip(ml, raw_p):
            t = teams.get(o.get("team_id"), {})
            bi = o.get("bet_info") or {}
            _price(conn, "sportsbook_consensus", str(g["id"]), t.get("abbr"),
                   f"{league.upper()} {g.get('start_time')}", rp / tot, now, raw_id,
                   {"league": league, "start": g.get("start_time"), "team": t.get("full_name"),
                    "american": o["odds"], "vig": tot - 1,
                    "tickets_pct": (bi.get("tickets") or {}).get("percent"),
                    "money_pct": (bi.get("money") or {}).get("percent")})
            k += 1
    return _finish(conn, raw_id, "sportsbooks", k)


# ------------------------------------------------------------------ polls (bring your own CSV)
def import_polls_csv(conn, path: str, source: str) -> int:
    """CSV columns: race, pollster, candidate, pct, end_date, published_at, url. Attribution required."""
    data = open(path, "rb").read()
    raw_id = db.store_raw(conn, f"polls:{source}", path.rsplit("/", 1)[-1], None, data)
    now, k = time.time(), 0
    for r in csv.DictReader(io.StringIO(data.decode("utf-8-sig"))):
        pub = ts(r["published_at"]) if r.get("published_at") else None
        k += _obs(conn, f"polls:{source}", f"{r['race']}|{r['pollster']}|{r['candidate']}", r.get("end_date"),
                  float(r["pct"]), "pct", pub, now, pub or now, "first_release", r.get("url"), raw_id)
    return _finish(conn, raw_id, "polls_csv", k)


# ------------------------------------------------------------------ Kalshi top traders (unofficial)
KALSHI_SOCIAL = "https://api.elections.kalshi.com/v1/social"


def kalshi_traders(conn, f, metrics=("projected_pnl", "volume"), limit=100, categories=(None, "Sports")) -> int:
    """Leaderboard ranks + public profile metrics, snapshotted over time (diffs give daily P&L).
    Uses Kalshi's undocumented web-app endpoints (/v1/social); they may change without notice.
    Positions are only stored for traders who made their holdings public (most top traders hide them).
    Money fields arrive in 1/10000 dollars."""
    now, k, seen = time.time(), 0, set()
    for metric in metrics:
        for cat in categories:
            params = {"metric_name": metric, "limit": limit}
            if cat:
                params["category"] = cat
            body, raw_id = f.get_json("kalshi_social", f"{KALSHI_SOCIAL}/leaderboard", params)
            for r in body.get("rank_list", []):
                if r.get("is_anonymous") or not r.get("nickname"):
                    continue
                _obs(conn, "kalshi_social", f"rank:{metric}:{cat or 'all'}:{r['nickname']}",
                     datetime.fromtimestamp(now, timezone.utc).isoformat(), float(r["rank"]), "rank",
                     None, now, now, "snapshot", f"{KALSHI_SOCIAL}/leaderboard", raw_id, {"value": r.get("value")})
                seen.add(r["nickname"])
                k += 1
            _finish(conn, raw_id, "kalshi_leaderboard", 0)
    for nick in sorted(seen):
        body, raw_id = f.get_json("kalshi_social", f"{KALSHI_SOCIAL}/profile/metrics", {"nickname": nick})
        m = body.get("metrics") or {}
        stamp = datetime.fromtimestamp(now, timezone.utc).isoformat()
        for key, scale, unit in (("pnl", 1e-4, "USD"), ("dollars_traded", 1e-4, "USD"),
                                 ("volume", 1.0, "contracts"), ("num_markets_traded", 1.0, "markets")):
            if m.get(key) is not None:
                k += _obs(conn, "kalshi_social", f"{nick}:{key}", stamp, float(m[key]) * scale, unit, None, now, now,
                          "snapshot", f"{KALSHI_SOCIAL}/profile/metrics", raw_id)
        _finish(conn, raw_id, "kalshi_trader_metrics", 0)
        body, raw_id = f.get_json("kalshi_social", f"{KALSHI_SOCIAL}/profile/holdings", {"nickname": nick, "limit": 100})
        for h in body.get("holdings") or []:
            _doc(conn, "kalshi_social", f"{nick}:{h.get('market_ticker') or h.get('ticker')}:{int(now)}", "holding",
                 nick, None, None, now, raw_id, h)
            k += 1
        _finish(conn, raw_id, "kalshi_trader_holdings", 0)
    return k


def trader_profiles(conn) -> list[dict]:
    """Latest metrics per trader with return-on-turnover: the market-maker vs directional tell."""
    rows = conn.execute("""SELECT series_id, value FROM ext_observations o WHERE source='kalshi_social'
        AND series_id NOT LIKE 'rank:%' AND available_at=(SELECT MAX(available_at) FROM ext_observations
        WHERE source='kalshi_social' AND series_id=o.series_id)""").fetchall()
    by: dict = {}
    for r in rows:
        nick, key = r["series_id"].rsplit(":", 1)
        by.setdefault(nick, {"trader": nick})[key] = r["value"]
    out = []
    for p in by.values():
        if p.get("dollars_traded"):
            p["return_on_turnover"] = p.get("pnl", 0) / p["dollars_traded"]
        if p.get("num_markets_traded") and p.get("dollars_traded"):
            p["dollars_per_market"] = p["dollars_traded"] / p["num_markets_traded"]
        if (p.get("num_markets_traded") or 0) > 20000 or (p.get("return_on_turnover") or 1) < 0.015:
            p["style"] = "market maker / high-frequency"
        elif p.get("dollars_traded"):
            p["style"] = "directional"
        else:
            p["style"] = "unknown (turnover hidden)"
        out.append(p)
    return sorted(out, key=lambda p: -(p.get("pnl") or 0))


REGISTRY = {
    "nws_obs": nws_observations, "nws_fcst": nws_forecasts, "bls": bls, "fred": fred, "fed": fed,
    "sec": sec_filings, "coinbase": coinbase, "gdelt": gdelt, "espn": espn_scores,
    "manifold": manifold, "polymarket": polymarket, "sportsbooks": sportsbooks, "kalshi_traders": kalshi_traders,
}
DEFAULT_RUN = ["nws_obs", "nws_fcst", "bls", "fed", "sec", "coinbase", "espn", "manifold", "polymarket",
               "sportsbooks", "kalshi_traders", "gdelt"]
