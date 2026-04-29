import logging

import httpx

_IP_API_URL = "https://ip-api.com/json/"
_log = logging.getLogger(__name__)


async def fetch_location_by_ip() -> str:
    """Return the city for the current public IP address.

    Uses ip-api.com (free, no API key required for non-commercial use).
    Raises RuntimeError if geolocation fails.
    Raises httpx.HTTPError on network issues.
    """
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(_IP_API_URL)
    resp.raise_for_status()
    data = resp.json()

    if data.get("status") != "success":
        msg = data.get("message", "unknown error")
        _log.warning("IP geolocation failed: %s", msg)
        raise RuntimeError(f"IP geolocation failed: {msg}")

    city = data.get("city", "Unknown city")
    country = data.get("country", "")
    _log.info("IP geolocation resolved to %s, %s", city, country)
    return f"{city}, {country}"


async def fetch_location_by_user_id(user_id: str, location: str | None = None) -> str:
    """Resolve a location for the given user.

    Uses the caller-supplied location when provided; falls back to IP geolocation.
    """
    if location:
        _log.debug("Using supplied location for user %s: %s", user_id, location)
        return location
    _log.debug("No location for user %s, falling back to IP geolocation", user_id)
    return await fetch_location_by_ip()
