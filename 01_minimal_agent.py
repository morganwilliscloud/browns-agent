from strands import Agent
from strands.models.ollama import OllamaModel


from personality import TRUE_BELIEVER

def get_model():
    """Optional local model; omit model= to use the default Bedrock model."""
    return OllamaModel(
        host="http://localhost:11434",
        model_id="gemma4:latest",
        context_window_limit=32768,
        options={"num_ctx": 32768},
        keep_alive="30m",
        additional_args={"think": False},
    )

agent = Agent(model=get_model(),system_prompt=TRUE_BELIEVER)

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
