"""Detect which of the five canonical funds a question names (5.2.4)."""

import re

from src.loading.corpus import ALLOWLIST

_ALIASES: dict[str, tuple[str, ...]] = {
    "hdfc-large-cap-fund-direct-growth": ("large cap", "large-cap"),
    "hdfc-equity-fund-direct-growth": ("flexi cap", "flexi-cap", "flexicap"),
    "hdfc-elss-tax-saver-fund-direct-plan-growth": ("elss", "tax saver", "tax-saver"),
    "hdfc-small-cap-fund-direct-growth": ("small cap", "small-cap"),
    "hdfc-balanced-advantage-fund-direct-growth": (
        "balanced advantage",
        "hybrid fund",
    ),
}

_PAGE_BY_SLUG = {page.slug: page for page in ALLOWLIST}

_PATTERNS: dict[str, re.Pattern] = {}


def _pattern(alias: str) -> re.Pattern:
    if alias not in _PATTERNS:
        _PATTERNS[alias] = re.compile(rf"\b{re.escape(alias)}\b", re.IGNORECASE)
    return _PATTERNS[alias]


def detect_funds(question: str) -> list[str]:
    """Return allowlist slugs mentioned in the question, in corpus order."""
    text = question.lower()
    found: list[str] = []
    for page in ALLOWLIST:
        for alias in _ALIASES[page.slug]:
            if _pattern(alias).search(text):
                found.append(page.slug)
                break
    return found


def page_for_slug(slug: str):
    return _PAGE_BY_SLUG[slug]


def url_for_slug(slug: str) -> str:
    return _PAGE_BY_SLUG[slug].source_url