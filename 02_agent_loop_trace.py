from strands import Agent

from hooks.logging_hook import LoggingHook
from personality import TRUE_BELIEVER
from tools.tailgate_weather import get_tailgate_weather

agent = Agent(
    system_prompt=TRUE_BELIEVER,
    tools=[get_tailgate_weather], 
    hooks=[LoggingHook()],
)

agent("How is the weather for tailgating today?")

print("\n" + "=" * 60)
print("What the loop built (agent.messages):")
print("=" * 60)
for i, msg in enumerate(agent.messages):
    kinds = []
    for block in msg["content"]:
        if "toolUse" in block:
            kinds.append(f"toolUse:{block['toolUse']['name']}")
        elif "toolResult" in block:
            kinds.append("toolResult")
        elif "text" in block:
            kinds.append(f"text:{block['text'][:60]!r}")
    print(f"  [{i}] {msg['role']:<9} {', '.join(kinds)}")
