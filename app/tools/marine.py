from langchain.tools import tool

from app.services.marine import fetch_marine_forecast


@tool
async def get_marine_forecast(city: str, days: int = 3) -> str:
    """Get a marine forecast for a coastal city: wave height, swell, and wind waves.

    Use this for questions about beach, surfing, sailing, or coastal activities.
    Best suited for cities near the coast — inland city data may not be meaningful.
    Returns up to 7 days of daily marine conditions.
    """
    try:
        return await fetch_marine_forecast(city, days)
    except ValueError:
        return f"City '{city}' not found. Try a nearby coastal city or a different spelling."
    except Exception as e:
        return f"Marine forecast service temporarily unavailable ({e}). You may retry."
