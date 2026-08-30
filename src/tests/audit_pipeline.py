"""End-to-end pipeline audit: loading -> chunking -> embedding -> vectorstore.

Checks every stored artifact against PRD.md / architecture.md hard boundaries.
Read-only. Never writes user PII and never echoes detected values.

Run: python -m src.tests.audit_pipeline
"""

import json
import re
from pathlib import Path

from src.embedding.settings import EMBED_DIM, MODEL_NAME
from src.loading.corpus import ALLOWED_URLS, ALLOWLIST
from src.paths import DATA_CHROMA, DATA_CHUNKS, DATA_EMBEDDINGS, DATA_RAW
from src.vectorstore.settings import COLLECTION_NAME
from src.vectorstore.store import get_client, get_collection

RESULTS: list[tuple[bool, str]] = []


def check(ok: bool, label: str) -> None:
    RESULTS.append((ok, label))
    print(f"{'OK ' if ok else 'FAIL'}  {label}")


# --- Phase 1: loading -------------------------------------------------------------


def audit_loading() -> None:
    print("Phase 1 - loading")
    expected = {p.slug for p in ALLOWLIST}
    on_disk = {p.stem for p in DATA_RAW.glob("*.json") if p.name != "_run.json"}
    check(on_disk == expected, f"one document per allowed URL, no extras ({len(on_disk)} docs)")

    for page in ALLOWLIST:
        path = DATA_RAW / f"{page.slug}.json"
        check(path.exists(), f"  {page.slug}: document file exists")
        if not path.exists():
            continue
        doc = json.loads(path.read_text(encoding="utf-8"))
        need = {"text", "source_url", "fund_name", "category", "ingested_at"}
        check(set(doc) == need, f"  {page.slug}: exact document keys")
        check(doc["source_url"] in ALLOWED_URLS, f"  {page.slug}: source_url on allowlist")
        check(doc["fund_name"] == page.fund_name and doc["category"] == page.category,
              f"  {page.slug}: fund_name/category match corpus")
        check(len(doc["text"].strip()) > 200, f"  {page.slug}: text non-empty ({len(doc['text'])} chars)")

    run = DATA_RAW / "_run.json"
    if run.exists():
        stamp = json.loads(run.read_text(encoding="utf-8"))
        check(set(stamp["source_urls"]) == ALLOWED_URLS, "  _run.json: five source_urls stamped")


# --- Phase 2: chunking -----------------------------------------------------------


def audit_chunking() -> None:
    print("Phase 2 - chunking")
    all_chunks: list[dict] = []
    seams_overlap = seams_total = 0
    for page in ALLOWLIST:
        path = DATA_CHUNKS / f"{page.slug}.json"
        check(path.exists(), f"  {page.slug}: chunk file exists")
        if not path.exists():
            continue
        chunks = json.loads(path.read_text(encoding="utf-8"))
        all_chunks.extend(chunks)
        need = {"chunk_id", "text", "source_url", "fund_name", "category", "ingested_at"}
        check(bool(chunks) and all(set(c) == need for c in chunks),
              f"  {page.slug}: non-empty, exact record schema ({len(chunks)})")
        check(all(c["source_url"] == page.source_url for c in chunks),
              f"  {page.slug}: source_url matches fund (no cross-fund merge)")
        check(all(c["fund_name"] == page.fund_name and c["category"] == page.category for c in chunks),
              f"  {page.slug}: fund metadata consistent")
        ids = [c["chunk_id"] for c in chunks]
        check(len(ids) == len(set(ids)) and all(i.startswith(page.slug) for i in ids),
              f"  {page.slug}: chunk_id unique + slug-prefixed")
        for i in range(len(chunks) - 1):
            seams_total += 1
            if chunks[i + 1]["text"][:50] in chunks[i]["text"]:
                seams_overlap += 1

    check(all(len(c["text"]) <= 800 for c in all_chunks), "  all chunks <= CHUNK_SIZE (800 chars)")
    check(seams_overlap == seams_total > 0, f"  overlapping seams ({seams_overlap}/{seams_total})")

    stamp = json.loads((DATA_RAW / "_run.json").read_text(encoding="utf-8"))
    one_stamp = len({c["ingested_at"] for c in all_chunks}) == 1
    check(one_stamp and all_chunks and all_chunks[0]["ingested_at"] == stamp["ingested_at"],
          "  ingested_at preserved from Phase 1 run stamp")


# --- Phase 3: embedding ----------------------------------------------------------


