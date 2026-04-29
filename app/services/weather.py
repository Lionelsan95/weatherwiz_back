import logging

import httpx

from app.services._cache import TTLCache
from app.services.geocoding import resolve_city
from app.services.wmo import WMO_CODES

_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
_log = logging.getLogger(__name__)
_cache = TTLCache()


async def fetch_weather(city: str) -> str:
    """Return a human-readable current weather string for a city.

    Uses Open-Meteo (free, no API key required).
    Raises ValueError if city is not found.
    Raises httpx.HTTPError on network issues.
    """
    geo = await resolve_city(city)
    cache_key = f"weather:{geo.lat},{geo.lon}"

    cached = await _cache.get(cache_key)
    if cached:
        _log.debug("Cache hit for weather %s", geo.name)
        return cached

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            _FORECAST_URL,
            params={
                "latitude": geo.lat,
                "longitude": geo.lon,
                "current_weather": True,
                "wind_speed_unit": "kmh",
            },
        )
    resp.raise_for_status()
    cw = resp.json()["current_weather"]

    code = cw["weathercode"]
    condition = WMO_CODES.get(code, "unknown conditions")
    if condition == "unknown conditions":
        _log.warning("Unknown WMO code %d for %s", code, geo.name)

    result = (
        f"{geo.name}, {geo.country}: {cw['temperature']}°C, {condition}, "
        f"wind {cw['windspeed']} km/h"
    )
    await _cache.set(cache_key, result)
    _log.info("Weather fetched for %s: %s", geo.name, result)
    return result
