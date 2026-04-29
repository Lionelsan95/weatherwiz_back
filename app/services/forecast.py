import logging

import httpx

from app.services._cache import TTLCache
from app.services.geocoding import resolve_city
from app.services.wmo import WMO_CODES

_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
_log = logging.getLogger(__name__)
_cache = TTLCache()


async def fetch_daily_forecast(city: str, days: int = 7) -> str:
    """Return a day-by-day forecast summary for up to 16 days.

    Raises ValueError if city not found.
    Raises httpx.HTTPError on network issues.
    """
    days = min(max(days, 1), 16)
    geo = await resolve_city(city)
    cache_key = f"daily:{geo.lat},{geo.lon}:{days}"

    cached = await _cache.get(cache_key)
    if cached:
        _log.debug("Cache hit for daily forecast %s (%d days)", geo.name, days)
        return cached

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            _FORECAST_URL,
            params={
                "latitude": geo.lat,
                "longitude": geo.lon,
                "daily": (
                    "weathercode,temperature_2m_max,temperature_2m_min,"
                    "precipitation_probability_max,windspeed_10m_max,"
                    "sunrise,sunset,uv_index_max"
                ),
                "forecast_days": days,
                "timezone": geo.timezone,
                "wind_speed_unit": "kmh",
            },
        )
    resp.raise_for_status()
    daily = resp.json()["daily"]

    lines = [f"Daily forecast for {geo.name}, {geo.country} ({days} days):"]
    for i, date in enumerate(daily["time"]):
        code = daily["weathercode"][i]
        condition = WMO_CODES.get(code, "unknown conditions")
        t_max = daily["temperature_2m_max"][i]
        t_min = daily["temperature_2m_min"][i]
        rain_prob = daily["precipitation_probability_max"][i]
        wind = daily["windspeed_10m_max"][i]
        uv = daily["uv_index_max"][i]
        sunrise = daily["sunrise"][i].split("T")[1] if daily["sunrise"][i] else "N/A"
        sunset = daily["sunset"][i].split("T")[1] if daily["sunset"][i] else "N/A"
        lines.append(
            f"  {date}: {condition}, {t_min}–{t_max}°C, "
            f"rain {rain_prob}%, wind {wind} km/h, UV {uv}, "
            f"sunrise {sunrise} / sunset {sunset}"
        )

    result = "\n".join(lines)
    await _cache.set(cache_key, result)
    _log.info("Daily forecast fetched for %s (%d days)", geo.name, days)
    return result


async def fetch_hourly_forecast(city: str, hours: int = 24) -> str:
    """Return an hour-by-hour forecast for the next N hours (max 48).

    Raises ValueError if city not found.
    Raises httpx.HTTPError on network issues.
    """
    hours = min(max(hours, 1), 48)
    geo = await resolve_city(city)
    cache_key = f"hourly:{geo.lat},{geo.lon}:{hours}"

    cached = await _cache.get(cache_key)
    if cached:
        _log.debug("Cache hit for hourly forecast %s (%d hours)", geo.name, hours)
        return cached

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            _FORECAST_URL,
            params={
                "latitude": geo.lat,
                "longitude": geo.lon,
                "hourly": (
                    "temperature_2m,apparent_temperature,"
                    "precipitation_probability,precipitation,"
                    "windspeed_10m,windgusts_10m,weathercode,visibility"
                ),
                "forecast_days": 2,
                "timezone": geo.timezone,
                "wind_speed_unit": "kmh",
            },
        )
    resp.raise_for_status()
    hourly = resp.json()["hourly"]

    lines = [f"Hourly forecast for {geo.name}, {geo.country} (next {hours}h):"]
    for i, ts in enumerate(hourly["time"][:hours]):
        code = hourly["weathercode"][i]
        condition = WMO_CODES.get(code, "unknown")
        temp = hourly["temperature_2m"][i]
        feels = hourly["apparent_temperature"][i]
        rain_prob = hourly["precipitation_probability"][i]
        precip = hourly["precipitation"][i]
        wind = hourly["windspeed_10m"][i]
        gusts = hourly["windgusts_10m"][i]
        vis = hourly["visibility"][i]
        time_label = ts.split("T")[1]
        lines.append(
            f"  {time_label}: {condition}, {temp}°C (feels {feels}°C), "
            f"rain {rain_prob}% ({precip}mm), wind {wind} km/h (gusts {gusts}), "
            f"visibility {vis}m"
        )

    result = "\n".join(lines)
    await _cache.set(cache_key, result)
    _log.info("Hourly forecast fetched for %s (%d hours)", geo.name, hours)
    return result
