import pytest
import respx
import httpx

from app.services.geocoding import _GEO_URL
from app.services.weather import fetch_weather, _FORECAST_URL


GEO_SUCCESS = {
    "results": [{"name": "Paris", "country": "France", "latitude": 48.85, "longitude": 2.35}]
}

FORECAST_SUCCESS = {
    "current_weather": {"temperature": 18.5, "windspeed": 12.0, "weathercode": 2}
}


@respx.mock
async def test_fetch_weather_returns_formatted_string():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json=GEO_SUCCESS))
    respx.get(_FORECAST_URL).mock(return_value=httpx.Response(200, json=FORECAST_SUCCESS))

    result = await fetch_weather("Paris")

    assert "Paris" in result
    assert "18.5°C" in result
    assert "partly cloudy" in result
    assert "12.0 km/h" in result


@respx.mock
async def test_fetch_weather_raises_for_unknown_city():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json={"results": []}))

    with pytest.raises(ValueError, match="City not found"):
        await fetch_weather("Atlantis")


@respx.mock
async def test_fetch_weather_raises_on_http_error():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(500))

    with pytest.raises(httpx.HTTPStatusError):
        await fetch_weather("Paris")


@respx.mock
async def test_fetch_weather_unknown_wmo_code():
    geo = {**GEO_SUCCESS}
    forecast = {"current_weather": {"temperature": 5.0, "windspeed": 3.0, "weathercode": 999}}
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json=geo))
    respx.get(_FORECAST_URL).mock(return_value=httpx.Response(200, json=forecast))

    result = await fetch_weather("Paris")
    assert "unknown conditions" in result
