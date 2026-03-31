"""Application configuration from environment variables."""

from __future__ import annotations

import os

TABLE = "semantic_docs"

DEFAULT_CHUNK_SIZE = int(os.getenv("SEEKDB_CHUNK_SIZE", "900"))
DEFAULT_CHUNK_OVERLAP = int(os.getenv("SEEKDB_CHUNK_OVERLAP", "150"))

INGEST_COMMIT_EVERY = int(os.getenv("SEEKDB_INGEST_COMMIT_EVERY", "25"))

SEARCH_DEDUP_MULTIPLIER = int(os.getenv("SEEKDB_SEARCH_DEDUP_MULTIPLIER", "40"))
SEARCH_MAX_FETCH = int(os.getenv("SEEKDB_SEARCH_MAX_FETCH", "1000"))
