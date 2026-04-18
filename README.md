# Funny Weather Agent

A production-ready AI agent that answers weather questions exclusively in puns.
Built with LangChain, LangGraph, and Claude as a clean, evolvable MVP.

---

## Purpose

This project is a learning POC that demonstrates:

- How to structure a **LangChain agent** project for real production use
- How to separate **domain logic** (services) from **framework wiring** (agent) and **entry points** (CLI, API)
- How to use **completely free, no-key APIs** (Open-Meteo, ip-api.com) in a real agent tool
- How to write **tests for LangChain tools** without hitting real LLMs or APIs

The agent uses two tools: one to get the current weather for any city (via Open-Meteo),
and one to resolve the user's location (via a static map with IP geolocation fallback).
It wraps every response in weather puns, because why not.

---

## Project Structure

```
funny_weather_agent/
├── app/
│   ├── config.py           # Settings loaded from .env (pydantic-settings)
│   ├── schemas.py          # Pure dataclasses: UserContext, WeatherResponse
│   ├── prompts.py          # SYSTEM_PROMPT — the agent's personality
│   ├── tools.py            # @tool wrappers (thin, just call services)
│   ├── agent.py            # LangChain / LangGraph wiring
│   └── services/
│       ├── weather.py      # Fetches weather from Open-Meteo (free, no key)
│       └── location.py     # Resolves user location (static map + ip-api.com)
├── entrypoints/
│   ├── cli.py              # Interactive CLI (Click)
│   └── api.py              # REST API (FastAPI)
├── tests/
│   ├── test_services_weather.py
│   ├── test_services_location.py
│   ├── test_tools.py
│   └── test_api.py
├── .env.example
├── requirements.txt
└── README.md
```

**Key design rule:** one reason to change per file.
- Change the weather provider → edit `services/weather.py` only
- Tune the agent's tone → edit `prompts.py` only
- Add a Slack entrypoint → add `entrypoints/slack.py` only

---

## Tech Stack

| Layer | Technology |
|---|---|
| LLM | Claude Sonnet 4.6 (Anthropic) |
| Agent framework | LangChain 1.0+ / LangGraph 0.4+ |
| Weather data | [Open-Meteo](https://open-meteo.com) — free, no API key |
| IP geolocation | [ip-api.com](http://ip-api.com) — free, no API key |
| HTTP client | httpx |
| REST API | FastAPI + Uvicorn |
| CLI | Click |
| Settings | pydantic-settings |
| Tests | pytest + respx (HTTP mocking) |

---

## Prerequisites

- Python 3.12+
- An [Anthropic API key](https://console.anthropic.com/)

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

**4. Configure environment variables**

```bash
cp .env.example .env
```

Edit `.env` and set your key:

```env
ANTHROPIC_API_KEY=sk-ant-...
MODEL_NAME=claude-sonnet-4-6   # optional, this is the default
```

---

## Running the Agent

### CLI (interactive chat)

```bash
python -m entrypoints.cli
```

Options:

```
--user-id TEXT  User ID for location resolution (default: 1)
```

Example session:

```
Funny Weather Agent — type 'quit' to exit

You: what's the weather like?
Agent: It's a 'breeze'-y 22°C in Miami today — I'd say the forecast is sun-sational!
Conditions: Miami, US: 22.0°C, mainly clear, wind 15.0 km/h

You: what about Paris?
Agent: Paris is giving us a 'drizzle' of romance at 14°C — très chic and très wet!
Conditions: Paris, France: 14.2°C, light rain, wind 8.0 km/h

You: quit
Bye! Stay weather-wise!
```

### API (REST)

Start the server:

```bash
uvicorn entrypoints.api:app --reload
```

The API is available at `http://localhost:8000`.

**Endpoints:**

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/chat` | Send a message to the agent |

**POST /chat — request body:**

```json
{
  "message": "What's the weather in Tokyo?",
  "user_id": "1",
  "thread_id": null
}
```

- `user_id`: identifies the user (used for location lookup). Default: `"1"`.
- `thread_id`: pass back the value from a previous response to continue a conversation. Omit or set to `null` to start a new one.

**POST /chat — response:**

```json
{
  "punny_response": "Tokyo is having a 'mist'-erious 18°C day — fog-tastic!",
  "weather_conditions": "Tokyo, Japan: 18.3°C, foggy, wind 5.0 km/h",
  "thread_id": "a3f1c2d4-..."
}
```

**Interactive docs:** `http://localhost:8000/docs`

---

## Running Tests

All tests are isolated — no real LLM calls, no real HTTP requests.

```bash
ANTHROPIC_API_KEY=test pytest tests/ -v
```

**Test coverage by layer:**

| File | What it tests |
|---|---|
| `test_services_weather.py` | Open-Meteo parsing, error handling, WMO code mapping |
| `test_services_location.py` | ip-api.com parsing, static user map, fallback logic |
| `test_tools.py` | Tool wrappers, error catch-and-return, ToolRuntime function call |
| `test_api.py` | FastAPI endpoints, thread_id lifecycle, 500 on agent error |

> **Note on `ToolRuntime` testing:** LangChain injects `ToolRuntime` at the framework level —
> it cannot be passed via `tool.invoke()`. Tests for `get_user_location` call `tool.func()`
> directly to bypass the framework and test the underlying logic.

---

## Multi-turn Conversations

The agent maintains conversation memory within a session using LangGraph's `InMemorySaver`.
Memory is scoped to a `thread_id` and lives for the duration of the process (restarting the
server resets all conversations).

**CLI:** memory is automatic — each launch creates a new `thread_id` via `uuid4`.

**API:** pass `thread_id` back in subsequent requests to continue the same conversation:

```bash
# Turn 1
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is the weather in London?", "user_id": "1"}'
# → { ..., "thread_id": "abc-123" }

# Turn 2 — continue the same conversation
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "And what about Paris?", "user_id": "1", "thread_id": "abc-123"}'
```

---

## User Location Resolution

The `get_user_location` tool resolves a `user_id` to a city using this priority:

1. **Static map** — `"1"` → Miami, `"2"` → San Francisco
2. **IP geolocation fallback** — for unknown user IDs, calls `ip-api.com`

To connect a real user-profile service, edit `app/services/location.py` only.

---

## External APIs

| API | Usage | Limits | Key required |
|---|---|---|---|
| [Open-Meteo Geocoding](https://geocoding-api.open-meteo.com) | City name → lat/lon | 10,000 req/day | No |
| [Open-Meteo Forecast](https://api.open-meteo.com) | lat/lon → current weather | 10,000 req/day | No |
| [ip-api.com](http://ip-api.com/json/) | IP → city | 45 req/min | No |
| [Anthropic API](https://console.anthropic.com) | LLM inference | Pay per token | **Yes** |

---

## Extending the Project

**Swap the weather provider** (e.g., tomorrow.io, OpenWeatherMap):
→ Edit `app/services/weather.py`. `tools.py` and everything else stays the same.

**Add a new user ID with a fixed location**:
→ Edit the `_STATIC_USERS` dict in `app/services/location.py`.

**Add a new entry point** (e.g., Slack bot, webhook):
→ Create `entrypoints/slack.py`. Import `agent` from `app.agent` and `UserContext` from `app.schemas`.

**Change the agent's personality**:
→ Edit `app/prompts.py`.

**Switch the LLM model**:
→ Change `MODEL_NAME` in your `.env` file.
