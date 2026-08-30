"""One chunk file per fund page under data/chunks/."""

import json
from pathlib import Path

from src.paths import DATA_CHUNKS

CHUNK_KEYS = (
    "chunk_id",
    "text",
    "source_url",
    "fund_name",
    "category",
    "ingested_at",
)


def save_fund_chunks(slug: str, chunks: list[dict]) -> Path:
    for chunk in chunks:
        missing = [k for k in CHUNK_KEYS if k not in chunk]
        if missing:
            raise ValueError(f"Chunk missing keys: {missing}")
        if not chunk["source_url"]:
            raise ValueError("source_url is required on every chunk")

    DATA_CHUNKS.mkdir(parents=True, exist_ok=True)
    path = DATA_CHUNKS / f"{slug}.json"
    path.write_text(
        json.dumps(chunks, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return path
