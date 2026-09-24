"""Stage 7: Persistent fan memories with the native Mem0 integration.

Run: python 07_persistent_memory.py
Inspect saved facts: python 07_persistent_memory.py --memories
Each launch starts a new conversation; Mem0 remembers the fan across launches.
Requires Ollama running with nomic-embed-text:v1.5 downloaded.
"""

import json
import logging
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

from mem0_strands import Mem0MemoryStore
from strands.memory import MemoryManager
from strands.models.ollama import OllamaModel

from strands import Agent

from hooks.pain_monitor_hook import INTERRUPT_NAME, PainMonitorHook
from personality import PAIN_TRACKING_ADDENDUM, TRUE_BELIEVER
from tools.browns_data import (
    get_draft_picks,
    get_player_season_stats,
    get_season_games,
    search_plays,
)
from tools.find_bar import find_nearest_bar
from tools.pain_index import update_pain_index
from tools.tailgate_weather import get_tailgate_weather


def get_model():
    """Optional local model; omit model= to use the default Bedrock model."""
    return OllamaModel(
        host="http://localhost:11434",
        model_id="gemma4:latest",
        context_window_limit=32768,
        options={"num_ctx": 32768},
        additional_args={"think": False},
    )


def get_memory():
    """Native Mem0 integration: local storage and embeddings, no Mem0 API key."""
    # Hide only missing optional search extras; keep real memory failures visible.
    optional_warnings = (
        "Failed to load spaCy lemma model: spaCy is not installed. Install it with: pip install mem0ai[nlp]",
        "Failed to load spaCy full model: spaCy is not installed. Install it with: pip install mem0ai[nlp]",
        'fastembed not installed - BM25 keyword search disabled. Install it with: pip install "mem0ai[extras]"',
    )
    for name in ("mem0.utils.spacy_models", "mem0.vector_stores.qdrant"):
        logging.getLogger(name).addFilter(
            lambda record: record.levelno != logging.WARNING
            or record.getMessage() not in optional_warnings
        )
    memory_dir = ROOT / ".agent/mem0"
    memory_dir.mkdir(parents=True, exist_ok=True)
    return Mem0MemoryStore(
        user_id="dawg-pound-fan-001",
        extraction=False,  # The agent saves facts through the native add_memory tool.
        config={
            "llm": {"provider": "ollama", "config": {
                "model": "gemma4:latest", "ollama_base_url": "http://localhost:11434"}},
            "embedder": {"provider": "ollama", "config": {
                "model": "nomic-embed-text:v1.5", "embedding_dims": 768,
                "ollama_base_url": "http://localhost:11434"}},
            "vector_store": {"provider": "qdrant", "config": {
                "collection_name": "browns_fans", "embedding_model_dims": 768,
                "path": str(memory_dir / "qdrant"), "on_disk": True}},
            "history_db_path": str(memory_dir / "history.db"),
        },
    )


def build_agent():
    return Agent(
        name="browns-fan",
        # model=get_model(),  # Uncomment for local Ollama; otherwise default Bedrock.
        system_prompt=TRUE_BELIEVER + PAIN_TRACKING_ADDENDUM,
        tools=[
            get_season_games,
            get_player_season_stats,
            search_plays,
            get_draft_picks,
            get_tailgate_weather,
            find_nearest_bar,
            update_pain_index,
        ],
        hooks=[PainMonitorHook()],
        context_manager="auto",
        memory_manager=MemoryManager(stores=[get_memory()], add_tool_config=True),
        callback_handler=None,
    )


def main():
    if sys.argv[1:] == ["--memories"]:
        store = get_memory()
        print(json.dumps(store.client.mem0.get_all(filters=store.scope, top_k=100), indent=2))
        return
    agent = build_agent()
    print("🐶 Browns Fan Agent — Mem0 memory (type 'quit' to exit)")
    print("Memory: local Mem0 in .agent/mem0")
    try:
        while True:
            prompt = input("\n🏈 You: ").strip()
            if prompt.lower() in ("quit", "exit", "q"):
                break
            if not prompt:
                continue

            result = agent(prompt)
            while result.stop_reason == "interrupt":
                responses = []
                for interrupt in result.interrupts:
                    if interrupt.name == INTERRUPT_NAME:
                        print(f"\n🚨 {interrupt.reason['prompt']}")
                    else:
                        print(f"\n{interrupt.name}: {interrupt.reason}")
                    answer = input("Authorize? (y/N): ")
                    responses.append({
                        "interruptResponse": {
                            "interruptId": interrupt.id,
                            "response": answer,
                        }
                    })
                result = agent(responses)

            print(f"\n🐶 Agent: {result}")
            print(f"   [Pain Index: {agent.state.get('pain_index') or 0}/10 "
                  f"{agent.state.get('pain_level') or '🟢 Manageable'}]")
    except (EOFError, KeyboardInterrupt):
        pass
    finally:
        print("\nGo Browns!")


if __name__ == "__main__":
    main()
