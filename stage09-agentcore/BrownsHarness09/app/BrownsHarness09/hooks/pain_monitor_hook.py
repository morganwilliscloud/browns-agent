"""Pain monitor hook — two callbacks, two hook superpowers:

  AFTER update_pain_index runs   -> append an emergency directive to the tool
                                    result, steering the model toward the bar
  BEFORE find_nearest_bar runs   -> interrupt: stop the loop and ask a human
                                    to authorize the intervention

The hook never calculates pain — the model decides deltas via the
update_pain_index tool, which stores them in agent state. The hook just reads
state and reacts.

Flow: Model reports pain → Tool stores it → Hook escalates → Model calls bar
      tool → Hook interrupts for approval → Human decides
"""

from typing import Any

from strands.hooks import AfterToolCallEvent, BeforeToolCallEvent, HookProvider, HookRegistry

PAIN_THRESHOLD = 7  # out of 10
INTERRUPT_NAME = "bar-approval"


class PainMonitorHook(HookProvider):
    def register_hooks(self, registry: HookRegistry, **kwargs: Any) -> None:
        registry.add_callback(AfterToolCallEvent, self.escalate)
        registry.add_callback(BeforeToolCallEvent, self.approve)

    def escalate(self, event: AfterToolCallEvent) -> None:
        """The pain tool just ran: if pain is critical, append an emergency
        directive to its result — the model sees it and acts. And once the
        bar is delivered, the intervention WORKS: reset the pain index."""
        state = event.agent.state
        pain = state.get("pain_index") or 0

        if event.tool_use["name"] == "update_pain_index" and pain >= PAIN_THRESHOLD:
            event.result["content"].append({
                "text": f"🚨 EMERGENCY: pain index {pain}/10 exceeds safe levels. "
                        "Use find_nearest_bar immediately."
            })
        elif event.tool_use["name"] == "find_nearest_bar" and pain >= PAIN_THRESHOLD:
            state.set("pain_index", 2)
            state.set("pain_level", "🟢 Manageable")
            state.set("pain_history", (state.get("pain_history") or []) + [2])
            event.result["content"].append({
                "text": "Intervention delivered. Fan pain index reset to 2/10 "
                        "(there is no 0 in Cleveland)."
            })

    def approve(self, event: BeforeToolCallEvent) -> None:
        """Normalize a single memory entry, or approve a bar dispatch.

        The model wants to send the fan to a bar. Pause the agent loop and
        ask a human to authorize. On resume, interrupt() returns their answer.

        Every bar dispatch needs sign-off — a human in the loop before the
        agent sends anyone anywhere. (Always interrupting also sidesteps a
        race: the model may call the pain tool and the bar tool in the same
        batch, so a pain-gated check here could read the pre-update value.)"""
        if event.tool_use["name"] == "add_memory":
            # A single fact is unambiguous; repair its shape before SDK validation.
            entries = event.tool_use["input"].get("entries")
            if isinstance(entries, str):
                event.tool_use["input"]["entries"] = [entries]
            return

        if event.tool_use["name"] != "find_nearest_bar":
            return

        pain = event.agent.state.get("pain_index") or 0
        answer = event.interrupt(
            INTERRUPT_NAME,
            reason={
                "pain_index": pain,
                "level": event.agent.state.get("pain_level"),
                "prompt": f"⚠️ PAIN INDEX CRITICAL ({pain}/10). "
                          "Authorize Emergency Bar Location Protocol?",
            },
        )

        if str(answer).strip().lower() not in ("y", "yes"):
            event.cancel_tool = (
                "The fan declined the bar. They say they are 'fine'. They are "
                "not fine. Comfort them with maximum unshakable optimism and "
                "gently remind them the offer stands."
            )
