import json
import os
import time

from openai import OpenAI

from . import tools

client = OpenAI(
    base_url=os.environ.get("OPENROUTER_BASE", "https://openrouter.ai/api/v1"),
    api_key=os.environ.get("OPENROUTER_API_KEY", ""),
)
MODEL = os.environ.get("MODEL", "deepseek/deepseek-chat")

SYSTEM = (
    "You are a data copilot for Josue Barros's portfolio. Use tools BEFORE answering: "
    "query_warehouse for quantitative questions about repositories, languages and revenue; "
    "search_docs for explanations about the projects. Tables available: "
    "fct_repo_snapshot(full_name,language,size_kb,stars,forks,pushed_at), "
    "agg_repos_by_language(language,repos,total_mb,stars), "
    "fct_revenue(month,country,orders,revenue_usd,aov_usd). "
    "Ground every claim in tool output, be concise, and if the tools cannot answer, say so."
)

TOOLS = [
    {"type": "function", "function": {
        "name": "query_warehouse",
        "description": "Run a read-only SELECT over the analytics warehouse (Postgres marts).",
        "parameters": {"type": "object", "properties": {"sql": {"type": "string", "description": "A SELECT/WITH SQL query."}}, "required": ["sql"]},
    }},
    {"type": "function", "function": {
        "name": "search_docs",
        "description": "Search short documentation about the portfolio projects.",
        "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
    }},
]


def run(messages, max_steps=4):
    t0 = time.time()
    trace = {"tools": [], "tokens": 0, "steps": 0}
    msgs = [{"role": "system", "content": SYSTEM}] + [
        {"role": m.get("role", "user"), "content": m.get("content", "")} for m in messages
    ][-8:]
    for _ in range(max_steps):
        trace["steps"] += 1
        resp = client.chat.completions.create(
            model=MODEL, messages=msgs, tools=TOOLS, tool_choice="auto", temperature=0, max_tokens=500,
        )
        if getattr(resp, "usage", None):
            trace["tokens"] += resp.usage.total_tokens or 0
        msg = resp.choices[0].message
        if msg.tool_calls:
            msgs.append({"role": "assistant", "content": msg.content or "", "tool_calls": [
                {"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in msg.tool_calls
            ]})
            for tc in msg.tool_calls:
                name = tc.function.name
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except Exception:  # noqa: BLE001
                    args = {}
                out = tools.query_warehouse(**args) if name == "query_warehouse" else tools.search_docs(**args)
                trace["tools"].append({"name": name, "args": args})
                msgs.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(out)[:4000]})
            continue
        answer = msg.content or ""
        trace["latency_ms"] = int((time.time() - t0) * 1000)
        trace["steps_used"] = trace["steps"]
        return answer, trace
    return "I couldn't finish within the step budget.", {
        "tools": trace["tools"], "tokens": trace["tokens"],
        "latency_ms": int((time.time() - t0) * 1000), "steps_used": trace["steps"],
    }
