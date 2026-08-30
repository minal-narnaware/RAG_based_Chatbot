"""Public GET of allowlisted URLs only. Does not crawl hrefs."""

from urllib.parse import urlparse

import requests

from src.loading.corpus import ALLOWED_URLS

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-IN,en;q=0.9",
}


def _path(url: str) -> str:
    return urlparse(url).path.rstrip("/")


def _allowed_paths() -> set[str]:
    return {_path(u) for u in ALLOWED_URLS}


def fetch_html(url: str, timeout_s: float = 30) -> str:
    if url not in ALLOWED_URLS:
        raise ValueError(f"URL not on allowlist: {url}")

    response = requests.get(
        url,
        headers=_HEADERS,
        timeout=timeout_s,
        allow_redirects=True,
    )
    response.raise_for_status()

    if urlparse(response.url).hostname not in {"groww.in", "www.groww.in"}:
        raise ValueError(f"Redirect left Groww ({url} -> {response.url})")
    if _path(response.url) not in _allowed_paths():
        raise ValueError(f"Redirect left allowlist ({url} -> {response.url})")

    return response.text
