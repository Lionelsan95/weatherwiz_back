from langchain.tools import tool

from app.services.air_quality import fetch_air_quality


@tool
async def get_air_quality(city: str) -> str:
    """Get current air quality for a city: AQI, PM2.5, PM10, pollen, and dust.

    Use this alongside weather data when the user asks about outdoor activities
    like running, cycling, or picnics — especially for users with allergies or
    respiratory conditions. Pollen levels matter for spring/summer planning.
    """
    try:
        return await fetch_air_quality(city)
    except ValueError:
        return f"City '{city}' not found. Try a nearby major city or a different spelling."
    except Exception as e:
        return f"Air quality service temporarily unavailable ({e}). You may retry."
