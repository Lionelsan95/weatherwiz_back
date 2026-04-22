import pytest
import respx
import httpx
from unittest.mock import patch

from app.tools.weather import get_weather_for_location
from app.tools.location import get_user_location
from app.services.geocoding import _GEO_URL
from app.services.weather import _FORECAST_URL
from app.services.location import _IP_API_URL


GEO_SUCCESS = {
    "results": [{"name": "London", "country": "UK", "latitude": 51.5, "longitude": -0.12}]
}
FORECAST_SUCCESS = {
    "current_weather": {"temperature": 12.0, "windspeed": 20.0, "weathercode": 61}
}


@respx.mock
def test_get_weather_for_location_success():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json=GEO_SUCCESS))
    respx.get(_FORECAST_URL).mock(return_value=httpx.Response(200, json=FORECAST_SUCCESS))

    result = get_weather_for_location.invoke({"city": "London"})

    assert "London" in result
    assert "12.0°C" in result
    assert "light rain" in result


@respx.mock
def test_get_weather_for_location_city_not_found():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json={"results": []}))

    result = get_weather_for_location.invoke({"city": "Nowhere"})

    assert "not found" in result


@respx.mock
def test_get_weather_for_location_service_error():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(500))

    result = get_weather_for_location.invoke({"city": "Paris"})

    assert "unavailable" in result


def test_get_user_location_underlying_function_calls_service():
    # ToolRuntime is injected by the agent framework and cannot be tested
    # via tool.invoke(). We test the underlying function directly.
    with patch("app.tools.location.fetch_location_by_user_id", return_value="Miami, US") as mock:
        class FakeContext:
            user_id = "1"
            location = None
        class FakeRuntime:
            context = FakeContext()

        result = get_user_location.func(runtime=FakeRuntime())
        mock.assert_called_once_with("1", None)
        assert result == "Miami, US"


def test_get_user_location_handles_service_error():
    with patch("app.tools.location.fetch_location_by_user_id", side_effect=RuntimeError("timeout")):
        class FakeContext:
            user_id = "1"
            location = None
        class FakeRuntime:
            context = FakeContext()

        result = get_user_location.func(runtime=FakeRuntime())
        assert "detection failed" in result
