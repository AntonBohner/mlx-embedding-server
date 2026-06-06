from __future__ import annotations

import asyncio
import base64
import struct
import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException

from qwen_embedding_server.auth import require_api_key
from qwen_embedding_server.config import Settings
from qwen_embedding_server.model import EmbeddingModel
from qwen_embedding_server.schemas import EmbeddingsRequest

settings = Settings.from_env()
model = EmbeddingModel(model_path=settings.model_path, max_length=settings.max_length)


async def auth_dependency(authorization: str | None = Header(default=None)) -> None:
    require_api_key(settings, authorization)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    stop_event = asyncio.Event()
    task = asyncio.create_task(_idle_unload_loop(stop_event))
    try:
        yield
    finally:
        stop_event.set()
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        model.unload()


app = FastAPI(title="MLX Embedding Server", version="0.1.0", lifespan=lifespan)


async def _idle_unload_loop(stop_event: asyncio.Event) -> None:
    while not stop_event.is_set():
        await asyncio.sleep(30)
        await asyncio.to_thread(model.unload_if_idle, settings.idle_unload_seconds)


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "model_id": settings.model_id,
        "model_path": str(settings.model_path),
        "model_path_exists": settings.model_path.exists(),
        "loaded": model.loaded,
        "native_dimensions": model.native_dimensions,
        "max_length": settings.max_length,
        "batch_size": settings.batch_size,
        "idle_unload_seconds": settings.idle_unload_seconds,
    }


@app.get("/v1/models", dependencies=[Depends(auth_dependency)])
async def list_models() -> dict[str, Any]:
    now = int(time.time())
    return {
        "object": "list",
        "data": [
            {
                "id": settings.model_id,
                "object": "model",
                "created": now,
                "owned_by": "local-mlx",
            }
        ],
    }


@app.post("/v1/embeddings", dependencies=[Depends(auth_dependency)])
async def embeddings(payload: EmbeddingsRequest) -> dict[str, Any]:
    requested_model = payload.model or settings.model_id
    if requested_model != settings.model_id:
        raise HTTPException(
            status_code=404,
            detail=f"Model '{requested_model}' is not loaded. Available: {settings.model_id}",
        )
    texts = [payload.input] if isinstance(payload.input, str) else payload.input
    try:
        vectors = await asyncio.to_thread(model.embed, texts, batch_size=settings.batch_size)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Embedding generation failed: {exc}") from exc

    dimensions = payload.dimensions
    if dimensions:
        vectors = [_resize_vector(vector, dimensions) for vector in vectors]

    encoding_format = payload.encoding_format or "float"
    embeddings: list[list[float] | str]
    if encoding_format == "base64":
        embeddings = [_float_vector_to_base64(vector) for vector in vectors]
    else:
        embeddings = vectors

    return {
        "object": "list",
        "data": [
            {
                "object": "embedding",
                "index": index,
                "embedding": embedding,
            }
            for index, embedding in enumerate(embeddings)
        ],
        "model": settings.model_id,
        "usage": _usage(texts),
    }


@app.post("/admin/unload", dependencies=[Depends(auth_dependency)])
async def unload() -> dict[str, Any]:
    unloaded = await asyncio.to_thread(model.unload)
    return {"status": "ok", "unloaded": unloaded, "loaded": model.loaded}


def _resize_vector(vector: list[float], dimensions: int) -> list[float]:
    if len(vector) == dimensions:
        return vector
    if len(vector) < dimensions:
        return vector + [0.0] * (dimensions - len(vector))
    return vector[:dimensions]


def _float_vector_to_base64(vector: list[float]) -> str:
    return base64.b64encode(struct.pack(f"<{len(vector)}f", *vector)).decode("ascii")


def _usage(texts: list[str]) -> dict[str, int]:
    # OpenAI-compatible field. This rough counter is informational only.
    approx_tokens = sum(max(1, len(text) // 4) for text in texts)
    return {"prompt_tokens": approx_tokens, "total_tokens": approx_tokens}
