from unittest.mock import patch
from datetime import datetime

from app.tools.datetime_ import get_current_datetime


def test_get_current_datetime_contains_date_and_time():
    result = get_current_datetime.invoke({})
    assert "Current date:" in result
    assert "Current time:" in result
    assert "Day of week:" in result
    assert "This weekend:" in result


def test_get_current_datetime_weekend_is_always_saturday_sunday():
    # Pin to a known Wednesday
    fixed = datetime(2026, 4, 22, 10, 0)  # Wednesday
    with patch("app.tools.datetime_.datetime") as mock_dt:
        mock_dt.now.return_value = fixed
        mock_dt.side_effect = lambda *a, **kw: datetime(*a, **kw)
        result = get_current_datetime.invoke({})

    assert "2026-04-25" in result  # Saturday
    assert "2026-04-26" in result  # Sunday
