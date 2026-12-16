"""Read-only Kalshi API client for research.

* Public market data needs no credentials.
* Personal history (portfolio endpoints) needs an API key id + private key FILE on the
  machine running APEX. The key is loaded from disk at runtime and never written to the database.
* This client can only issue GET requests to an explicit allowlist of read endpoints.
  It cannot place, amend or cancel orders, and it cannot move money. Trading is out of scope.

Historical partition: markets settled / trades created before GET /historical/cutoff live under
/historical/*; newer data lives under the live endpoints. `paginate_both` walks both.
"""
from __future__ import annotations

import base64
import os
import re
import time
from pathlib import Path

from .http import Fetcher

PROD = "https://api.elections.kalshi.com/trade-api/v2"
DEMO = "https://demo-api.kalshi.co/trade-api/v2"

READ_ONLY_ENDPOINTS = [
    r"/exchange/status", r"/series", r"/series/[^/]+", r"/events", r"/events/[^/]+",
    r"/markets", r"/markets/[^/]+", r"/markets/[^/]+/orderbook", r"/markets/trades",
    r"/series/[^/]+/markets/[^/]+/candlesticks", r"/markets/candlesticks",
    r"/historical/cutoff", r"/historical/markets", r"/historical/markets/[^/]+",
    r"/historical/markets/[^/]+/candlesticks", r"/historical/trades",
    # authenticated, read-only
    r"/portfolio/balance", r"/portfolio/positions", r"/portfolio/orders", r"/portfolio/fills",
    r"/portfolio/settlements", r"/historical/fills", r"/historical/orders",
]
_ALLOWED = [re.compile("^" + p + "$") for p in READ_ONLY_ENDPOINTS]


class EndpointNotAllowed(PermissionError):
    pass


def num(v, scale: float = 1.0):
    """Kalshi returns '0.5600' dollar strings, *_fp strings, or (older) integer cents."""
    if v is None or v == "":
        return None
    try:
        return float(v) * scale
    except (TypeError, ValueError):
        return None


class Signer:
    """Signs requests with an Ed25519 or RSA private key loaded from a file path."""

    def __init__(self, key_id: str, key_path: str | Path):
        from cryptography.hazmat.primitives import serialization  # optional dependency
        self.key_id = key_id
        pem = Path(key_path).expanduser().read_bytes()
        self._key = serialization.load_pem_private_key(pem, password=None)

    def headers(self, method: str, path: str) -> dict:
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import ed25519, padding, rsa
        ts = str(int(time.time() * 1000))
        msg = (ts + method.upper() + path.split("?")[0]).encode()
        if isinstance(self._key, ed25519.Ed25519PrivateKey):
            sig = self._key.sign(msg)
        elif isinstance(self._key, rsa.RSAPrivateKey):
            sig = self._key.sign(msg, padding.PSS(mgf=padding.MGF1(hashes.SHA256()),
                                                  salt_length=padding.PSS.DIGEST_LENGTH), hashes.SHA256())
        else:
            raise ValueError("unsupported Kalshi key type (expected Ed25519 or RSA)")
        return {"KALSHI-ACCESS-KEY": self.key_id, "KALSHI-ACCESS-TIMESTAMP": ts,
                "KALSHI-ACCESS-SIGNATURE": base64.b64encode(sig).decode()}

    @classmethod
    def from_env(cls, env: str = "prod") -> "Signer | None":
        """Reads KALSHI_<ENV>_KEY_ID and KALSHI_<ENV>_KEY_FILE (a path, never the key itself)."""
        p = env.upper()
        kid, kfile = os.environ.get(f"KALSHI_{p}_KEY_ID"), os.environ.get(f"KALSHI_{p}_KEY_FILE")
        return cls(kid, kfile) if kid and kfile else None


class Kalshi:
    def __init__(self, fetcher: Fetcher, base: str = PROD, signer: Signer | None = None):
        self.f, self.base, self.signer = fetcher, base, signer
        self._prefix = "/" + base.split("/", 3)[3]  # /trade-api/v2

    def get(self, path: str, params: dict | None = None, auth: bool = False):
        if not any(r.match(path) for r in _ALLOWED):
            raise EndpointNotAllowed(f"GET {path} is not on the read-only allowlist")
        headers = None
        if auth:
            if not self.signer:
                raise PermissionError("this endpoint needs KALSHI_PROD_KEY_ID / KALSHI_PROD_KEY_FILE")
            headers = self.signer.headers("GET", self._prefix + path)
        return self.f.get_json("kalshi", self.base + path, params, headers=headers, endpoint=path)

    def paginate(self, path: str, key: str, params: dict | None = None, cursor: str | None = None,
                 auth: bool = False, on_page=None, max_pages: int | None = None):
        """Yields (items, raw_id, next_cursor). Resumable from `cursor`."""
        params = dict(params or {})
        pages = 0
        while True:
            if cursor:
                params["cursor"] = cursor
            body, raw_id = self.get(path, params, auth=auth)
            cursor = body.get("cursor") or None
            yield body.get(key) or [], raw_id, cursor
            pages += 1
            if not cursor or (max_pages and pages >= max_pages):
                return

    def cutoff(self) -> dict:
        body, _ = self.get("/historical/cutoff")
        return body
