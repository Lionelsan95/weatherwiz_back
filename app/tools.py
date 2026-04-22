from langchain.tools import tool, ToolRuntime

from app.schemas import UserContext
from app.services.weather import fetch_weather
from app.services.location import fetch_location_by_user_id


@tool
def get_weather_for_location(city: str) -> str:
    """Get the current weather for a given city."""
    try:
        return fetch_weather(city)
    except ValueError as e:
        return f"Sorry, I couldn't find that city: {e}"
    except Exception as e:
        return f"Weather service unavailable: {e}"


@tool
def get_user_location(runtime: ToolRuntime[UserContext]) -> str:
    """Get the user's current location based on their profile."""
    try:
        return fetch_location_by_user_id(runtime.context.user_id, runtime.context.location)
    except Exception as e:
        return f"Location service unavailable: {e}"
