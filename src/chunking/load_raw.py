"""Load Phase 1 documents for the five allowlisted funds only."""

import json

from src.loading.corpus import ALLOWED_URLS, ALLOWLIST
from src.loading.persist import DOCUMENT_KEYS
from src.paths import DATA_RAW


def load_raw_documents() -> list[dict]:
    documents: list[dict] = []
    for page in ALLOWLIST:
        path = DATA_RAW / f"{page.slug}.json"
        if not path.exists():
            raise FileNotFoundError(
                f"Missing Phase 1 document {path}. Run: python -m src.loading"
            )
        document = json.loads(path.read_text(encoding="utf-8"))
        missing = [k for k in DOCUMENT_KEYS if k not in document]
        if missing:
            raise ValueError(f"{path} missing keys: {missing}")
        if document["source_url"] not in ALLOWED_URLS:
            raise ValueError(f"{path} source_url is not on the allowlist")
        documents.append({"slug": page.slug, **document})
    return documents
