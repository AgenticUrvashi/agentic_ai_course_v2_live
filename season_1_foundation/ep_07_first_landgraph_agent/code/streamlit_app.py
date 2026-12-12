from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st
from dotenv import find_dotenv, load_dotenv

def __load_env()->None:
    found = find_dotenv(usecwd=True)
    if found:
        load_dotenv(found)
        return
    for parent in Path(__file__).resolve().parents:
        if (parent / ".env").is_file():
            load_dotenv(parent / ".env")
            return
__load_env()

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import langgraph_agent

@st.cache_resource
def get_agent(mode: str):
    if mode == "Prebuilt (create_agent)":
        return langgraph_agent.build_agent_prebilt()
    return langgraph_agent.build_agent()

def main() -> None:
    st.set_page_config(page_title="AI Doctor", page_icon="🤖")
    st.title("🤖 AI Doctor")
    st.caption(f"Model: `{langgraph_agent.MODEL}` . Graph: `START → agemt → tools → agent → END`")

    with st.sidebar:
        mode = st.radio(
            "Agent builder",
            ["Manual StateGraph (build_agent)", "Prebuild (create_agent)"],
        )
        st.markdown("**Available tools**")
        for t in langgraph_agent.tools:
            st.markdown(f"- `{t.name}`: {t.description}")
        if st.button("Clear chat"):
            st.session_state.messages = []
            st.rerun()

    agent = get_agent(mode)

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            if msg.get("steps"):
                with st.expander("Tool steps"):
                    for step in msg["steps"]:
                        st.markdown(step)

            st.markdown(msg["content"])
    if prompt := st.chat_input("Ask something (e.g. What is the population of Japan divided by 2?)"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        history = [
            {"role": m["role"], "content": m["content"]}
            for m in st.session_state.messages
        ]

        steps: list[str] = []
        answer = ""
        seen = len(history)

        with st.chat_message("assistant"):
            with st.status("Running agent...", expanded=True) as status:
                for chunk in agent.stream({"messages": history}, stream_mode="values"):
                    for msg in chunk["messages"][seen:]:
                        seen += 1
                        if msg.__class__.__name__=="HumanMessage":
                            continue
                        if getattr(msg, "tool_calls", None):
                            for tc in msg.tool_calls:
                                line = f"**tool:** `{tc['name']}({tc['args']})`"
                                steps.append(line)
                                st.markdown(line)
                        
                        elif msg.__class__.__name__ == "ToolMessage":
                            line = f"**result:** `{msg.content}`"
                            steps.append(line)
                            st.markdown(line)
                        elif msg.content:
                            answer = str(msg.content)
                status.update(label="Done", state="complete", expanded=False)

            st.markdown(answer)

        st.session_state.messages.append(
            {"role":"assistant", "content": answer, "steps":steps}
        )

if __name__ == "__main__":
    main()