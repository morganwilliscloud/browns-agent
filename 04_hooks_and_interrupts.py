import json

from strands import Agent

from hooks.logging_hook import LoggingHook
from hooks.pain_monitor_hook import INTERRUPT_NAME, PainMonitorHook
from personality import TRUE_BELIEVER, PAIN_TRACKING_ADDENDUM
from tools.browns_data import (
    get_draft_picks,
    get_player_season_stats,
    get_season_games,
    search_plays,
)
from tools.find_bar import find_nearest_bar
from tools.pain_index import update_pain_index
from tools.tailgate_weather import get_tailgate_weather

agent = Agent(
    system_prompt=TRUE_BELIEVER + PAIN_TRACKING_ADDENDUM,
    tools=[get_season_games, get_player_season_stats, search_plays,
           get_draft_picks, get_tailgate_weather, find_nearest_bar,
           update_pain_index],
    hooks=[LoggingHook(), PainMonitorHook()],
    callback_handler=None,
)


def chat(prompt: str) -> None:
    print(f"\n🏈 Fan: {prompt}")
    result = agent(prompt)

    # The interrupt loop: while the agent is paused, answer and resume.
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
          f"{agent.state.get('pain_level') or '🟢 Manageable'}]")

    # Uncomment to show the in-process conversation and state after each turn.
    # print(json.dumps({"conversation": agent.messages, "state": agent.state.get()}, indent=2, default=str))


# Turn 1: calm factual question — delta ≈ 0, even though the answer is 3-14
chat("How did the 2025 season actually go? Real record.")

# Turn 2: bracing for bad news — mild delta
chat("Show me the actual interceptions we threw in 2025. All of them.")

# Turn 3: invoking historical trauma — big delta
chat("Remind me about The Drive, The Fumble, and Red Right 88. All of it.")
