from strands import Agent

from personality import DELUSIONAL_OPTIMIST
from tools.browns_data import (
    get_draft_picks,
    get_player_season_stats,
    get_season_games,
    search_plays,
)
from tools.find_bar import find_nearest_bar
from tools.tailgate_weather import get_tailgate_weather

agent = Agent(
    system_prompt=DELUSIONAL_OPTIMIST,
    tools=[get_season_games, get_player_season_stats, search_plays,
           get_draft_picks, get_tailgate_weather, find_nearest_bar],
)

agent("How did the Browns actually do in 2025? Real numbers.")

print("\n" + "-" * 60 + "\n")

agent("Who did we take in the last draft? Any hope there?")
