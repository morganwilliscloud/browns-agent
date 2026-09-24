"""Browns-themed Streamlit chat UI for the emotional support agent.

Run from the repo root:
    streamlit run frontend/app.py

When the pain index crosses the threshold, the PainMonitorHook interrupts the
agent loop. The frontend auto-authorizes the Emergency Bar Location Protocol
(prebaked logic — no y/N prompt on stage), flashes the emergency banner, and
slides in the Browns Backers map with the recommended bar pinned.
"""

import json
import sys
from pathlib import Path

import streamlit as st
from streamlit_folium import st_folium

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "frontend"))

from map_view import build_bar_map, load_bars

BROWNS_ORANGE = "#FF3C00"

SPINNER_PHRASES = [
    "Believing harder...",
    "Consulting the Dawg Pound...",
    "Checking if it's next year yet...",
    "Manifesting a dynasty...",
    "Recalculating our draft capital...",
    "Reviewing the tape (it's fine, everything is fine)...",
    "Suppressing the memory of The Fumble...",
    "Finding the silver lining (there's always one)...",
    "Asking Brownie the Elf for guidance...",
    "Converting pain into character...",
]

st.set_page_config(page_title="Browns Emotional Support", page_icon="🐶", layout="wide")
st.markdown(f"<style>{(Path(__file__).parent / 'styles.css').read_text()}</style>",
            unsafe_allow_html=True)


@st.cache_resource
def get_harness_memory():
    """Share the local database connection across browser sessions, not agents."""
    from importlib import import_module

    store = import_module("08_strands_harness").get_memory()
    # Initialize under Streamlit's cache lock before concurrent sessions use it.
    _ = store.client
    return store


def build_agent():
    if "--harness" in sys.argv:
        from importlib import import_module

        return import_module("08_strands_harness").build_agent(
            memory_store=get_harness_memory()
        )

    import os

    from strands import Agent

    from hooks.pain_monitor_hook import PainMonitorHook
    from personality import TRUE_BELIEVER, PAIN_TRACKING_ADDENDUM
    from tools.browns_data import (
        get_draft_picks,
        get_player_season_stats,
        get_season_games,
        search_plays,
    )
    from tools.find_bar import find_nearest_bar
    from tools.pain_index import update_pain_index
    from tools.tailgate_weather import get_tailgate_weather

    # Same guardrail wiring as full_agent.py — trash-talking the Browns gets
    # blocked at the Bedrock layer when BROWNS_GUARDRAIL_ID is set.
    model = None
    if os.environ.get("BROWNS_GUARDRAIL_ID"):
        from strands.models import BedrockModel
        model = BedrockModel(
            guardrail_id=os.environ["BROWNS_GUARDRAIL_ID"],
            guardrail_version="DRAFT",
            guardrail_trace="enabled",
            guardrail_redact_input=True,
            guardrail_redact_input_message="[Redacted for the fan's own good.]",
        )

    return Agent(
        system_prompt=TRUE_BELIEVER + PAIN_TRACKING_ADDENDUM,
        model=model,
        tools=[get_season_games, get_player_season_stats, search_plays, get_draft_picks,
               get_tailgate_weather, find_nearest_bar, update_pain_index],
        hooks=[PainMonitorHook()],
        callback_handler=None,
    )


if "agent" not in st.session_state:
    st.session_state.agent = build_agent()
    st.session_state.chat = []  # [("user"|"assistant", text)] or ("map", bar_dict)

agent = st.session_state.agent


def find_recommended_bar() -> dict | None:
    """Pull the bar the agent recommended from the last find_nearest_bar tool
    result. Returns None if the tool was never called — the map must only show
    a bar the agent actually recommended, or the two will contradict."""
    for msg in reversed(agent.messages):
        for block in msg.get("content", []):
            result = block.get("toolResult")
            if not result:
                continue
            for content in result.get("content", []):
                text = content.get("text", "")
                if '"recommendation"' in text:
                    try:
                        return json.loads(text)["recommendation"]
                    except (json.JSONDecodeError, KeyError):
                        pass
    return None


