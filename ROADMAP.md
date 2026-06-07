# Roadmap

`mlx-embedding-server` is intentionally small: a local OpenAI-compatible embedding API for Apple Silicon and MLX. The goal is to make local embeddings feel as easy to use as a hosted endpoint while keeping data private and self-hosted.

## Near term

- Strengthen OpenAI `/v1/embeddings` compatibility with more request/response tests.
- Add a small compatibility matrix for tested MLX embedding models.
- Document memory, startup, and latency behavior for common Apple Silicon machines.
- Harden the installer and LaunchAgent flow.
- Add examples for private RAG, semantic search, and local agent memory.

## Model and retrieval support

- Support more MLX embedding model layouts through documented config profiles.
- Document quantized model options where MLX support is stable.
- Explore optional reranker support as a separate endpoint if there is a clean local MLX path.
- Add benchmark scripts for embedding throughput, memory use, cold start, and idle unload.

## Integrations

- Add example configs for common OpenAI-compatible clients.
- Add reference snippets for LangChain, LlamaIndex, vector stores, and local agent memory systems.
- Document safe private-network usage, including Tailscale-based access patterns.
- Explore a tiny local status UI or macOS menu bar companion later, without making the core server heavier.

## Non-goals for now

- This is not a general LLM inference server.
- This is not a multimodal image/video/audio server.
- This project should stay focused on embeddings and retrieval-adjacent local AI workflows.
