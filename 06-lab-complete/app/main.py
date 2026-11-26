"""Production AI agent with auth, Redis controls, health checks and JSON logs."""
import json
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.auth import verify_api_key
from app.config import settings
from app.cost_guard import check_budget, record_cost
from app.rate_limiter import check_rate_limit
from app.redis_client import r, redis_healthy
from utils.mock_llm import ask as llm_ask


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {"ts": datetime.now(timezone.utc).isoformat(), "lvl": record.levelname}
        if isinstance(record.msg, dict):
            payload.update(record.msg)
        else:
            payload["event"] = record.getMessage()
        return json.dumps(payload, ensure_ascii=False)


logger = logging.getLogger("production_agent")
logger.handlers.clear()
stream = logging.StreamHandler()
stream.setFormatter(JsonFormatter())
logger.addHandler(stream)
logger.setLevel(logging.INFO)
logger.propagate = False


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("startup")
    yield
    r.close()
    logger.info("shutdown_complete")


app = FastAPI(title="Production AI Agent", lifespan=lifespan)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    user_id: str | None = None


@app.get("/health")
def health():
    # Liveness is independent of Redis so a Redis outage won't restart the app.
    return {"status": "ok", "environment": settings.environment}


@app.get("/ready")
def ready():
    if not redis_healthy():
        raise HTTPException(status_code=503, detail="Redis unavailable")
    return {"ready": True}


@app.post("/ask")
def ask(body: AskRequest, api_key: str = Depends(verify_api_key)):
    check_rate_limit(api_key)
    check_budget()
    answer = llm_ask(body.question)
    # The lab mock exposes text only; estimate token counts for the budget exercise.
    input_tokens = max(1, len(body.question) // 4)
    output_tokens = max(1, len(answer) // 4)
    cost = record_cost(input_tokens, output_tokens)
    logger.info({"event": "request", "path": "/ask", "status": 200,
                 "input_tokens": input_tokens, "output_tokens": output_tokens,
                 "cost_usd": round(cost, 10)})
    return {"question": body.question, "answer": answer}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.port,
                timeout_graceful_shutdown=10)
