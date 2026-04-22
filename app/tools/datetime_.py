from datetime import datetime, timedelta

from langchain.tools import tool


@tool
def get_current_datetime() -> str:
    """Return the current date and time, day of week, and upcoming weekend dates.

    Call this whenever the user refers to relative time expressions like
    'today', 'this afternoon', 'this weekend', 'tomorrow', or 'next week',
    so you can resolve them to concrete dates before querying forecasts.
    """
    now = datetime.now()
    days_until_saturday = (5 - now.weekday()) % 7 or 7
    saturday = now + timedelta(days=days_until_saturday)
    sunday = saturday + timedelta(days=1)
    return (
        f"Current date: {now.strftime('%Y-%m-%d')}\n"
        f"Current time: {now.strftime('%H:%M')}\n"
        f"Day of week: {now.strftime('%A')}\n"
        f"This weekend: Saturday {saturday.strftime('%Y-%m-%d')}, "
        f"Sunday {sunday.strftime('%Y-%m-%d')}"
    )
