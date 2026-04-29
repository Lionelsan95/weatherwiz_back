import logging

import httpx

from app.services._cache import TTLCache
from app.services.geocoding import resolve_city
from app.services.wmo import WMO_CODES

_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
_log = logging.getLogger(__name__)
_cache = TTLCache()


async def fetch_historical_weather(city: str, start_date: str, end_date: str) -> str:
    """Return historical daily weather for a city between two dates.

    Dates must be in YYYY-MM-DD format.
    Raises ValueError if city not found or dates are invalid.
    Raises httpx.HTTPError on network issues.
    """
    geo = await resolve_city(city)
    cache_key = f"historical:{geo.lat},{geo.lon}:{start_date}:{end_date}"

    cached = await _cache.get(cache_key)
    if cached:
        _log.debug("Cache hit for historical %s (%s→%s)", geo.name, start_date, end_date)
        return cached

    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            _ARCHIVE_URL,
            params={
                "latitude": geo.lat,
                "longitude": geo.lon,
                "start_date": start_date,
                "end_date": end_date,
                "daily": (
                    "weathercode,temperature_2m_max,temperature_2m_min,"
                    "precipitation_sum,windspeed_10m_max"
                ),
                "timezone": geo.timezone,
                "wind_speed_unit": "kmh",
            },
        )
    resp.raise_for_status()
    data = resp.json()
    daily = data.get("daily", {})
    dates = daily.get("time", [])

    if not dates:
        _log.warning("No historical data for %s between %s and %s", city, start_date, end_date)
        raise ValueError(f"No historical data for {city} between {start_date} and {end_date}.")

    lines = [f"Historical weather for {geo.name}, {geo.country} ({start_date} → {end_date}):"]
    for i, date in enumerate(dates):
        code = daily["weathercode"][i]
        condition = WMO_CODES.get(code, "unknown conditions")
        t_max = daily["temperature_2m_max"][i]
        t_min = daily["temperature_2m_min"][i]
        precip = daily["precipitation_sum"][i]
        wind = daily["windspeed_10m_max"][i]
        lines.append(
            f"  {date}: {condition}, {t_min}–{t_max}°C, "
            f"precipitation {precip}mm, wind {wind} km/h"
        )

    result = "\n".join(lines)
    await _cache.set(cache_key, result)
    _log.info("Historical weather fetched for %s (%d days)", geo.name, len(dates))
    return result
