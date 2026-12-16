"""APEX Research Database: one SQLite file, raw-first, append-only where it matters.

Layers
  raw_responses   every byte fetched from every source, zlib-compressed, sha256-addressed,
                  never modified. All normalized rows carry the raw_id they were parsed from.
  transform_log   one row per parse of a raw response (transform name + version + row count):
                  the auditable lineage from raw bytes to tables.
  k_*             normalized Kalshi data (series, events, markets, candles, trades, books).
  ext_*           external observations and documents, each with source attribution,
                  publication time and `available_at` (the earliest time the fact was knowable).
  forecasts       immutable prediction records (UPDATE/DELETE blocked by triggers).
  p_*             personal trading history (no credentials are ever stored).

Point-in-time rule (research integrity)
  Every fact that can feed a forecast has an `available_at` timestamp (unix seconds).
  Feature queries must filter `available_at <= prediction_ts`; see apex.pit.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
import zlib
from pathlib import Path

DEFAULT_DB = Path(os.environ.get("APEX_DB", Path.home() / ".apex" / "apex.db"))
SCHEMA_VERSION = 1

SCHEMA = r"""
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);

-- ---------------------------------------------------------------- raw + lineage
CREATE TABLE IF NOT EXISTS raw_responses (
  id INTEGER PRIMARY KEY,
  source TEXT NOT NULL,            -- kalshi, kalshi_ws, nws, bls, fed, sec, coinbase, ...
  endpoint TEXT NOT NULL,          -- path or channel
  params TEXT NOT NULL,            -- canonical JSON of query params
  fetched_at REAL NOT NULL,        -- unix seconds (local clock, UTC)
  http_status INTEGER,
  sha256 TEXT NOT NULL,
  body BLOB NOT NULL               -- zlib(raw bytes)
);
CREATE INDEX IF NOT EXISTS raw_src ON raw_responses(source, endpoint, fetched_at);
CREATE TRIGGER IF NOT EXISTS raw_no_update BEFORE UPDATE ON raw_responses
  BEGIN SELECT RAISE(ABORT, 'raw_responses is append-only'); END;
CREATE TRIGGER IF NOT EXISTS raw_no_delete BEFORE DELETE ON raw_responses
  BEGIN SELECT RAISE(ABORT, 'raw_responses is append-only'); END;

