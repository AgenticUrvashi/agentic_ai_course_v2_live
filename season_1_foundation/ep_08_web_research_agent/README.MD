# Ep 08 — Web Research AI Agent (Student Notes · PROJECT #1)

**Level:** Applied · **Study time:** 90 min · **Output:** your first GitHub portfolio project
**Goal:** Build an agent that **searches the web, reads pages, and answers with sources** — and do it **safely** (real outbound requests need real security).

---

## 1. What we're building
Ask anything → the agent:
1. **searches** the web (Tavily),
2. **reads** the most relevant page(s),
3. **answers with citations** (links it used).

This is the Season 1 capstone and **Project #1** for your portfolio.

---

## 2. New concepts

### 2.1 Real search tool
**What is Tavily?** A **search API made for AI agents** — your code sends a query and gets back clean, ready-to-use search results (instead of scraping Google yourself). It's the agent's "Google."

**How to get the key (free):**
1. Go to **tavily.com** and sign up (free tier is plenty for this project).
2. Open your **dashboard** → copy your **API key** (starts with `tvly-`).
3. Add it to `.env` as `TAVILY_API_KEY=tvly-...` (same secret-handling rules as Ep 02 — it stays in `.env`, never in code or GitHub).

If you skip this, the code **falls back to a mock** so it still runs — but with no real web results.

### 2.2 Reading a web page — **and the security that matters**
The agent fetches URLs that come from search results. **Fetching attacker-influenced URLs is a classic SSRF risk** (Server-Side Request Forgery): a malicious URL could point at internal services (`http://localhost`, cloud metadata at `169.254.169.254`, private IPs) and leak secrets.

**So our `read_url` tool enforces (per our security rules):**
- only `http`/`https` schemes,
- only ports 80/443,
- **resolve the hostname and reject private / loopback / link-local / reserved IPs**,
- a timeout and a size limit.

> This is exactly the kind of detail that separates a toy demo from job-grade work — and interviewers love it.

### 2.3 Sourced answers
We keep the URLs the agent actually used and show them as citations — trust + a real product feature.

---

## 3. Build
`code/final/research_agent.py`:
- `search` (Tavily or mock) + `read_url` (SSRF-guarded) tools,
- LangGraph agent (Ep 07 pattern),
- answer + sources printed.

Run:
```bash
cd code/final
uv pip install -r ../../requirements.txt   # adds langchain-tavily, httpx
python research_agent.py
```

**Expected output** (verified 30 Aug 2026 · `gpt-6-luna`, no Tavily key — abridged; wording varies):
```text
USER: What is the Model Context Protocol (MCP) and why is it useful? Cite sources.

ANSWER:
I'm not finding credible sources ... The web search results available in my session
appear to be mock placeholders ... Could you share a link to where you saw MCP
mentioned ...
```
Without a `TAVILY_API_KEY` the search is **mocked**, so the agent honestly says it has no sources (good — no hallucinated citations). **Set `TAVILY_API_KEY` in `.env`** to see it do real web research and cite live pages — re-run it yourself with the key before recording.

### Code walkthrough (step by step)
| Step | What it does | Why it matters |
|---|---|---|
| **STEP 1** | config + limits (ports, timeout, size) | Safe defaults |
| **STEP 2** | `is_safe_url()` — the SSRF guard | The job-grade security detail |
| **STEP 2a** | scheme + port allow-list | Only public http/https on 80/443 |
| **STEP 2b** | resolve host, reject private IPs | Blocks localhost / metadata / DNS tricks |
| **STEP 3** | `search` tool | Tavily or mock |
| **STEP 4** | `read_url` — validate *before* fetching | Never fetch an unsafe URL |
| **STEP 5** | build the Ep 07 agent loop | Reuse what you know |
| **STEP 6** | run + cite sources | The deliverable |

---

## 4. Ship it (portfolio step)
1. Put this in its own repo `web-research-agent`. *(Need the Git commands? They're in Ep 02 §3 Step 5: `git init` → `git add .` → `git commit` → create a repo on github.com → `git push`.)*
2. Write a README: what it does, a demo GIF, the architecture (graph diagram), and **call out the SSRF protection** (shows maturity).
3. Push to GitHub. This is Project #1 of 6 — the first thing recruiters will see.

> **Resume line:** "Built a LangGraph web-research agent with cited answers and SSRF-safe URL fetching."

---

## 5. What you learned
- A complete, useful agent: search → read → cite.
- **SSRF-safe outbound requests** (scheme/port/IP validation, timeouts).
- How to package a project for your portfolio.

## 6. Self-check
1. What is SSRF and why is fetching search-result URLs risky?
2. Name 3 checks `read_url` performs before fetching.
3. Why do citations matter for a research agent?

## 7. Homework
`exercises.md` — add multi-page reading, test the SSRF guard with a localhost URL, and write the repo README.

---

**Season 1 done!** You can build a real, useful, *safe* agent. **Next season (LangGraph Deep Dive)** makes it bulletproof and production-grade — the hireable core. *"It works — until a hard task breaks it. Let's fix that for good."*

---

## References & Verify (official docs · verified June 2026)
Master list: [`../../REFERENCES.md`](../../REFERENCES.md). Open them and verify it yourself.
- **Agents (`create_agent`) / tools:** https://docs.langchain.com/oss/python/langchain/agents
- **Tool integrations:** https://docs.langchain.com/oss/python/integrations/tools
- **Tavily search:** https://docs.tavily.com/
- **SSRF (the security we add to `read_url`) — OWASP:** https://owasp.org/www-community/attacks/Server_Side_Request_Forgery
- **Python `ipaddress` (private/loopback checks):** https://docs.python.org/3/library/ipaddress.html

> Tested with: `langgraph` 1.2.11, `langchain` 1.3.18, `httpx`, `langchain-tavily` 0.2.18 (run end-to-end 30 Aug 2026 on `gpt-6-luna`, mock-search path; re-run once with a real `TAVILY_API_KEY` before recording).