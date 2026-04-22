# Funny Weather Agent

A production-ready AI agent that answers weather questions exclusively in puns.
Built with LangChain, LangGraph, and a **swappable LLM** — run Claude in production,
Ollama locally for free.

---

## Purpose

This project is a learning POC that demonstrates:

- How to structure a **LangChain agent** project for real production use
- How to separate **domain logic** (services) from **framework wiring** (agent) and **entry points** (CLI, API)
- How to **swap the LLM provider** (Anthropic, Ollama, OpenAI…) with a single `.env` change, no code change
- How to use **completely free, no-key APIs** (Open-Meteo, ip-api.com) in a real agent tool
- How to write **tests for LangChain tools** without hitting real LLMs or APIs
- How to design a **truly agentic system** — goal-driven prompt, rich tool docstrings, informative errors — so the model reasons and recovers rather than executing a fixed script

The agent uses two tools: one to get the current weather for any city (via Open-Meteo),
and one to resolve the user's location (via caller-supplied override or IP geolocation).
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
│   ├── agent.py            # LangChain / LangGraph wiring + provider routing
│   └── services/
│       ├── weather.py      # Fetches weather from Open-Meteo (free, no key)
│       └── location.py     # Resolves user location (caller-supplied or ip-api.com)
├── entrypoints/
│   ├── cli.py              # Interactive CLI (Click)
│   └── api.py              # REST API (FastAPI)
├── tests/
│   ├── test_agent_config.py    # LLM provider routing (anthropic / ollama / openai)
│   ├── test_services_weather.py
│   ├── test_services_location.py
│   ├── test_tools.py
│   └── test_api.py
├── .env.example
├── requirements.txt
└── README.md
```

**Key design rule:** one reason to change per file.
- Switch LLM provider → change `.env` only
- Change the weather provider → edit `services/weather.py` only
- Tune the agent's tone → edit `prompts.py` only
- Add a Slack entrypoint → add `entrypoints/slack.py` only

---

## Tech Stack

| Layer | Technology |
|---|---|
| LLM (default) | Claude Sonnet 4.6 (Anthropic) |
| LLM (local) | Any Ollama model (llama3.2, mistral, qwen…) |
| Agent framework | LangChain 1.0+ / LangGraph 0.4+ |
| Provider routing | `langchain.chat_models.init_chat_model` |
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

Install Ollama from [ollama.com](https://ollama.com), then pull the model you want:

```bash
ollama pull llama3.2
# or: ollama pull mistral, ollama pull qwen2.5, etc.
```

Set your `.env`:

```env
MODEL_PROVIDER=ollama
MODEL_NAME=llama3.2
# OLLAMA_BASE_URL=http://localhost:11434  ← this is the default, omit if unchanged
```

Start the agent normally — it will connect to your local Ollama server.

### OpenAI

```env
MODEL_PROVIDER=openai
MODEL_NAME=gpt-4o
OPENAI_API_KEY=sk-...
```

### How it works

LangChain's `init_chat_model` is the provider router. It accepts a `model_provider`
parameter and routes to the correct integration package automatically:

```python
# app/agent.py — the only routing logic needed
def _build_model():
    extra = {}
    if settings.model_provider == "ollama":
        extra["base_url"] = settings.ollama_base_url  # only ollama needs this
    return init_chat_model(
        settings.model_name,
        model_provider=settings.model_provider,
        temperature=0,
        **extra,
    )
```

Adding a new provider (e.g., Groq, Mistral) = set `MODEL_PROVIDER` in `.env`.
No code change needed unless the provider requires a non-standard kwarg like Ollama's `base_url`.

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
  "location": "Tokyo, JP",
  "thread_id": null
}
```

- `user_id`: identifies the user for context. Default: `"1"`.
- `location`: *(optional)* explicit city to use, e.g. `"Paris, FR"`. Omit to auto-detect from the caller's public IP.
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
| `test_agent_config.py` | Provider routing: Ollama gets `base_url`, others don't |
| `test_services_weather.py` | Open-Meteo parsing, error handling, WMO code mapping |
| `test_services_location.py` | ip-api.com parsing, explicit location override, fallback logic |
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

The `get_user_location` tool resolves a city for the current user using this priority:

1. **Caller-supplied location** — pass `location` in the API request body or `--location` on the CLI. Used as-is, no network call.
2. **IP geolocation fallback** — when no location is provided, calls `ip-api.com` to detect the city from the caller's public IP.

To connect a real user-profile service, edit `app/services/location.py` only.

---

## External APIs

| API | Usage | Limits | Key required |
|---|---|---|---|
| [Open-Meteo Geocoding](https://geocoding-api.open-meteo.com) | City name → lat/lon | 10,000 req/day | No |
| [Open-Meteo Forecast](https://api.open-meteo.com) | lat/lon → current weather | 10,000 req/day | No |
| [ip-api.com](http://ip-api.com/json/) | IP → city | 45 req/min | No |
| [Anthropic API](https://console.anthropic.com) | LLM inference (default) | Pay per token | Yes |
| [Ollama](https://ollama.com) | LLM inference (local) | Unlimited | No |

---

## Extending the Project

**Use a different local model with Ollama:**
→ `ollama pull <model>` then set `MODEL_NAME=<model>` in `.env`.

**Add a new LLM provider** (e.g., Groq, Mistral):
→ Set `MODEL_PROVIDER=groq` and `MODEL_NAME=llama-3.1-8b-instant` in `.env`.
If the provider needs a custom kwarg (like Ollama's `base_url`), add one `if` branch in `app/agent.py`.

**Swap the weather provider** (e.g., tomorrow.io, OpenWeatherMap):
→ Edit `app/services/weather.py`. `tools.py` and everything else stays the same.

**Fix a user's location without touching code:**
→ Pass `"location": "City, Country"` in the API request body or `--location "City, Country"` on the CLI.

**Add a new entry point** (e.g., Slack bot, webhook):
→ Create `entrypoints/slack.py`. Import `agent` from `app.agent` and `UserContext` from `app.schemas`.

**Change the agent's personality:**
→ Edit `app/prompts.py`.