CREATE TABLE IF NOT EXISTS transform_log (
  id INTEGER PRIMARY KEY,
  raw_id INTEGER NOT NULL REFERENCES raw_responses(id),
  transform TEXT NOT NULL,
  version TEXT NOT NULL,
  rows INTEGER NOT NULL,
  at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS tl_raw ON transform_log(raw_id);

CREATE TABLE IF NOT EXISTS sync_state (
  job TEXT PRIMARY KEY, cursor TEXT, done INTEGER DEFAULT 0, updated_at REAL, info TEXT
);

-- ---------------------------------------------------------------- kalshi
CREATE TABLE IF NOT EXISTS k_series (
  ticker TEXT PRIMARY KEY, title TEXT, category TEXT, frequency TEXT, tags TEXT,
  fee_type TEXT, fee_multiplier REAL, settlement_sources TEXT, contract_url TEXT,
  raw_id INTEGER, first_seen REAL, last_seen REAL
);
CREATE TABLE IF NOT EXISTS k_events (
  event_ticker TEXT PRIMARY KEY, series_ticker TEXT, category TEXT, title TEXT, sub_title TEXT,
  mutually_exclusive INTEGER, strike_date TEXT, raw_id INTEGER, first_seen REAL, last_seen REAL
);
CREATE TABLE IF NOT EXISTS k_markets (
  ticker TEXT PRIMARY KEY, event_ticker TEXT, series_ticker TEXT, market_type TEXT,
  title TEXT, yes_sub_title TEXT, no_sub_title TEXT, rules_primary TEXT, rules_secondary TEXT,
  strike_type TEXT, floor_strike REAL, cap_strike REAL,
  created_ts REAL, open_ts REAL, close_ts REAL, expected_expiration_ts REAL, settlement_ts REAL,
  status TEXT, result TEXT, settlement_value REAL, expiration_value TEXT,
  volume REAL, open_interest REAL, last_price REAL, yes_bid REAL, yes_ask REAL,
  is_mve INTEGER, tier TEXT,       -- tier: live | historical (which API partition it came from)
  raw_id INTEGER, first_seen REAL, last_seen REAL
);
CREATE INDEX IF NOT EXISTS km_series ON k_markets(series_ticker);
CREATE INDEX IF NOT EXISTS km_event ON k_markets(event_ticker);
CREATE INDEX IF NOT EXISTS km_status ON k_markets(status, close_ts);

-- every observed change of a market's status / top of book (live capture)
CREATE TABLE IF NOT EXISTS k_market_log (
  id INTEGER PRIMARY KEY, ticker TEXT NOT NULL, observed_at REAL NOT NULL, seq INTEGER,
  kind TEXT NOT NULL,              -- listed | status | price | settled
  status TEXT, result TEXT, yes_bid REAL, yes_ask REAL, last_price REAL,
  volume REAL, open_interest REAL, raw_id INTEGER
);
CREATE INDEX IF NOT EXISTS kml_t ON k_market_log(ticker, observed_at);

CREATE TABLE IF NOT EXISTS k_candles (
  ticker TEXT NOT NULL, period_min INTEGER NOT NULL, end_ts INTEGER NOT NULL,
  p_open REAL, p_high REAL, p_low REAL, p_close REAL, p_mean REAL,
  bid_close REAL, ask_close REAL, bid_high REAL, ask_low REAL,
  volume REAL, open_interest REAL, raw_id INTEGER,
  PRIMARY KEY (ticker, period_min, end_ts)
);

CREATE TABLE IF NOT EXISTS k_trades (
  trade_id TEXT PRIMARY KEY, ticker TEXT NOT NULL, created_ts REAL NOT NULL,
  yes_price REAL, count REAL, taker_side TEXT, is_block INTEGER, raw_id INTEGER
);
CREATE INDEX IF NOT EXISTS kt_t ON k_trades(ticker, created_ts);

CREATE TABLE IF NOT EXISTS k_book_snapshots (
  id INTEGER PRIMARY KEY, ticker TEXT NOT NULL, captured_at REAL NOT NULL,
  seq INTEGER,                     -- exchange seq (websocket) or local capture seq (REST)
  seq_source TEXT,                 -- ws | local
  yes_levels TEXT, no_levels TEXT, -- JSON [[price, qty], ...]
  best_yes_bid REAL, best_no_bid REAL, yes_depth REAL, no_depth REAL, raw_id INTEGER
);
CREATE INDEX IF NOT EXISTS kbs_t ON k_book_snapshots(ticker, captured_at);
CREATE TABLE IF NOT EXISTS k_book_deltas (
  id INTEGER PRIMARY KEY, ticker TEXT NOT NULL, received_at REAL NOT NULL, sid INTEGER, seq INTEGER,
  side TEXT, price REAL, delta REAL, raw_id INTEGER
);
CREATE INDEX IF NOT EXISTS kbd_t ON k_book_deltas(ticker, seq);

-- ---------------------------------------------------------------- external
CREATE TABLE IF NOT EXISTS ext_observations (
  id INTEGER PRIMARY KEY, source TEXT NOT NULL, series_id TEXT NOT NULL,
  period TEXT,                     -- what the value describes (e.g. 2026-11, 2026-12-16T18:00Z)
  value REAL, unit TEXT,
  published_at REAL,               -- when the source published it (if known)
  retrieved_at REAL NOT NULL,
  available_at REAL NOT NULL,      -- earliest time this value was knowable (point-in-time key)
  vintage TEXT,                    -- 'first_release' | 'latest' (may include revisions) | 'forecast'
  url TEXT, meta TEXT, raw_id INTEGER,
  UNIQUE(source, series_id, period, vintage, published_at)
);
CREATE INDEX IF NOT EXISTS eo_s ON ext_observations(source, series_id, available_at);
CREATE TABLE IF NOT EXISTS ext_documents (
  id INTEGER PRIMARY KEY, source TEXT NOT NULL, doc_id TEXT NOT NULL, kind TEXT,
  title TEXT, url TEXT, published_at REAL, retrieved_at REAL NOT NULL, available_at REAL NOT NULL,
  meta TEXT, raw_id INTEGER, UNIQUE(source, doc_id)
);
CREATE INDEX IF NOT EXISTS ed_s ON ext_documents(source, available_at);
CREATE TABLE IF NOT EXISTS ext_market_prices (     -- independent prediction markets / sportsbooks
  id INTEGER PRIMARY KEY, source TEXT NOT NULL, market_id TEXT NOT NULL, outcome TEXT,
  question TEXT, prob REAL, observed_at REAL NOT NULL, available_at REAL NOT NULL,
  meta TEXT, raw_id INTEGER
);
CREATE INDEX IF NOT EXISTS emp_s ON ext_market_prices(source, market_id, observed_at);
CREATE TABLE IF NOT EXISTS ext_links (              -- analyst-confirmed mappings to Kalshi markets
  kalshi_ticker TEXT NOT NULL, source TEXT NOT NULL, ref TEXT NOT NULL, relation TEXT,
  method TEXT, created_at REAL, PRIMARY KEY (kalshi_ticker, source, ref)
);

-- ---------------------------------------------------------------- forecasts (immutable)
CREATE TABLE IF NOT EXISTS forecasts (
  id INTEGER PRIMARY KEY,
  ticker TEXT NOT NULL,
  predicted_at REAL NOT NULL,      -- the information cutoff: no input may be newer
  prob REAL NOT NULL CHECK (prob >= 0 AND prob <= 1),
  prob_lo REAL, prob_hi REAL,
  model TEXT NOT NULL, model_version TEXT NOT NULL,
  mode TEXT NOT NULL DEFAULT 'live',   -- live (made in real time) | backtest (reconstructed PIT)
  market_bid REAL, market_ask REAL, market_mid REAL, market_ts REAL,
  inputs TEXT,                     -- JSON: every input used, each with its available_at
  inputs_sha256 TEXT,
  created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS f_t ON forecasts(ticker, predicted_at);
CREATE INDEX IF NOT EXISTS f_m ON forecasts(model, model_version);
CREATE UNIQUE INDEX IF NOT EXISTS f_uniq ON forecasts(ticker, model, model_version, mode, predicted_at);
CREATE TRIGGER IF NOT EXISTS forecasts_no_update BEFORE UPDATE ON forecasts
  BEGIN SELECT RAISE(ABORT, 'forecasts are immutable'); END;
CREATE TRIGGER IF NOT EXISTS forecasts_no_delete BEFORE DELETE ON forecasts
  BEGIN SELECT RAISE(ABORT, 'forecasts are immutable'); END;
CREATE TRIGGER IF NOT EXISTS forecasts_no_lookahead BEFORE INSERT ON forecasts
  WHEN NEW.market_ts IS NOT NULL AND NEW.market_ts > NEW.predicted_at
  BEGIN SELECT RAISE(ABORT, 'market price is newer than the prediction timestamp'); END;

-- outcomes and errors are derived, never written onto the forecast row
CREATE VIEW IF NOT EXISTS forecast_scores AS
SELECT f.*, m.result, m.settlement_ts, m.series_ticker, s.category,
       CASE m.result WHEN 'yes' THEN 1.0 WHEN 'no' THEN 0.0 END AS outcome,
       CASE WHEN m.result IN ('yes','no')
            THEN (f.prob - (m.result='yes')) * (f.prob - (m.result='yes')) END AS brier,
       CASE WHEN m.result IN ('yes','no') AND f.market_mid IS NOT NULL
            THEN (f.market_mid - (m.result='yes')) * (f.market_mid - (m.result='yes')) END AS market_brier
FROM forecasts f
JOIN k_markets m ON m.ticker = f.ticker
LEFT JOIN k_series s ON s.ticker = m.series_ticker;

-- ---------------------------------------------------------------- personal history
CREATE TABLE IF NOT EXISTS p_orders (
  order_id TEXT PRIMARY KEY, ticker TEXT, side TEXT, action TEXT, type TEXT, status TEXT,
  price REAL, initial_count REAL, fill_count REAL, remaining_count REAL,
  created_ts REAL, last_update_ts REAL, fees REAL, raw_id INTEGER
);
CREATE TABLE IF NOT EXISTS p_fills (
  fill_id TEXT PRIMARY KEY, order_id TEXT, ticker TEXT, side TEXT, action TEXT,
  price REAL, count REAL, is_taker INTEGER, fee REAL, created_ts REAL, raw_id INTEGER
);
CREATE TABLE IF NOT EXISTS p_settlements (
  ticker TEXT NOT NULL, settled_ts REAL NOT NULL, result TEXT, yes_count REAL, no_count REAL,
  yes_cost REAL, no_cost REAL, revenue REAL, fee REAL, raw_id INTEGER,
  PRIMARY KEY (ticker, settled_ts)
);
CREATE TABLE IF NOT EXISTS p_positions (
  snapshot_ts REAL NOT NULL, ticker TEXT NOT NULL, position REAL, exposure REAL,
  realized_pnl REAL, fees_paid REAL, raw_id INTEGER, PRIMARY KEY (snapshot_ts, ticker)
);
CREATE TABLE IF NOT EXISTS p_balance (
  snapshot_ts REAL PRIMARY KEY, balance REAL, portfolio_value REAL, raw_id INTEGER
);
"""


def connect(path: Path | str = DEFAULT_DB) -> sqlite3.Connection:
    path = Path(path)
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=60)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.execute("INSERT OR IGNORE INTO meta VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),))
    conn.commit()
    return conn


def canon(params: dict | None) -> str:
    return json.dumps({k: v for k, v in sorted((params or {}).items()) if v is not None},
                      separators=(",", ":"), default=str)


def store_raw(conn: sqlite3.Connection, source: str, endpoint: str, params: dict | None,
              body: bytes, status: int | None = 200, fetched_at: float | None = None) -> int:
    """Persist raw bytes *before* any parsing. Returns raw_id."""
    cur = conn.execute(
        "INSERT INTO raw_responses (source, endpoint, params, fetched_at, http_status, sha256, body)"
        " VALUES (?,?,?,?,?,?,?)",
        (source, endpoint, canon(params), fetched_at or time.time(), status,
         hashlib.sha256(body).hexdigest(), zlib.compress(body, 6)))
    return cur.lastrowid


def raw_body(conn: sqlite3.Connection, raw_id: int) -> bytes:
    row = conn.execute("SELECT body, sha256 FROM raw_responses WHERE id=?", (raw_id,)).fetchone()
    data = zlib.decompress(row["body"])
    if hashlib.sha256(data).hexdigest() != row["sha256"]:
        raise ValueError(f"raw {raw_id}: checksum mismatch")
    return data


def log_transform(conn: sqlite3.Connection, raw_id: int, transform: str, version: str, rows: int) -> None:
    conn.execute("INSERT INTO transform_log (raw_id, transform, version, rows, at) VALUES (?,?,?,?,?)",
                 (raw_id, transform, version, rows, time.time()))


def get_state(conn, job: str) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM sync_state WHERE job=?", (job,)).fetchone()


def set_state(conn, job: str, cursor: str | None, done: bool = False, info: dict | None = None) -> None:
    conn.execute("INSERT INTO sync_state (job, cursor, done, updated_at, info) VALUES (?,?,?,?,?)"
                 " ON CONFLICT(job) DO UPDATE SET cursor=excluded.cursor, done=excluded.done,"
                 " updated_at=excluded.updated_at, info=excluded.info",
                 (job, cursor, int(done), time.time(), json.dumps(info) if info else None))
