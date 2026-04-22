# Funny Weather Agent

A production-ready AI weather advisor agent built with LangChain, LangGraph, and a **swappable LLM** — run Claude in production, Ollama locally for free.

---

## Purpose

This project is a learning POC that demonstrates:

- How to structure a **LangChain agent** project for real production use
- How to separate **domain logic** (services) from **framework wiring** (agent) and **entry points** (CLI, API)
- How to **swap the LLM provider** (Anthropic, Ollama, OpenAI…) with a single `.env` change, no code change
- How to use **completely free, no-key APIs** (Open-Meteo ecosystem, ip-api.com) in a real agent tool
- How to write **tests for LangChain tools** without hitting real LLMs or APIs
- How to design a **truly agentic system** — goal-driven prompt, rich tool docstrings, informative errors — so the model reasons and recovers rather than executing a fixed script

The agent answers real decision-oriented questions like:
- *"I want to visit Strasbourg this weekend. Which day looks better?"*
- *"Can I go running this afternoon?"*
- *"Should I take an umbrella today?"*
- *"I'll be in Yaoundé for 3 days next month — what should I pack?"*

---

## Project Structure

```
funny_weather_agent/
├── app/
│   ├── config.py               # Settings loaded from .env (pydantic-settings)
│   ├── schemas.py              # Pure dataclasses: UserContext, AgentResponse
│   ├── prompts.py              # SYSTEM_PROMPT — goal-driven, no scripted rules
│   ├── agent.py                # LangChain / LangGraph wiring + provider routing
│   │
│   ├── tools/                  # LangChain @tool adapters — one file per domain
│   │   ├── __init__.py         # Exports ALL_TOOLS — the only list agent.py needs
│   │   ├── datetime_.py        # get_current_datetime (stdlib, no API)
│   │   ├── location.py         # get_user_location
│   │   ├── weather.py          # get_weather_for_location, get_daily_forecast, get_hourly_forecast
│   │   ├── air_quality.py      # get_air_quality
│   │   ├── historical.py       # get_historical_weather
│   │   └── marine.py           # get_marine_forecast
│   │
│   └── services/               # Pure Python + httpx — no framework, no LangChain
│       ├── geocoding.py        # City name → lat/lon (shared by all Open-Meteo services)
│       ├── weather.py          # Current conditions (Open-Meteo Forecast API)
│       ├── forecast.py         # Daily (16-day) and hourly (48h) forecast
│       ├── air_quality.py      # AQI, pollen, PM2.5, dust (Open-Meteo Air Quality API)
│       ├── historical.py       # Historical archive (Open-Meteo Archive API)
│       ├── marine.py           # Wave height, swell (Open-Meteo Marine API)
│       └── location.py         # User location resolution (ip-api.com)
│
├── entrypoints/
│   ├── cli.py                  # Interactive CLI (Click)
│   └── api.py                  # REST API (FastAPI)
│
├── tests/
│   ├── test_agent_config.py
│   ├── test_api.py
│   ├── test_tools.py
│   ├── test_tools_datetime.py
│   ├── test_services_weather.py
│   ├── test_services_forecast.py
│   ├── test_services_air_quality.py
│   ├── test_services_historical.py
│   ├── test_services_marine.py
│   └── test_services_location.py
│
├── .env.example
├── requirements.txt
└── README.md
```

**Key architectural rules:**
- **Adding a tool = 2 files, never more** — create `app/services/X.py`, create `app/tools/X.py`, register in `app/tools/__init__.py`. `agent.py` and entrypoints never change.
- **Services know nothing about LangChain** — pure Python, testable standalone with `respx`.
- **Tools know nothing about business logic** — thin adapters: call service, catch exception, return an informative string.
- **`agent.py` is blind to specific tools** — it only imports `ALL_TOOLS`.
- **Geocoding is shared infrastructure** — all Open-Meteo services call `geocoding.py`, never duplicate the city lookup.

---

## Tools Available to the Agent

