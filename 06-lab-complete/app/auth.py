"""Constant time API key verification for protected routes."""
import hmac

from fastapi import Header, HTTPException

from app.config import settings


def verify_api_key(api_key: str | None = Header(default=None, alias="X-API-Key")) -> str:
    if not settings.agent_api_key or not api_key or not hmac.compare_digest(
        api_key, settings.agent_api_key
    ):
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key",
                            headers={"WWW-Authenticate": "ApiKey"})
    return api_key
