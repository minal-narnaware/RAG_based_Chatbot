"""Phase 1 data loading: allowlist GET → main text → data/raw/."""

from datetime import datetime, timezone

from src.loading.corpus import ALLOWLIST
from src.loading.extract import assert_nonempty, extract_main_text
from src.loading.fetch import fetch_html
from src.loading.persist import save_page, save_run_stamp


def run_data_loading() -> list[dict]:
    ingested_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    documents: list[dict] = []

    for page in ALLOWLIST:
        html = fetch_html(page.source_url)
        text = assert_nonempty(extract_main_text(html), page.source_url)
        document = {
            "text": text,
            "source_url": page.source_url,
            "fund_name": page.fund_name,
            "category": page.category,
            "ingested_at": ingested_at,
        }
        save_page(page.slug, html, document)
        documents.append(document)

    save_run_stamp(ingested_at, [page.source_url for page in ALLOWLIST])
    return documents
