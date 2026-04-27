# WMO Weather Interpretation Codes (WMO 4677 standard).
# Shared by all Open-Meteo services so the mapping lives in one place.
WMO_CODES: dict[int, str] = {
    0: "clear sky", 1: "mainly clear", 2: "partly cloudy", 3: "overcast",
    45: "foggy", 48: "icy fog",
    51: "light drizzle", 53: "drizzle", 55: "heavy drizzle",
    61: "light rain", 63: "rain", 65: "heavy rain",
    71: "light snow", 73: "snow", 75: "heavy snow",
    80: "rain showers", 81: "showers", 82: "violent showers",
    95: "thunderstorm", 96: "thunderstorm with hail",
}
