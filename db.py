"""SeekDB D0 connection helpers (TLS required)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pymysql
from dotenv import load_dotenv

# Repository root = this directory (clone root contains demo.py, db.py, …).
_ROOT = Path(__file__).resolve().parent
load_dotenv(_ROOT / ".env.seekdb")


def _print_failed_sql(cur: pymysql.cursors.Cursor, sql: str, args: tuple) -> None:
    print("--- Last SQL before error ---", file=sys.stderr)
    try:
        merged = cur.mogrify(sql, args)
        if isinstance(merged, bytes):
            merged = merged.decode("utf-8", errors="replace")
        # Avoid dumping megabytes if content/embedding is huge
        max_len = int(os.getenv("SEEKDB_SQL_DEBUG_MAX_LEN", "8000"))
        if len(merged) > max_len:
            print(merged[:max_len], file=sys.stderr)
            print(f"... [truncated, total {len(merged)} chars; set SEEKDB_SQL_DEBUG_MAX_LEN]", file=sys.stderr)
        else:
            print(merged, file=sys.stderr)
    except Exception as mog_exc:  # noqa: BLE001
        print(sql.strip(), file=sys.stderr)
        print(f"Params: {args!r}", file=sys.stderr)
        print(f"(mogrify failed: {mog_exc})", file=sys.stderr)
    print("---", file=sys.stderr)


def execute_sql(cur: pymysql.cursors.Cursor, sql: str, args: tuple | None = None):
    """
    Run cursor.execute; on failure print the statement (interpolated via mogrify) to stderr, then re-raise.
    """
    a = args if args is not None else ()
    try:
        return cur.execute(sql, a)
    except Exception:
        _print_failed_sql(cur, sql, a)
        raise


def get_connection():
    host = os.environ.get("D0_HOST")
    user = os.environ.get("D0_USERNAME")
    password = os.environ.get("D0_PASSWORD")
    database = os.environ.get("D0_DATABASE")
    port = int(os.environ.get("D0_PORT", "2881"))
    if not all([host, user, password, database]):
        raise RuntimeError(
            "Missing D0_* variables. Copy .env.seekdb from project root or run: "
            'eval "$(curl -s -X POST https://d0.seekdb.ai/api/v1/instances?format=shell)"'
        )
    return pymysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
        charset="utf8mb4",
        ssl={"ssl": {}},
        cursorclass=pymysql.cursors.DictCursor,
    )
