"""Best-effort main-content extract from public HTML. No link following."""

import json
import re
from typing import Any

from bs4 import BeautifulSoup

_MIN_TEXT_CHARS = 200
_DROP_TAGS = ("script", "style", "noscript", "svg", "iframe", "template")
_DROP_SELECTORS = ("nav", "footer", "header", "aside")


def _flatten_json_text(value: Any, out: list[str], depth: int = 0) -> None:
    if depth > 12:
        return
    if isinstance(value, str):
        s = value.strip()
        if len(s) > 1:
            out.append(s)
        return
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        out.append(str(value))
        return
    if isinstance(value, dict):
        for child in value.values():
            _flatten_json_text(child, out, depth + 1)
        return
    if isinstance(value, list):
        for child in value:
            _flatten_json_text(child, out, depth + 1)


def _next_data_text(soup: BeautifulSoup) -> str:
    node = soup.find("script", id="__NEXT_DATA__")
    if not node or not node.string:
        return ""
    try:
        payload = json.loads(node.string)
    except json.JSONDecodeError:
        return ""
    parts: list[str] = []
    _flatten_json_text(payload, parts)
    return "\n".join(parts)


def _visible_main_text(soup: BeautifulSoup) -> str:
    work = BeautifulSoup(str(soup), "html.parser")
    for tag in work(_DROP_TAGS):
        tag.decompose()
    for selector in _DROP_SELECTORS:
        for tag in work.select(selector):
            tag.decompose()

    root = work.find("main") or work.find("article") or work.body or work
    text = root.get_text(separator="\n", strip=True)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_main_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    visible = _visible_main_text(soup)
    embedded = _next_data_text(soup)
    if embedded and len(embedded) > len(visible):
        text = f"{visible}\n\n{embedded}" if visible else embedded
    else:
        text = visible
    text = re.sub(r"[ \t]+\n", "\n", text).strip()
    return text


def assert_nonempty(text: str, source_url: str) -> str:
    if len(text.strip()) < _MIN_TEXT_CHARS:
        raise RuntimeError(
            f"Empty or too-short extract for {source_url}; "
            "not substituting another URL"
        )
    return text
