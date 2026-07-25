"""The pain index tool. The MODEL decides the delta each turn — it understands
context far better than keyword matching would. The tool just stores the value
in agent state (a side channel: shared with hooks, never burns context tokens)."""

import json

from strands import ToolContext, tool

LEVELS = [
    (2, "🟢 Manageable"),
    (4, "🟡 Concerning"),
    (6, "🟠 Elevated"),
    (8, "🔴 Critical"),
    (10, "💀 DEFCON DAWG POUND"),
]


def pain_level(value: int) -> str:
    for threshold, label in LEVELS:
        if value <= threshold:
            return label
    return LEVELS[-1][1]


@tool(context=True)
def update_pain_index(delta: int, reason: str, tool_context: ToolContext) -> str:
    """Update the fan's emotional pain index after each exchange.
    Call this every turn to track how the fan is doing.

    Args:
        delta: How much to adjust the pain index. Range: -3 to +5.
               Positive = more pain (bad stats, losses, painful memories).
               Negative = relief (wins, good news, hope).
               Cannot go below 0 — this IS Cleveland, there's always baseline pain.
        reason: Brief explanation of why pain changed (e.g., "mentioned 0-16 season",
                "recalled 2021 playoff win", "checked score and Browns are winning")
    """
    state = tool_context.agent.state
    current = state.get("pain_index") or 0

    delta = max(-3, min(5, delta))
    new_value = max(0, min(10, current + delta))
    level = pain_level(new_value)

    state.set("pain_index", new_value)
    state.set("pain_level", level)
    state.set("pain_reason", reason)
    history = state.get("pain_history") or []
    state.set("pain_history", history + [new_value])

    return json.dumps({
        "pain_index": new_value,
        "previous": current,
        "delta": delta,
        "level": level,
        "reason": reason,
    })
