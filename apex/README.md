# APEX Research Database

A research-only data platform for Kalshi prediction markets. It acquires, preserves, validates and
analyzes data that can improve forecasting accuracy. **It cannot trade:** the Kalshi client
only issues GET requests to a hard-coded allowlist of read endpoints. Order, cancel, transfer and
withdrawal endpoints are not reachable from this code.

Python 3.10+, standard library only. Optional: `cryptography` (to sign requests for your own
account history) and `websockets` (for websocket capture).

```bash
cd apex
python -m apex init                                    # ~/.apex/apex.db (or --db PATH / APEX_DB)
python -m apex backfill series                         # all 18k+ series: rules, fees, settlement sources
python -m apex backfill markets --series KXNBAGAME KXFED KXHIGHNY      # both historical + live partitions
python -m apex backfill markets --category Economics   # every series in a category
python -m apex backfill markets --all                  # every non-combo market on the exchange (large)
python -m apex backfill candles --series KXNBAGAME     # hourly price/bid/ask/volume/OI history
python -m apex backfill trades  --series KXFED         # every historical trade
python -m apex capture --interval 30 --top 200         # permanent live capture (leave running)
python -m apex ext                                     # all keyless external connectors
python -m apex forecast backtest --horizon 24 6 1      # point-in-time baselines + walk-forward models
python -m apex forecast live --league nba              # live sportsbook-consensus forecasts
python -m apex research                                # inefficiency / calibration report
python -m apex verify                                  # integrity checks (exit 1 on any issue)
python -m apex dashboard -o apex_dashboard.html
python -m unittest discover tests
```

## 1. Kalshi historical data

* **Series**: title, category, frequency, fee type and multiplier, contract terms URL, settlement sources.
* **Events**: title, mutual exclusivity (used for related-contract analysis).
* **Markets**: rules (`rules_primary`/`rules_secondary`), strikes, created/open/close/expected-expiration/
  settlement timestamps, status, result, settlement value, volume, open interest, last/bid/ask.
* **Candlesticks**: 1-minute, hourly or daily OHLC of trade price, bid and ask, plus volume and open interest.
* **Trades**: every execution with price, size, taker side and block flag.

**Historical cutoff.** Kalshi moves settled markets and old trades into a separate `/historical/*`
partition (`GET /historical/cutoff`). Every backfill walks both partitions. Each market row records
which partition (`tier`) it came from, and candles and trades are fetched from the matching endpoint.
Cursors are checkpointed after every page in `sync_state`, so an interrupted backfill resumes where it stopped.

## 2. Live data capture

`apex capture` runs forever. Each cycle records:

| What | How |
|---|---|
| New listings, status changes, settlements | `GET /markets?min_updated_ts=` diffed against the stored state, written to `k_market_log` |
| Every trade | `GET /markets/trades?min_ts=` (overlapping windows, deduplicated by `trade_id`) |
| Order books | full-depth snapshots of the watched set, stored only when changed |
| Sequence numbers | a local monotonically increasing sequence across all captured events (`seq_source='local'`) |

Raw responses are stored before anything is parsed.

Limits of REST capture:
* Polling sees every *observed* state, not every intermediate book change.
* Kalshi does not always bump `updated_time` on a pure price move, so tick-level price history comes from trades and book snapshots.

`apex capture-ws` records every `orderbook_delta`, `trade` and lifecycle message with the exchange's own
`sid`/`seq`. It detects sequence gaps and re-snapshots. Kalshi requires an API key for websockets, so
this runs only on your machine.

## 3. Personal trading history

* `apex personal csv export.csv`: Kalshi's account-history export. No keys involved.
* `apex personal api`: on **your own machine**, set `KALSHI_PROD_KEY_ID` and
  `KALSHI_PROD_KEY_FILE=/path/to/key.pem` (a *path*; never paste a key anywhere). It imports orders,
  fills, settlements, positions and balance, including the historical partition. It supports both
  Ed25519 and RSA keys.

Only trading fields are stored. No password, private key or personal identity data is requested or kept.

## 4. External data

Every row carries `source`, `url`, `published_at`, `retrieved_at` and **`available_at`**, the
earliest time the fact was knowable.

