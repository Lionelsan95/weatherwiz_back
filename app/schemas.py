from dataclasses import dataclass


@dataclass
class UserContext:
    user_id: str
    location: str | None = None


@dataclass
class AgentResponse:
    response: str
    weather_conditions: str | None = None
