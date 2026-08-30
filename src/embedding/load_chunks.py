"""Load Phase 2 chunk records for the five allowlisted funds only."""

import json

from pathlib import Path

from src.loading.corpus import ALLOWLIST
from src.paths import DATA_CHUNKS


def load_chunk_records() -> list[dict]:
    records: list[dict] = []
    for page in ALLOWLIST:
        path = DATA_CHUNKS / f"{page.slug}.json"
        if not path.exists():
            raise FileNotFoundError(
                f"Missing Phase 2 chunks {path}. Run: python -m src.chunking"
            )
        chunks = json.loads(path.read_text(encoding="utf-8"))
        if not chunks:
            raise ValueError(f"{path} contains no chunks")
        for chunk in chunks:
            if chunk["source_url"] != page.source_url:
                raise ValueError(f"{path} mixed source_url in chunks")
            records.append({"slug": page.slug, **chunk})
    return records