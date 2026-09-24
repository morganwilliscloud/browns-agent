"""Game-day weather for the Muni Lot via the National Weather Service API.
Real API, no key required.

The tool returns plain forecast data — no editorializing. Deciding whether
it's 'true fan weather' is the model's job; it has the personality.
"""

import json
import urllib.request

from strands import tool

# NWS gridpoint for downtown Cleveland (41.4822, -81.6697), resolved via
# https://api.weather.gov/points/41.4822,-81.6697
NWS_URL = "https://api.weather.gov/gridpoints/CLE/84,65/forecast"


@tool
def get_tailgate_weather(game_date: str = "next sunday") -> str:
    """Get weather conditions for tailgating at the Muni Lot on game day.

    Args:
        game_date: When the game is (e.g., "next sunday", "2026-12-15")
    """
    try:
        req = urllib.request.Request(NWS_URL, headers={"User-Agent": "BrownsAgent/1.0"})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read())
    except Exception as e:
        return json.dumps({"error": f"Could not reach the National Weather Service: {e}"})

    period = data["properties"]["periods"][0]
    return json.dumps({
        "period": period["name"],
        "forecast": period["detailedForecast"],
        "temperature": f"{period['temperature']}°{period['temperatureUnit']}",
        "wind": f"{period['windSpeed']} {period['windDirection']}",
        "precipitation_chance": (period.get("probabilityOfPrecipitation") or {}).get("value"),
        "source": "National Weather Service",
    })
