# Ep 07 — First LangGraph Agent (Student Notes)

**Level:** Core (this is the #1 framework in job posts) · **Study time:** 75–90 min
**Goal:** Rebuild Ep 05's agent in LangGraph — same behavior, far cleaner and stronger. This is the construction pattern you'll use the rest of the course.

---

## 1. From raw loop → graph
In Ep 05 you wrote the loop by hand. LangGraph expresses the *same* loop as a graph:

```
START → [agent] → (tool calls?) → [tools] → back to [agent]
                  └── (no tool calls) → END
```
- **[agent] node**: calls the LLM (with tools bound).
- **[tools] node**: runs whatever tools the agent requested (`ToolNode` does this for you).
- **conditional edge**: "if the agent asked for tools, go to tools; else finish" (`tools_condition`).
- **edge tools → agent**: feed results back — that's the loop.

LangGraph handles the loop, the message passing, and (later) persistence, timeouts, streaming.

---

## 2. Key building blocks
| Piece | Role |
|---|---|
| `MessagesState` | Built-in state holding a `messages` list with the right **reducer** (auto-appends) — more in Ep 09 |
| `StateGraph(State)` | The graph builder |
| `add_node` | Add a step |
| `add_edge` / `add_conditional_edges` | Wire fixed / decision-based flow |
| `ToolNode(tools)` | Prebuilt node that executes tool calls |
| `tools_condition` | Prebuilt router: tools vs END |
| `.compile()` then `.invoke()/.stream()` | Run it |

> **Reducer preview:** why does appending to `messages` "just work"? Because `MessagesState` uses the `add_messages` reducer. Reducers are *the* concept behind 90% of LangGraph bugs — full episode next (Ep 09).

---

## 3. Build: the agent graph
`code/final/langgraph_agent.py` rebuilds the Ep 05 agent:
- same `search` + `calculator` tools,
- `agent` node + `ToolNode`,
- conditional routing with `tools_condition`,
- streamed step-by-step output.

Run:
```bash
cd code/final
python langgraph_agent.py
```

**Expected output** (verified 30 Aug 2026 · `gpt-6-luna` — wording varies):
```text
USER: What is the population of Japan divided by 2?

tool: search({'query': 'Population of Japan 2024'})
result: Japan's population is about 124 million.
AI: Approximately 62 million people (124 million ÷ 2 = 62,000,000).
```
The search tool is mocked (a small built-in fact dictionary) — the point is to see the **tool call inside a graph**.
Compare with Ep 05: no manual loop, no manual message bookkeeping, ready for persistence/streaming/HITL later.

### Code walkthrough (step by step)
| Step | What it does | Why it matters |
|---|---|---|
| **STEP 1** | define tools | Same hands as Ep 05 |
| **STEP 2** | `bind_tools()` | Model knows the tools |
| **STEP 3** | `agent_node` | Calls LLM; reply auto-appends (reducer) |
| **STEP 4** | `StateGraph(MessagesState)` + `ToolNode` | Graph + prebuilt tool runner |
| **STEP 5** | `add_conditional_edges(..., tools_condition)` + loop edge | The agent/tools loop |
| **STEP 6** | `.compile()` | Runnable agent |
| **STEP 7** | `.stream(stream_mode="values")` | See each step of the loop |
| **STEP 8** | `create_agent(MODEL, tools=tools)` | The 1-line shortcut for everything above |

---

## 3b. The shortcut: `create_agent()`
Now that you've wired the loop by hand, here's the payoff: that exact `agent → tools → agent → END` graph is so common that LangChain ships it prebuilt.

```python
from langchain.agents import create_agent
agent = create_agent(MODEL, tools=tools)   # same graph as build_agent(), one line
```

It builds the **same** `StateGraph` you just built — `create_agent()` is the prebuilt version of the thing you now understand, not a different concept.

**When to use which:**
| Use… | When… | Where in this course |
|---|---|---|
| Manual `StateGraph` | you need control over state, routing, memory, steps | all of Season 2 |
| `create_agent()` | the agent isn't the part you're customizing | Seasons 4–6 (MCP, eval, deploy) |

> `create_agent` is the **v1 API**. The older `create_react_agent` is **deprecated** — don't use it.

---

## 4. What you learned
- The canonical LangGraph agent: `agent` node + `ToolNode` + `tools_condition` loop.
- `MessagesState`, `add_node`, conditional edges, compile/invoke.
- Why this scales where raw code didn't.
- That `create_agent()` is the 1-line prebuilt of this same graph — and when to reach for it vs build by hand.

## 5. Self-check
1. Which node runs tools, and which decides whether to use them?
2. What does `tools_condition` return, and where does each path go?
3. Why does appending to `messages` work automatically?

## 6. Homework
`exercises.md` — add a tool, add a system prompt, and visualize the graph.

---

**Next (Ep 08):** Let's make it genuinely useful — a **web research agent** that searches, reads, and answers **with sources**. That's your **Project #1** for GitHub.

---

## References & Verify (official docs · verified June 2026)
Master list: [`../../REFERENCES.md`](../../REFERENCES.md). Open them and verify it yourself.
- **Workflows & agents (`StateGraph`, `ToolNode`, `tools_condition`):** https://docs.langchain.com/oss/python/langgraph/workflows-agents
- **Graph API (nodes, edges, `MessagesState`):** https://docs.langchain.com/oss/python/langgraph/graph-api

> Tested with: `langgraph` 1.2.11, `langchain` 1.3.18 (run end-to-end 30 Aug 2026 on `gpt-6-luna`). Core graph APIs are unchanged in v1.