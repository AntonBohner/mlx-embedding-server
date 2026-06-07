<div align="center">
  <img src="assets/logo.svg" width="96" height="96" alt="MLX Embedding Server" />
  <h1>MLX Embedding Server</h1>
  <p>A small OpenAI-compatible embedding server for local MLX models on Apple Silicon.</p>

  <p>
    <img src="https://img.shields.io/badge/api-OpenAI--compatible-111827" alt="OpenAI-compatible API" />
    <img src="https://img.shields.io/badge/runtime-MLX-6f42c1" alt="MLX runtime" />
    <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+" />
    <img src="https://img.shields.io/badge/platform-macOS%20%7C%20Apple%20Silicon-0f766e" alt="macOS Apple Silicon" />
    <img src="https://img.shields.io/badge/license-MIT-green" alt="MIT License" />
  </p>
</div>

---

Run a local embedding model behind the same `/v1/embeddings` shape used by OpenAI clients. It is built for privacy-first RAG, local agents, self-hosted memory systems, and workflows that need embeddings without sending text to a hosted API.

The default target is Qwen3 Embedding on MLX, but the server is intentionally small: model path, model id, batch size, dimensions, auth, port, and idle unload are all configurable.

## Features

| | |
|---|---|
| **OpenAI-compatible** | `GET /v1/models` and `POST /v1/embeddings` responses shaped for common clients |
| **Local MLX runtime** | Uses `mlx-embeddings` for Apple Silicon acceleration |
| **Lazy load** | Loads the model on first embedding request |
| **Idle unload** | Frees MLX/Metal memory after a configurable idle window |
| **Float or base64** | Supports `encoding_format: "float"` and `"base64"` |
| **Dimension resize** | Optional `dimensions` field pads/truncates vectors for fixed schemas |
| **Bearer auth** | Optional comma-separated API keys for local network exposure |
| **LaunchAgent helper** | macOS user service install for always-on local use |

## Quick install

Clone and wire the CLI/LaunchAgent in one line:

```bash
curl -fsSL https://raw.githubusercontent.com/antonboehner/mlx-embedding-server/main/install.sh | bash
```

Or, if you prefer no curl-pipe:

```bash
git clone https://github.com/antonboehner/mlx-embedding-server.git ~/.local/src/mlx-embedding-server && ~/.local/src/mlx-embedding-server/install.sh
```

The installer does not download a model or install ML dependencies into system Python. Point `~/.mlx-embedding-server/service.env` at your MLX model and use a conda/project environment.

## Quick start

### 1. Create an environment

Use a project or conda environment. Do not install ML packages into system Python.

```bash
conda env create -f environment.yml
conda activate mlx-embed
pip install -e .
```

### 2. Download or point to an MLX embedding model

Set the model path in a service env file or directly in your shell:

```bash
mkdir -p ~/.mlx-embedding-server
cp .env.example ~/.mlx-embedding-server/service.env
$EDITOR ~/.mlx-embedding-server/service.env
```

The most important setting is:

```env
MLX_EMBED_MODEL_PATH=$HOME/models/mlx/Qwen3-Embedding-0.6B-bf16
```

### 3. Run in the foreground

```bash
mlxembed serve
```

The default base URL is:

```text
http://127.0.0.1:8791/v1
```

### 4. Test the API

```bash
curl http://127.0.0.1:8791/health

curl http://127.0.0.1:8791/v1/embeddings \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen3-embedding-local","input":"local embeddings stay local"}'
```

If you set `MLX_EMBED_API_KEYS`, send a standard HTTP bearer-token `Authorization` header with one of the configured tokens.

## macOS service

Install the user LaunchAgent and CLI links:

```bash
./scripts/install-launch-agent.sh
mlxembed status
mlxembed smoke
```

Common commands:

```bash
mlxembed start
mlxembed stop
mlxembed restart
mlxembed status
mlxembed logs -f
mlxembed unload
mlxembed smoke
```

The legacy `qwenembed` command is kept as a compatibility alias for early installs.

## Configuration

Primary environment variables use the `MLX_EMBED_` prefix. Early `QWEN_EMBED_` variables are still accepted as backwards-compatible aliases.

| Variable | Default | Purpose |
|---|---:|---|
| `MLX_EMBED_HOST` | `127.0.0.1` | Bind host |
| `MLX_EMBED_PORT` | `8791` | HTTP port |
| `MLX_EMBED_MODEL_ID` | `qwen3-embedding-local` | Public model id returned by `/v1/models` |
| `MLX_EMBED_MODEL_PATH` | `$HOME/models/mlx/Qwen3-Embedding-0.6B-bf16` | Local MLX model folder |
| `MLX_EMBED_MAX_LENGTH` | `8192` | Token/text truncation length passed to the processor |
| `MLX_EMBED_BATCH_SIZE` | `8` | Texts per embedding batch |
| `MLX_EMBED_IDLE_UNLOAD_SECONDS` | `900` | Seconds before model unload; `0` disables idle unload |
| `MLX_EMBED_API_KEYS` | empty | Optional comma-separated bearer tokens |
| `MLX_EMBED_RUNTIME_DIR` | `~/.mlx-embedding-server/runtime` | Logs and active-port file |
| `MLX_EMBED_PYTHON_BIN` | auto-detected | Python used by the daemon wrapper |

## API shape

```http
GET /health
GET /v1/models
POST /v1/embeddings
POST /admin/unload
```

Embedding request example:

```json
{
  "model": "qwen3-embedding-local",
  "input": ["first text", "second text"],
  "encoding_format": "float",
  "dimensions": 1536
}
```

The server returns an OpenAI-style list response with `data[].embedding`, `model`, and a rough `usage` field.

## Roadmap and security

- [`ROADMAP.md`](ROADMAP.md) tracks planned model compatibility, benchmark, reranker, integration, and local UI work.
- [`SECURITY.md`](SECURITY.md) describes safe local/private-network deployment and vulnerability reporting.
- [`AGENTS.md`](AGENTS.md) gives Codex/agent instructions for maintaining the project.

## Compatibility notes

This project started as `qwen-embedding-server`. To avoid breaking existing local setups:

- `qwenembed` still works as a CLI alias.
- `QWEN_EMBED_*` environment variables still work.
- If an old `~/.qwen-embedding-server` service directory exists and the new one does not, the CLI will prefer the old directory.

New installs should use `mlxembed` and `MLX_EMBED_*`.

## License

MIT