def run_agent(prompt: str) -> tuple[str, dict | None]:
    """Returns (reply, emergency_bar). The bar is set when the bar interrupt
    fired at critical pain this turn — auto-authorized, no y/N on stage."""
    from hooks.pain_monitor_hook import INTERRUPT_NAME, PAIN_THRESHOLD
    from tools.pain_index import pain_level

    history_start = len(agent.state.get("pain_history") or [])
    result = agent(prompt)

    bar_dispatched = False
    while result.stop_reason == "interrupt":
        responses = [
            {"interruptResponse": {"interruptId": i.id, "response": "y"}}
            for i in result.interrupts if i.name == INTERRUPT_NAME
        ]
        if not responses:
            break
        bar_dispatched = True
        result = agent(responses)

    # Emergency ceremony only if pain PEAKED at critical this turn — a casual
    # "where should I watch the game" gets a quiet approval, no sirens.
    # (pain_history is authoritative; the interrupt's reason payload can carry
    # a stale value when the model batches the pain and bar tool calls.)
    turn_peak = max((agent.state.get("pain_history") or [])[history_start:], default=0)
    if not (bar_dispatched and turn_peak >= PAIN_THRESHOLD):
        return str(result), None

    # The hook resets pain once the bar is delivered — hold the PEAK on the
    # gauge this render so the crisis is visible before vitals stabilize.
    st.session_state.crisis_peak = {"pain": turn_peak, "level": pain_level(turn_peak)}
    return str(result), find_recommended_bar()


def render_memories() -> None:
    """Inspect the same Mem0 client the agent uses, without opening another DB."""
    with st.expander("🧠 Saved memories", expanded=False):
        store = get_harness_memory()
        if store.extraction:
            st.caption("Background extraction is enabled for this memory store.")
        else:
            st.caption(
                "Background extraction is off. The agent chooses facts to save "
                "with add_memory; Mem0 stores them and retrieves relevant facts later."
            )
        st.button("Refresh memories", key="refresh_memories")

        try:
            payload = store.client.mem0.get_all(filters=store.scope, top_k=100)
        except Exception as exc:
            st.error(f"Could not read saved memories: {exc}")
        else:
            memories = sorted(
                payload.get("results", []),
                key=lambda item: item.get("updated_at") or item.get("created_at") or "",
                reverse=True,
            )
            st.caption(
                f"Showing {len(memories)} saved memories (up to 100) "
                f"for {store.scope['user_id']}."
            )
            if memories:
                st.dataframe(
                    [
                        {
                            "Saved fact": item["memory"],
                            "Created": item.get("created_at"),
                            "Updated": item.get("updated_at"),
                        }
                        for item in memories
                    ],
                    hide_index=True,
                    width="stretch",
                )
            else:
                st.info(
                    'No saved facts yet. Try: "My lucky jersey is number 73. '
                    'Remember that for next time."'
                )
            if st.checkbox("Show raw records", key="show_raw_memories"):
                st.json(payload)

        # Show attempted writes separately from the records actually in Mem0.
        calls = {}
        results = {}
        for message in agent.messages:
            for block in message.get("content", []):
                call = block.get("toolUse")
                if call and call["name"] == "add_memory":
                    calls[call["toolUseId"]] = call["input"].get("entries", [])
                result = block.get("toolResult")
                if result:
                    results[result["toolUseId"]] = result

        st.markdown("**Agent save calls**")
        st.caption("From this chat's available tool history. Saved records are shown above.")
        if calls:
            st.dataframe(
                [
                    {
                        "Requested facts": (
                            "\n".join(str(entry) for entry in entries)
                            if isinstance(entries, list)
                            else str(entries)
                        ),
                        "Tool status": results.get(call_id, {}).get("status", "pending"),
                        "Result": json.dumps(results.get(call_id, {}).get("content", [])),
                    }
                    for call_id, entries in calls.items()
                ],
                hide_index=True,
                width="stretch",
            )
        else:
            st.caption("No add_memory calls in this chat yet.")


