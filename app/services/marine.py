import logging

import httpx

from app.services._cache import TTLCache
from app.services.geocoding import resolve_city

_MARINE_URL = "https://marine-api.open-meteo.com/v1/marine"
_log = logging.getLogger(__name__)
_cache = TTLCache()


async def fetch_marine_forecast(city: str, days: int = 3) -> str:
    """Return a marine forecast (waves, swell) for a coastal city.

    Best used for cities near the coast. Inland cities will return data but
    values may not be meaningful.
    Raises ValueError if city not found.
    Raises httpx.HTTPError on network issues.
    """
    days = min(max(days, 1), 7)
    geo = await resolve_city(city)
    cache_key = f"marine:{geo.lat},{geo.lon}:{days}"

    cached = await _cache.get(cache_key)
    if cached:
        _log.debug("Cache hit for marine forecast %s (%d days)", geo.name, days)
        return cached

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            _MARINE_URL,
            params={
                "latitude": geo.lat,
                "longitude": geo.lon,
                "daily": (
                    "wave_height_max,wave_direction_dominant,wave_period_max,"
                    "wind_wave_height_max,swell_wave_height_max,swell_wave_direction_dominant"
                ),
                "forecast_days": days,
                "timezone": geo.timezone,
            },
        )
    resp.raise_for_status()
    daily = resp.json().get("daily", {})
    dates = daily.get("time", [])

    if not dates:
        _log.info("No marine data for %s (likely inland)", geo.name)
        return f"No marine data available for {geo.name}, {geo.country}."

    def _fmt(v: object, unit: str = "") -> str:
        return f"{v}{unit}" if v is not None else "N/A"

    lines = [f"Marine forecast for {geo.name}, {geo.country} ({days} days):"]
    for i, date in enumerate(dates):
        wave_h = daily["wave_height_max"][i]
        wave_dir = daily["wave_direction_dominant"][i]
        wave_p = daily["wave_period_max"][i]
        wind_wave = daily["wind_wave_height_max"][i]
        swell_h = daily["swell_wave_height_max"][i]
        swell_dir = daily["swell_wave_direction_dominant"][i]

        lines.append(
            f"  {date}: wave {_fmt(wave_h, 'm')} / {_fmt(wave_dir, '°')} / period {_fmt(wave_p, 's')}, "
            f"wind wave {_fmt(wind_wave, 'm')}, "
            f"swell {_fmt(swell_h, 'm')} / {_fmt(swell_dir, '°')}"
        )

    result = "\n".join(lines)
    await _cache.set(cache_key, result)
    _log.info("Marine forecast fetched for %s (%d days)", geo.name, days)
    return result
