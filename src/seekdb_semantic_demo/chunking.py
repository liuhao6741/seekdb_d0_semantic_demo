"""Paragraph-aware text chunking with character overlap."""

from __future__ import annotations

import re


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _hard_split(s: str, max_chars: int, overlap: int) -> list[str]:
    if max_chars <= 0:
        return [s] if s else []
    out: list[str] = []
    i = 0
    n = len(s)
    while i < n:
        end = min(i + max_chars, n)
        out.append(s[i:end])
        if end >= n:
            break
        step = max_chars - overlap
        i += step if step > 0 else max_chars
    return out


def chunk_text(text: str, max_chars: int, overlap: int) -> list[str]:
    """
    Split text into chunks: merge paragraphs up to max_chars; oversized paragraphs
    are split with sliding overlap. Empty input yields [].
    """
    text = normalize_text(text)
    if not text:
        return []
    overlap = max(0, min(overlap, max_chars - 1)) if max_chars > 1 else 0
    raw_paras = [p.strip() for p in re.split(r"\n\s*\n+", text) if p.strip()]
    if not raw_paras:
        raw_paras = [text]

    chunks: list[str] = []
    buf = ""

    def flush_buf() -> None:
        nonlocal buf
        if buf:
            chunks.append(buf)
            buf = ""

    for para in raw_paras:
        if len(para) > max_chars:
            flush_buf()
            chunks.extend(_hard_split(para, max_chars, overlap))
            continue
        sep = "\n\n" if buf else ""
        candidate = f"{buf}{sep}{para}" if buf else para
        if len(candidate) <= max_chars:
            buf = candidate
        else:
            flush_buf()
            buf = para

    flush_buf()
    return chunks
