# seekdb_d0_semantic_demo

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

<p align="center">
  <img src="docs/web-ui-preview.png" alt="SeekDB semantic search demo — web UI: upload PDF/Markdown, search with L2 vector similarity" width="720">
</p>

<p align="center">
  <em>Flask web UI after <code>seekdb-semantic-web</code> — ingest corpus, run natural-language search against SeekDB D0.</em>
</p>

---

**seekdb_semantic_demo** is a small Python toolkit that ingests **PDF** and **Markdown** into [**SeekDB D0**](https://d0.seekdb.ai/SKILL.md) (MySQL-compatible over **TLS**): extract text → paragraph-aware **chunking** → **384-dimensional** embeddings (FastEmbed [`BAAI/bge-small-en-v1.5`](https://huggingface.co/BAAI/bge-small-en-v1.5), with **sklearn** fallback) → **IVF** vector index → **L2** similarity search. Ship a **CLI** and a minimal **Flask** UI for uploads and queries.

**No sample corpus is bundled** — bring your own `.pdf`, `.md`, or `.markdown` files.

| | |
|---|---|
| **License** | [MIT](LICENSE) |
| **Python** | 3.10+ |
| **Package** | `seekdb_semantic_demo` (`src/` layout) |

## What you get

| Capability | Details |
|------------|---------|
| **Formats** | PDF via [pypdf](https://pypi.org/project/pypdf/); Markdown with UTF-8 / BOM / latin-1 fallback; optional YAML front matter stripping. |
| **Chunking** | Paragraph merge up to a max size; long blocks split with configurable overlap. |
| **Search** | Top-k by L2 distance; **deduplication** on `(source, chunk_index)` so re-ingests do not flood results with duplicate chunks. |
| **Operations** | Batched `COMMIT` during ingest; failed SQL echoed to stderr (truncated) via `execute_sql` in `db.py`. |

## Quick start

### 1. Install

```bash
git clone git@github.com:liuhao6741/seekdb_d0_semantic_demo.git
cd seekdb_d0_semantic_demo
pip install -e .
```

This registers **`seekdb-semantic`**, **`seekdb-semantic-web`**, and `python -m seekdb_semantic_demo`.

### 2. Provision SeekDB D0

```bash
curl -X POST https://d0.seekdb.ai/api/v1/instances
```

Or call `POST https://d0.seekdb.ai/api/v1/instances` (JSON) and map `host`, `port`, `username`, `password`, `database`. Credentials are **one-time**; instances **expire** (often ~7 days). Full details: [SeekDB D0 SKILL](https://d0.seekdb.ai/SKILL.md).

### 3. Configure

Create **`.env.seekdb`** in the **repository root** (next to `pyproject.toml`):

```env
D0_HOST=gw0.apac.seekdb.ai
D0_PORT=2881
D0_USERNAME=u_yourInstanceId
D0_PASSWORD=your_one_time_password
D0_DATABASE=d0_yourInstanceId
```

Optional **`.env`** in the same directory for Hugging Face / mirror settings. Values in the **current working directory** override the repo root when both exist.

### 4. Initialize, ingest, search

```bash
python -m seekdb_semantic_demo init
python -m seekdb_semantic_demo ingest ./docs/guide.md ./paper.pdf
python -m seekdb_semantic_demo search "your question" -k 5
```

Same with the CLI shorthand:

```bash
seekdb-semantic init
seekdb-semantic ingest ./docs/guide.md
seekdb-semantic search "your question" -k 5
```

`ingest` accepts `--chunk-size` and `--chunk-overlap` (defaults from env or 900 / 150).

### 5. Web UI

```bash
seekdb-semantic-web
# or: python -m seekdb_semantic_demo.web_app
```

Open [http://127.0.0.1:5050](http://127.0.0.1:5050) (override with `PORT`). Upload files in the browser or keep using the CLI; both target the same D0 table.

## CLI reference

| Command | Purpose |
|---------|---------|
| `init` | `DROP` + `CREATE` table `semantic_docs` (vector + IVF). **Deletes all stored chunks.** |
| `ingest PATH [PATH …]` | Chunk, embed, and insert `.pdf` / `.md` / `.markdown`. |
| `search QUERY` | Vector search; `-k` / `--top-k` (default 5). |

## Configuration (environment)

| Variable | Role |
|----------|------|
| `D0_HOST`, `D0_PORT`, `D0_USERNAME`, `D0_PASSWORD`, `D0_DATABASE` | SeekDB D0 connection (required) |
| `SEEKDB_CHUNK_SIZE`, `SEEKDB_CHUNK_OVERLAP` | Chunking |
| `SEEKDB_INGEST_COMMIT_EVERY` | Commit every N inserts (`0` = single commit at end) |
| `SEEKDB_SEARCH_DEDUP_MULTIPLIER`, `SEEKDB_SEARCH_MAX_FETCH` | Search over-fetch before dedupe |
| `SEEKDB_NO_HF_MIRROR`, `SEEKDB_HF_ENDPOINT`, `HF_ENDPOINT` | Hugging Face model download (default China mirror unless disabled) |
| `SEEKDB_SQL_DEBUG_MAX_LEN` | Max length of failed SQL printed to stderr |
| `FLASK_SECRET_KEY`, `PORT` | Web app |

## Project layout

```
seekdb_d0_semantic_demo/
├── LICENSE
├── README.md
├── AGENTS.md               # Cursor / Claude Code context
├── pyproject.toml
├── .gitignore
├── docs/
│   └── web-ui-preview.png  # README hero — web UI reference
└── src/seekdb_semantic_demo/
    ├── __main__.py
    ├── paths.py
    ├── config.py
    ├── db.py
    ├── embeddings.py
    ├── chunking.py
    ├── extractors.py
    ├── ingest_pipeline.py
    ├── search_service.py
    ├── cli.py
    └── web_app.py
```

## SeekDB D0 limits (short)

TTL, **512 MB** storage, **64** tables, **5** connections, **100** QPS, **30 s** query timeout — see [SKILL](https://d0.seekdb.ai/SKILL.md). `CREATE DATABASE` and plain TCP (non-TLS) are not available.

## Troubleshooting

- **`Missing D0_*`** — Add `.env.seekdb` at repo root or export variables.
- **Duplicate search hits** — Re-ingesting appends rows; run `init` to wipe, or rely on in-query dedupe.
- **Empty PDF text** — Scanned PDFs without a text layer.
- **`RequestsDependencyWarning`** — From transitive deps (FastEmbed / HF); unrelated to DB connectivity.
- **Embeddings** — `bge-small-en-v1.5` is **English-centric**; other languages may rank lower.

## AI assistants

For Cursor / Claude Code, see **[AGENTS.md](./AGENTS.md)** (architecture, D0 provisioning, copy-paste context).

## License

[MIT](LICENSE) © 2026 liuhao6741

SeekDB D0 is a separate service; follow [its usage policy](https://d0.seekdb.ai/SKILL.md).
