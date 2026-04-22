import httpx

from app.services.geocoding import resolve_city

_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

_WMO_CODES = {
    0: "clear sky", 1: "mainly clear", 2: "partly cloudy", 3: "overcast",
    45: "foggy", 48: "icy fog",
    51: "light drizzle", 53: "drizzle", 55: "heavy drizzle",
    61: "light rain", 63: "rain", 65: "heavy rain",
    71: "light snow", 73: "snow", 75: "heavy snow",
    80: "rain showers", 81: "showers", 82: "violent showers",
    95: "thunderstorm", 96: "thunderstorm with hail",
}


def fetch_daily_forecast(city: str, days: int = 7) -> str:
    """Return a day-by-day forecast summary for up to 16 days.

    Raises ValueError if city not found.
    Raises httpx.HTTPError on network issues.
    """
    days = min(max(days, 1), 16)
    geo = resolve_city(city)

    resp = httpx.get(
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
        timeout=10,
    )
    resp.raise_for_status()
    daily = resp.json()["daily"]

    lines = [f"Daily forecast for {geo.name}, {geo.country} ({days} days):"]
    for i, date in enumerate(daily["time"]):
        code = daily["weathercode"][i]
        condition = _WMO_CODES.get(code, "unknown conditions")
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

    return "\n".join(lines)


def fetch_hourly_forecast(city: str, hours: int = 24) -> str:
    """Return an hour-by-hour forecast for the next N hours (max 48).

    Raises ValueError if city not found.
    Raises httpx.HTTPError on network issues.
    """
    hours = min(max(hours, 1), 48)
    geo = resolve_city(city)

    resp = httpx.get(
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
        timeout=10,
    )
    resp.raise_for_status()
    hourly = resp.json()["hourly"]

    lines = [f"Hourly forecast for {geo.name}, {geo.country} (next {hours}h):"]
    for i, ts in enumerate(hourly["time"][:hours]):
        code = hourly["weathercode"][i]
        condition = _WMO_CODES.get(code, "unknown")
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

    return "\n".join(lines)
