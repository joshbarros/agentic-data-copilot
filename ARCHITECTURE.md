# Architecture

```mermaid
flowchart LR
    U[Browser chat] -->|POST /chat| API[FastAPI agent]
    API --> LLM[OpenRouter · deepseek]
    LLM -->|tool calls| API
    API -->|query_warehouse| PG[(Postgres marts<br/>fct_repo_snapshot, agg_*, fct_revenue)]
    API -->|search_docs| DOCS[(Project docs)]
    API --> TR[(Trace: tools·tokens·latency)]
    EVAL[evals.py golden set] --> API
```

## Agent loop
System prompt lists the warehouse tables. The model decides which tool to call
(`query_warehouse` for numbers, `search_docs` for explanations), we execute it, feed the result
back, and loop (max 4 steps) until a final grounded answer.

## Safety & quality
- `query_warehouse` allows **only SELECT/WITH**, single statement, auto `LIMIT 50` (read-only).
- **Per-IP rate limit** (20/min) to protect LLM cost.
- **Tracing**: every answer returns `tools`, `tokens`, `latency_ms`, `trace_id` (exposed at `/trace/{id}`).
- **Evals**: `app/evals.py` runs a golden set and asserts tool usage + grounded answers; fails CI < 70%.

## Deploy
FastAPI container behind Caddy at `agent.portfolio.josuebarros.com`; connects to the analytics
Postgres over the compose network; LLM via OpenRouter.
