from app.tools.location import get_user_location
from app.tools.weather import get_weather_for_location

ALL_TOOLS = [
    get_user_location,
    get_weather_for_location,
]
