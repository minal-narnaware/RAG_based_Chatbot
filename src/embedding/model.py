"""Lazy shared SentenceTransformer instance (all-MiniLM-L6-v2)."""

from functools import lru_cache


@lru_cache(maxsize=1)
def get_model():
    from sentence_transformers import SentenceTransformer

    from src.embedding.settings import MODEL_NAME

    return SentenceTransformer(MODEL_NAME)