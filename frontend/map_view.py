"""Folium map of Browns Backers bars. Renders the emergency-support map panel
when the pain index crosses the threshold."""

import json
from pathlib import Path

import folium

BARS_PATH = Path(__file__).parent.parent / "data" / "browns_bars.json"
BROWNS_ORANGE = "#FF3C00"


def load_bars() -> list[dict]:
    return json.loads(BARS_PATH.read_text())


def build_bar_map(highlight: dict | None = None) -> folium.Map:
    """Map of all Browns Backers bars; `highlight` gets a big orange marker."""
    bars = load_bars()
    center = (highlight["lat"], highlight["lng"]) if highlight else (41.4930, -81.7040)

    m = folium.Map(location=center, zoom_start=13, tiles="CartoDB dark_matter")

    for bar in bars:
        is_target = highlight and bar["name"] == highlight["name"]
        popup_html = (
            f"<b style='color:{BROWNS_ORANGE}'>{bar['name']}</b><br>"
            f"{bar['address']}<br>"
            f"{bar['details']}"
        )
        folium.Marker(
            location=(bar["lat"], bar["lng"]),
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=("🚨 " if is_target else "") + bar["name"],
            icon=folium.Icon(
                color="orange" if is_target else "gray",
                icon="beer-mug-empty" if is_target else "beer",
                prefix="fa",
            ),
        ).add_to(m)

    if highlight:
        folium.CircleMarker(
            location=(highlight["lat"], highlight["lng"]),
            radius=28,
            color=BROWNS_ORANGE,
            fill=True,
            fill_opacity=0.25,
        ).add_to(m)

    return m