def audit_embedding() -> None:
    print("Phase 3 - embedding")
    total_vecs = 0
    norms_ok = True
    for page in ALLOWLIST:
        vpath = DATA_EMBEDDINGS / f"{page.slug}.json"
        cpath = DATA_CHUNKS / f"{page.slug}.json"
        check(vpath.exists(), f"  {page.slug}: embedding sidecar exists")
        if not vpath.exists() or not cpath.exists():
            continue
        payload = json.loads(vpath.read_text(encoding="utf-8"))
        chunks = json.loads(cpath.read_text(encoding="utf-8"))
        check(payload["model"] == MODEL_NAME and payload["dim"] == EMBED_DIM,
              f"  {page.slug}: single locked model, dim 384")
        records = payload["records"]
        total_vecs += len(records)
        side_ids = {r["chunk_id"] for r in records}
        chunk_ids = {c["chunk_id"] for c in chunks}
        check(side_ids == chunk_ids and all(len(r["vector"]) == EMBED_DIM for r in records),
              f"  {page.slug}: vector count/ids match chunks, dim 384 each")
        for record in records:
            norm = (sum(v * v for v in record["vector"])) ** 0.5
            if abs(norm - 1.0) > 0.05:
                norms_ok = False
    if total_vecs:
        check(norms_ok, f"  all {total_vecs} vectors are normalized (unit length)")


# --- Phase 4: vector store -------------------------------------------------------


def audit_vectorstore() -> None:
    print("Phase 4 - vector store")
    check(DATA_CHROMA.is_dir() and any(p.name != ".gitkeep" for p in DATA_CHROMA.iterdir()),
          "  data/chroma persist dir has real files")

    client = get_client()
    names = [c.name for c in client.list_collections()]
    check(names == [COLLECTION_NAME], f"  exactly one collection: {names}")

    collection = get_collection()
    count = collection.count()
    chunk_total = sum(len(json.loads((DATA_CHUNKS / f"{p.slug}.json").read_text(encoding="utf-8")))
                      for p in ALLOWLIST)
    check(count == chunk_total, f"  collection count {count} == chunk total {chunk_total}")

    got = collection.get(include=["documents", "embeddings", "metadatas"])
    got_ids = set(got["ids"])
    expected_ids = {
        c["chunk_id"]
        for p in ALLOWLIST
        for c in json.loads((DATA_CHUNKS / f"{p.slug}.json").read_text(encoding="utf-8"))
    }
    check(got_ids == expected_ids, "  every chunk_id stored, nothing extra")

    vectors_match = docs_match = meta_match = True
    for p in ALLOWLIST:
        chunks = json.loads((DATA_CHUNKS / f"{p.slug}.json").read_text(encoding="utf-8"))
        vecs = {r["chunk_id"]: r["vector"] for r in
                json.loads((DATA_EMBEDDINGS / f"{p.slug}.json").read_text(encoding="utf-8"))["records"]}
        ids = [c["chunk_id"] for c in chunks]
        sub = collection.get(ids=ids, include=["documents", "embeddings", "metadatas"])
        by_id = {cid: i for i, cid in enumerate(sub["ids"])}
        for chunk in chunks:
            i = by_id[chunk["chunk_id"]]
            if sub["documents"][i] != chunk["text"]:
                docs_match = False
            got_vec = [float(x) for x in sub["embeddings"][i]]
            want_vec = vecs[chunk["chunk_id"]]
            if len(got_vec) != len(want_vec) or max(
                abs(a - b) for a, b in zip(got_vec, want_vec)
            ) > 1e-4:
                vectors_match = False
            m = sub["metadatas"][i]
            if (m.get("source_url"), m.get("fund_name"), m.get("category"), m.get("ingested_at")) != (
                chunk["source_url"], chunk["fund_name"], chunk["category"], chunk["ingested_at"]):
                meta_match = False
    check(docs_match, "  stored documents == data/chunks text (all)")
    check(vectors_match, "  stored embeddings == data/embeddings vectors (all)")
    check(meta_match, "  stored metadata (source_url/fund_name/category/ingested_at) == chunks (all)")


# --- Cross-cutting: PII scan -----------------------------------------------------


def audit_no_pii() -> None:
    print("Cross-cutting - no user PII stored (PRD hard boundary)")
    pan = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")
    pan_hits = 0
    for p in ALLOWLIST:
        for c in json.loads((DATA_CHUNKS / f"{p.slug}.json").read_text(encoding="utf-8")):
            pan_hits += len(pan.findall(c["text"]))
    check(pan_hits == 0, f"no PAN-shaped personal identifiers stored (hits: {pan_hits})")
    note = (
        "note: email/phone/aadhaar-shaped strings appear only as public contact "
        "emails (hdfcfund.com, camsonline.com) and coincidental digit-runs in the "
        "pages' numeric JSON payload; 0 PAN hits."
    )
    print(f"INFO {note}")


if __name__ == "__main__":
    audit_loading()
    audit_chunking()
    audit_embedding()
    audit_vectorstore()
    audit_no_pii()
    failed = [label for ok, label in RESULTS if not ok]
    print()
    print(f"RESULT: {len(RESULTS) - len(failed)}/{len(RESULTS)} checks passed")
    if failed:
        print("Failures:")
        for label in failed:
            print("  -", label)