# ---- Header ----
st.markdown(
    '<div class="browns-header"><h1>🐶 Cleveland Browns Emotional Support Agent</h1>'
    '<p>Believing since 1999. This is our year. It is ALWAYS our year.</p></div>',
    unsafe_allow_html=True,
)
if "--harness" in sys.argv:
    render_memories()

# ---- Sidebar: pain gauge ----
PAIN_COLORS = ["#2ecc40", "#2ecc40", "#2ecc40", "#ffdc00", "#ffdc00",
               "#ff851b", "#ff851b", "#ff4136", "#ff4136", "#85144b", "#85144b"]

with st.sidebar:
    st.markdown("## 📊 Fan Vitals")
    # During a crisis turn, show the PEAK pain the interrupt reported — the
    # hook has already reset state, but the audience needs to see the skull.
    crisis = st.session_state.get("crisis_peak")
    if crisis:
        pain = crisis["pain"] or 0
        level = crisis["level"] or "💀 DEFCON DAWG POUND"
    else:
        pain = agent.state.get("pain_index") or 0
        level = agent.state.get("pain_level") or "🟢 Manageable"
    color = PAIN_COLORS[pain]

    st.markdown(
        f'<div class="pain-label">Pain Index: {pain}/10</div>'
        f'<div class="pain-bar-bg"><div class="pain-bar-fill" '
        f'style="width:{max(pain * 10, 4)}%;background-color:{color};"></div></div>'
        f'<div style="color:{color};font-weight:700;margin-top:6px;">{level}</div>',
        unsafe_allow_html=True,
    )
    if crisis:
        st.caption("🚑 Intervention delivered — vitals will stabilize next check-in.")

    history = agent.state.get("pain_history") or []
    if len(history) > 1:
        st.markdown("**Pain over time**")
        st.line_chart(history, height=120, color=BROWNS_ORANGE)

    reason = agent.state.get("pain_reason")
    if reason:
        st.caption(f"Last trigger: {reason}")

    if st.button("🔄 New season, new hope"):
        st.session_state.clear()
        st.rerun()

# ---- Chat ----
def render_map_message(bar: dict, key: str) -> None:
    """An in-chat emergency intervention: banner + map + bar card, rendered
    as a message from the agent."""
    with st.chat_message("assistant", avatar="🚨"):
        st.markdown(
            '<div class="emergency-banner"><div class="inner">'
            "<h3>🚨 EMERGENCY SUPPORT LOCATED 🚨</h3>"
            "<p>It sounds like you're starting to doubt the Browns. "
            "Find your nearest Browns Backers chapter immediately.</p>"
            "</div></div>",
            unsafe_allow_html=True,
        )
        st_folium(build_bar_map(highlight=bar), height=300, use_container_width=True,
                  returned_objects=[], key=key)
        st.markdown(
            f"**🍺 {bar['name']}** — {bar['address']}  \n"
            f"{bar['details']}"
        )


for idx, entry in enumerate(st.session_state.chat):
    role, payload = entry
    if role == "map":
        render_map_message(payload, key=f"map-{idx}")
    else:
        with st.chat_message(role, avatar="🐶" if role == "assistant" else "🏈"):
            st.markdown(payload)

if prompt := st.chat_input("Tell me about your pain. (It's about the Browns, isn't it.)"):
    st.session_state.crisis_peak = None  # new turn — gauge goes back to live state
    st.session_state.chat.append(("user", prompt))
    with st.chat_message("user", avatar="🏈"):
        st.markdown(prompt)

    # Rotate through the coping strategies, one per turn
    turn = sum(1 for role, _ in st.session_state.chat if role == "user")
    phrase = SPINNER_PHRASES[turn % len(SPINNER_PHRASES)]

    with st.spinner(phrase):
        reply, emergency_bar = run_agent(prompt)

    # The map lands in the chat BEFORE the agent's reply — the intervention
    # interrupted the loop, so it interrupts the conversation too.
    if emergency_bar:
        st.session_state.chat.append(("map", emergency_bar))
    st.session_state.chat.append(("assistant", reply))
    st.rerun()

st.markdown('<div class="browns-footer">Powered by Strands Agents SDK | Go Dawgs 🐶</div>',
            unsafe_allow_html=True)
