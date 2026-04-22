from app.tools.datetime_ import get_current_datetime
from app.tools.location import get_user_location
from app.tools.weather import get_weather_for_location, get_daily_forecast, get_hourly_forecast

ALL_TOOLS = [
    get_current_datetime,
    get_user_location,
    get_weather_for_location,
    get_daily_forecast,
    get_hourly_forecast,
]
