import pytest
import respx
import httpx

from app.services.geocoding import _GEO_URL
from app.services.historical import fetch_historical_weather, _ARCHIVE_URL

GEO_SUCCESS = {
    "results": [{"name": "Yaoundé", "country": "Cameroon", "latitude": 3.87,
                 "longitude": 11.52, "timezone": "Africa/Douala"}]
}

ARCHIVE_SUCCESS = {
    "daily": {
        "time": ["2025-06-01", "2025-06-02"],
        "weathercode": [61, 3],
        "temperature_2m_max": [28.0, 26.0],
        "temperature_2m_min": [20.0, 19.0],
        "precipitation_sum": [12.4, 0.0],
        "windspeed_10m_max": [10.0, 8.0],
    }
}


@respx.mock
async def test_fetch_historical_weather_returns_summary():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json=GEO_SUCCESS))
    respx.get(_ARCHIVE_URL).mock(return_value=httpx.Response(200, json=ARCHIVE_SUCCESS))

    result = await fetch_historical_weather("Yaoundé", "2025-06-01", "2025-06-02")

    assert "Yaoundé" in result
    assert "2025-06-01" in result
    assert "slight rain" in result
    assert "12.4mm" in result


@respx.mock
async def test_fetch_historical_weather_raises_on_unknown_city():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json={"results": []}))

    with pytest.raises(ValueError, match="City not found"):
        await fetch_historical_weather("Atlantis", "2025-06-01", "2025-06-02")


@respx.mock
async def test_fetch_historical_weather_raises_on_http_error():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json=GEO_SUCCESS))
    respx.get(_ARCHIVE_URL).mock(return_value=httpx.Response(500))

    with pytest.raises(httpx.HTTPStatusError):
        await fetch_historical_weather("Yaoundé", "2025-06-01", "2025-06-02")
