import httpx

_IP_API_URL = "https://ip-api.com/json/"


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
        raise RuntimeError(f"IP geolocation failed: {data.get('message', 'unknown error')}")

    city = data.get("city", "Unknown city")
    country = data.get("country", "")
    return f"{city}, {country}"


async def fetch_location_by_user_id(user_id: str, location: str | None = None) -> str:
    """Resolve a location for the given user.

    Uses the caller-supplied location when provided; falls back to IP geolocation.
    """
    if location:
        return location
    return await fetch_location_by_ip()
