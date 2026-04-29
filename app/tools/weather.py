from langchain.tools import tool

from app.services.weather import fetch_weather
from app.services.forecast import fetch_daily_forecast, fetch_hourly_forecast


@tool
async def get_weather_for_location(city: str) -> str:
    """Get current weather for a city: temperature, wind speed, and sky conditions.

    If the city is not found, try a nearby major city or a different spelling.
    If the service is temporarily unavailable, you may retry or try a different city.
    """
    try:
        return await fetch_weather(city)
    except ValueError:
        return f"City '{city}' not found. Try a nearby major city or a different spelling."
    except Exception as e:
        return f"Weather service temporarily unavailable ({e}). You may retry or try a different city."


@tool
async def get_daily_forecast(city: str, days: int = 7) -> str:
    """Get a day-by-day weather forecast for a city (1 to 16 days).

    Returns max/min temperature, precipitation probability, wind, UV index,
    and sunrise/sunset for each day. Use this to compare days for visit planning,
    weekend decisions, or multi-day trip advice.
    Note: forecast reliability decreases beyond 7 days — flag this to the user.
    """
    try:
        return await fetch_daily_forecast(city, days)
    except ValueError:
        return f"City '{city}' not found. Try a nearby major city or a different spelling."
    except Exception as e:
        return f"Forecast service temporarily unavailable ({e}). You may retry."


@tool
async def get_hourly_forecast(city: str, hours: int = 24) -> str:
    """Get an hour-by-hour weather breakdown for a city (up to 48 hours ahead).

    Returns temperature, feels-like, precipitation probability, wind, gusts,
    and visibility per hour. Use this for same-day decisions like outdoor
    activities, running, or whether to carry an umbrella this morning.
    """
    try:
        return await fetch_hourly_forecast(city, hours)
    except ValueError:
        return f"City '{city}' not found. Try a nearby major city or a different spelling."
    except Exception as e:
        return f"Hourly forecast service temporarily unavailable ({e}). You may retry."
