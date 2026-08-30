"""Retrieval (architecture 5.2): embed → Chroma top-k → allowlist → fund prefer."""

from src.loading.corpus import ALLOWED_URLS
from src.retrieval.funds import detect_funds, page_for_slug
from src.retrieval.settings import DOMINANCE_SHARE, FETCH_K, TOP_K
from src.vectorstore.query import query


def _allowlist_filter(hits: list[dict]) -> list[dict]:
    return [hit for hit in hits if hit["source_url"] in ALLOWED_URLS]


def _prefer_named_fund(hits: list[dict], slugs: list[str]) -> list[dict]:
    if not slugs:
        return hits
    named_urls = {page_for_slug(slug).source_url for slug in slugs}
    primary = [h for h in hits if h["source_url"] in named_urls]
    secondary = [h for h in hits if h["source_url"] not in named_urls]
    return (primary + secondary)[:TOP_K]


def retrieve(embedding: list[float], question: str | None = None, top_k: int = TOP_K) -> list[dict]:
    slugs = detect_funds(question or "")
    hits = query(
        embedding,
        top_k=FETCH_K,
        where=None,
    )
    hits = _allowlist_filter(hits)
    hits = _prefer_named_fund(hits, slugs)
    return hits[:top_k]


def implied_fund(hits: list[dict]) -> str | None:
    """Dominant fund among hits, or None (5.2.5: don't pick a winner)."""
    if not hits:
        return None
    lead_url = hits[0]["source_url"]
    window = hits[: min(5, len(hits))]
    share = sum(1 for h in window if h["source_url"] == lead_url) / len(window)
    if share >= DOMINANCE_SHARE:
        return lead_url
    return None