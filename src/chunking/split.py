"""Small overlapping chunks per document. Keep headings with following text."""

import re

from src.chunking.settings import CHUNK_OVERLAP, CHUNK_SIZE

_HEADING_LABELS = (
    "expense ratio",
    "min. for sip",
    "min for sip",
    "minimum sip",
    "minimum investments",
    "min. for 1st investment",
    "min. for 2nd investment",
    "exit load",
    "exit load, stamp duty and tax",
    "lock-in",
    "lock in",
    "lock_in",
    "riskometer",
    "risk",
    "fund benchmark",
    "benchmark",
    "investment objective",
    "capital-gains",
    "capital gains",
    "tax implication",
    "stamp duty",
    "about",
    "fund house",
    "holdings",
    "understand terms",
    "nav",
    "fund size",
    "aum",
)


def _is_heading(line: str) -> bool:
    s = line.strip()
    if not s or len(s) > 90:
        return False
    lower = s.lower().rstrip(":")
    if any(label == lower or lower.startswith(label) for label in _HEADING_LABELS):
        return True
    if s.endswith((".", "%")):
        return False
    words = s.split()
    return 1 <= len(words) <= 8 and not re.search(r"\d{2,}", s)


def _units_from_text(text: str) -> list[str]:
    lines = [ln.strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln]
    if not lines:
        return []

    units: list[str] = []
    current: list[str] = []
    for line in lines:
        if _is_heading(line) and current:
            units.append("\n".join(current))
            current = [line]
        else:
            current.append(line)
    if current:
        units.append("\n".join(current))
    return units


def _split_long(text: str, size: int, overlap: int) -> list[str]:
    if len(text) <= size:
        return [text]
    parts: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            nl = text.rfind("\n", start + overlap, end)
            if nl > start:
                end = nl
        piece = text[start:end].strip()
        if piece:
            parts.append(piece)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return parts


def chunk_text(
    text: str,
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[str]:
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    units = _units_from_text(text)
    if not units:
        return []

    chunks: list[str] = []
    buf = ""

    def flush() -> None:
        nonlocal buf
        if buf.strip():
            chunks.append(buf.strip())
        buf = ""

    for unit in units:
        unit_starts_heading = _is_heading(unit.split("\n", 1)[0])
        if (
            buf
            and unit_starts_heading
            and len(buf) + len(unit) + 2 > chunk_size
        ):
            flush()
            tail = chunks[-1][-overlap:] if overlap and chunks else ""
            buf = f"{tail}\n\n{unit}".strip() if tail else unit
            if len(buf) > chunk_size:
                long_parts = _split_long(buf, chunk_size, overlap)
                chunks.extend(long_parts[:-1])
                buf = long_parts[-1]
            continue

        candidate = f"{buf}\n\n{unit}".strip() if buf else unit
        if len(candidate) <= chunk_size:
            buf = candidate
            continue

        if buf:
            flush()
            tail = chunks[-1][-overlap:] if overlap and chunks else ""
            buf = f"{tail}\n\n{unit}".strip() if tail else unit
        else:
            buf = unit

        if len(buf) > chunk_size:
            long_parts = _split_long(buf, chunk_size, overlap)
            chunks.extend(long_parts[:-1])
            buf = long_parts[-1]

    if buf.strip():
        chunks.append(buf.strip())
    return chunks
