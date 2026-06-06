from __future__ import annotations

import os
from pathlib import Path
import unittest
from unittest.mock import patch

from qwen_embedding_server.config import Settings


class SettingsEnvTest(unittest.TestCase):
    def test_modern_env_names(self) -> None:
        with patch.dict(
            os.environ,
            {
                "MLX_EMBED_HOST": "0.0.0.0",
                "MLX_EMBED_PORT": "9999",
                "MLX_EMBED_MODEL_ID": "demo-model",
                "MLX_EMBED_MODEL_PATH": "~/models/demo",
                "MLX_EMBED_API_KEYS": "one,two",
            },
            clear=True,
        ):
            settings = Settings.from_env()
        self.assertEqual(settings.host, "0.0.0.0")
        self.assertEqual(settings.port, 9999)
        self.assertEqual(settings.model_id, "demo-model")
        self.assertEqual(settings.model_path, Path("~/models/demo").expanduser())
        self.assertEqual(settings.api_keys, ("one", "two"))

    def test_legacy_qwen_env_names_still_work(self) -> None:
        with patch.dict(
            os.environ,
            {
                "QWEN_EMBED_PORT": "8792",
                "QWEN_EMBED_MODEL_PATH": "~/models/legacy",
            },
            clear=True,
        ):
            settings = Settings.from_env()
        self.assertEqual(settings.port, 8792)
        self.assertEqual(settings.model_path, Path("~/models/legacy").expanduser())


if __name__ == "__main__":
    unittest.main()
