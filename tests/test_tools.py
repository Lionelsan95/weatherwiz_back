import respx
import httpx
from unittest.mock import AsyncMock, patch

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
async def test_get_weather_for_location_success():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json=GEO_SUCCESS))
    respx.get(_FORECAST_URL).mock(return_value=httpx.Response(200, json=FORECAST_SUCCESS))

    result = await get_weather_for_location.ainvoke({"city": "London"})

    assert "London" in result
    assert "12.0°C" in result
    assert "slight rain" in result


@respx.mock
async def test_get_weather_for_location_city_not_found():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(200, json={"results": []}))

    result = await get_weather_for_location.ainvoke({"city": "Nowhere"})

    assert "not found" in result


@respx.mock
async def test_get_weather_for_location_service_error():
    respx.get(_GEO_URL).mock(return_value=httpx.Response(500))

    result = await get_weather_for_location.ainvoke({"city": "Paris"})

    assert "unavailable" in result


async def test_get_user_location_underlying_function_calls_service():
    with patch("app.tools.location.fetch_location_by_user_id", new=AsyncMock(return_value="Miami, US")) as mock:
        class FakeContext:
            user_id = "1"
            location = None
        class FakeRuntime:
            context = FakeContext()

        result = await get_user_location.coroutine(runtime=FakeRuntime())
        mock.assert_called_once_with("1", None)
        assert result == "Miami, US"


async def test_get_user_location_handles_service_error():
    with patch("app.tools.location.fetch_location_by_user_id", new=AsyncMock(side_effect=RuntimeError("timeout"))):
        class FakeContext:
            user_id = "1"
            location = None
        class FakeRuntime:
            context = FakeContext()

        result = await get_user_location.coroutine(runtime=FakeRuntime())
        assert "detection failed" in result
