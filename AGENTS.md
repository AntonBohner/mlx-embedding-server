# Agent instructions

Use these notes when working on this repository with Codex or another coding agent.

## Project shape

This is a small OpenAI-compatible local embedding server for Apple Silicon and MLX. Keep the core scope focused on embeddings and retrieval-adjacent workflows.

Do not turn this into a general LLM, image, video, or audio server inside this repo.

## Development rules

- Do not install packages into system Python.
- Use a project or conda environment for ML dependencies.
- Preserve compatibility with existing `qwenembed` and `QWEN_EMBED_*` aliases unless a migration is documented.
- Keep installer changes conservative and readable.
- Prefer tests for config compatibility and OpenAI API response shape.
- Keep defaults local-first and safe: `127.0.0.1`, no public exposure by default.

## Useful checks

```bash
python3 -m compileall -q src tests
PYTHONPATH=src python3 -m unittest discover -s tests
bash -n install.sh bin/mlxembed bin/qwenembed bin/qwenembed-daemon scripts/install-launch-agent.sh
plutil -lint launchd/mlx-embedding-server.plist
```

## Roadmap boundaries

Good future work:

- more MLX embedding model compatibility
- OpenAI API compatibility tests
- benchmark scripts and model compatibility matrix
- RAG and local agent memory examples
- installer and LaunchAgent hardening
- optional reranker support if it stays clean and local
- lightweight local status UI only if it does not bloat the server

Avoid broad, unfocused platform expansion.
