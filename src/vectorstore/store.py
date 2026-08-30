"""Persistent ChromaDB client + the single prototype collection."""

import os

os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

import chromadb  # noqa: E402

from src.paths import DATA_CHROMA  # noqa: E402
from src.vectorstore.settings import COLLECTION_METADATA, COLLECTION_NAME  # noqa: E402

_client = None


def get_client() -> chromadb.PersistentClient:
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=str(DATA_CHROMA))
    return _client


def get_collection() -> chromadb.Collection:
    return get_client().get_or_create_collection(
        COLLECTION_NAME,
        metadata=COLLECTION_METADATA,
    )


def reset_collection() -> chromadb.Collection:
    """Drop-and-recreate so a re-ingest replaces all chunks (last-updated stays consistent)."""
    client = get_client()
    if COLLECTION_NAME in [c.name for c in client.list_collections()]:
        client.delete_collection(COLLECTION_NAME)
    return client.create_collection(
        COLLECTION_NAME,
        metadata=COLLECTION_METADATA,
    )


def collection_count() -> int:
    return get_collection().count()