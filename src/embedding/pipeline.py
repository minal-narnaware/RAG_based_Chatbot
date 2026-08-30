"""Phase 3 embedding: chunk texts → MiniLM vectors → data/embeddings/."""

from src.embedding.embed import embed_texts
from src.embedding.load_chunks import load_chunk_records
from src.embedding.persist import save_fund_vectors


def _group_by_slug(records: list[dict]) -> dict[str, list[dict]]:
    by_slug: dict[str, list[dict]] = {}
    for record in records:
        by_slug.setdefault(record["slug"], []).append(record)
    return by_slug


def run_embedding() -> dict[str, list[dict]]:
    by_slug = _group_by_slug(load_chunk_records())

    by_slug_vectors: dict[str, list[dict]] = {}
    for slug, chunks in by_slug.items():
        vectors = embed_texts([chunk["text"] for chunk in chunks])
        if len(vectors) != len(chunks):
            raise RuntimeError(
                f"{slug}: expected {len(chunks)} vectors, got {len(vectors)}"
            )
        records = [
            {"chunk_id": chunk["chunk_id"], "vector": vector}
            for chunk, vector in zip(chunks, vectors)
        ]
        save_fund_vectors(slug, records)
        by_slug_vectors[slug] = records

    return by_slug_vectors