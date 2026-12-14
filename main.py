import os
import time
import asyncio
from collections import defaultdict, deque

import httpx
from fastapi import FastAPI, Header, HTTPException, Request, Depends
from pydantic import BaseModel, Field

app = FastAPI(title="AI10 Production-Ready AI Service")

API_KEY = os.getenv("AI_SERVICE_API_KEY", "local-dev-key")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
PRIMARY_MODEL = os.getenv("GROQ_PRIMARY_MODEL", "openai/gpt-oss-120b")
FALLBACK_MODEL = os.getenv("GROQ_FALLBACK_MODEL", "openai/gpt-oss-20b")

REQUEST_TIMEOUT = 8
RATE_LIMIT = 5
RATE_WINDOW = 60

request_history = defaultdict(deque)
metrics = {"success": 0, "fallback": 0, "degraded": 0, "failed": 0}


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)


class AskResponse(BaseModel):
    answer: str
    status: str
    model: str


async def authenticate(x_api_key: str = Header(default="")):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return True


def check_rate_limit(client_ip: str):
    now = time.monotonic()
    history = request_history[client_ip]

    while history and now - history[0] > RATE_WINDOW:
        history.popleft()

    if len(history) >= RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Try again later.")

    history.append(now)


async def call_model(question: str, model: str) -> str:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is not configured")

    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        response = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
            json={
                "model": model,
                "messages": [{"role": "user", "content": question}],
                "temperature": 0.2
            }
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "AI10 Production AI Service"}


@app.get("/metrics")
async def get_metrics():
    return metrics


@app.post("/ask", response_model=AskResponse)
async def ask(
    request: AskRequest,
    http_request: Request,
    authenticated: bool = Depends(authenticate)
):
    check_rate_limit(http_request.client.host)

    try:
        answer = await asyncio.wait_for(
            call_model(request.question, PRIMARY_MODEL),
            timeout=REQUEST_TIMEOUT
        )
        metrics["success"] += 1
        return AskResponse(answer=answer, status="success", model=PRIMARY_MODEL)

    except Exception as primary_error:
        print(f"Primary model failed: {primary_error}")

    try:
        answer = await asyncio.wait_for(
            call_model(request.question, FALLBACK_MODEL),
            timeout=REQUEST_TIMEOUT
        )
        metrics["fallback"] += 1
        return AskResponse(answer=answer, status="fallback", model=FALLBACK_MODEL)

    except Exception as fallback_error:
        print(f"Fallback model failed: {fallback_error}")
        metrics["degraded"] += 1
        return AskResponse(
            answer="The AI service is temporarily unavailable. Please try again later.",
            status="degraded",
            model="none"
        )