| Connector | Source | Point-in-time quality |
|---|---|---|
| `nws_obs` / `nws_fcst` | National Weather Service observations and hourly forecasts for the stations Kalshi's temperature markets settle on | observation time plus a 20-minute lag; forecast issue time |
| `bls` | Bureau of Labor Statistics: CPI, core CPI, unemployment, payrolls | latest vintage, so `available_at` = retrieval time (no backdating) |
| `fred` | ALFRED real-time vintages (needs `FRED_API_KEY`) | true first-release dates |
| `fed` | Federal Reserve monetary-policy, press and speech feeds | RSS publication time |
| `sec` | SEC EDGAR 10-K/10-Q/8-K filings | EDGAR acceptance timestamp |
| `coinbase` | BTC/ETH/SOL hourly candles | candle close |
| `espn` | game status and final scores | retrieval time |
| `manifold`, `polymarket` | independent prediction-market probabilities | observation time |
| `sportsbooks` | Action Network consensus moneylines (de-vigged) and public ticket/money % | observation time |
| `gdelt` | news article index | first-seen time (the service is intermittent) |
| polls | `connectors.import_polls_csv(conn, path, source)`, attribution required | publication time you supply |

There is no free official polling API. Sources that need paid keys are intentionally left out.

## 5. Forecast database

`forecasts` rows are **immutable**: SQLite triggers abort every `UPDATE`/`DELETE`, and an insert whose
market price is newer than the prediction time. Each row stores:
* market ticker and prediction timestamp
* probability and 90% interval
* model name and version; `live` or `backtest` mode
* the exchange bid/ask/mid at prediction time
* the JSON list of every input with its `available_at`, plus its SHA-256

Outcomes and errors are never written onto a forecast; the `forecast_scores` view joins them. A new
model version writes new rows, and old rows stay as they were.

Included models:
* `market_mid`: the exchange mid. The baseline every model must beat.
* `recal_mid`: a walk-forward, per-category logit recalibration of the mid, refit monthly on labels
  public before the month began (minus the horizon). It quantifies favourite/longshot bias out of sample.
* `sportsbook_devig` (live): the de-vigged sportsbook consensus for Kalshi game markets.

## 6. Data science (`apex research`)

Reports:
* coverage
* calibration (reliability with Wilson intervals)
* Brier, log loss and skill versus the exchange, by model, category and month
* a chronological 70/30 train/test of price bias per category, with significance
* spread versus error
* accuracy at 48/24/12/6/3/1 hours before scheduled expiry
* related-contract gaps: mutually exclusive events whose YES asks or bids don't sum to $1 after taker fees
* an event study of market moves after Federal Reserve releases
* independent forecasts versus the exchange

## 7. Research integrity

* **Raw first.** Every response is compressed, SHA-256-addressed and append-only (`raw_responses` triggers).
* **Lineage.** Every normalized row has a `raw_id`, and every parse is logged in `transform_log` with
  its transform version.
* **No look-ahead.** Features are read only through `apex.pit.PITContext(t)`, which refuses any input
  with `available_at > t` and records each input used.
  * Backtests anchor on the market's *scheduled* expiry (fixed at listing), never on its actual
    settlement time.
  * Training labels must settle before the prediction time.
  * Data that may have been revised is never backdated.
* **Chronological evaluation only.** Walk-forward refits and time-ordered train/test with a label gap.
* `apex verify` re-hashes stored raw bytes and checks lineage, look-ahead, post-settlement
  forecasts and the immutability triggers.

## 8. Dashboards

`apex dashboard` writes one self-contained HTML file covering:
* historical coverage and data completeness, with source freshness
* calibration and model-versus-exchange accuracy
* category performance and the out-of-sample bias test
* price convergence before expiry, spread versus error, and related-contract gaps
* the Federal Reserve event study
* your trading performance
* model skill by month

## Running it permanently

On your own computer or a small always-on server:

```bash
# crontab
*/30 * * * *  cd ~/Lifeos/apex && python3 -m apex ext >> ~/.apex/ext.log 2>&1
15 4 * * *    cd ~/Lifeos/apex && python3 -m apex backfill markets --category Sports Economics "Climate and Weather" && python3 -m apex backfill candles --limit 20000
30 5 * * *    cd ~/Lifeos/apex && python3 -m apex forecast backtest --horizon 24 6 1 && python3 -m apex dashboard -o ~/.apex/dashboard.html
# and keep `python3 -m apex capture` running under systemd/launchd/tmux
```

Autonomous live trading is **not** part of this package and is not activated by anything here.
