import httpx

_GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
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
    geo_resp = httpx.get(
        _GEO_URL,
        params={"name": city, "count": 1, "language": "en", "format": "json"},
        timeout=10,
    )
    geo_resp.raise_for_status()
    geo_data = geo_resp.json()

    results = geo_data.get("results")
    if not results:
        raise ValueError(f"City not found: {city}")

    loc = results[0]
    lat, lon = loc["latitude"], loc["longitude"]
    name = loc.get("name", city)
    country = loc.get("country", "")

    forecast_resp = httpx.get(
        _FORECAST_URL,
        params={
            "latitude": lat,
            "longitude": lon,
            "current_weather": True,
            "wind_speed_unit": "kmh",
        },
        timeout=10,
    )
    forecast_resp.raise_for_status()
    cw = forecast_resp.json()["current_weather"]

    condition = _WMO_CODES.get(cw["weathercode"], "unknown conditions")
    return (
        f"{name}, {country}: {cw['temperature']}°C, {condition}, "
        f"wind {cw['windspeed']} km/h"
    )
