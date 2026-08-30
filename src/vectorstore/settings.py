"""Phase 4 vector store settings. Single collection for the five funds only."""

COLLECTION_NAME = "hdfc_faq"

COLLECTION_METADATA = {"hnsw:space": "cosine"}

METADATA_KEYS = ("source_url", "fund_name", "category", "ingested_at")