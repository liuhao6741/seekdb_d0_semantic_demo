"""Text embeddings: FastEmbed (preferred) or sklearn HashingVectorizer (offline fallback)."""

from __future__ import annotations

import os
from pathlib import Path

# Hugging Face Hub: default to China mirror before any hf_hub / fastembed import.
# Override: SEEKDB_HF_ENDPOINT, or SEEKDB_NO_HF_MIRROR=1 to use official hub.
from dotenv import load_dotenv

_root = Path(__file__).resolve().parent
load_dotenv(_root / ".env.seekdb")
load_dotenv(_root / ".env")

if os.getenv("SEEKDB_NO_HF_MIRROR", "").lower() not in ("1", "true", "yes"):
    _hf_endpoint = os.getenv("SEEKDB_HF_ENDPOINT", "https://hf-mirror.com")
    os.environ.setdefault("HF_ENDPOINT", _hf_endpoint)

import warnings

import numpy as np

_DIM = 384

_fastembed_model = None
_sklearn_vectorizer = None
_warned_fallback = False


def _embed_fastembed(texts: list[str]) -> np.ndarray:
    global _fastembed_model
    if _fastembed_model is None:
        from fastembed import TextEmbedding

        _fastembed_model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
    vectors = list(_fastembed_model.embed(texts))
    arr = np.stack([np.asarray(v, dtype=np.float32) for v in vectors], axis=0)
    if arr.shape[1] != _DIM:
        raise RuntimeError(f"Expected embedding dim {_DIM}, got {arr.shape[1]}")
    return arr


def _embed_sklearn(texts: list[str]) -> np.ndarray:
    global _sklearn_vectorizer, _warned_fallback
    if _sklearn_vectorizer is None:
        from sklearn.feature_extraction.text import HashingVectorizer

        _sklearn_vectorizer = HashingVectorizer(
            n_features=_DIM,
            alternate_sign=False,
            ngram_range=(1, 2),
        )
    if not _warned_fallback:
        warnings.warn(
            "Using sklearn HashingVectorizer (lexical similarity). "
            "Install fastembed; model download uses HF_ENDPOINT (default https://hf-mirror.com).",
            stacklevel=2,
        )
        _warned_fallback = True
    X = _sklearn_vectorizer.transform(texts)
    arr = X.toarray().astype(np.float32)
    norms = np.linalg.norm(arr, axis=1, keepdims=True) + np.float32(1e-9)
    return arr / norms


def embed_texts(texts: list[str]) -> np.ndarray:
    """Return float32 array of shape (len(texts), 384)."""
    try:
        return _embed_fastembed(texts)
    except Exception:
        return _embed_sklearn(texts)


def embed_query(text: str) -> np.ndarray:
    return embed_texts([text])[0]


def vector_to_sql_literal(vec: np.ndarray) -> str:
    """SeekDB VECTOR literal as bracketed comma-separated floats."""
    flat = np.asarray(vec, dtype=np.float64).flatten()
    return "[" + ",".join(f"{x:.8g}" for x in flat) + "]"


def embedding_dimension() -> int:
    return _DIM
