"""Write one HTML + one JSON document per allowlisted URL under data/raw/."""

import json
from pathlib import Path

from src.paths import DATA_RAW

DOCUMENT_KEYS = ("text", "source_url", "fund_name", "category", "ingested_at")


def save_page(slug: str, html: str, document: dict) -> tuple[Path, Path]:
    missing = [k for k in DOCUMENT_KEYS if k not in document]
    if missing:
        raise ValueError(f"Document missing keys: {missing}")

    DATA_RAW.mkdir(parents=True, exist_ok=True)
    html_path = DATA_RAW / f"{slug}.html"
    json_path = DATA_RAW / f"{slug}.json"
    html_path.write_text(html, encoding="utf-8")
    json_path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return html_path, json_path


def save_run_stamp(ingested_at: str, source_urls: list[str]) -> Path:
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    path = DATA_RAW / "_run.json"
    path.write_text(
        json.dumps(
            {"ingested_at": ingested_at, "source_urls": source_urls},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return path
