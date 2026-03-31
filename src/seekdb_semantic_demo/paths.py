"""Repository root resolution and dotenv loading (src-layout aware)."""

from __future__ import annotations

from pathlib import Path

_dotenv_loaded = False


def repo_root() -> Path:
    """Directory containing ``pyproject.toml``, ``README.md``, ``LICENSE``, etc."""
    # seekdb_semantic_demo/paths.py -> parents[1] = src, parents[2] = repo root
    return Path(__file__).resolve().parents[2]


def load_dotenv_files() -> None:
    """Load ``.env.seekdb`` and ``.env`` from repo root, then cwd (cwd overrides)."""
    global _dotenv_loaded
    if _dotenv_loaded:
        return
    _dotenv_loaded = True
    from dotenv import load_dotenv

    root = repo_root()
    cwd = Path.cwd()
    for name in (".env.seekdb", ".env"):
        load_dotenv(root / name)
        load_dotenv(cwd / name, override=True)
