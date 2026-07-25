"""Lifecycle logging hook for the 'what is the agent loop actually doing' stage.
Prints each event as it happens so the audience can watch the loop breathe."""

from typing import Any

from strands.hooks import (
    AfterModelCallEvent,
    AfterToolCallEvent,
    BeforeModelCallEvent,
    BeforeToolCallEvent,
    HookProvider,
    HookRegistry,
)


class LoggingHook(HookProvider):
    def register_hooks(self, registry: HookRegistry, **kwargs: Any) -> None:
        registry.add_callback(BeforeModelCallEvent, self.on_model_start)
        registry.add_callback(AfterModelCallEvent, self.on_model_end)
        registry.add_callback(BeforeToolCallEvent, self.on_tool_start)
        registry.add_callback(AfterToolCallEvent, self.on_tool_end)

    def on_model_start(self, event: BeforeModelCallEvent) -> None:
        print("  🧠 [loop] invoking model...")

    def on_model_end(self, event: AfterModelCallEvent) -> None:
        print("  🧠 [loop] model responded")

    def on_tool_start(self, event: BeforeToolCallEvent) -> None:
        print(f"  🔧 [loop] tool call: {event.tool_use['name']}({event.tool_use['input']})")

    def on_tool_end(self, event: AfterToolCallEvent) -> None:
        print(f"  🔧 [loop] tool done: {event.tool_use['name']}")
