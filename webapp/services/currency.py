"""Retrieve and cache the latest available USD-to-IDR reference rate."""

import json
import time
from threading import Lock
from urllib.error import URLError
from urllib.request import urlopen

API_URL = "https://api.frankfurter.dev/v2/rate/usd/idr"
CACHE_SECONDS = 30 * 60
REQUEST_TIMEOUT_SECONDS = 5

_cache = None
_cache_time = 0.0
_cache_lock = Lock()


class CurrencyRateUnavailable(RuntimeError):
    """Raised when no current or cached reference rate can be retrieved."""


def get_usd_idr_rate():
    """Return rate, observation date, source, and whether the cache was used."""
    global _cache, _cache_time

    now = time.monotonic()
    with _cache_lock:
        if _cache is not None and now - _cache_time < CACHE_SECONDS:
            return {**_cache, "cached": True}

        try:
            with urlopen(API_URL, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                payload = json.load(response)
            rate = float(payload["rate"])
            date = str(payload["date"])
            if rate <= 0 or not date:
                raise ValueError("API returned an invalid rate")
            _cache = {
                "base": payload.get("base", "USD"),
                "quote": payload.get("quote", "IDR"),
                "rate": rate,
                "date": date,
                "source": "Frankfurter (frankfurter.dev)",
            }
            _cache_time = now
            return {**_cache, "cached": False}
        except (KeyError, TypeError, ValueError, URLError, TimeoutError, OSError) as exc:
            if _cache is not None:
                return {**_cache, "cached": True}
            raise CurrencyRateUnavailable(
                "Kurs terbaru belum tersedia. Coba muat ulang beberapa saat lagi."
            ) from exc
