from __future__ import annotations

import json
import time
from pathlib import Path

from geopy.geocoders import Nominatim

CACHE_DIR = Path(__file__).resolve().parent.parent / "cache"
CACHE_FILE = CACHE_DIR / "geocode.json"


class RateLimiter:
    def __init__(self, interval: float = 1.0):
        self.interval = interval
        self._last = 0.0

    def wait(self):
        elapsed = time.monotonic() - self._last
        if elapsed < self.interval:
            time.sleep(self.interval - elapsed)
        self._last = time.monotonic()


def _load_cache() -> dict[str, list[float]]:
    if not CACHE_FILE.exists():
        return {}
    with open(CACHE_FILE) as f:
        return json.load(f)


def _save_cache(cache: dict):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    with open(CACHE_FILE, "w") as f:
        json.dump(cache, f, indent=2)


_geolocator = Nominatim(user_agent="walkability-scorer")
_rate_limiter = RateLimiter()


def geocode(address: str, use_cache: bool = True) -> tuple[float, float]:
    cache = _load_cache() if use_cache else {}
    if use_cache and address in cache:
        return tuple(cache[address])  # type: ignore

    _rate_limiter.wait()
    loc = _geolocator.geocode(address)
    if loc is None:
        raise ValueError(f"Could not geocode address: {address}")
    result = (loc.latitude, loc.longitude)

    if use_cache:
        cache[address] = result
        _save_cache(cache)

    return result


def geocode_batch(
    addresses: list[str], use_cache: bool = True
) -> dict[str, tuple[float, float]]:
    results: dict[str, tuple[float, float]] = {}
    for addr in addresses:
        try:
            results[addr] = geocode(addr, use_cache=use_cache)
        except ValueError:
            results[addr] = None
    return results
