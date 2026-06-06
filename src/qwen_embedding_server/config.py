from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _legacy_name(name: str) -> str:
    return name.replace("MLX_EMBED_", "QWEN_EMBED_", 1)


def _env(name: str, default: str | None = None) -> str | None:
    return os.environ.get(name) or os.environ.get(_legacy_name(name)) or default


def _int_env(name: str, default: int) -> int:
    raw = _env(name)
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


def _path_env(name: str, default: Path) -> Path:
    raw = _env(name, str(default))
    assert raw is not None
    return Path(raw).expanduser()


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    model_id: str
    model_path: Path
    max_length: int
    batch_size: int
    idle_unload_seconds: int
    api_keys: tuple[str, ...]
    runtime_dir: Path

    @classmethod
    def from_env(cls) -> "Settings":
        runtime_dir = _path_env(
            "MLX_EMBED_RUNTIME_DIR",
            Path.home() / ".mlx-embedding-server" / "runtime",
        )
        keys = tuple(
            key.strip()
            for key in (_env("MLX_EMBED_API_KEYS", "") or "").split(",")
            if key.strip()
        )
        return cls(
            host=_env("MLX_EMBED_HOST", "127.0.0.1") or "127.0.0.1",
            port=_int_env("MLX_EMBED_PORT", 8791),
            model_id=_env("MLX_EMBED_MODEL_ID", "qwen3-embedding-local") or "qwen3-embedding-local",
            model_path=_path_env(
                "MLX_EMBED_MODEL_PATH",
                Path.home() / "models" / "mlx" / "Qwen3-Embedding-0.6B-bf16",
            ),
            max_length=_int_env("MLX_EMBED_MAX_LENGTH", 8192),
            batch_size=max(1, _int_env("MLX_EMBED_BATCH_SIZE", 8)),
            idle_unload_seconds=max(0, _int_env("MLX_EMBED_IDLE_UNLOAD_SECONDS", 900)),
            api_keys=keys,
            runtime_dir=runtime_dir,
        )
