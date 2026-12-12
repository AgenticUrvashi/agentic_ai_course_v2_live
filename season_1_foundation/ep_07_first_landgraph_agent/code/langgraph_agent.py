from __future__ import annotations

import os
from dotenv import load_dotenv
from rich import print
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage
from langchain.chat_models import init_chat_model
from langgraph.graph import StateGraph, START,MessagesState
from langgraph.prebuilt import ToolNode,tools_condition
from langchain.agents import create_agent

load_dotenv()
MODEL = os.getenv("GROQ_MODEL", "groq:qwen/qwen3.8-27b")

@tool
def search(query:str)->str:
    """Look up a fact (mocked for the demo)."""
    facts = {
        "population of japan": "Japan's population is about 124 million.",
        "population of india": "India's population is about 1.43 billion.",
    }
    for k,v in facts.items():
        if k in query.lower():
            return v
    return "No result found (mocked search)."

@tool
def calculator(expression:str) -> str:
    """Evaluate basic arithmetic, e.g.'124456675/2'."""
    allowed = set("0123456789+-*/(). e")
    if not set(expression) <= allowed:
        return "Error: only basic arithmetic allowed."
    try:
        return str(eval(expression)) #safe: restricted charset ## eval(2+5*2)
    except Exception:
        return "Error: invalid expression."

tools = [search, calculator]
llm_with_tools = init_chat_model(MODEL).bind_tools(tools)
SYSTEM = SystemMessage(content="You are a helpful reasrch agent. Use tools when needed, then answer clear.")


def agent_node(state:MessagesState)->dict:
    response = llm_with_tools.invoke([SYSTEM, *state["messages"]])
    return {"messages" : [response]}

def build_agent():

    graph = StateGraph(MessagesState)

    graph.add_node('agent', agent_node)
    graph.add_node('tools', ToolNode(tools))

    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
     
    return graph.compile()

def build_agent_prebilt():
    return create_agent(MODEL,tools=tools)

def main():
    # app = build_agent()
    app = build_agent_prebilt()

    question = "what is the population of japan divided by 2?"

    print(f"[bold cyan]USER:[/bold cyan] {question}\n")

    # app.invoke()
    for chunk in app.stream({"messages": [{"role": "user", "content": question}]},
                            stream_mode="values"):
        msg = chunk["messages"][-1]
        if msg.__class__.__name__=="HumanMessage":
            continue
        if getattr(msg, "tool_calls", None):
            for tc in msg.tool_calls:
                print(f"[yellow]tool:[/yellow] {tc['name']}({tc['args']})")
        elif msg.__class__.__name__=="ToolMessage":
            print(f"[green]result:[/green] {msg.content}")
        elif msg.content:
            print(f"[bold magenta]AI:[/bold magenta] {msg.content}")

if __name__=="__main__":

    main()
    # app = build_agent()
    # png_bytes = app.get_graph().draw_mermaid_png()
    # with open("agent_graph.png","wb") as f:
    #     f.write(png_bytes)

    # create_agent(MODEL, tools=tools)