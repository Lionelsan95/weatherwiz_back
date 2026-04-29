import logging
from dataclasses import dataclass

import httpx

_GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
_log = logging.getLogger(__name__)


@dataclass
class GeoLocation:
    lat: float
    lon: float
    name: str
    country: str
    timezone: str


async def resolve_city(city: str) -> GeoLocation:
    """Resolve a city name to geographic coordinates.

    Raises ValueError if the city is not found.
    Raises httpx.HTTPError on network issues.
    """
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
    _log.info("Resolved %r → %s, %s (%.4f, %.4f)", city, geo.name, geo.country, geo.lat, geo.lon)
    return geo
