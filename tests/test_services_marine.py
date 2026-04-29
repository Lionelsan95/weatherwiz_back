import pytest
import respx
import httpx

from app.services.geocoding import _GEO_URL
from app.services.marine import fetch_marine_forecast, _MARINE_URL

GEO_SUCCESS = {
    "results": [{"name": "Biarritz", "country": "France", "latitude": 43.48,
                 "longitude": -1.56, "timezone": "Europe/Paris"}]
}

MARINE_SUCCESS = {
    "daily": {
        "time": ["2026-04-26"],
        "wave_height_max": [1.8],
        "wave_direction_dominant": [270],
        "wave_period_max": [9.0],
        "wind_wave_height_max": [1.2],
        "swell_wave_height_max": [1.4],
        "swell_wave_direction_dominant": [265],
    }
}


@respx.mock
async def test_fetch_marine_forecast_returns_summary():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json=GEO_SUCCESS))
    respx.get(_MARINE_URL).mock(return_value=httpx.Response(200, json=MARINE_SUCCESS))

    result = await fetch_marine_forecast("Biarritz", days=1)

    assert "Biarritz" in result
    assert "1.8m" in result
    assert "swell" in result


@respx.mock
async def test_fetch_marine_forecast_raises_on_unknown_city():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json={"results": []}))

    with pytest.raises(ValueError, match="City not found"):
        await fetch_marine_forecast("Atlantis")


@respx.mock
async def test_fetch_marine_forecast_raises_on_http_error():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json=GEO_SUCCESS))
    respx.get(_MARINE_URL).mock(return_value=httpx.Response(503))

    with pytest.raises(httpx.HTTPStatusError):
        await fetch_marine_forecast("Biarritz")
