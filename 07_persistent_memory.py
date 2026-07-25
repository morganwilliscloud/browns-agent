"""Stage 7: Persistent memory — conversations that survive restarts.

AgentCore Memory gives the agent short-term memory (conversation history within
a session) AND long-term memory (summaries, preferences, and facts extracted
across sessions). Stop the script, come back tomorrow, and the agent still
knows your name, your lucky jersey, and how much pain you've endured.

Prerequisites:
    python setup_memory.py
    export BROWNS_MEMORY_ID=<id>
    export BROWNS_GUARDRAIL_ID=<id>   (from setup_guardrail.py)
"""

import os
import uuid

from strands import Agent
from strands.models import BedrockModel
from bedrock_agentcore.memory.integrations.strands.config import AgentCoreMemoryConfig
from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager

from hooks.logging_hook import LoggingHook
from hooks.pain_monitor_hook import INTERRUPT_NAME, PainMonitorHook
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

# --- Memory setup -----------------------------------------------------------

MEMORY_ID = os.environ.get("BROWNS_MEMORY_ID")
if not MEMORY_ID:
    raise SystemExit("Run setup_memory.py first, then: export BROWNS_MEMORY_ID=<id>")

GUARDRAIL_ID = os.environ.get("BROWNS_GUARDRAIL_ID")
if not GUARDRAIL_ID:
    raise SystemExit("Run setup_guardrail.py first, then: export BROWNS_GUARDRAIL_ID=<id>")

# Actor ID identifies the fan. In a real app this would come from auth.
# For the demo, we hardcode it so memory persists across script restarts.
ACTOR_ID = "dawg-pound-fan-001"

# Each run gets a fresh session, but the agent remembers past sessions via LTM.
SESSION_ID = f"session_{uuid.uuid4().hex[:8]}"

print(f"📝 Actor:   {ACTOR_ID}")
print(f"📝 Session: {SESSION_ID}")
print(f"   (Long-term memories from prior sessions will be recalled automatically)\n")

# --- Agent assembly (everything from stages 3-6 + memory) --------------------

model = BedrockModel(
    guardrail_id=GUARDRAIL_ID,
    guardrail_version="DRAFT",
    guardrail_trace="enabled",
    guardrail_redact_input=True,
    guardrail_redact_input_message="[Fan said something unspeakable about the Browns. Redacted for their own good.]",
)

memory_config = AgentCoreMemoryConfig(
    memory_id=MEMORY_ID,
    session_id=SESSION_ID,
    actor_id=ACTOR_ID,
)

session_manager = AgentCoreMemorySessionManager(
    agentcore_memory_config=memory_config,
    region_name="us-west-2",
)

agent = Agent(
    system_prompt=DELUSIONAL_OPTIMIST + PAIN_TRACKING_ADDENDUM,
    model=model,
    tools=[get_season_games, get_player_season_stats, search_plays,
           get_draft_picks, get_tailgate_weather, find_nearest_bar,
           update_pain_index],
    hooks=[LoggingHook(), PainMonitorHook()],
    session_manager=session_manager,
    callback_handler=None,
)

# --- Interactive loop --------------------------------------------------------


def chat(prompt: str) -> None:
    """Send a message, handle any pain-monitor interrupts."""
    result = agent(prompt)

    while result.stop_reason == "interrupt":
        responses = []
        for interrupt in result.interrupts:
            if interrupt.name == INTERRUPT_NAME:
                print(f"\n  🚨 {interrupt.reason['prompt']}")
                answer = input("     Authorize? (y/N): ")
                responses.append({
                    "interruptResponse": {"interruptId": interrupt.id, "response": answer}
                })
        result = agent(responses)

    print(f"\n🐶 Agent: {result}")
    print(f"   [Pain Index: {agent.state.get('pain_index') or 0}/10 "
          f"{agent.state.get('pain_level') or '🟢 Manageable'}]\n")


print("Browns Fan Agent — with persistent memory (type 'quit' to exit)")
print("=" * 60)

while True:
    user_input = input("🏈 You: ").strip()
    if user_input.lower() in ("quit", "exit", "q"):
        print("Go Browns! (Your memories are saved for next time.)")
        break
    if not user_input:
        continue
    chat(user_input)