| Tool | Source | What it does |
|---|---|---|
| `get_current_datetime` | Python stdlib | Returns today's date, time, day, and upcoming weekend dates — resolves relative expressions |
| `get_user_location` | ip-api.com | Detects user's city from profile or public IP |
| `get_weather_for_location` | Open-Meteo Forecast | Current conditions: temp, wind, sky |
| `get_daily_forecast` | Open-Meteo Forecast | Day-by-day forecast up to 16 days |
| `get_hourly_forecast` | Open-Meteo Forecast | Hour-by-hour breakdown up to 48h |
| `get_air_quality` | Open-Meteo Air Quality | AQI, PM2.5, PM10, pollen, dust, UV |
| `get_historical_weather` | Open-Meteo Archive | Past weather for any date range — proxy for seasonal planning |
| `get_marine_forecast` | Open-Meteo Marine | Wave height, swell, wind waves for coastal cities |

All APIs are **free and require no API key**.

---

## Tech Stack

| Layer | Technology |
|---|---|
| LLM (default) | Claude Sonnet 4.6 (Anthropic) |
| LLM (local) | Any Ollama model (llama3.2, mistral, qwen…) |
| Agent framework | LangChain 1.0+ / LangGraph 0.4+ |
| Provider routing | `langchain.chat_models.init_chat_model` |
| Weather data | [Open-Meteo](https://open-meteo.com) — free, no API key |
| Air quality | [Open-Meteo Air Quality](https://open-meteo.com/en/docs/air-quality-api) — free, no API key |
| Historical archive | [Open-Meteo Archive](https://open-meteo.com/en/docs/historical-weather-api) — free, no API key |
| Marine forecast | [Open-Meteo Marine](https://open-meteo.com/en/docs/marine-weather-api) — free, no API key |
| IP geolocation | [ip-api.com](http://ip-api.com) — free, no API key |
| HTTP client | httpx |
| REST API | FastAPI + Uvicorn |
| CLI | Click |
| Settings | pydantic-settings |
| Tests | pytest + respx (HTTP mocking) |

---

## Prerequisites

- Python 3.12+
- One of the following:
  - An [Anthropic API key](https://console.anthropic.com/) *(default)*
  - [Ollama](https://ollama.com) installed and running locally *(free, no key)*
  - An [OpenAI API key](https://platform.openai.com/) *(optional)*

---

## Setup

**1. Clone and enter the project**

```bash
git clone <repo-url>
cd funny_weather_agent
```

**2. Create and activate the virtual environment**

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Configure your LLM provider**

```bash
cp .env.example .env
```

See the [Switching LLM providers](#switching-llm-providers) section below.

---

## Switching LLM Providers

Provider selection lives entirely in `.env`. No code changes required.

### Anthropic (default)

```env
MODEL_PROVIDER=anthropic
MODEL_NAME=claude-sonnet-4-6
ANTHROPIC_API_KEY=sk-ant-...
```

### Ollama — fully local, no API key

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

---

## Running the Agent

### CLI (interactive chat)

```bash
python -m entrypoints.cli
```

Options:

```
--user-id TEXT   User ID for context (default: 1)
--location TEXT  Override location, e.g. "Paris, FR". Omit to auto-detect via IP.
```

Example session:

```
Weather Advisor Agent — type 'quit' to exit

You: I want to visit Strasbourg this weekend. Which day looks better?
Agent: Based on the forecast, Saturday April 26 is significantly better:
  14°C, partly cloudy, 20% rain probability, wind 12 km/h.
  Sunday April 27 brings heavier rain (80% probability) and temperatures
  dropping to 8°C. I'd recommend Saturday for your visit.

You: Can I go running this afternoon in Lyon?
Agent: Current conditions at 3pm in Lyon: 22°C, feels like 21°C, 5% rain
  probability, wind 8 km/h, good visibility. Air quality AQI is 32 (Fair),
  pollen levels low. Good conditions for a run — no concerns.

You: quit
Bye!
```

### API (REST)

```bash
uvicorn entrypoints.api:app --reload
```

**POST /chat — request body:**

```json
{
  "message": "Should I take an umbrella today?",
  "user_id": "1",
  "location": "Paris, FR",
  "thread_id": null
}
```

- `location`: *(optional)* explicit city, e.g. `"Paris, FR"`. Omit to auto-detect from IP.
- `thread_id`: pass back from a previous response to continue the conversation.

**POST /chat — response:**

```json
{
  "response": "There is a 75% chance of rain this afternoon in Paris, with precipitation expected between 2pm and 6pm. Yes, take an umbrella.",
  "weather_conditions": null,
  "thread_id": "a3f1c2d4-..."
}
```

**Interactive docs:** `http://localhost:8000/docs`

---

## Running Tests

```bash
source .venv/bin/activate
pytest tests/ -v
```

All tests are isolated — no real LLM calls, no real HTTP requests (respx mocks all external APIs).

**Test coverage by layer:**

| File | What it tests |
|---|---|
| `test_agent_config.py` | Provider routing, response extraction |
| `test_api.py` | FastAPI endpoints, thread_id lifecycle |
| `test_tools.py` | Weather tool wrappers and error handling |
| `test_tools_datetime.py` | Datetime tool, weekend date resolution |
| `test_services_weather.py` | Current weather fetch, WMO code mapping |
| `test_services_forecast.py` | Daily and hourly forecast, day clamping |
| `test_services_air_quality.py` | AQI, pollen, PM2.5 parsing |
| `test_services_historical.py` | Archive fetch, date range |
| `test_services_marine.py` | Wave height, swell parsing |
| `test_services_location.py` | IP geolocation, explicit location override |

---

## User Location Resolution

The `get_user_location` tool resolves a city using this priority:

1. **Caller-supplied location** — pass `location` in the API request or `--location` on the CLI. Used as-is, no network call.
2. **IP geolocation fallback** — calls `ip-api.com` to detect city from the caller's public IP.

---

## Multi-turn Conversations

The agent maintains conversation memory within a session using LangGraph's `InMemorySaver`. Memory is scoped to a `thread_id` and lives for the duration of the process.

```bash
# Turn 1
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Which day should I visit Strasbourg this weekend?", "user_id": "1"}'
# → { ..., "thread_id": "abc-123" }

# Turn 2 — continue the conversation
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What should I pack for that day?", "user_id": "1", "thread_id": "abc-123"}'
```

---

## External APIs

| API | Usage | Limits | Key required |
|---|---|---|---|
| [Open-Meteo Forecast](https://api.open-meteo.com) | Current + daily + hourly weather | 10,000 req/day | No |
| [Open-Meteo Air Quality](https://air-quality-api.open-meteo.com) | AQI, pollen, dust | 10,000 req/day | No |
| [Open-Meteo Archive](https://archive-api.open-meteo.com) | Historical weather | 10,000 req/day | No |
| [Open-Meteo Marine](https://marine-api.open-meteo.com) | Wave / swell forecast | 10,000 req/day | No |
| [Open-Meteo Geocoding](https://geocoding-api.open-meteo.com) | City name → lat/lon | 10,000 req/day | No |
| [ip-api.com](http://ip-api.com/json/) | IP → city | 45 req/min | No |
| [Anthropic API](https://console.anthropic.com) | LLM inference (default) | Pay per token | Yes |
| [Ollama](https://ollama.com) | LLM inference (local) | Unlimited | No |

---

## Extending the Project

**Add a new tool:**
1. Create `app/services/new_service.py` (pure Python + httpx)
2. Create `app/tools/new_tool.py` (thin `@tool` wrapper)
3. Add it to `ALL_TOOLS` in `app/tools/__init__.py`

`agent.py`, `entrypoints/`, and `config.py` require zero changes.

**Fix a user's location without touching code:**
→ Pass `"location": "City, Country"` in the API request or `--location "City, Country"` on the CLI.

**Swap the weather provider:**
→ Edit `app/services/weather.py` only. Tools and agent stay unchanged.

**Add a new LLM provider:**
→ Set `MODEL_PROVIDER` and `MODEL_NAME` in `.env`. If the provider needs a custom kwarg (like Ollama's `base_url`), add one `if` branch in `app/agent.py`.

**Add a new entrypoint (e.g., Slack bot):**
→ Create `entrypoints/slack.py`. Import `agent` from `app.agent` and `UserContext` from `app.schemas`.
