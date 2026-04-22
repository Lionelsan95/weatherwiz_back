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


def fetch_weather(city: str) -> str:
    """Return a human-readable current weather string for a city.

    Uses Open-Meteo (free, no API key required).
    Raises ValueError if city is not found.
    Raises httpx.HTTPError on network issues.
    """
    geo = resolve_city(city)

    resp = httpx.get(
        _FORECAST_URL,
        params={
            "latitude": geo.lat,
            "longitude": geo.lon,
            "current_weather": True,
            "wind_speed_unit": "kmh",
        },
        timeout=10,
    )
    resp.raise_for_status()
    cw = resp.json()["current_weather"]

    condition = _WMO_CODES.get(cw["weathercode"], "unknown conditions")
    return (
        f"{geo.name}, {geo.country}: {cw['temperature']}°C, {condition}, "
        f"wind {cw['windspeed']} km/h"
    )
