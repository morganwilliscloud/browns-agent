from strands import Agent

from personality import TRUE_BELIEVER
from tools.browns_data import (
    get_draft_picks,
    get_player_season_stats,
    get_season_games,
    search_plays,
)
from tools.find_bar import find_nearest_bar
from tools.tailgate_weather import get_tailgate_weather

agent = Agent(
    system_prompt=TRUE_BELIEVER,
    tools=[get_season_games, get_player_season_stats, search_plays,
           get_draft_picks, get_tailgate_weather, find_nearest_bar],
)

agent("How many games did we lose by one score in 2025? Were we actually close to a winning season?")

print("\n" + "-" * 60 + "\n")

agent("Was our defense or our offense the bigger problem in 2025? Use real numbers.")
