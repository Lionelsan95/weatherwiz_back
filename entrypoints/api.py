import uuid
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.agent import agent, extract_response
from app.schemas import UserContext, AgentResponse
from entrypoints.openai_router import router as openai_router

app = FastAPI(title="WeatherWiz API", version="1.0.0")

# Allow browser clients (Open WebUI, etc.) on any origin.
# Tighten CORS origins in production by replacing "*" with your frontend URL.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(openai_router, prefix="/v1")


class ChatRequest(BaseModel):
    message: str
    user_id: str = "1"
    location: str | None = None
    thread_id: str | None = None


class ChatResponse(BaseModel):
    response: str
    weather_conditions: str | None
    thread_id: str


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    thread_id = req.thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    context = UserContext(user_id=req.user_id, location=req.location)

    try:
        response = agent.invoke(
            {"messages": [{"role": "user", "content": req.message}]},
            config={**config, "run_name": "weather-query", "metadata": {"user_id": req.user_id}},
            context=context,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    result = extract_response(response)
    return ChatResponse(
        response=result.response,
        weather_conditions=result.weather_conditions,
        thread_id=thread_id,
    )
