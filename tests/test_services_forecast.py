import pytest
import respx
import httpx

from app.services.geocoding import _GEO_URL
from app.services.forecast import fetch_daily_forecast, fetch_hourly_forecast, _FORECAST_URL

GEO_SUCCESS = {
    "results": [{"name": "Strasbourg", "country": "France", "latitude": 48.58,
                 "longitude": 7.75, "timezone": "Europe/Paris"}]
}

DAILY_SUCCESS = {
    "daily": {
        "time": ["2026-04-26", "2026-04-27"],
        "weathercode": [2, 61],
        "temperature_2m_max": [16.0, 11.0],
        "temperature_2m_min": [8.0, 6.0],
        "precipitation_probability_max": [20, 80],
        "windspeed_10m_max": [15.0, 25.0],
        "uv_index_max": [4.0, 2.0],
        "sunrise": ["2026-04-26T06:30", "2026-04-27T06:28"],
        "sunset": ["2026-04-26T20:45", "2026-04-27T20:47"],
    }
}

HOURLY_SUCCESS = {
    "hourly": {
        "time": ["2026-04-22T14:00", "2026-04-22T15:00"],
        "weathercode": [0, 61],
        "temperature_2m": [20.0, 18.0],
        "apparent_temperature": [19.0, 16.0],
        "precipitation_probability": [5, 60],
        "precipitation": [0.0, 1.2],
        "windspeed_10m": [10.0, 18.0],
        "windgusts_10m": [15.0, 28.0],
        "visibility": [20000, 8000],
    }
}


@respx.mock
async def test_fetch_daily_forecast_returns_summary():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json=GEO_SUCCESS))
    respx.get(_FORECAST_URL).mock(return_value=httpx.Response(200, json=DAILY_SUCCESS))

    result = await fetch_daily_forecast("Strasbourg", days=2)

    assert "Strasbourg" in result
    assert "2026-04-26" in result
    assert "partly cloudy" in result
    assert "80%" in result


@respx.mock
async def test_fetch_daily_forecast_clamps_days_to_16():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json=GEO_SUCCESS))
    respx.get(_FORECAST_URL).mock(return_value=httpx.Response(200, json=DAILY_SUCCESS))

    await fetch_daily_forecast("Strasbourg", days=99)


@respx.mock
async def test_fetch_daily_forecast_raises_on_unknown_city():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json={"results": []}))

    with pytest.raises(ValueError, match="City not found"):
        await fetch_daily_forecast("Atlantis")


@respx.mock
async def test_fetch_hourly_forecast_returns_summary():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json=GEO_SUCCESS))
    respx.get(_FORECAST_URL).mock(return_value=httpx.Response(200, json=HOURLY_SUCCESS))

    result = await fetch_hourly_forecast("Strasbourg", hours=2)

    assert "Strasbourg" in result
    assert "14:00" in result
    assert "clear sky" in result
    assert "feels" in result


@respx.mock
async def test_fetch_hourly_forecast_raises_on_unknown_city():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json={"results": []}))

    with pytest.raises(ValueError, match="City not found"):
        await fetch_hourly_forecast("Atlantis")
