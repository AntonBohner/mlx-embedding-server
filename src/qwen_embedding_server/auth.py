from __future__ import annotations

from fastapi import Header, HTTPException

from qwen_embedding_server.config import Settings


def require_api_key(settings: Settings, authorization: str | None = Header(default=None)) -> None:
    if not settings.api_keys:
        return
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    if token not in settings.api_keys:
        raise HTTPException(status_code=401, detail="Invalid bearer token")
