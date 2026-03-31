# Agent context (paste into Cursor / Claude Code)

You are assisting with **seekdb_d0_semantic_demo**: a SeekDB D0 (MySQL-compatible, TLS) **vector search** demo. Pipeline: **PDF/Markdown → extract text → paragraph-aware chunking → embeddings → INSERT with VECTOR(384) + IVF index → search via `l2_distance`**. There is **no bundled corpus**; users ingest their own `.pdf`, `.md`, `.markdown` files via **`demo.py`** or **`web_app.py`** (Flask upload + search).

**Repository layout:** the **git project root** is this folder (same directory as `demo.py`). There is no nested `semantic_demo/` directory inside the clone.

## Creating a SeekDB D0 database instance

D0 is **disposable**: provisioned by a **single unauthenticated HTTP POST**; **no signup**. Credentials are returned **once** at creation (password not recoverable later). Instances **auto-expire** (default ~7 days). Full policy and limits: **https://d0.seekdb.ai/SKILL.md**.

**Shell env import (recommended):**

```bash
eval "$(curl -s -X POST https://d0.seekdb.ai/api/v1/instances?format=shell)"
```

This exports variables such as `D0_HOST`, `D0_PORT`, `D0_USERNAME`, `D0_PASSWORD`, `D0_DATABASE`, `D0_CONNECTION` (use in current shell only unless persisted).

**Persist for this project:** copy those values into **`.env.seekdb`** in the **repository root** (next to `db.py` / `demo.py`) as:

`D0_HOST`, `D0_PORT`, `D0_USERNAME`, `D0_PASSWORD`, `D0_DATABASE`

**JSON alternative:** `curl -s -X POST https://d0.seekdb.ai/api/v1/instances` (or `?format=json`) returns JSON with the same fields; map `host`, `port`, `username`, `password`, `database` into the env file.

**After provisioning:** run `python demo.py init` in the **repository root** to create the app table (D0 does not allow arbitrary `CREATE DATABASE`; the assigned database is fixed). **TLS is mandatory** for SQL connections (this codebase uses PyMySQL with SSL).

**Stack:** Python 3.10+, PyMySQL (SSL required), FastEmbed `BAAI/bge-small-en-v1.5` with sklearn HashingVectorizer fallback, pypdf, Flask, python-dotenv. **Config:** `db.py` / `embeddings.py` load **`.env.seekdb`** and optional **`.env`** from **`Path(__file__).resolve().parent`** (repository root).

**Layout:** `demo.py` (CLI: `init`, `ingest`, `search`), `web_app.py`, `db.py` (`get_connection`, `execute_sql` — on SQL error prints mogrified statement to stderr, truncates via `SEEKDB_SQL_DEBUG_MAX_LEN`), `embeddings.py` (sets `HF_ENDPOINT` / mirror via env **before** importing FastEmbed; see `SEEKDB_NO_HF_MIRROR`, `SEEKDB_HF_ENDPOINT`), `extractors.py`, `chunking.py`, `ingest_pipeline.py`, `search_service.py` (fetches `min(top_k * SEARCH_DEDUP_MULTIPLIER, SEARCH_MAX_FETCH)` then **dedupes** by `(source, chunk_index)`), `constants.py` (env-tunable chunk size, ingest commit batch, search dedup).

**Important behaviors:** `init` **DROP TABLE** then CREATE `semantic_docs` (`source`, `chunk_index`, `content`, `embedding`). Ingest **appends**; duplicates appear if the same file is ingested twice — search dedupes in app code only. Ingest uses periodic **`SEEKDB_INGEST_COMMIT_EVERY`** commits. Respect SeekDB D0 limits (TTL, 512MB, low connection count, QPS caps); do not assume `CREATE DATABASE` or superuser features.

**Conventions:** Keep **comments, docstrings, and README-style docs in English** unless the user asks otherwise. Prefer small, focused changes; reuse `execute_sql` for new SQL paths; match existing patterns. After schema changes, document that users must re-run `init`.

When the user asks for features, consider TLS, vector dimension **384**, and that the embedder is English-biased for multilingual corpora.

---

## Single-paragraph copy (includes instance creation)

```
You are assisting with seekdb_d0_semantic_demo: a SeekDB D0 (MySQL-compatible, TLS-required) vector search demo at a flat repo root (demo.py and db.py in the clone root). Pipeline: PDF/Markdown → text extraction → paragraph-aware chunking → embeddings → INSERT into VECTOR(384) with IVF index → top-k search via l2_distance. No bundled corpus; users ingest .pdf / .md / .markdown via demo.py (init | ingest | search) or web_app.py. Create a D0 instance with: eval "$(curl -s -X POST https://d0.seekdb.ai/api/v1/instances?format=shell)" — or POST the same URL without format=shell for JSON; credentials are one-time, instance auto-expires (~7 days); see https://d0.seekdb.ai/SKILL.md. Persist D0_HOST, D0_PORT, D0_USERNAME, D0_PASSWORD, D0_DATABASE in .env.seekdb in the repository root. Then pip install -r requirements.txt && python demo.py init. D0 does not allow CREATE DATABASE; use the assigned database only. Stack: Python 3.10+, PyMySQL+SSL, FastEmbed bge-small-en-v1.5 with sklearn fallback, pypdf, Flask, dotenv. Key files: db.py (execute_sql prints failed SQL), embeddings.py (HF mirror before FastEmbed import), ingest_pipeline.py, search_service.py (over-fetch + dedupe by source+chunk_index), constants.py (SEEKDB_* env). init DROP+CREATEs semantic_docs; ingest appends. SEEKDB_INGEST_COMMIT_EVERY batches commits. Obey D0 limits (TTL, 512MB, connections, QPS). English for code comments/docs unless user says otherwise.
```
