"""Embed texts with the shared all-MiniLM model.

Same model for chunk (ingest) and question (query) vectors.
Callers must NOT pass PII here; Phase 5 gates run before this.
"""

from src.embedding.model import get_model


def embed_texts(texts: list[str], batch_size: int = 32) -> list[list[float]]:
    if not texts:
        return []
    vectors = get_model().encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )
    return [v.tolist() for v in vectors]


def embed_text(text: str) -> list[float]:
    if not text.strip():
        raise ValueError("refusing to embed empty text")
    return embed_texts([text])[0]