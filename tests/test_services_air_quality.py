import pytest
import respx
import httpx

from app.services.geocoding import _GEO_URL
from app.services.air_quality import fetch_air_quality, _AQ_URL

GEO_SUCCESS = {
    "results": [{"name": "Lyon", "country": "France", "latitude": 45.75,
                 "longitude": 4.85, "timezone": "Europe/Paris"}]
}

AQ_SUCCESS = {
    "current": {
        "european_aqi": 35,
        "pm2_5": 12.4,
        "pm10": 20.1,
        "pollen_birch": 5.0,
        "pollen_grass": 2.0,
        "pollen_ragweed": 0.0,
        "dust": 8.3,
        "uv_index": 3.0,
    }
}


@respx.mock
async def test_fetch_air_quality_returns_summary():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json=GEO_SUCCESS))
    respx.get(_AQ_URL).mock(return_value=httpx.Response(200, json=AQ_SUCCESS))

    result = await fetch_air_quality("Lyon")

    assert "Lyon" in result
    assert "AQI" in result
    assert "PM2.5" in result
    assert "Pollen" in result
    assert "Fair" in result


@respx.mock
async def test_fetch_air_quality_raises_on_unknown_city():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json={"results": []}))

    with pytest.raises(ValueError, match="City not found"):
        await fetch_air_quality("Atlantis")


@respx.mock
async def test_fetch_air_quality_raises_on_http_error():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json=GEO_SUCCESS))
    respx.get(_AQ_URL).mock(return_value=httpx.Response(503))

    with pytest.raises(httpx.HTTPStatusError):
        await fetch_air_quality("Lyon")
