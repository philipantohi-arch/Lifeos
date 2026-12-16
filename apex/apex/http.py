"""HTTP fetcher that stores every response in raw_responses before returning it."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request

from . import db

USER_AGENT = "apex-research/0.1"


class FetchError(RuntimeError):
    def __init__(self, msg: str, status: int | None = None, body: bytes = b""):
        super().__init__(msg)
        self.status, self.body = status, body


class Fetcher:
    """Rate-limited GET with retries. Every 2xx/4xx body is persisted raw (with source attribution)."""

    def __init__(self, conn, min_interval: float = 0.1, timeout: float = 30, retries: int = 4,
                 user_agent: str = USER_AGENT):
        self.conn = conn
        self.min_interval, self.timeout, self.retries = min_interval, timeout, retries
        self.user_agent = user_agent
        self._last = 0.0
        self.calls = 0

    def get(self, source: str, url: str, params: dict | None = None, headers: dict | None = None,
            store: bool = True, endpoint: str | None = None) -> tuple[bytes, int | None]:
        q = urllib.parse.urlencode({k: v for k, v in (params or {}).items() if v is not None})
        full = url + (("&" if "?" in url else "?") + q if q else "")
        hdrs = {"User-Agent": self.user_agent, "Accept": "application/json, */*"}
        hdrs.update(headers or {})
        delay = 1.0
        for attempt in range(self.retries + 1):
            wait = self.min_interval - (time.time() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.time()
            self.calls += 1
            fetched_at = time.time()
            try:
                with urllib.request.urlopen(urllib.request.Request(full, headers=hdrs),
                                            timeout=self.timeout) as r:
                    body, status = r.read(), r.status
            except urllib.error.HTTPError as e:
                body, status = e.read(), e.code
                if status in (429, 500, 502, 503, 504) and attempt < self.retries:
                    time.sleep(delay)
                    delay *= 2
                    continue
                raw_id = self._store(source, endpoint or url, params, body, status, fetched_at) if store else None
                raise FetchError(f"{status} {full}: {body[:200]!r}", status, body) from None
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                if attempt < self.retries:
                    time.sleep(delay)
                    delay *= 2
                    continue
                raise FetchError(f"network error {full}: {e}") from None
            raw_id = self._store(source, endpoint or url, params, body, status, fetched_at) if store else None
            return body, raw_id
        raise FetchError(f"exhausted retries: {full}")

    def get_json(self, source: str, url: str, params: dict | None = None, **kw):
        body, raw_id = self.get(source, url, params, **kw)
        return json.loads(body), raw_id

    def _store(self, source, endpoint, params, body, status, fetched_at):
        raw_id = db.store_raw(self.conn, source, endpoint, params, body, status, fetched_at)
        self.conn.commit()
        return raw_id
