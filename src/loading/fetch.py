"""Public GET of allowlisted URLs only. Does not crawl hrefs."""
import time
from urllib.parse import urlparse

import requests

from src.loading.corpus import ALLOWED_URLS

# Groww throttles: a page can trickle in for well over a minute, and a slow
# read must not abort the whole ingest and leave a half-built corpus.
ATTEMPTS = 4
BACKOFF_S = 15
RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})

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


def fetch_html(url: str, timeout_s: float = 120) -> str:
    if url not in ALLOWED_URLS:
        raise ValueError(f"URL not on allowlist: {url}")

    response = _get_with_retries(url, timeout_s)

    if urlparse(response.url).hostname not in {"groww.in", "www.groww.in"}:
        raise ValueError(f"Redirect left Groww ({url} -> {response.url})")
    if _path(response.url) not in _allowed_paths():
        raise ValueError(f"Redirect left allowlist ({url} -> {response.url})")

    return response.text


def _get_with_retries(url: str, timeout_s: float) -> requests.Response:
    """GET with bounded retries on timeouts and throttling/5xx responses."""
    last_error: Exception | None = None
    for attempt in range(1, ATTEMPTS + 1):
        wait = BACKOFF_S * 2 ** (attempt - 1)
        try:
            response = requests.get(
                url,
                headers=_HEADERS,
                timeout=timeout_s,
                allow_redirects=True,
            )
            if response.status_code in RETRY_STATUSES and attempt < ATTEMPTS:
                last_error = requests.HTTPError(
                    f"{response.status_code} from {url}", response=response
                )
                wait = _retry_after_s(response) or wait
            else:
                response.raise_for_status()
                return response
        except (requests.Timeout, requests.ConnectionError) as error:
            last_error = error
            if attempt == ATTEMPTS:
                break
        time.sleep(wait)

    raise RuntimeError(f"Giving up on {url} after {ATTEMPTS} attempts") from last_error


def _retry_after_s(response: requests.Response) -> float | None:
    """Seconds from a Retry-After header (Cloudflare sends one with 429), capped."""
    value = (response.headers.get("Retry-After") or "").strip()
    if not value.isdigit():
        return None
    return min(float(value), 120.0)
