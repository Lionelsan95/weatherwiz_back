from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain.agents.structured_output import ToolStrategy
from langgraph.checkpoint.memory import InMemorySaver

from app.config import settings
from app.schemas import UserContext, WeatherResponse
from app.prompts import SYSTEM_PROMPT
from app.tools import get_weather_for_location, get_user_location


def build_agent():
    model = init_chat_model(settings.model_name, temperature=0)
    checkpointer = InMemorySaver()
    return create_agent(
        model=model,
        system_prompt=SYSTEM_PROMPT,
        tools=[get_user_location, get_weather_for_location],
        context_schema=UserContext,
        response_format=ToolStrategy(WeatherResponse),
        checkpointer=checkpointer,
    )


agent = build_agent()
