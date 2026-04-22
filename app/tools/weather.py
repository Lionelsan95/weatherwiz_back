from langchain.tools import tool

from app.services.weather import fetch_weather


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
