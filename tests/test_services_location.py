import pytest
import respx
import httpx

from app.services.location import fetch_location_by_ip, fetch_location_by_user_id, _IP_API_URL


IP_API_SUCCESS = {"status": "success", "city": "Miami", "country": "United States"}
IP_API_FAIL = {"status": "fail", "message": "reserved range"}


@respx.mock
async def test_fetch_location_by_ip_returns_city():
    respx.get(_IP_API_URL).mock(return_value=httpx.Response(200, json=IP_API_SUCCESS))

    result = await fetch_location_by_ip()

    assert "Miami" in result
    assert "United States" in result


@respx.mock
async def test_fetch_location_by_ip_raises_on_fail_status():
    respx.get(_IP_API_URL).mock(return_value=httpx.Response(200, json=IP_API_FAIL))

    with pytest.raises(RuntimeError, match="IP geolocation failed"):
        await fetch_location_by_ip()


@respx.mock
async def test_fetch_location_by_ip_raises_on_http_error():
    respx.get(_IP_API_URL).mock(return_value=httpx.Response(503))

    with pytest.raises(httpx.HTTPStatusError):
        await fetch_location_by_ip()


async def test_fetch_location_by_user_id_uses_supplied_location():
    assert await fetch_location_by_user_id("1", location="Miami, US") == "Miami, US"
    assert await fetch_location_by_user_id("any", location="Tokyo, Japan") == "Tokyo, Japan"


@respx.mock
async def test_fetch_location_by_user_id_unknown_falls_back_to_ip():
    respx.get(_IP_API_URL).mock(return_value=httpx.Response(200, json=IP_API_SUCCESS))

    result = await fetch_location_by_user_id("unknown-user")

    assert "Miami" in result
