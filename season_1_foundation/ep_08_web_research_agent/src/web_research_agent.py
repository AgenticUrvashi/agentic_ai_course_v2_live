from __future__ import annotations

from html.parser import HTMLParser
import ipaddress
import os
import re
import socket
from urllib.parse import urlparse
import httpx

from dotenv import  load_dotenv
from rich import print
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage
from langchain.chat_models import init_chat_model
from langgraph.graph import StateGraph, START, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition

load_dotenv()
MODEL = os.getenv("GROQ_MODEL", "groq:qwen/qwen3.8-27b")
TIMEOUT_S = 10
MAX_BYTES = 200_000
MAX_TEXT_CHARS = 3_000
ALLOWED_PORTS = {80, 443}
ALLOWED_SCHEMES = {'http', 'https'}


class _TextExtractor(HTMLParser):
    """Extract visible text from HTML while ignoring script/style/svg blocks."""

    _SKIP_TAGS = {"script", "style", "noscript", "svg"}

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.lower() in self._SKIP_TAGS:
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self._SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            stripped = data.strip()
            if stripped:
                self._parts.append(stripped)

    def get_text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self._parts)).strip()


def _html_to_text(raw: str) -> str:
    parser = _TextExtractor()
    parser.feed(raw)
    parser.close()
    return parser.get_text()

## SSRF risk (Server-Side Request Forgery)
def is_safe_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
    except Exception:
        return False
    # 2a — scheme + port allow-list
    if parsed.scheme not in ALLOWED_SCHEMES:
        return False
    host = parsed.hostname
    if not host:
        return False
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    if port not in ALLOWED_PORTS:
        return False
    # 2b — resolve the host and reject ANY private/loopback/reserved IP
    #      (this blocks localhost, 169.254.169.254 metadata, DNS tricks, etc.)
    try:
        infos = socket.getaddrinfo(host, port)
    except socket.gaierror:
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if (ip.is_private or ip.is_loopback or ip.is_link_local
                or ip.is_reserved or ip.is_multicast or ip.is_unspecified):
            return False
    return True


@tool
def search(query: str) -> str:
    """Search the web and return top results title, URL, content snippet, raw_content, answer, images"""
    if os.getenv("TAVILY_API_KEY"):
        from langchain_tavily import TavilySearch
        return str(TavilySearch(max_results=4).invoke(query))[:4_000]
    return ("[mock] 1) https://example.com/agents — 'AI agents overview' | "
            "set TAVILY_API_KEY in .env for real search.")

@tool
def read_url(url: str) -> str:
    """Fetch and return readable text from a public web page URL."""
    if not is_safe_url(url):
        return "Blocked: URL failed safety checks (only public http/https allowed)."
    try:
        # follow_redirects=False so a redirect can't jump to a private IP.
        with httpx.Client(
            timeout=TIMEOUT_S,
            follow_redirects=False,
            headers={"User-Agent": "Mozilla/5.0 (compatible; WebResearchAgent/1.0)"},
        ) as client:
            resp = client.get(url)
            resp.raise_for_status()
            raw = resp.text[:MAX_BYTES]
            content_type = resp.headers.get("content-type", "").lower()
            text = _html_to_text(raw) if "html" in content_type or "<html" in raw[:500].lower() else raw
            return text[:MAX_TEXT_CHARS]
    except Exception as exc:
        return f"Could not read URL ({type(exc).__name__})."

tools = [search, read_url]
llm_with_tools = init_chat_model(MODEL).bind_tools(tools)
SYSTEM = SystemMessage(content=(
    "You are a web research agent.\n"
    "- If the user provides a URL, call read_url on it directly (do not search first).\n"
    "- Otherwise, call search first. If the search snippets already answer the question, "
    "answer directly; only call read_url if you need deeper details (at most 1–2 pages).\n"
    "- If read_url fails or is blocked, do not keep retrying—report what could not be read.\n"
    "- ALWAYS list the source URLs you used as citations."
))

def agent_node(state: MessagesState) -> dict:
    messages = [SYSTEM, *state["messages"]]
    for attempt in range(3):
        try:
            return {"messages": [llm_with_tools.invoke(messages)]}
        except Exception as exc:
            if "tool_use_failed" in str(exc) and attempt < 2:
                continue
            raise

def build():
    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(tools))

    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")

    return graph.compile()

def main() -> None:
    web_search_agent = build()
    question = "Current price of gold in India?"
    print(f"[bold cyan]USER:[/bold cyan] {question}\n")
    result = web_search_agent.invoke({"messages": [{"role": "user", "content": question}]})
    print(f"[bold magenta]ANSWER:[/bold magenta]\n{result['messages'][-1].content}")

if __name__=="__main__":
    main()