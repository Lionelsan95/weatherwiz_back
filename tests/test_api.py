import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from entrypoints.api import app
from app.schemas import WeatherResponse

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def _mock_agent_response(punny: str, conditions: str | None = None):
    result = WeatherResponse(punny_response=punny, weather_conditions=conditions)
    return {"structured_response": result}


def test_chat_returns_response():
    with patch("entrypoints.api.agent") as mock_agent:
        mock_agent.invoke.return_value = _mock_agent_response(
            "You're in for a 'rein'-deer level storm!", "London, UK: 12.0°C, light rain"
        )
        resp = client.post("/chat", json={"message": "What's the weather?", "user_id": "1"})

    assert resp.status_code == 200
    body = resp.json()
    assert "rein" in body["punny_response"]
    assert body["weather_conditions"] == "London, UK: 12.0°C, light rain"
    assert "thread_id" in body


def test_chat_generates_thread_id_when_absent():
    with patch("entrypoints.api.agent") as mock_agent:
        mock_agent.invoke.return_value = _mock_agent_response("Sun-believable!")
        resp = client.post("/chat", json={"message": "Hi", "user_id": "1"})

    assert resp.status_code == 200
    thread_id = resp.json()["thread_id"]
    assert len(thread_id) == 36  # UUID4 format


def test_chat_reuses_provided_thread_id():
    with patch("entrypoints.api.agent") as mock_agent:
        mock_agent.invoke.return_value = _mock_agent_response("Hail yeah!")
        resp = client.post(
            "/chat",
            json={"message": "Continue", "user_id": "1", "thread_id": "my-thread-123"},
        )

    assert resp.json()["thread_id"] == "my-thread-123"


def test_chat_returns_500_on_agent_error():
    with patch("entrypoints.api.agent") as mock_agent:
        mock_agent.invoke.side_effect = RuntimeError("LLM timeout")
        resp = client.post("/chat", json={"message": "Crash me", "user_id": "1"})

    assert resp.status_code == 500
