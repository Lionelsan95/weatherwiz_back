from langchain.tools import tool, ToolRuntime

from app.schemas import UserContext
from app.services.location import fetch_location_by_user_id


@tool
async def get_user_location(runtime: ToolRuntime[UserContext]) -> str:
    """Detect the user's current city when they have not specified one.

    Returns a 'City, Country' string based on the user's profile or IP geolocation.
    Call this before fetching weather if the user's location is unknown.
    """
    try:
        return await fetch_location_by_user_id(runtime.context.user_id, runtime.context.location)
    except Exception as e:
        return f"Location detection failed ({e}). Ask the user to specify their city directly."
