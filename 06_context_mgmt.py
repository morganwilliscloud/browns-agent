"""Stage 6: Conversation management — context window hygiene.

Every message in the conversation is re-sent to the model on every turn.
A whole season of venting adds up. SummarizingConversationManager watches
context and, when it gets too big, compresses the oldest messages into a
summary — keeping the arc, dropping the words.

In production it triggers automatically on context pressure. You won't hit
that in a short demo, so this loop adds a `summarize` command that triggers
the same compression on demand — watch the message count drop while the
agent still remembers everything that mattered.

Commands:  summarize  — force the compression now
           history    — show what's actually in context
           quit
"""

from strands import Agent
from strands.experimental.context_manager import ContextManager, Offload

from personality import TRUE_BELIEVER
from tools.browns_data import get_season_games

# context_manager=ContextManager(
#         strategies=[
#             # When the context window hits 85% utilization, summarize the
#             # oldest messages into a single summary message.
#             # The 2 most recent matching messages are never touched.
#             Offload.summarize("*").when(utilization=0.85, preserve_recent=2),
#         ],
#         stash=False,
#     )

agent = Agent(
    system_prompt=TRUE_BELIEVER,
    tools=[get_season_games],
    context_manager="auto",
    callback_handler=None,
)


def show_history():
    print(f"\n  --- context: {len(agent.messages)} messages ---")
    for i, msg in enumerate(agent.messages):
        for block in msg["content"]:
            if "text" in block:
                print(f"  [{i}] {msg['role']:<9} {block['text'][:70]!r}")
            elif "toolUse" in block:
                print(f"  [{i}] {msg['role']:<9} toolUse: {block['toolUse']['name']}")
            elif "toolResult" in block:
                print(f"  [{i}] {msg['role']:<9} toolResult")
    print()


print("Browns Fan Agent — conversation management demo")
print("Commands: summarize | history | quit")
print("=" * 60)

while True:
    user_input = input("\n🏈 You: ").strip()
    if user_input.lower() in ("quit", "exit", "q"):
        print("Go Browns!")
        break
    if not user_input:
        continue

    if user_input.lower() == "history":
        show_history()
        continue

    if user_input.lower() == "summarize":
        before = len(agent.messages)
        manager.reduce_context(agent)   # what auto-triggers on context pressure
        print(f"\n  📦 Compressed {before} messages -> {len(agent.messages)}")
        print("  The oldest messages are now one summary — ask the agent "
              "something from earlier to prove it still remembers.")
        show_history()
        continue

    result = agent(user_input)
    print(f"\n🐶 Agent: {result}")
    print(f"   [context: {len(agent.messages)} messages]")
