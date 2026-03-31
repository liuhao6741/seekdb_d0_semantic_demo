# SeekDB D0 semantic search demo

A small **ingest → chunk → embed → vector search** pipeline against [SeekDB D0](https://d0.seekdb.ai/SKILL.md): MySQL-compatible storage, **IVF** vector index, **L2** distance queries. Ships with a **CLI** (`demo.py`) and a **Flask** UI (`web_app.py`) for uploads and search.

**There is no bundled corpus.** You provide PDF or Markdown files.

## AI assistants (Cursor, Claude Code)

Use **[AGENTS.md](./AGENTS.md)** as the handoff prompt: SeekDB D0 provisioning (`curl` / JSON), where to put `.env.seekdb`, pipeline overview, module layout, env tunables, conventions, and a **single-paragraph copy** you can paste into an agent. In Cursor, `@`-mention `AGENTS.md` when working in this folder.

## Features

- **Formats**: `.pdf` (text extraction via [pypdf](https://pypi.org/project/pypdf/)), `.md` / `.markdown` (UTF-8; optional YAML front matter stripped).
- **Chunking**: Paragraph-aware merge up to a max character size; long spans split with overlap.
- **Embeddings**: [FastEmbed](https://github.com/qdrant/fastembed) `BAAI/bge-small-en-v1.5` (384 dimensions), with **sklearn HashingVectorizer** fallback if the model cannot load.
- **Search**: Top-k by `l2_distance`; results **deduplicated** by `(source, chunk_index)` so repeated ingests of the same file do not flood top-k with identical chunks.
- **TLS**: PyMySQL connects with SSL to the D0 SQL proxy (required by D0).

## Project layout

| Path | Role |
|------|------|
| `demo.py` | CLI: `init`, `ingest`, `search` |
| `web_app.py` | Flask: upload + search |
| `db.py` | Connection, `execute_sql` (prints failed SQL to stderr) |
| `embeddings.py` | FastEmbed / sklearn, optional HF mirror |
| `extractors.py` | PDF / Markdown text extraction |
| `chunking.py` | Chunk logic |
| `ingest_pipeline.py` | Extract → chunk → embed → insert |
| `search_service.py` | Vector search + dedupe |
| `constants.py` | Table name, defaults from environment |
| `AGENTS.md` | Agent-oriented context + copy-paste prompt for Cursor / Claude Code |

This **repository root** (the directory that contains `demo.py`) is where **`.env.seekdb`** must live.

## Clone

```bash
git clone git@github.com:liuhao6741/seekdb_d0_semantic_demo.git
cd seekdb_d0_semantic_demo
```

## Prerequisites

- **Python** 3.10+
- A **SeekDB D0** instance (credentials returned once at creation; instance auto-expires, typically ~7 days).

### Create a D0 instance

```bash
eval "$(curl -s -X POST https://d0.seekdb.ai/api/v1/instances?format=shell)"
```

Or `POST` without `format=shell` and copy fields from the JSON response.

### Credentials file

Create **`.env.seekdb`** in the **repository root** (next to `demo.py`), for example:

```env
D0_HOST=gw0.apac.seekdb.ai
D0_PORT=2881
D0_USERNAME=u_yourInstanceId
D0_PASSWORD=your_one_time_password
D0_DATABASE=d0_yourInstanceId
```

Optional: `embeddings.py` also loads `.env` in the same directory so you can keep HF-related variables separate from secrets.

## Install

```bash
pip install -r requirements.txt
```

## Quick start

```bash
# 1. Schema (drops existing table if any)
python demo.py init

# 2. Ingest your files
python demo.py ingest ./doc.md ./paper.pdf

# 3. Search
python demo.py search "your query" -k 5
```

Or run **`python web_app.py`**, upload files, then use the search form (default <http://127.0.0.1:5050>).

## CLI reference

### `init`

Creates table `semantic_docs` with a `VECTOR(384)` column and IVF index. **Drops** the table first — all rows are removed.

```bash
python demo.py init
```

### `ingest`

One or more paths; suffix must be `.pdf`, `.md`, or `.markdown`.

```bash
python demo.py ingest /path/to/a.md /path/to/b.pdf
python demo.py ingest ./notes.md --chunk-size 1200 --chunk-overlap 200
```

| Flag | Meaning |
|------|---------|
| `--chunk-size` | Max characters per chunk (default **900**, or `SEEKDB_CHUNK_SIZE`) |
| `--chunk-overlap` | Overlap when hard-splitting long text (default **150**, or `SEEKDB_CHUNK_OVERLAP`) |

**Note:** Ingesting the same file again **appends** duplicate `(source, chunk_index)` rows unless you run `init` first.

### `search`

```bash
python demo.py search "natural language query" -k 5
```

| Flag | Meaning |
|------|---------|
| `-k`, `--top-k` | Number of distinct chunks to return after deduplication (default **5**) |

## Web UI

```bash
python web_app.py
```

| Setting | Default / notes |
|---------|------------------|
| Listen | `127.0.0.1` |
| Port | `5050`, or `PORT` env |
| Max upload | **32 MiB** per request (`MAX_CONTENT_LENGTH` in `web_app.py`) |
| Secret key | `FLASK_SECRET_KEY` env (defaults to a dev string — set in production) |

Accepted uploads: `.pdf`, `.md`, `.markdown` (multiple files per request).

## Database schema

Table **`semantic_docs`** (after `init`):

| Column | Type | Description |
|--------|------|-------------|
| `id` | INT | Auto-increment primary key |
| `source` | VARCHAR(512) | Original filename (CLI) or `secure_filename` (web) |
| `chunk_index` | INT | 0-based chunk order within that source |
| `content` | TEXT | Chunk plain text |
| `embedding` | VECTOR(384) | IVF index, L2 distance |

## Chunking behavior

1. Normalize newlines and collapse excessive whitespace.
2. Split on blank lines into paragraphs; merge paragraphs until adding the next would exceed `chunk_size`.
3. Any paragraph longer than `chunk_size` is split with a sliding window and `chunk_overlap`.

## Embeddings and language

- Primary model **`BAAI/bge-small-en-v1.5`** is **English-oriented**. Chinese and other languages may still retrieve reasonable neighbors but quality is not guaranteed; for production multilingual RAG, consider swapping the embedder in `embeddings.py`.
- If FastEmbed fails (network, disk, etc.), **HashingVectorizer** is used (lexical, not semantic).

## Environment variables

### SeekDB connection

Loaded from **`.env.seekdb`** in the repository root (see above).

| Variable | Required | Description |
|----------|----------|-------------|
| `D0_HOST` | Yes | SQL proxy hostname |
| `D0_PORT` | No | Default `2881` |
| `D0_USERNAME` | Yes | MySQL user |
| `D0_PASSWORD` | Yes | Password |
| `D0_DATABASE` | Yes | Database name |

### Chunking and ingest

| Variable | Default | Description |
|----------|---------|-------------|
| `SEEKDB_CHUNK_SIZE` | `900` | Max characters per chunk |
| `SEEKDB_CHUNK_OVERLAP` | `150` | Overlap for hard splits |
| `SEEKDB_INGEST_COMMIT_EVERY` | `25` | `COMMIT` every N inserts; `0` = single commit at end |

### Search deduplication

| Variable | Default | Description |
|----------|---------|-------------|
| `SEEKDB_SEARCH_DEDUP_MULTIPLIER` | `40` | SQL `LIMIT` = `min(top_k × multiplier, SEARCH_MAX_FETCH)` before dedupe |
| `SEEKDB_SEARCH_MAX_FETCH` | `1000` | Cap on rows read for one query |

### Hugging Face (model download)

Set in `.env` or `.env.seekdb` in the repository root; read in `embeddings.py` **before** importing FastEmbed.

| Variable | Description |
|----------|-------------|
| `HF_ENDPOINT` | If unset, defaults to `https://hf-mirror.com` unless disabled below |
| `SEEKDB_NO_HF_MIRROR` | Set to `1` / `true` / `yes` to skip forcing a China mirror |
| `SEEKDB_HF_ENDPOINT` | Mirror base URL when mirror is enabled (default `https://hf-mirror.com`) |

### SQL error debugging

| Variable | Default | Description |
|----------|---------|-------------|
| `SEEKDB_SQL_DEBUG_MAX_LEN` | `8000` | Max characters printed for failed SQL (embedding literals can be long) |

On any failed `execute_sql`, the **last statement** (mogrified) is printed to **stderr**.

## SeekDB D0 limits (summary)

| Resource | Typical limit |
|----------|----------------|
| Instance TTL | ~7 days (operator-configurable) |
| Storage | 512 MB |
| Tables per DB | 64 |
| Connections | 5 |
| QPS | 100 (per user) |
| Query timeout | 30 s |

Full detail and blocked SQL features: [SeekDB D0 SKILL](https://d0.seekdb.ai/SKILL.md).

## Troubleshooting

### `Missing D0_* variables`

Ensure `.env.seekdb` is in the **repository root** (same folder as `demo.py`), or export variables in the shell before running.

### MySQL CLI / `mysql_native_password`

Some MySQL 9 clients cannot load `mysql_native_password`. This project uses **PyMySQL + TLS**; you do not need the `mysql` binary for the demo.

### `RequestsDependencyWarning` (urllib3 / chardet)

Comes from dependencies pulled in by FastEmbed/Hugging Face. It does not indicate a broken database connection. Upgrading `urllib3` / `requests` in your environment may silence it.

### Duplicate top search hits

Same `(source, chunk_index)` inserted multiple times (repeated `ingest` without `init`). Search **dedupes** in application code; to remove duplicates from the database, run **`python demo.py init`** and ingest again.

### Empty or tiny ingest count

- **PDF**: scanned images without text layers yield little or no text.
- **Markdown**: wrong encoding may garble text; the extractor tries UTF-8, UTF-8-BOM, then latin-1 with replacement.

### Proxy / server errors on ingest (e.g. SQL state 1227)

Historically some proxies rejected very large single transactions; this demo **commits every N rows** (`SEEKDB_INGEST_COMMIT_EVERY`). If errors persist, verify the D0 instance is **active**, not over storage limits, and retry. Use **`SEEKDB_SQL_DEBUG_MAX_LEN`** to inspect the failing statement on stderr.

## License

Demo code in this folder: use and modify as needed. Respect SeekDB D0 [usage policy](https://d0.seekdb.ai/SKILL.md) (no stress testing, no abuse).
