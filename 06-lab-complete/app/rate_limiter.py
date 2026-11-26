"""Atomic Redis backed sliding window rate limiter."""
import hashlib
import time
import uuid

from fastapi import HTTPException

from app.config import settings
from app.redis_client import r


_CHECK_LIMIT = r.register_script("""
local key = KEYS[1]
local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
redis.call('ZREMRANGEBYSCORE', key, '-inf', now - window)
local count = redis.call('ZCARD', key)
if count >= limit then
  local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
  local retry = math.max(1, math.ceil(tonumber(oldest[2]) + window - now))
  return {0, retry}
end
redis.call('ZADD', key, now, ARGV[4])
redis.call('EXPIRE', key, window + 5)
return {1, 0}
""")


def check_rate_limit(key: str) -> None:
    now = time.time()
    hashed_key = hashlib.sha256(key.encode()).hexdigest()
    allowed, retry_after = _CHECK_LIMIT(
        keys=[f"rate:{hashed_key}"],
        args=[now, 60, settings.rate_limit_per_minute,
              f"{now:.6f}:{uuid.uuid4().hex}"],
    )
    if not allowed:
        raise HTTPException(status_code=429, detail="Rate limit exceeded",
                            headers={"Retry-After": str(retry_after)})
