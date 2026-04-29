import asyncio
import logging
from dataclasses import dataclass

import httpx

_GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
_log = logging.getLogger(__name__)

# Coordinates never change: cache indefinitely, bounded to avoid unbounded growth.
_geo_cache: dict[str, "GeoLocation"] = {}
_geo_lock = asyncio.Lock()


def clear_geo_cache() -> None:
    _geo_cache.clear()


@dataclass
class GeoLocation:
    lat: float
    lon: float
    name: str
    country: str
    timezone: str


async def resolve_city(city: str) -> "GeoLocation":
    """Resolve a city name to geographic coordinates.

    Results are cached for the process lifetime (coordinates don't change).
    Raises ValueError if the city is not found.
    Raises httpx.HTTPError on network issues.
    """
    key = city.strip().lower()
    if key in _geo_cache:
        _log.debug("Geocoding cache hit for %r", city)
        return _geo_cache[key]

    async with _geo_lock:
        # Double-check after acquiring lock (another coroutine may have filled it).
        if key in _geo_cache:
            return _geo_cache[key]

        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                _GEO_URL,
                params={"name": city, "count": 1, "language": "en", "format": "json"},
            )
        resp.raise_for_status()
        results = resp.json().get("results")
        if not results:
            _log.warning("City not found: %s", city)
            raise ValueError(f"City not found: {city}")
        loc = results[0]
        geo = GeoLocation(
            lat=loc["latitude"],
            lon=loc["longitude"],
            name=loc.get("name", city),
            country=loc.get("country", ""),
            timezone=loc.get("timezone", "UTC"),
        )
        _geo_cache[key] = geo
        _log.info("Resolved %r → %s, %s (%.4f, %.4f)", city, geo.name, geo.country, geo.lat, geo.lon)
        return geo
