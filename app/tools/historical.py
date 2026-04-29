from langchain.tools import tool

from app.services.historical import fetch_historical_weather


@tool
async def get_historical_weather(city: str, start_date: str, end_date: str) -> str:
    """Get historical daily weather for a city between two dates (YYYY-MM-DD format).

    Use this when the user asks about weather patterns beyond the 16-day forecast
    window — e.g. 'What is June usually like in Yaoundé?' or 'What was the weather
    last August?'. Historical data is a reliable proxy for seasonal planning.
    Always clarify to the user that this is past data, not a future forecast.
    """
    try:
        return await fetch_historical_weather(city, start_date, end_date)
    except ValueError as e:
        return str(e)
    except Exception as e:
        return f"Historical weather service temporarily unavailable ({e}). You may retry."
