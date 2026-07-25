"""Emergency support locator. Finds the nearest Browns Backers bar from the
mock database in data/browns_bars.json (lat/lng included for the map view)."""

import json
import random
from pathlib import Path

from strands import tool

BARS_PATH = Path(__file__).parent.parent / "data" / "browns_bars.json"


@tool
def find_nearest_bar(location: str = "Cleveland, OH") -> str:
    """Find the nearest Browns Backers bar for emotional support during games.

    Args:
        location: City or neighborhood to search near. Defaults to Cleveland.
    """
    bars = json.loads(BARS_PATH.read_text())
    bar = random.choice(bars)
    return json.dumps({
        "recommendation": bar,
        "distance": f"{random.uniform(0.3, 2.1):.1f} miles away",
        "message": f"🍺 Emergency support located. Get yourself to {bar['name']}.",
    })
