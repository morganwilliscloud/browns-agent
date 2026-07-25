import os

from strands import Agent
from strands.agent.conversation_manager import SummarizingConversationManager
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
    conversation_manager=SummarizingConversationManager(
        summary_ratio=0.5,
        preserve_recent_messages=4,
        summarization_system_prompt=(
            "Summarize this Browns fan's emotional journey concisely. Preserve: "
            "their hot takes and predictions, moments of peak pain, and any "
            "glimmers of hope. Note the overall trajectory of their season."
        ),
    ),
    callback_handler=None,
)

# Simulate a long conversation in one session to show summarization in action.
# In a real interactive session (like 01_minimal_agent.py with a loop), this
# would kick in organically once you've chatted long enough.
season = [
    "Week 1: WE WON! 24-10! This is the year, I'm telling you. 12-5, book it.",
    "Week 4: Lost three straight. The o-line is a turnstile.",
    "Week 7: We just lost to a backup QB making his first career start.",
    "Week 10: I watched us miss a 28-yard field goal to lose by 2.",
    "Week 14: Mathematically eliminated. In November. Again.",
]

for check_in in season:
    print(f"\n🏈 Fan: {check_in}")
    agent(check_in)

print(f"\n{'=' * 60}")
print(f"Messages in context: {len(agent.messages)}")
print("(In a longer session the manager would compress early messages into a")
print(" summary — keeping the arc, dropping the verbatim text.)")
