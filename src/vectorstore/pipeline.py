"""Phase 4 build: chunks + MiniLM vectors → single Chroma collection (replace on re-ingest)."""

import json

from src.embedding.settings import EMBED_DIM, MODEL_NAME
from src.loading.corpus import ALLOWLIST
from src.paths import DATA_CHUNKS, DATA_EMBEDDINGS
from src.vectorstore.settings import METADATA_KEYS
from src.vectorstore.store import reset_collection


def _load_pairs() -> list[tuple[dict, list[float]]]:
    pairs: list[tuple[dict, list[float]]] = []
    for page in ALLOWLIST:
        chunk_path = DATA_CHUNKS / f"{page.slug}.json"
        vec_path = DATA_EMBEDDINGS / f"{page.slug}.json"
        if not chunk_path.exists():
            raise FileNotFoundError(
                f"Missing Phase 2 chunks {chunk_path}. Run: python -m src.chunking"
            )
        if not vec_path.exists():
            raise FileNotFoundError(
                f"Missing Phase 3 vectors {vec_path}. Run: python -m src.embedding"
            )

        chunks = json.loads(chunk_path.read_text(encoding="utf-8"))
        payload = json.loads(vec_path.read_text(encoding="utf-8"))
        if payload["model"] != MODEL_NAME:
            raise RuntimeError(
                f"{vec_path} used model {payload['model']} != {MODEL_NAME}; "
                "do not mix embedding models"
            )
        if payload["dim"] != EMBED_DIM:
            raise RuntimeError(f"{vec_path} dim {payload['dim']} != {EMBED_DIM}")

        records = {r["chunk_id"]: r for r in payload["records"]}
        for chunk in chunks:
            record = records.get(chunk["chunk_id"])
            if record is None:
                raise RuntimeError(
                    f"Missing vector for {chunk['chunk_id']} in {vec_path}"
                )
            pairs.append((chunk, record["vector"]))

    return pairs


def run_build() -> int:
    pairs = _load_pairs()
    collection = reset_collection()

    collection.add(
        ids=[chunk["chunk_id"] for chunk, _ in pairs],
        documents=[chunk["text"] for chunk, _ in pairs],
        embeddings=[vector for _, vector in pairs],
        metadatas=[
            {key: chunk[key] for key in METADATA_KEYS}
            for chunk, _ in pairs
        ],
    )

    count = collection.count()
    if count != len(pairs):
        raise RuntimeError(
            f"Indexed {count} != source {len(pairs)} chunks"
        )
    return count