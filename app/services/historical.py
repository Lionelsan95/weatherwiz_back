import httpx

from app.services.geocoding import resolve_city

_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

_WMO_CODES = {
    0: "clear sky", 1: "mainly clear", 2: "partly cloudy", 3: "overcast",
    45: "foggy", 48: "icy fog",
    51: "light drizzle", 53: "drizzle", 55: "heavy drizzle",
    61: "light rain", 63: "rain", 65: "heavy rain",
    71: "light snow", 73: "snow", 75: "heavy snow",
    80: "rain showers", 81: "showers", 82: "violent showers",
    95: "thunderstorm", 96: "thunderstorm with hail",
}


def fetch_historical_weather(city: str, start_date: str, end_date: str) -> str:
    """Return historical daily weather for a city between two dates.

    Dates must be in YYYY-MM-DD format.
    Raises ValueError if city not found or dates are invalid.
    Raises httpx.HTTPError on network issues.
    """
    geo = resolve_city(city)

    resp = httpx.get(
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
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    daily = data.get("daily", {})
    dates = daily.get("time", [])

    if not dates:
        raise ValueError(f"No historical data for {city} between {start_date} and {end_date}.")

    lines = [f"Historical weather for {geo.name}, {geo.country} ({start_date} → {end_date}):"]
    for i, date in enumerate(dates):
        code = daily["weathercode"][i]
        condition = _WMO_CODES.get(code, "unknown conditions")
        t_max = daily["temperature_2m_max"][i]
        t_min = daily["temperature_2m_min"][i]
        precip = daily["precipitation_sum"][i]
        wind = daily["windspeed_10m_max"][i]
        lines.append(
            f"  {date}: {condition}, {t_min}–{t_max}°C, "
            f"precipitation {precip}mm, wind {wind} km/h"
        )

    return "\n".join(lines)
