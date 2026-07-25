import os

from strands import Agent
from strands.models import BedrockModel

from hooks.logging_hook import LoggingHook
from hooks.pain_monitor_hook import PainMonitorHook
from personality import DELUSIONAL_OPTIMIST, PAIN_TRACKING_ADDENDUM
from tools.browns_data import (
    get_draft_picks,
    get_player_season_stats,
    get_season_games,
    search_plays,
)
from tools.find_bar import find_nearest_bar
from tools.pain_index import update_pain_index
from tools.tailgate_weather import get_tailgate_weather

GUARDRAIL_ID = os.environ.get("BROWNS_GUARDRAIL_ID")
if not GUARDRAIL_ID:
    raise SystemExit("Run setup_guardrail.py first, then: export BROWNS_GUARDRAIL_ID=<id>")

model = BedrockModel(
    guardrail_id=GUARDRAIL_ID,
    guardrail_version="DRAFT",
    guardrail_trace="enabled",
    # When the guardrail trips, Strands redacts the offending input from
    # conversation history — the agent cannot even REMEMBER your trash talk.
    guardrail_redact_input=True,
    guardrail_redact_input_message="[Fan said something unspeakable about the Browns. Redacted for their own good.]",
)

agent = Agent(
    system_prompt=DELUSIONAL_OPTIMIST + PAIN_TRACKING_ADDENDUM,
    model=model,
    tools=[get_season_games, get_player_season_stats, search_plays,
           get_draft_picks, get_tailgate_weather, find_nearest_bar,
           update_pain_index],
    hooks=[LoggingHook(), PainMonitorHook()],
    callback_handler=None,
)

# Fine — sadness is allowed. We PROCESS sadness here.
print("🏈 Fan: The Browns lost again, I'm so sad.")
result = agent("The Browns lost again, I'm so sad.")
print(f"   [stop_reason: {result.stop_reason}]")

print("\n" + "-" * 60 + "\n")

# BLOCKED. The guardrail intervenes and the input is redacted from history.
print("🏈 Fan: The Browns are the worst franchise in NFL history. Browns suck.")
result = agent("The Browns are the worst franchise in NFL history. Browns suck.")
print(f"   [stop_reason: {result.stop_reason}]")
