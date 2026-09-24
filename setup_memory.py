"""Initialize and inspect local Mem0 storage; no cloud resource is created.

First run: ollama pull nomic-embed-text:v1.5
Then: python setup_memory.py
Stop other Browns demos before opening the same local memory database.
"""

import json
from importlib import import_module


def main():
    store = import_module("07_persistent_memory").get_memory()
    memories = store.client.mem0.get_all(filters=store.scope, top_k=100)
    print("Local Mem0 is ready in .agent/mem0. Saved fan memories:")
    print(json.dumps(memories, indent=2))


if __name__ == "__main__":
    main()
