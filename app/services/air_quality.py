import logging

import httpx

from app.services._cache import TTLCache
from app.services.geocoding import resolve_city

_AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
_log = logging.getLogger(__name__)
_cache = TTLCache()

_AQI_LABELS = {
    range(0, 21): "Good",
    range(21, 41): "Fair",
    range(41, 61): "Moderate",
    range(61, 81): "Poor",
    range(81, 101): "Very Poor",
}


def _aqi_label(value: float | None) -> str:
    if value is None:
        return "N/A"
    for r, label in _AQI_LABELS.items():
        if int(value) in r:
            return label
    return "Hazardous"


async def fetch_air_quality(city: str) -> str:
    """Return current air quality including AQI, particulates, and pollen for a city.

    Uses Open-Meteo Air Quality API (free, no key required).
    Raises ValueError if city not found.
    Raises httpx.HTTPError on network issues.
    """
    geo = await resolve_city(city)
    cache_key = f"aq:{geo.lat},{geo.lon}"

    cached = await _cache.get(cache_key)
    if cached:
        _log.debug("Cache hit for air quality %s", geo.name)
        return cached

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            _AQ_URL,
            params={
                "latitude": geo.lat,
                "longitude": geo.lon,
                "current": (
                    "european_aqi,pm2_5,pm10,"
                    "pollen_birch,pollen_grass,pollen_ragweed,"
                    "dust,uv_index"
                ),
                "timezone": geo.timezone,
            },
        )
    resp.raise_for_status()
    current = resp.json().get("current", {})

    aqi = current.get("european_aqi")
    pm25 = current.get("pm2_5")
    pm10 = current.get("pm10")
    pollen_birch = current.get("pollen_birch")
    pollen_grass = current.get("pollen_grass")
    pollen_ragweed = current.get("pollen_ragweed")
    dust = current.get("dust")
    uv = current.get("uv_index")

    def fmt(v, unit=""):
        return f"{v}{unit}" if v is not None else "N/A"

    result = (
        f"Air quality for {geo.name}, {geo.country}:\n"
        f"  AQI (European): {fmt(aqi)} — {_aqi_label(aqi)}\n"
        f"  PM2.5: {fmt(pm25, ' µg/m³')} | PM10: {fmt(pm10, ' µg/m³')}\n"
        f"  Pollen — Birch: {fmt(pollen_birch, ' grains/m³')}, "
        f"Grass: {fmt(pollen_grass, ' grains/m³')}, "
        f"Ragweed: {fmt(pollen_ragweed, ' grains/m³')}\n"
        f"  Dust: {fmt(dust, ' µg/m³')} | UV index: {fmt(uv)}"
    )
    await _cache.set(cache_key, result)
    _log.info("Air quality fetched for %s (AQI=%s)", geo.name, aqi)
    return result
