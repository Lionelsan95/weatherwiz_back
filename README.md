# WeatherWiz 🌤️

An AI weather advisor that answers real decision-oriented questions — not just "what's the weather". Built with LangChain, LangGraph, and a Chainlit chat UI, with a swappable LLM backend and zero paid APIs.

---

## What WeatherWiz can do

- **Visit planning** — *"I want to visit Strasbourg this weekend — which day looks better?"*
- **Activity advice** — *"Can I go running this afternoon?"* / *"Good conditions for cycling today?"*
- **Packing guidance** — *"I'll be in Yaoundé for 3 days next month — what should I pack?"*
- **Quick checks** — *"Should I take an umbrella today?"* / *"Is the air quality good for a walk?"*
- **Coastal planning** — *"Will it be good for surfing in Biarritz this weekend?"*
- **Seasonal planning** — *"What is June usually like in Lisbon?"*

Every answer explains the reasoning behind the recommendation and flags uncertainty when forecasts extend beyond 7 days.

---

## Architecture

```
weatherwiz/
├── app/
│   ├── config.py               # Settings loaded from .env (pydantic-settings)
│   ├── schemas.py              # Dataclasses: UserContext, AgentResponse
│   ├── prompts.py              # System prompt — goal-driven, no scripted rules
│   ├── agent.py                # LangChain / LangGraph wiring, provider routing
│   │
│   ├── tools/                  # @tool adapters — one file per domain
│   │   ├── __init__.py         # ALL_TOOLS registry — the only list agent.py needs
│   │   ├── datetime_.py        # get_current_datetime (stdlib)
│   │   ├── location.py         # get_user_location
│   │   ├── weather.py          # get_weather_for_location, get_daily_forecast, get_hourly_forecast
│   │   ├── air_quality.py      # get_air_quality
│   │   ├── historical.py       # get_historical_weather
│   │   └── marine.py           # get_marine_forecast
│   │
│   └── services/               # Pure Python + httpx — no framework dependencies
│       ├── geocoding.py        # City → lat/lon (shared by all Open-Meteo services)
│       ├── weather.py          # Current conditions
│       ├── forecast.py         # Daily (16-day) and hourly (48h) forecast
│       ├── air_quality.py      # AQI, pollen, PM2.5, dust
│       ├── historical.py       # Historical archive
│       ├── marine.py           # Wave height, swell
│       └── location.py         # User location (ip-api.com)
│
├── entrypoints/
│   ├── chainlit_app.py         # Chat UI (Chainlit) — primary interface
│   └── api.py                  # REST API (FastAPI) — programmatic access
│
├── tests/                      # Full test coverage, no real API calls
├── .chainlit/
│   └── config.toml             # UI config: name, chain-of-thought visibility
├── chainlit.md                 # Welcome screen content
└── .env.example
```

**Architectural rules:**
- **Adding a tool = 2 files** — `services/X.py` + `tools/X.py`, then one line in `tools/__init__.py`. Nothing else changes.
- **Services are framework-free** — pure Python + httpx, testable in isolation with `respx`.
- **Tools are thin adapters** — call service, catch exception, return an informative string the agent can reason about.
- **`agent.py` is blind to specific tools** — imports only `ALL_TOOLS`.
- **Geocoding is shared infrastructure** — all Open-Meteo services call `geocoding.py`; no duplication.

---

## Tools

| Tool | API | What it provides |
|---|---|---|
| `get_current_datetime` | stdlib | Today's date, time, day, upcoming weekend — resolves relative expressions |
| `get_user_location` | ip-api.com | Detects city from user profile or public IP |
| `get_weather_for_location` | Open-Meteo Forecast | Current temp, wind, sky conditions |
| `get_daily_forecast` | Open-Meteo Forecast | Day-by-day summary up to 16 days |
| `get_hourly_forecast` | Open-Meteo Forecast | Hour-by-hour breakdown up to 48h |
| `get_air_quality` | Open-Meteo Air Quality | AQI, PM2.5, PM10, pollen (birch/grass/ragweed), dust |
| `get_historical_weather` | Open-Meteo Archive | Past weather for any date range — seasonal planning proxy |
| `get_marine_forecast` | Open-Meteo Marine | Wave height, swell, wind waves for coastal cities |

All APIs are **free and require no API key**.

---

## Tech stack

