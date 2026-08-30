"""Phase 2 chunking: per-document overlapping chunks → data/chunks/."""

from src.chunking.load_raw import load_raw_documents
from src.chunking.persist import save_fund_chunks
from src.chunking.split import chunk_text


def _records_for_document(document: dict) -> list[dict]:
    pieces = chunk_text(document["text"])
    if not pieces:
        raise RuntimeError(
            f"No chunks produced for {document['source_url']}; "
            "not merging with another fund"
        )
    records = []
    slug = document["slug"]
    for index, text in enumerate(pieces):
        records.append(
            {
                "chunk_id": f"{slug}-{index:04d}",
                "text": text,
                "source_url": document["source_url"],
                "fund_name": document["fund_name"],
                "category": document["category"],
                "ingested_at": document["ingested_at"],
            }
        )
    return records


def run_chunking() -> dict[str, list[dict]]:
    by_slug: dict[str, list[dict]] = {}
    for document in load_raw_documents():
        slug = document["slug"]
        records = _records_for_document(document)
        urls = {c["source_url"] for c in records}
        if urls != {document["source_url"]}:
            raise RuntimeError(f"Chunks for {slug} mixed source URLs")
        save_fund_chunks(slug, records)
        by_slug[slug] = records
    return by_slug
