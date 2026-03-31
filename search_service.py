"""Vector similarity search against SeekDB."""

from __future__ import annotations

from db import execute_sql, get_connection
from embeddings import embed_query, vector_to_sql_literal

from constants import SEARCH_DEDUP_MULTIPLIER, SEARCH_MAX_FETCH, TABLE


def _dedupe_by_chunk(rows: list[dict], top_k: int) -> list[dict]:
    """Keep first occurrence per (source, chunk_index) — rows must be ordered by ascending dist."""
    seen: set[tuple[str, int]] = set()
    out: list[dict] = []
    for r in rows:
        key = (r["source"], int(r["chunk_index"]))
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
        if len(out) >= top_k:
            break
    return out


def search_documents(query: str, top_k: int = 5) -> list[dict]:
    """
    Return up to top_k rows: id, source, chunk_index, content, dist (L2 distance).
    Deduplicates by (source, chunk_index) so repeated ingests of the same file do not
    fill the result list with identical chunks (fetches more rows internally when needed).
    """
    q = query.strip()
    if not q:
        return []
    vec = embed_query(q)
    lit = vector_to_sql_literal(vec)
    fetch_limit = min(max(top_k * SEARCH_DEDUP_MULTIPLIER, top_k), SEARCH_MAX_FETCH)
    sql = f"""
    SELECT id, source, chunk_index, content,
           l2_distance(embedding, %s) AS dist
    FROM {TABLE}
    ORDER BY dist
    LIMIT %s
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            execute_sql(cur, sql, (lit, fetch_limit))
            rows = cur.fetchall()
        return _dedupe_by_chunk(rows, top_k)
    finally:
        conn.close()
