"""Canonical corpus allowlist (architecture.md Phase 1). No other URLs."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CorpusPage:
    source_url: str
    fund_name: str
    category: str
    slug: str


ALLOWLIST: tuple[CorpusPage, ...] = (
    CorpusPage(
        source_url="https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth",
        fund_name="HDFC Large Cap Fund Direct Growth",
        category="Large-cap",
        slug="hdfc-large-cap-fund-direct-growth",
    ),
    CorpusPage(
        source_url="https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth",
        fund_name="HDFC Flexi Cap Fund Direct Growth",
        category="Flexi-cap",
        slug="hdfc-equity-fund-direct-growth",
    ),
    CorpusPage(
        source_url="https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth",
        fund_name="HDFC ELSS Tax Saver Fund Direct Plan Growth",
        category="ELSS",
        slug="hdfc-elss-tax-saver-fund-direct-plan-growth",
    ),
    CorpusPage(
        source_url="https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth",
        fund_name="HDFC Small Cap Fund Direct Growth",
        category="Small-cap",
        slug="hdfc-small-cap-fund-direct-growth",
    ),
    CorpusPage(
        source_url="https://groww.in/mutual-funds/hdfc-balanced-advantage-fund-direct-growth",
        fund_name="HDFC Balanced Advantage Fund Direct Growth",
        category="Hybrid",
        slug="hdfc-balanced-advantage-fund-direct-growth",
    ),
)

ALLOWED_URLS = frozenset(page.source_url for page in ALLOWLIST)


def page_for_url(url: str) -> CorpusPage | None:
    normalized = url.rstrip("/")
    for page in ALLOWLIST:
        if page.source_url.rstrip("/") == normalized:
            return page
    return None
