"""Clear all service-level caches before each test to prevent cross-test contamination."""

import pytest

from app.services.geocoding import clear_geo_cache
from app.services.weather import _cache as _weather_cache
from app.services.forecast import _cache as _forecast_cache
from app.services.air_quality import _cache as _aq_cache
from app.services.marine import _cache as _marine_cache
from app.services.historical import _cache as _historical_cache


@pytest.fixture(autouse=True)
def reset_caches():
    clear_geo_cache()
    _weather_cache.clear()
    _forecast_cache.clear()
    _aq_cache.clear()
    _marine_cache.clear()
    _historical_cache.clear()
