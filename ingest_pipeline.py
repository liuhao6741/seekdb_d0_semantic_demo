"""Chunk, embed, and insert documents into SeekDB."""

from __future__ import annotations

from pathlib import Path

from chunking import chunk_text
from constants import (
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    INGEST_COMMIT_EVERY,
    TABLE,
)
from db import execute_sql, get_connection
from embeddings import embed_texts, vector_to_sql_literal
from extractors import extract_text, supported_suffix


def ingest_bytes(
    *,
    source_label: str,
    raw: bytes,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> int:
    """
    Extract text, chunk, embed, insert. Returns number of rows inserted.
    """
    size = chunk_size if chunk_size is not None else DEFAULT_CHUNK_SIZE
    overlap = chunk_overlap if chunk_overlap is not None else DEFAULT_CHUNK_OVERLAP
    if size < 100:
        raise ValueError("chunk_size must be at least 100")
    if overlap >= size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    plain = extract_text(source_label, raw)
    chunks = chunk_text(plain, size, overlap)
    if not chunks:
        return 0

    mat = embed_texts(chunks)
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            for idx, body in enumerate(chunks):
                lit = vector_to_sql_literal(mat[idx])
                execute_sql(
                    cur,
                    f"INSERT INTO {TABLE} (`source`, `chunk_index`, `content`, `embedding`) "
                    "VALUES (%s, %s, %s, %s)",
                    (source_label[:512], idx, body, lit),
                )
                every = INGEST_COMMIT_EVERY
                if every > 0 and (idx + 1) % every == 0:
                    conn.commit()
        conn.commit()
    finally:
        conn.close()
    return len(chunks)


def ingest_path(
    path: Path,
    *,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> int:
    path = path.expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    if not supported_suffix(path):
        raise ValueError(f"Unsupported file: {path.name}")
    raw = path.read_bytes()
    return ingest_bytes(
        source_label=path.name,
        raw=raw,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
