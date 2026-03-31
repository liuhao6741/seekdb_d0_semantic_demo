# Agent context (Cursor / Claude Code)

You are working on **seekdb_d0_semantic_demo**: a **src-layout** Python package **`seekdb_semantic_demo`** (under `src/`) that ingests PDF/Markdown into **SeekDB D0**, chunks text, embeds with **FastEmbed** `BAAI/bge-small-en-v1.5` (384-dim, sklearn fallback), stores **VECTOR** + IVF index, and searches with **L2 distance**. **No bundled corpus.**

## Repo layout

- **Root:** `LICENSE` (MIT), `README.md`, `pyproject.toml`, `AGENTS.md`, `.gitignore`, `.env.seekdb` (gitignored).
- **Package:** `src/seekdb_semantic_demo/` — `paths.py` (repo root = `Path(__file__).resolve().parents[2]`, `load_dotenv_files()`), `config.py` (was constants), `db.py`, `embeddings.py`, `chunking.py`, `extractors.py`, `ingest_pipeline.py`, `search_service.py`, `cli.py`, `web_app.py`, `__main__.py`.

## Install & run

- `pip install -e .` from repo root.
- CLI: `python -m seekdb_semantic_demo …` or console script **`seekdb-semantic`**.
- Web: **`seekdb-semantic-web`** or `python -m seekdb_semantic_demo.web_app`.

## SeekDB D0 instance

```bash
eval "$(curl -s -X POST https://d0.seekdb.ai/api/v1/instances?format=shell)"
```

Persist `D0_*` in **`.env.seekdb`** at **repository root** (same level as `pyproject.toml`). Then `python -m seekdb_semantic_demo init`. Docs: https://d0.seekdb.ai/SKILL.md

## Conventions

- **English** for code comments and docs unless the user asks otherwise.
- New SQL → use **`execute_sql`** in `db.py`.
- Respect D0 limits; vector dim **384**; TLS required for MySQL client.

---

## Single-paragraph copy

```
You are assisting with seekdb_d0_semantic_demo: MIT-licensed Python package seekdb_semantic_demo (src layout). SeekDB D0 TLS MySQL: PDF/MD ingest → chunk → FastEmbed bge-small-en-v1.5 (384-dim) or sklearn fallback → IVF vector + L2 search. pip install -e .; CLI: python -m seekdb_semantic_demo or seekdb-semantic; web: seekdb-semantic-web. .env.seekdb at repo root (paths.repo_root()). D0: curl POST https://d0.seekdb.ai/api/v1/instances?format=shell. Key modules: paths, config, db.execute_sql, embeddings (HF mirror before fastembed), ingest_pipeline, search_service (dedupe by source+chunk_index). init DROP+CREATEs semantic_docs. English comments unless user specifies otherwise.
```
