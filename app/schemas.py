from dataclasses import dataclass


@dataclass
class UserContext:
    user_id: str


@dataclass
class WeatherResponse:
    punny_response: str
    weather_conditions: str | None = None
