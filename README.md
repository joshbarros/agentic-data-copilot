# agentic-data-copilot

A **tool-using LLM agent** over a real warehouse and project docs — the market's #1 theme
(*agents + evals + LLM/RAG*). FastAPI + OpenRouter function-calling, with **evals** and **tracing**.

## What it proves
- **Agentic loop** with tool calling: `query_warehouse` (read-only SQL) + `search_docs` (retrieval)
- **Grounded answers** from live data (Postgres marts) — not hallucinated
- **Evals**: golden set asserting tool usage + answer grounding (`app/evals.py`)
- **Tracing**: tokens, latency, tool calls returned per answer (`/trace/{id}`)
- **Safety**: SELECT-only SQL guard + per-IP rate limit

## Tools
| Tool | What |
| --- | --- |
| `query_warehouse(sql)` | read-only SELECT/WITH over `fct_repo_snapshot`, `agg_repos_by_language`, `fct_revenue` (auto `LIMIT 50`) |
| `search_docs(query)` | keyword retrieval over short docs for the multi-cloud projects |

## Run
```bash
export OPENROUTER_API_KEY=...
export DB_HOST=localhost DB_NAME=analytics DB_USER=analytics DB_PASSWORD=analytics
pip install -r requirements.txt
uvicorn app.main:app --port 8000
curl -s localhost:8000/chat -H 'content-type: application/json' \
  -d '{"messages":[{"role":"user","content":"How many repositories are in the warehouse?"}]}'
python -m app.evals
```

## Architecture
See [`ARCHITECTURE.md`](ARCHITECTURE.md).
