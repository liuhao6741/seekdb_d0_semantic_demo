"""Extract plain text from PDF and Markdown bytes."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from pypdf import PdfReader


def _strip_yaml_front_matter(text: str) -> str:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "\n".join(lines[i + 1 :]).lstrip("\n")
    return text


def extract_markdown(data: bytes) -> str:
    for enc in ("utf-8", "utf-8-sig"):
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            text = None
    else:
        text = data.decode("latin-1", errors="replace")
    return _strip_yaml_front_matter(text)


def extract_pdf(data: bytes) -> str:
    reader = PdfReader(BytesIO(data))
    parts: list[str] = []
    for page in reader.pages:
        t = page.extract_text()
        if t and t.strip():
            parts.append(t.strip())
    return "\n\n".join(parts)


def extract_text(filename: str, data: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return extract_pdf(data)
    if ext in (".md", ".markdown"):
        return extract_markdown(data)
    raise ValueError(f"Unsupported file type {ext!r}; use .pdf, .md, or .markdown")


def supported_suffix(path: Path) -> bool:
    return path.suffix.lower() in {".pdf", ".md", ".markdown"}
