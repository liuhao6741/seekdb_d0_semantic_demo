"""Shared constants for SeekDB semantic demo."""

import os

TABLE = "semantic_docs"

# Chunking (override with SEEKDB_CHUNK_SIZE / SEEKDB_CHUNK_OVERLAP)
DEFAULT_CHUNK_SIZE = int(os.getenv("SEEKDB_CHUNK_SIZE", "900"))
DEFAULT_CHUNK_OVERLAP = int(os.getenv("SEEKDB_CHUNK_OVERLAP", "150"))

# Commit every N rows during ingest (SeekDB proxy may reject one huge transaction).
# Set to 0 to commit only once at the end (old behavior).
INGEST_COMMIT_EVERY = int(os.getenv("SEEKDB_INGEST_COMMIT_EVERY", "25"))

# Search: fetch extra rows then dedupe by (source, chunk_index) so top-k is not filled with duplicate ingests.
SEARCH_DEDUP_MULTIPLIER = int(os.getenv("SEEKDB_SEARCH_DEDUP_MULTIPLIER", "40"))
SEARCH_MAX_FETCH = int(os.getenv("SEEKDB_SEARCH_MAX_FETCH", "1000"))
