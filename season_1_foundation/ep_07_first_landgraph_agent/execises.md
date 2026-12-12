# Ep 07 — Exercises

1. Add a third tool (e.g. `currency_convert`). Ask a question that chains all three.
2. Add/extend the system prompt to make the agent always cite which tool it used.
3. Visualize the graph: `print(app.get_graph().draw_mermaid())` and paste into a mermaid viewer.
4. Compare line counts: your Ep 05 raw agent vs this LangGraph version. Note what LangGraph removed.
5. Refactor to use the prebuilt `create_agent` (from `langchain.agents`) and confirm same behavior. Note pros/cons of manual graph vs prebuilt.
6. **Interview:** "Explain the agent/tools loop in LangGraph." — describe nodes, `tools_condition`, and the loopback edge.

## Solution hints
- `tools_condition` routes to `"tools"` when the last AI message has tool calls, else `END`.
- Manual graph = full control/teaching; `create_agent` = speed.