"""Optional vector sidecars per fund under data/embeddings/ (debug / re-index)."""

import json
from pathlib import Path

from src.embedding.settings import EMBED_DIM, MODEL_NAME
from src.paths import DATA_EMBEDDINGS


VECTOR_KEYS = ("chunk_id", "vector")


def save_fund_vectors(slug: str, records: list[dict]) -> Path:
    for record in records:
        missing = [k for k in VECTOR_KEYS if k not in record]
        if missing:
            raise ValueError(f"Vector record missing keys: {missing}")
        vector = record["vector"]
        if len(vector) != EMBED_DIM:
            raise ValueError(
                f"{record['chunk_id']} vector dim {len(vector)} != {EMBED_DIM}"
            )

    DATA_EMBEDDINGS.mkdir(parents=True, exist_ok=True)
    path = DATA_EMBEDDINGS / f"{slug}.json"
    payload = {
        "model": MODEL_NAME,
        "dim": EMBED_DIM,
        "records": records,
    }
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return path