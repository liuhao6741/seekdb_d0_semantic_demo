#!/usr/bin/env python3
"""
Semantic search demo on SeekDB D0 (vector + L2 distance).

Commands:
  python demo.py init — create table + IVF vector index (drops existing table)
  python demo.py ingest FILE [FILE ...] — PDF/Markdown → chunk → embed → insert
  python demo.py search "your question"

Chunking defaults: SEEKDB_CHUNK_SIZE (default 900), SEEKDB_CHUNK_OVERLAP (default 150).

Model download: HF_ENDPOINT defaults to https://hf-mirror.com unless SEEKDB_NO_HF_MIRROR=1.

Web UI (upload + search): python web_app.py (from repository root)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from constants import TABLE
from db import execute_sql, get_connection
from embeddings import embedding_dimension
from ingest_pipeline import ingest_path
from search_service import search_documents


def cmd_init(_: argparse.Namespace) -> None:
    dim = embedding_dimension()
    ddl_drop = f"DROP TABLE IF EXISTS {TABLE}"
    ddl_create = f"""
    CREATE TABLE {TABLE} (
        id INT PRIMARY KEY AUTO_INCREMENT,
        source VARCHAR(512) NOT NULL,
        chunk_index INT NOT NULL,
        content TEXT,
        embedding VECTOR({dim}),
        VECTOR INDEX idx_emb(embedding) WITH(DISTANCE=l2, TYPE=ivf_flat, LIB=ob)
    )
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            execute_sql(cur, ddl_drop)
            execute_sql(cur, ddl_create)
        conn.commit()
        print(f"OK: table {TABLE} created with VECTOR({dim}) + IVF index.")
    finally:
        conn.close()


def cmd_ingest(args: argparse.Namespace) -> None:
    total = 0
    for raw in args.paths:
        path = Path(raw)
        try:
            n = ingest_path(
                path,
                chunk_size=args.chunk_size,
                chunk_overlap=args.chunk_overlap,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"Error {path}: {exc}", file=sys.stderr)
            sys.exit(1)
        print(f"  {path.name}: {n} chunks")
        total += n
    print(f"OK: inserted {total} chunk(s) into {TABLE}.")


def cmd_search(args: argparse.Namespace) -> None:
    q = args.query.strip()
    if not q:
        print("Empty query.", file=sys.stderr)
        sys.exit(1)
    try:
        rows = search_documents(q, top_k=args.top_k)
    except Exception as exc:  # noqa: BLE001
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    if not rows:
        print("No rows — run `python demo.py init` then ingest PDF/Markdown (or use the web upload).")
        sys.exit(1)
    print(f"Query: {q!r}\n")
    for r in rows:
        label = f"{r['source']} · chunk {int(r['chunk_index']) + 1}"
        print(f"  [{r['id']}] {label}  (L2: {float(r['dist']):.4f})")
        snippet = r["content"][:160].replace("\n", " ") if r["content"] else ""
        if r["content"] and len(r["content"]) > 160:
            snippet += "…"
        print(f"       {snippet}\n")


def main() -> None:
    p = argparse.ArgumentParser(description="SeekDB semantic search demo")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="Create vector table and index (drops existing table)")

    ip = sub.add_parser("ingest", help="Ingest PDF or Markdown files (chunk + embed + insert)")
    ip.add_argument("paths", nargs="+", help="Paths to .pdf, .md, or .markdown files")
    ip.add_argument(
        "--chunk-size",
        type=int,
        default=None,
        help="Max characters per chunk (default from SEEKDB_CHUNK_SIZE or 900)",
    )
    ip.add_argument(
        "--chunk-overlap",
        type=int,
        default=None,
        help="Overlap when hard-splitting (default from SEEKDB_CHUNK_OVERLAP or 150)",
    )

    sp = sub.add_parser("search", help="Run semantic search")
    sp.add_argument("query", help="Natural language query")
    sp.add_argument("-k", "--top-k", type=int, default=5, help="Number of results")

    args = p.parse_args()
    if args.cmd == "init":
        cmd_init(args)
    elif args.cmd == "ingest":
        cmd_ingest(args)
    elif args.cmd == "search":
        cmd_search(args)


if __name__ == "__main__":
    main()
