"""Similarity query over the single collection. Returns hits + metadata."""

from src.vectorstore.settings import METADATA_KEYS
from src.vectorstore.store import get_collection


def query(
    embedding: list[float],
    top_k: int = 5,
    where: dict | None = None,
) -> list[dict]:
    if top_k < 1:
        raise ValueError("top_k must be >= 1")

    params: dict = {
        "query_embeddings": [embedding],
        "n_results": top_k,
        "include": ["documents", "metadatas", "distances"],
    }
    if where is not None:
        params["where"] = where

    result = get_collection().query(**params)

    hits: list[dict] = []
    for i, chunk_id in enumerate(result["ids"][0]):
        metadata = result["metadatas"][0][i] or {}
        hits.append(
            {
                "chunk_id": chunk_id,
                "text": result["documents"][0][i],
                "distance": result["distances"][0][i],
                **{key: metadata.get(key) for key in METADATA_KEYS},
            }
        )
    return hits