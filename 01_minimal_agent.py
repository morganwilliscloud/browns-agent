from strands import Agent

from personality import TRUE_BELIEVER

agent = Agent(system_prompt=TRUE_BELIEVER)

print("Browns Fan Agent (type 'quit' to exit)")
print("-" * 40)

while True:
    user_input = input("\nYou: ").strip()
    if user_input.lower() in ("quit", "exit", "q"):
        print("Go Browns!")
        break
    if not user_input:
        continue
    agent(user_input)
