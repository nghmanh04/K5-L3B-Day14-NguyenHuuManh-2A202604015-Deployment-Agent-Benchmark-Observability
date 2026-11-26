"""Daily LLM budget guard stored atomically in Redis."""
from datetime import datetime, timezone

from fastapi import HTTPException

from app.config import settings
from app.redis_client import r

PRICE_INPUT_PER_1K = 0.00015
PRICE_OUTPUT_PER_1K = 0.0006


def _budget_key() -> str:
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return f"llm_cost:daily:{day}"


def check_budget() -> None:
    spent = float(r.get(_budget_key()) or 0)
    if spent >= settings.daily_budget_usd:
        raise HTTPException(status_code=402, detail="Daily LLM budget exceeded")


def record_cost(input_tokens: int, output_tokens: int) -> float:
    cost = (input_tokens * PRICE_INPUT_PER_1K +
            output_tokens * PRICE_OUTPUT_PER_1K) / 1000
    script = r.register_script("""
    local total = tonumber(redis.call('GET', KEYS[1]) or '0') + tonumber(ARGV[1])
    if total > tonumber(ARGV[2]) then return 0 end
    redis.call('SET', KEYS[1], string.format('%.12f', total), 'EX', 172800)
    return 1
    """)
    if not script(keys=[_budget_key()], args=[cost, settings.daily_budget_usd]):
        raise HTTPException(status_code=402, detail="Daily LLM budget exceeded")
    return cost
