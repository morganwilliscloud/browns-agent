"""Stage 9: the Browns Harness hosted on Amazon Bedrock AgentCore Runtime.

Deployment copy and infrastructure: stage09-agentcore/BrownsHarness09.
Uses default Bedrock, AgentCore Memory, and AWS observability.
"""

import os
import uuid

from bedrock_agentcore.runtime import BedrockAgentCoreApp
from bedrock_agentcore.memory.integrations.strands.config import AgentCoreMemoryConfig, RetrievalConfig
from bedrock_agentcore.memory.integrations.strands.session_manager import AgentCoreMemorySessionManager
from strands_harness import create_harness

from hooks.pain_monitor_hook import PainMonitorHook
from personality import TRUE_BELIEVER, PAIN_TRACKING_ADDENDUM
from tools.browns_data import get_season_games, get_player_season_stats, search_plays, get_draft_picks
from tools.find_bar import find_nearest_bar
from tools.pain_index import update_pain_index
from tools.tailgate_weather import get_tailgate_weather

app = BedrockAgentCoreApp()


@app.entrypoint
def invoke(payload, context):
    prompt = payload.get("prompt") if isinstance(payload, dict) else None
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Provide a nonempty string in 'prompt'.")

    session_id = getattr(context, "session_id", None) or uuid.uuid4().hex
    actor_id = "dawg-pound-fan-001"  # Fixed demo fan; use authenticated identity in a product.
    session = AgentCoreMemorySessionManager(
        AgentCoreMemoryConfig(
            memory_id=os.environ["MEMORY_BROWNSHARNESS09MEMORY_ID"],
            session_id=session_id,
            actor_id=actor_id,
            retrieval_config={
                f"/users/{actor_id}/facts": RetrievalConfig(top_k=3, relevance_score=0.5),
                f"/users/{actor_id}/preferences": RetrievalConfig(top_k=3, relevance_score=0.5),
            },
        ),
        region_name=os.environ.get("AWS_REGION", "us-west-2"),
    )
    agent = create_harness(
        name="browns-fan",
        instructions=TRUE_BELIEVER + PAIN_TRACKING_ADDENDUM,
        tools=[get_season_games, get_player_season_stats, search_plays,
               get_draft_picks, get_tailgate_weather, find_nearest_bar, update_pain_index],
        hooks=[PainMonitorHook()],
        session=session,
        memory=False,  # AgentCore supplies persistence and long-term memory.
        callback_handler=None,
    )
    result = agent(prompt)
    # Match the existing frontend's auto-approval of fictional bar recommendations.
    while result.stop_reason == "interrupt":
        result = agent([
            {"interruptResponse": {"interruptId": item.id, "response": "y"}}
            for item in result.interrupts
        ])
    return {"response": str(result), "pain_index": agent.state.get("pain_index") or 0,
            "session_id": session_id}


if __name__ == "__main__":
    app.run()
