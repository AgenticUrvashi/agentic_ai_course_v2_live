"""
Ep 08 — Simple Streamlit UI for `web_research_agent.py`.

Streamlit lets you build a chat UI in pure Python (no HTML/JS needed).

Install (once, if not already installed):
    uv pip install streamlit

Run:
    streamlit run web_research_agent_streamlit_ui.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import streamlit as st
from dotenv import find_dotenv, load_dotenv

# Load course-material/.env whether launched from repo root or this folder.
def _load_env() -> None:
    found = find_dotenv(usecwd=True)
    if found:
        load_dotenv(found)
        return
    for parent in Path(__file__).resolve().parents:
        if (parent / ".env").is_file():
            load_dotenv(parent / ".env")
            return

_load_env()

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import web_research_agent  # noqa: E402


# STEP 1 — Build & cache the agent so Streamlit doesn't recompile on every click.
@st.cache_resource
def get_agent():
    return web_research_agent.build()


def _preview(text: object, limit: int = 300) -> str:
    """Keep long search/HTML tool outputs compact and safe inside Markdown."""
    cleaned = " ".join(str(text).split())
    if len(cleaned) > limit:
        cleaned = cleaned[:limit] + "…"
    return cleaned.replace("`", "'")

def main() -> None:
    st.set_page_config(page_title="Web Research Agent", page_icon="🔍")
    st.title("🔍 Web Research Agent")
    st.caption(
        f"Model: `{web_research_agent.MODEL}` · "
        "Graph: `START → agent → tools → agent → END` · Search → Read (SSRF-safe) → Cite"
    )

    # STEP 2 — Sidebar status & controls matching Ep 08 concepts.
    with st.sidebar:
        st.markdown("**Search backend**")
        if os.getenv("TAVILY_API_KEY"):
            st.success("Tavily live search enabled (`TAVILY_API_KEY` found).")
        else:
            st.info("Mock search mode (set `TAVILY_API_KEY` in `.env` for live web search).")

        st.markdown("**SSRF guard (`read_url`)**")
        schemes = ", ".join(sorted(web_research_agent.ALLOWED_SCHEMES))
        ports = ", ".join(str(p) for p in sorted(web_research_agent.ALLOWED_PORTS))
        st.markdown(
            f"- Schemes: `{schemes}` · Ports: `{ports}`\n"
            "- Blocks private, loopback, link-local & reserved IPs\n"
            f"- Redirects disabled · Max `{web_research_agent.MAX_BYTES:,}` bytes · `{web_research_agent.TIMEOUT_S}s` timeout"
        )

        st.markdown("**Available tools**")
        for t in web_research_agent.tools:
            st.markdown(f"- `{t.name}`: {t.description}")

        if st.button("Clear chat"):
            st.session_state.messages = []
            st.rerun()

    agent = get_agent()

    # STEP 3 — Keep chat history in session_state across reruns.
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # STEP 4 — Show previous messages (and any tool steps they used).
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            if msg.get("steps"):
                with st.expander("Tool steps"):
                    for step in msg["steps"]:
                        st.markdown(step)
            st.markdown(msg["content"])

    # STEP 5 — Chat input box at the bottom.
    if prompt := st.chat_input(
        "Ask a research question (e.g. What is the Model Context Protocol (MCP) and why is it useful?)"
    ):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Build message history for LangGraph from previous turns.
        history = [
            {"role": m["role"], "content": m["content"]}
            for m in st.session_state.messages
        ]

        # STEP 6 — Stream with stream_mode="values" (same pattern as Ep 07).
        steps: list[str] = []
        answer = ""
        seen = len(history)  # skip the echoed input messages

        with st.chat_message("assistant"):
            status = st.status("Researching...", expanded=True)
            try:
                with status:
                    for chunk in agent.stream({"messages": history}, stream_mode="values"):
                        for msg in chunk["messages"][seen:]:
                            seen += 1
                            if msg.__class__.__name__ == "HumanMessage":
                                continue
                            if getattr(msg, "tool_calls", None):
                                for tc in msg.tool_calls:
                                    line = f"**tool:** `{tc['name']}({tc['args']})`"
                                    steps.append(line)
                                    st.markdown(line)
                            elif msg.__class__.__name__ == "ToolMessage":
                                tool_name = getattr(msg, "name", None) or "tool"
                                line = f"**result ({tool_name}):** `{_preview(msg.content)}`"
                                steps.append(line)
                                st.markdown(line)
                            elif msg.content:
                                answer = str(msg.content)
                    status.update(label="Done", state="complete", expanded=False)

                st.markdown(answer)
                st.session_state.messages.append(
                    {"role": "assistant", "content": answer, "steps": steps}
                )
            except Exception as exc:
                status.update(label="Error", state="error", expanded=True)
                st.error(f"Error while running agent: {exc}")


if __name__ == "__main__":
    main()