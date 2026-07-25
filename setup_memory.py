"""One-time setup: create the AgentCore Memory resource for the Browns fan agent.

Run before 07_persistent_memory.py:
    python setup_memory.py
    export BROWNS_MEMORY_ID=<printed id>

This creates a memory with three long-term strategies:
  1. SessionSummarizer — compresses past sessions into summaries so the agent
     remembers the arc of your fandom without storing every word.
  2. PreferenceLearner — picks up on your preferences (favorite players, hated
     rivals, go-to bar, lucky jersey, etc.) across sessions.
  3. FactExtractor — retains factual tidbits you've shared (your name, how long
     you've been a fan, past game attendance) for recall later.
"""

import json

import boto3

client = boto3.client("bedrock-agentcore", region_name="us-west-2")

MEMORY_NAME = "browns-fan-memory"
MEMORY_DESCRIPTION = (
    "Persistent memory for the Browns fan agent. Stores session history, "
    "fan preferences, and factual knowledge across conversations."
)

STRATEGIES = [
    {
        "summaryMemoryStrategy": {
            "name": "SessionSummarizer",
            "namespaces": ["/summaries/{actorId}/{sessionId}"],
        }
    },
    {
        "userPreferenceMemoryStrategy": {
            "name": "PreferenceLearner",
            "namespaces": ["/preferences/{actorId}"],
        }
    },
    {
        "semanticMemoryStrategy": {
            "name": "FactExtractor",
            "namespaces": ["/facts/{actorId}"],
        }
    },
]

# Check if memory already exists
existing_memories = client.list_memories().get("memories", [])
existing = [m for m in existing_memories if m.get("name") == MEMORY_NAME]

if existing:
    memory_id = existing[0]["id"]
    print(f"Memory already exists: {memory_id}")
else:
    response = client.create_memory(
        name=MEMORY_NAME,
        description=MEMORY_DESCRIPTION,
        strategies=STRATEGIES,
    )
    memory_id = response["id"]
    print(f"Memory created!")
    print(f"  Name:       {MEMORY_NAME}")
    print(f"  ID:         {memory_id}")
    print(f"  Strategies: {json.dumps([list(s.keys())[0] for s in STRATEGIES], indent=2)}")

print(f"\nNow run: export BROWNS_MEMORY_ID={memory_id}")
