import os

from strands import Agent
from strands.agent.conversation_manager import SummarizingConversationManager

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

model = None
if os.environ.get("BROWNS_GUARDRAIL_ID"):
    from strands.models import BedrockModel
    model = BedrockModel(
        guardrail_id=os.environ["BROWNS_GUARDRAIL_ID"],
        guardrail_version="DRAFT",
        guardrail_trace="enabled",
        guardrail_redact_input=True,
        guardrail_redact_input_message="[Redacted for the fan's own good.]",
    )

agent = Agent(
    system_prompt=DELUSIONAL_OPTIMIST + PAIN_TRACKING_ADDENDUM,
    model=model,
    tools=[get_season_games, get_player_season_stats, search_plays, get_draft_picks,
           get_tailgate_weather, find_nearest_bar, update_pain_index],
    hooks=[PainMonitorHook()],
    callback_handler=None,  # no streaming to stdout — we print the reply ourselves
    conversation_manager=SummarizingConversationManager(
        summary_ratio=0.5,
        preserve_recent_messages=4,
    ),
)

print("🐶 Cleveland Browns Emotional Support Agent v1.0")
print("=" * 50)
print("(quit/exit to leave. But the pain stays with you.)")

while True:
    try:
        user_input = input("\n🏈 You: ")
    except (EOFError, KeyboardInterrupt):
        break
    if user_input.lower().strip() in ("quit", "exit"):
        break

    result = agent(user_input)

    while result.stop_reason == "interrupt":
        for interrupt in result.interrupts:
            if interrupt.name == INTERRUPT_NAME:
                print(f"\n🚨 {interrupt.reason['prompt']}")
                answer = input("   Authorize? (y/N): ")
                result = agent([{
                    "interruptResponse": {"interruptId": interrupt.id, "response": answer}
                }])

    print(f"\n🐶 Agent: {result}")
    pain = agent.state.get("pain_index") or 0
    level = agent.state.get("pain_level") or "🟢 Manageable"
    print(f"   [Pain Index: {pain}/10 {level}]")

print("\nGo Dawgs. There's always next year. 🐶")
