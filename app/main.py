import os
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from . import agent

app = FastAPI(title="Agentic Data Copilot")
TRACES: dict = {}
HITS: dict = {}
LIMIT = 20
WINDOW = 60


class ChatIn(BaseModel):
    messages: list[dict]


@app.post("/chat")
async def chat(body: ChatIn, request: Request):
    ip = request.client.host if request.client else "anon"
    now = time.time()
    bucket = [t for t in HITS.get(ip, []) if now - t < WINDOW]
    if len(bucket) >= LIMIT:
        return JSONResponse({"error": "rate limit"}, status_code=429)
    bucket.append(now)
    HITS[ip] = bucket
    answer, trace = agent.run(body.messages)
    tid = uuid.uuid4().hex[:12]
    TRACES[tid] = trace
    return {"answer": answer, "trace_id": tid, "trace": trace}


@app.get("/trace/{tid}")
def trace(tid: str):
    return TRACES.get(tid, {"error": "not found"})


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/")
def index():
    return FileResponse(os.path.join(os.path.dirname(__file__), "..", "static", "index.html"))
