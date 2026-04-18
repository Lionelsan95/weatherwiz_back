import httpx

_IP_API_URL = "http://ip-api.com/json/"


def fetch_location_by_ip() -> str:
    """Return the city for the current public IP address.

    Uses ip-api.com (free, no API key required for non-commercial use).
    Raises RuntimeError if geolocation fails.
    Raises httpx.HTTPError on network issues.
    """
    resp = httpx.get(_IP_API_URL, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    if data.get("status") != "success":
        raise RuntimeError(f"IP geolocation failed: {data.get('message', 'unknown error')}")

    city = data.get("city", "Unknown city")
    country = data.get("country", "")
    return f"{city}, {country}"


def fetch_location_by_user_id(user_id: str) -> str:
    """Resolve a user_id to a location.

    Placeholder: extend this to hit a real user-profile service.
    Falls back to IP geolocation for unknown user IDs.
    """
    _STATIC_USERS = {
        "1": "Miami, US",
        "2": "San Francisco, US",
    }
    if user_id in _STATIC_USERS:
        return _STATIC_USERS[user_id]
    return fetch_location_by_ip()