| Layer | Technology |
|---|---|
| LLM (default) | Claude Sonnet 4.6 (Anthropic) |
| LLM (local) | Any Ollama model (llama3.2, mistral, qwen…) |
| Agent framework | LangChain 1.0+ / LangGraph 0.4+ |
| Provider routing | `langchain.chat_models.init_chat_model` |
| Chat UI | Chainlit 2.11.1+ |
| REST API | FastAPI + Uvicorn |
| Weather / Forecast | [Open-Meteo](https://open-meteo.com) — free, no key |
| Air quality | [Open-Meteo Air Quality](https://open-meteo.com/en/docs/air-quality-api) |
| Historical data | [Open-Meteo Archive](https://open-meteo.com/en/docs/historical-weather-api) |
| Marine forecast | [Open-Meteo Marine](https://open-meteo.com/en/docs/marine-weather-api) |
| IP geolocation | [ip-api.com](http://ip-api.com) — free, no key |
| HTTP client | httpx |
| Settings | pydantic-settings |
| Tests | pytest + respx |

---

## Prerequisites

- Python 3.12+
- One of:
  - An [Anthropic API key](https://console.anthropic.com/) *(default)*
  - [Ollama](https://ollama.com) running locally *(free, no key)*
  - An [OpenAI API key](https://platform.openai.com/)

---

## Setup

```bash
git clone <repo-url>
cd weatherwiz

python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# Edit .env with your LLM provider credentials
```

---

## Running WeatherWiz

### Chat UI (Chainlit)

```bash
chainlit run entrypoints/chainlit_app.py
```

Opens at `http://localhost:8000`. On first load:
- Enter your city for faster responses, or press Enter to auto-detect from IP
- Use the starter questions or type your own
- Tool calls appear as collapsible steps so you can see exactly what data the agent fetched
- Click **📍 Update my location** in the welcome message to change location mid-session

### REST API

```bash
uvicorn entrypoints.api:app --reload
```

**POST /chat:**
```json
{
  "message": "Should I take an umbrella today?",
  "user_id": "user-123",
  "location": "Paris, France",
  "thread_id": null
}
```

**Response:**
```json
{
  "response": "There is a 75% chance of rain between 2pm and 6pm in Paris. Yes, take an umbrella.",
  "weather_conditions": null,
  "thread_id": "a3f1c2d4-..."
}
```

Pass `thread_id` back in subsequent requests to continue the same conversation.

Interactive docs: `http://localhost:8000/docs`

---

## Switching LLM providers

Everything lives in `.env` — no code changes.

### Anthropic (default)
```env
MODEL_PROVIDER=anthropic
MODEL_NAME=claude-sonnet-4-6
ANTHROPIC_API_KEY=sk-ant-...
```

### Ollama — local, no API key
```bash
ollama pull llama3.2
```
```env
MODEL_PROVIDER=ollama
MODEL_NAME=llama3.2
```

### OpenAI
```env
MODEL_PROVIDER=openai
MODEL_NAME=gpt-4o
OPENAI_API_KEY=sk-...
```

Adding a new provider: set `MODEL_PROVIDER` and `MODEL_NAME`. If the provider needs a non-standard kwarg (like Ollama's `base_url`), add one `if` branch in `app/agent.py`.

---

## Running tests

```bash
source .venv/bin/activate
pytest tests/ -v
```

All tests are isolated — no real LLM calls, no real HTTP requests (`respx` mocks all external APIs).

| File | What it covers |
|---|---|
| `test_agent_config.py` | Provider routing, response extraction |
| `test_api.py` | REST endpoints, thread_id lifecycle, error handling |
| `test_tools.py` | Weather tool wrappers and error messages |
| `test_tools_datetime.py` | Datetime tool, weekend date resolution |
| `test_services_weather.py` | Current weather fetch, WMO code mapping |
| `test_services_forecast.py` | Daily/hourly forecast, day count clamping |
| `test_services_air_quality.py` | AQI, pollen, PM2.5 parsing |
| `test_services_historical.py` | Archive fetch, date range handling |
| `test_services_marine.py` | Wave and swell data parsing |
| `test_services_location.py` | IP geolocation, explicit location override |

---

## User location resolution

`get_user_location` resolves the user's city using this priority:

1. **Caller-supplied** — pass `location` in the API body, or set it in the Chainlit UI on session start. No network call.
2. **IP geolocation** — calls ip-api.com to detect the city from the caller's public IP when no location is provided.

---

## Multi-turn conversations

WeatherWiz maintains conversation memory using LangGraph's `InMemorySaver`, scoped by `thread_id`. In the Chainlit UI, each browser session is automatically isolated. In the API, pass `thread_id` back from the previous response:

```bash
# Turn 1
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Which day should I visit Strasbourg this weekend?", "user_id": "1"}'
# → { ..., "thread_id": "abc-123" }

# Turn 2 — continues the conversation
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What should I pack for that day?", "user_id": "1", "thread_id": "abc-123"}'
```

---

## External APIs

| API | Usage | Rate limit | Key |
|---|---|---|---|
| [Open-Meteo Forecast](https://api.open-meteo.com) | Current + daily + hourly | 10,000 req/day | No |
| [Open-Meteo Air Quality](https://air-quality-api.open-meteo.com) | AQI, pollen, dust | 10,000 req/day | No |
| [Open-Meteo Archive](https://archive-api.open-meteo.com) | Historical weather | 10,000 req/day | No |
| [Open-Meteo Marine](https://marine-api.open-meteo.com) | Wave / swell forecast | 10,000 req/day | No |
| [Open-Meteo Geocoding](https://geocoding-api.open-meteo.com) | City name → coordinates | 10,000 req/day | No |
| [ip-api.com](http://ip-api.com/json/) | IP → city | 45 req/min | No |
| [Anthropic](https://console.anthropic.com) | LLM inference (default) | Pay per token | Yes |
| [Ollama](https://ollama.com) | LLM inference (local) | Unlimited | No |

---

## Extending WeatherWiz

**Add a new tool — 3 steps, nothing else changes:**
1. Create `app/services/new_service.py` — pure Python + httpx
2. Create `app/tools/new_tool.py` — `@tool` wrapper calling the service
3. Add to `ALL_TOOLS` in `app/tools/__init__.py`

**Change location detection:**
Pass `"location": "City, Country"` in the API request body. In the Chainlit UI, set it at session start or click **📍 Update my location**.

**Swap the weather provider:**
Edit `app/services/weather.py` only — tools and agent are unaffected.

**Add a new entrypoint (Slack, webhook, etc.):**
Create `entrypoints/your_entrypoint.py`. Import `agent` from `app.agent` and `UserContext` from `app.schemas`. The rest of the stack is unchanged.
