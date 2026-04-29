# WeatherWiz

An AI weather advisor that answers decision-oriented questions, not just raw forecasts.

> *"Should I visit Strasbourg this weekend?"*  
> *"Can I go running this afternoon?"*  
> *"What should I pack for Yaoundé in June?"*

Built with LangChain + LangGraph, a Chainlit chat UI, and a fully async service layer. No paid weather APIs — everything runs on free, key-less Open-Meteo endpoints.

---

## Features

- Natural language weather decisions with data-grounded reasoning
- 8 tools covering current conditions, daily/hourly forecasts, air quality, historical data, marine forecasts, and location detection
- Three entrypoints: Chainlit chat UI, REST API, OpenAI-compatible API (`/v1/`)
- Multi-turn conversation memory per session (LangGraph `InMemorySaver`)
- Swappable LLM backend: Anthropic (default), OpenAI, or local Ollama — change one line in `.env`
- Fully async HTTP layer with per-service TTL caching (1h) and permanent geocoding cache
- Structured logging across all services

---

## Requirements

- Python 3.13+
- [uv](https://docs.astral.sh/uv/) (package manager)
- One LLM provider:
  - **Anthropic** — get a key at [console.anthropic.com](https://console.anthropic.com)
  - **Ollama** — run locally, no key needed
  - **OpenAI** — get a key at [platform.openai.com](https://platform.openai.com)

---

## Quick start

```bash
git clone <repo-url>
cd weatherwiz/backend

cp .env.example .env
# Edit .env — set MODEL_PROVIDER and the matching API key

uv sync
```

---

## Running

### Chat UI — Chainlit

```bash
uv run chainlit run entrypoints/chainlit_app.py
```

Opens at `http://localhost:8000`. On first load you are asked for a city (or press Enter to auto-detect from your IP). Tool calls are shown as collapsible steps so you can see exactly what data the agent fetched.

### REST API — FastAPI

```bash
uv run uvicorn entrypoints.api:app --reload
```

Available at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

**POST `/chat`**

```json
{
  "message": "Should I take an umbrella today?",
  "user_id": "user-123",
  "location": "Paris, France",
  "thread_id": null
}
```

```json
{
  "response": "Rain is expected between 2 pm and 6 pm in Paris. Take an umbrella.",
  "weather_conditions": null,
  "thread_id": "a3f1c2d4-..."
}
```

Pass `thread_id` back in subsequent requests to continue the conversation.

**GET `/health`** — returns `{"status": "ok"}`.

### OpenAI-compatible API

```bash
uv run uvicorn entrypoints.api:app --reload
```

The same FastAPI process also exposes `/v1/models` and `/v1/chat/completions` (streaming + non-streaming), which is what Open WebUI connects to. See the `frontend/` folder for the Docker Compose setup.

---

## Configuration

All settings are loaded from `.env` via `pydantic-settings`. Copy `.env.example` to get started.

```env
# LLM provider — must be one of: anthropic, openai, azure_openai, ollama
MODEL_PROVIDER=anthropic
MODEL_NAME=claude-sonnet-4-6
ANTHROPIC_API_KEY=sk-ant-...

# OpenAI
# MODEL_PROVIDER=openai
# MODEL_NAME=gpt-4o
# OPENAI_API_KEY=sk-...

# Ollama — local, no key needed
# MODEL_PROVIDER=ollama
# MODEL_NAME=gemma3
# OLLAMA_BASE_URL=http://localhost:11434

# Auth for /v1/* — leave blank to disable (fine for local use)
# API_KEY=your-secret

# LangSmith tracing — optional
# LANGCHAIN_TRACING_V2=true
# LANGCHAIN_API_KEY=lsv2_...
# LANGCHAIN_PROJECT=weatherwiz
```

An invalid `MODEL_PROVIDER` value raises a clear error at startup rather than failing silently on the first request.

### Ollama setup

```bash
ollama pull gemma3   # or llama3.2, mistral, qwen2.5, …
```

Then set `MODEL_PROVIDER=ollama` and `MODEL_NAME=gemma3` in `.env`. No API key required.

---

## Project layout

```
backend/
├── app/
│   ├── config.py               # pydantic-settings — all env vars + logging init
│   ├── schemas.py              # UserContext, AgentResponse dataclasses
│   ├── prompts.py              # System prompt — goal-driven, not rule-based
│   ├── agent.py                # LangGraph agent, provider routing, ToolStrategy
│   │
│   ├── tools/                  # @tool adapters — one file per domain
│   │   ├── __init__.py         # ALL_TOOLS — the only list agent.py reads
│   │   ├── datetime_.py        # get_current_datetime
│   │   ├── location.py         # get_user_location
│   │   ├── weather.py          # get_weather_for_location, get_daily_forecast, get_hourly_forecast
│   │   ├── air_quality.py      # get_air_quality
│   │   ├── historical.py       # get_historical_weather
│   │   └── marine.py           # get_marine_forecast
│   │
│   └── services/               # Pure async Python + httpx — no framework deps
│       ├── _cache.py           # Async TTL cache (1h) used by all services
│       ├── geocoding.py        # City → coordinates, cached permanently
│       ├── weather.py          # Current conditions
│       ├── forecast.py         # Daily (16-day) and hourly (48h)
│       ├── air_quality.py      # AQI, PM2.5/PM10, pollen, dust, UV
│       ├── historical.py       # Weather archive — seasonal planning
│       ├── marine.py           # Wave height, swell, wind waves
│       ├── location.py         # IP geolocation (ip-api.com)
│       └── wmo.py              # WMO 4677 weather code table
│
├── entrypoints/
│   ├── chainlit_app.py         # Chainlit chat UI — primary interface
│   ├── api.py                  # FastAPI app — mounts REST + /v1/ router
│   └── openai_router.py        # OpenAI-compatible /v1/models + /v1/chat/completions
│
├── tests/                      # 56 tests — no real HTTP, no real LLM
│   ├── conftest.py             # autouse fixture that resets caches between tests
│   └── test_*.py
│
├── pyproject.toml
└── .env.example
```

---

## Tools

| Tool | Source | What it returns |
|------|--------|-----------------|
| `get_current_datetime` | stdlib | Today's date/time and the upcoming weekend dates |
| `get_user_location` | ip-api.com | User's city from their profile or public IP |
| `get_weather_for_location` | Open-Meteo | Current temperature, wind, sky condition |
| `get_daily_forecast` | Open-Meteo | Day-by-day summary up to 16 days (temp, rain %, wind, UV) |
| `get_hourly_forecast` | Open-Meteo | Hour-by-hour breakdown up to 48h |
| `get_air_quality` | Open-Meteo AQ | AQI (European), PM2.5, PM10, pollen, dust, UV index |
| `get_historical_weather` | Open-Meteo Archive | Past weather for any date range |
| `get_marine_forecast` | Open-Meteo Marine | Wave height, swell, wind waves for coastal cities |

All weather APIs are free and require no key.

---

## Architecture notes

### Agent

Two agent instances are built at startup:

- **`agent`** — uses `ToolStrategy` (structured output) for the REST `/chat` endpoint. Returns a typed `AgentResponse` with `response` and optional `weather_conditions`. Works with Anthropic and OpenAI.
- **`streaming_agent`** — no `ToolStrategy`, emits raw token chunks. Used by Chainlit and `/v1/chat/completions`. Required because `ToolStrategy` emits a JSON tool-call payload that breaks streaming.

### Async services

All services use `httpx.AsyncClient` and `await`. They never block the event loop, which matters in a streaming context where multiple coroutines may be active.

### Caching

- **Geocoding** — city names are cached permanently in a dict (coordinates don't change). Concurrent lookups for the same city are serialized with `asyncio.Lock` to prevent duplicate HTTP calls.
- **Weather data** — all five data services (weather, forecast, air quality, marine, historical) cache their responses for one hour using a shared `TTLCache`. Cache keys are based on coordinates and query parameters, so different cities never collide.

### Conversation memory

LangGraph's `InMemorySaver` stores message history per `thread_id`. State is in-process and lost on restart. For persistence across restarts, replace `InMemorySaver` with a Redis or SQLite checkpointer.

---

## Testing

```bash
uv run pytest tests/ -v
```

All 56 tests run in isolation — `respx` mocks every HTTP call at the transport level, and a `conftest.py` fixture resets all caches before each test.

| File | Coverage |
|------|----------|
| `test_agent_config.py` | Provider routing, `extract_response`, `ToolStrategy` activation |
| `test_api.py` | `POST /chat`, thread_id lifecycle, error propagation |
| `test_openai_router.py` | `/v1/models`, streaming and non-streaming completions, auth |
| `test_tools.py` | Weather tool error handling, location tool async mock |
| `test_tools_datetime.py` | Datetime tool, weekend date resolution |
| `test_services_weather.py` | Current weather fetch, WMO code mapping |
| `test_services_forecast.py` | Daily/hourly forecast, day count clamping |
| `test_services_air_quality.py` | AQI parsing, pollen, PM2.5 |
| `test_services_historical.py` | Archive fetch, empty result handling |
| `test_services_marine.py` | Wave/swell parsing, inland city fallback |
| `test_services_location.py` | IP geolocation, explicit location override |

---

## External APIs

| API | Endpoint | Rate limit | Key required |
|-----|----------|-----------|-------------|
| Open-Meteo Forecast | `api.open-meteo.com` | 10,000 req/day | No |
| Open-Meteo Air Quality | `air-quality-api.open-meteo.com` | 10,000 req/day | No |
| Open-Meteo Archive | `archive-api.open-meteo.com` | 10,000 req/day | No |
| Open-Meteo Marine | `marine-api.open-meteo.com` | 10,000 req/day | No |
| Open-Meteo Geocoding | `geocoding-api.open-meteo.com` | 10,000 req/day | No |
| ip-api.com | `ip-api.com/json/` | 45 req/min | No |
| Anthropic | `api.anthropic.com` | Pay per token | Yes |
| Ollama | `localhost:11434` | Unlimited | No |

Geocoding results are cached permanently so the geocoding quota is rarely touched after a warm-up period.

---

## Adding a tool

Three steps — nothing else changes.

**1. Create the service** (`app/services/uv_index.py`):

```python
import httpx
from app.services.geocoding import resolve_city

_URL = "https://..."

async def fetch_uv_index(city: str) -> str:
    geo = await resolve_city(city)
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(_URL, params={"latitude": geo.lat, "longitude": geo.lon})
    resp.raise_for_status()
    # parse and return a human-readable string
    return f"UV index for {geo.name}: ..."
```

**2. Create the tool** (`app/tools/uv_index.py`):

```python
from langchain.tools import tool
from app.services.uv_index import fetch_uv_index

@tool
async def get_uv_index(city: str) -> str:
    """Get the current UV index for a city."""
    try:
        return await fetch_uv_index(city)
    except ValueError:
        return f"City '{city}' not found."
    except Exception as e:
        return f"UV index service temporarily unavailable ({e})."
```

**3. Register it** (`app/tools/__init__.py`):

```python
from app.tools.uv_index import get_uv_index

ALL_TOOLS = [..., get_uv_index]
```

The agent picks it up automatically on next start.
