from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any


class EmbeddingModel:
    def __init__(self, *, model_path: Path, max_length: int) -> None:
        self.model_path = model_path
        self.max_length = max_length
        self._lock = threading.RLock()
        self._model: Any | None = None
        self._processor: Any | None = None
        self._loaded_at: float | None = None
        self._last_used_at: float | None = None
        self._native_dimensions: int | None = None

    @property
    def loaded(self) -> bool:
        return self._model is not None and self._processor is not None

    @property
    def native_dimensions(self) -> int | None:
        return self._native_dimensions

    @property
    def loaded_at(self) -> float | None:
        return self._loaded_at

    @property
    def last_used_at(self) -> float | None:
        return self._last_used_at

    def load(self) -> None:
        with self._lock:
            if self.loaded:
                return
            if not self.model_path.exists():
                raise FileNotFoundError(f"Model path does not exist: {self.model_path}")

            from mlx_embeddings import load as mlx_load

            model, processor = mlx_load(str(self.model_path), lazy=False)
            self._model = model
            self._processor = processor
            self._loaded_at = time.time()
            self._last_used_at = self._loaded_at
            self._native_dimensions = int(getattr(model.config, "hidden_size", 0) or 0) or None

    def unload(self) -> bool:
        with self._lock:
            if not self.loaded:
                return False
            self._model = None
            self._processor = None
            self._loaded_at = None
            self._last_used_at = None
            self._clear_mlx_cache()
            return True

    def unload_if_idle(self, idle_seconds: int) -> bool:
        if idle_seconds <= 0:
            return False
        with self._lock:
            if not self.loaded or self._last_used_at is None:
                return False
            if time.time() - self._last_used_at < idle_seconds:
                return False
        return self.unload()

    def embed(self, texts: list[str], *, batch_size: int) -> list[list[float]]:
        if not texts:
            return []
        self.load()
        vectors: list[list[float]] = []
        with self._lock:
            assert self._model is not None
            assert self._processor is not None

            from mlx_embeddings import generate
            import mlx.core as mx

            for start in range(0, len(texts), batch_size):
                batch = texts[start : start + batch_size]
                output = generate(
                    self._model,
                    self._processor,
                    texts=batch,
                    max_length=self.max_length,
                    padding=True,
                    truncation=True,
                )
                embeddings = output.text_embeds
                mx.eval(embeddings)
                vectors.extend(_to_python_float_rows(embeddings.tolist()))
            self._last_used_at = time.time()
        return vectors

    @staticmethod
    def _clear_mlx_cache() -> None:
        try:
            import mlx.core as mx

            mx.metal.clear_cache()
            mx.metal.reset_peak_memory()
        except Exception:
            pass


def _to_python_float_rows(rows: list[Any]) -> list[list[float]]:
    clean: list[list[float]] = []
    for row in rows:
        clean.append([float(value) for value in row])
    return clean
