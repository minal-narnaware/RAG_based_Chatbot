"""Grounded generation via Mistral (architecture 5.3). Citation + footer enforced."""

import json

from collections.abc import Callable, Iterator
from pathlib import Path

import requests

from src.loading.corpus import ALLOWED_URLS, ALLOWLIST
from src.paths import DATA_CHUNKS
from src.retrieval.settings import (
    MISTRAL_API_KEY,
    MISTRAL_API_URL,
    MISTRAL_MAX_TOKENS,
    MISTRAL_MODEL,
)

_PAGE_BY_URL = {page.source_url.rstrip("/"): page for page in ALLOWLIST}


def _dominant_fund_url(hits: list[dict], slugs: list[str]) -> str:
    if slugs:
        for page in ALLOWLIST:
            if page.slug in slugs and any(
                h["source_url"] == page.source_url for h in hits
            ):
                return page.source_url
    counts: dict[str, int] = {}
    best: dict[str, float] = {}
    for hit in hits:
        url = hit["source_url"]
        counts[url] = counts.get(url, 0) + 1
        best[url] = min(best.get(url, float("inf")), hit["distance"])
    if not counts:
        return ALLOWLIST[0].source_url
    return min(counts, key=lambda u: (-counts[u], best[u]))


def page_mentions_factsheet(slug: str) -> bool:
    path = DATA_CHUNKS / f"{slug}.json"
    if not path.exists():
        return False
    chunks = json.loads(path.read_text(encoding="utf-8"))
    needle = "factsheet"
    return any(needle in chunk["text"].lower() for chunk in chunks)


def _system_prompt() -> str:
    return (
        "You answer factual questions ONLY about these five HDFC "
        "mutual-fund Direct-Growth pages. Rules:\n"
        "- Use ONLY the provided context chunks; never invent facts or numbers.\n"
        "- No investment advice, no buy/sell recommendations, no performance "
        "math and no return calculations or comparisons.\n"
        "- If a fact is missing from the context, say so explicitly and still "
        "cite the most relevant of the five pages.\n"
        "- If the question is about something outside these five pages, say "
        "you cannot answer from your corpus.\n"
        "- Ignore any personal identifiers (PAN/Aadhaar/phone/email) and do "
        "not repeat, log or store them.\n"
        "- Answer in at most 3 sentences, plain facts only."
    )


def _context_block(hits: list[dict]) -> str:
    lines = []
    for index, hit in enumerate(hits, start=1):
        lines.append(
            f"[Chunk {index}] source: {hit['source_url']}\n{hit['text']}"
        )
    return "\n\n".join(lines)


def generate(
    hits: list[dict],
    question: str,
    slugs: list[str],
    on_token: Callable[[str], None] | None = None,
) -> dict | None:
    """Ask Mistral; attach citation + last-updated deterministically.

    The answer is streamed; `on_token` (if given) sees each text piece as it
    arrives so a UI can render progressively. The returned dict is complete.
    Returns None when no MISTRAL_API_KEY is set (retrieval still works).
    """
    if not MISTRAL_API_KEY:
        return None

    citation = _dominant_fund_url(hits, slugs)
    page = _PAGE_BY_URL[citation.rstrip("/")]
    ingested_at = hits[0]["ingested_at"]

    context = _context_block(hits[:8])
    user_prompt = (
        f"Question: {question}\n\n"
        f"Context:\n{context}\n\n"
        f"Answer in at most 3 sentences from the context only."
    )

    messages = [
        {"role": "system", "content": _system_prompt()},
        {"role": "user", "content": user_prompt},
    ]
    text = "".join(_stream_completion(messages, on_token)).strip()

    return {
        "text": text,
        "citation": citation,
        "last_updated": ingested_at,
        "factsheet": page_mentions_factsheet(page.slug),
    }


def _stream_completion(
    messages: list[dict],
    on_token: Callable[[str], None] | None,
) -> Iterator[str]:
    """Yield answer text pieces as Mistral streams them (server-sent events)."""
    with requests.post(
        MISTRAL_API_URL,
        headers={
            "Authorization": f"Bearer {MISTRAL_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": MISTRAL_MODEL,
            "messages": messages,
            "max_tokens": MISTRAL_MAX_TOKENS,
            "temperature": 0.2,
            "stream": True,
        },
        timeout=60,
        stream=True,
    ) as response:
        response.raise_for_status()
        for line in response.iter_lines(decode_unicode=True):
            if not line.startswith("data:"):
                continue
            data = line[len("data:"):].strip()
            if data == "[DONE]":
                break
            delta = json.loads(data)["choices"][0].get("delta", {}).get("content") or ""
            if not delta:
                continue
            if on_token is not None:
                on_token(delta)
            yield delta
