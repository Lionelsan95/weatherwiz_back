from langchain.tools import tool, ToolRuntime

from app.schemas import UserContext
from app.services.weather import fetch_weather
from app.services.location import fetch_location_by_user_id


@tool
def get_weather_for_location(city: str) -> str:
    """Get current weather for a city: temperature, wind speed, and sky conditions.

    If the city is not found, try a nearby major city or a different spelling.
    If the service is temporarily unavailable, you may retry or try a different city.
    """
    try:
        return fetch_weather(city)
    except ValueError:
        return f"City '{city}' not found. Try a nearby major city or a different spelling."
    except Exception as e:
        return f"Weather service temporarily unavailable ({e}). You may retry or try a different city."


@tool
def get_user_location(runtime: ToolRuntime[UserContext]) -> str:
    """Detect the user's current city when they have not specified one.

    Returns a 'City, Country' string based on the user's profile or IP geolocation.
    Call this before fetching weather if the user's location is unknown.
    """
    try:
        return fetch_location_by_user_id(runtime.context.user_id, runtime.context.location)
    except Exception as e:
        return f"Location detection failed ({e}). Ask the user to specify their city directly."
