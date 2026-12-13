"""Latest reference USD/IDR rate, cached per server process."""
import json
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from threading import Lock
from time import monotonic
from urllib.request import Request, urlopen

API_URL = "https://api.frankfurter.dev/v2/rate/USD/IDR"
CACHE_SECONDS = 3600
RETRY_SECONDS = 60
MAX_CACHE_SECONDS = 72 * 3600


@dataclass(frozen=True)
class ExchangeRate:
    rate: Decimal
    date: date
    stale: bool = False


_cached = None
_cached_at = 0.0
_retry_at = 0.0
_lock = Lock()


def get_usd_idr():
    """Return latest reference rate, marked fallback cache, or None on failure."""
    global _cached, _cached_at, _retry_at
    with _lock:
        now = monotonic()
        if _cached is not None and now - _cached_at < CACHE_SECONDS:
            return _cached
        if now >= _retry_at:
            try:
                req = Request(API_URL, headers={"User-Agent": "RPPS/1.0", "Accept": "application/json"})
                with urlopen(req, timeout=4) as response:
                    data = json.load(response)
                if data.get("base", "").upper() != "USD" or data.get("quote", "").upper() != "IDR":
                    raise ValueError("Unexpected currency pair")
                rate = Decimal(str(data["rate"]))
                if not rate.is_finite() or rate <= 0:
                    raise ValueError("Invalid exchange rate")
                quote = ExchangeRate(rate=rate, date=date.fromisoformat(data["date"]))
                _cached, _cached_at, _retry_at = quote, monotonic(), 0.0
                return quote
            except (OSError, ValueError, KeyError, TypeError, InvalidOperation):
                _retry_at = monotonic() + RETRY_SECONDS
        if _cached is not None and now - _cached_at < MAX_CACHE_SECONDS:
            return replace(_cached, stale=True)
        return None


def format_usd(amount):
    amount = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"US$ {amount:,.2f}"


def format_idr(amount):
    amount = Decimal(str(amount)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return f"Rp {amount:,.0f}".replace(",", ".")


def convert_usd_to_idr(amount, quote):
    return Decimal(str(amount)) * quote.rate
