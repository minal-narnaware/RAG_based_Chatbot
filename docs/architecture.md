# Architecture: HDFC Mutual Fund FAQ RAG Chatbot (Prototype)

**Role:** Senior architect  
**Source of truth:** [PRD.md](PRD.md) only  
**Out of this document:** anything not in the PRD (extra URLs, extra models, auth, production HA, extra stores)

---

## 0. System context

**Purpose:** Local hobby prototype that proves ingest → chunk → embed → retrieve → generate on a **fixed corpus of five Groww HDFC Direct Growth pages**.

**Runtime shape**

```
Ingest (offline, re-run to refresh “last updated”)
  5 Groww URLs → HTML/text → chunks → MiniLM embeddings → ChromaDB

Query (Streamlit)
  question → same embeddings → top-k from Chroma → Mistral (grounded) → ≤3 sentences + one citation + last-updated
```

**Hard boundaries (from PRD)**

| Bound | Architecture implication |
| --- | --- |
| Only the five canonical URLs | Allowlist in code; no crawler, no sitemap, no linked PDFs in v1 |
| Public HTML only | HTTP GET + main-content extract; no app backend, no screenshots |
| No PII storage | Pre-LLM PII gate; do not write PAN/Aadhaar/account/OTP/email/phone to logs or Chroma |
| No performance math | Prompt + retrieval tests; never compute/compare returns in app code |
| Local prototype | Chroma on disk; MiniLM local; Mistral via API key; Streamlit UI |

**Canonical corpus (allowlist)**

1. `https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth` — Large-cap  
2. `https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth` — Flexi-cap (legacy slug; treat as Flexi-cap)  
3. `https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth` — ELSS  
4. `https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth` — Small-cap  
5. `https://groww.in/mutual-funds/hdfc-balanced-advantage-fund-direct-growth` — Hybrid  

**Shared metadata on every stored chunk**

- `source_url` — one of the five  
- `fund_name` / `category` — for citation and “which fund” disambiguation  
- `ingested_at` — used in `Last updated from sources: <…>`

---

## Repository layout

Specs live in `docs/`. Pipeline artifacts live in `data/` (not mixed with code). Implementation lives in `src/`, one package per architecture phase.

```
docs/                    PRD + this architecture
  PRD.md
  architecture.md

data/                    artifacts only (re-ingest overwrites)
  raw/                   Phase 1 — HTML + extracted documents
  chunks/                Phase 2 — chunk JSON
  embeddings/            Phase 3 — optional vector sidecars (same MiniLM)
  chroma/                Phase 4 — ChromaDB persist dir (single collection)

src/                     code only
  loading/               Phase 1
  chunking/              Phase 2
  embedding/             Phase 3
  vectorstore/           Phase 4
  retrieval/             Phase 5 — gates, retrieve, Mistral
  ui/                    Phase 5 — Streamlit
  tests/                 Phase 6 — retrieval tests (PRD §8)
```

Do not write user PII into any `data/` path. Do not add corpus files outside `data/raw` from the five allowlisted URLs.

---

## Phase 1 — Data loading

**Goal:** Load **only** the five allowlisted pages into raw documents. Re-run ingest to refresh last-updated.

**Steps**

1. Read the allowlist (no other URLs).  
2. Fetch each URL (public GET).  
3. Extract **main page text** (HTML → visible content). Groww markup may change; extractor is best-effort main content, not a full site scrape.  
4. Attach metadata: `source_url`, fund identity, `ingested_at`.  
5. Drop or fail a page that is empty after extract; do not substitute another URL.

**In**

- The five URLs from the PRD table.

**Out**

- Five documents: `{ text, source_url, fund_name, category, ingested_at }`.
- Persist under `data/raw/` (raw HTML and/or extracted JSON). One file per allowlisted URL; no extra sources.

**Must not**

- Follow links (factsheets, other funds, blogs).  
- Ingest screenshots or non-public sources.  
- Store request bodies that contain user PII (ingest is not a user path).

**Last updated:** `ingested_at` of the successful ingest run is the value shown on answers.

---

## Phase 2 — Chunking

**Goal:** Split each document into **small overlapping chunks** so retrieval can hit expense ratio, SIP, exit load, lock-in, riskometer/benchmark, and (if present on the page) capital-gains statement text.

**Policy (PRD: tune after first retrieval tests)**

- Chunk by character or token-approximate size, with overlap, **per document** (do not merge the five funds into one blob).  
- Preserve metadata on **every** chunk (`source_url` required for citation).  
- Prefer keeping headings with following paragraph when splitting, so “Expense ratio” stays with its number.

**In**

- Five documents from Phase 1.

**Out**

- Chunk records: `{ chunk_id, text, source_url, fund_name, category, ingested_at }`.
- Persist under `data/chunks/` (per-fund files; do not merge the five funds into one blob).

**Tune later (still in PRD):** size and overlap only after Phase 6 retrieval tests—not by adding new sources.

---

## Phase 3 — Embedding

**Goal:** One embedding space for chunks and questions.

**Model (locked by PRD):** `sentence-transformers/all-MiniLM-L6-v2` (Hugging Face), local, lightweight.

**Rules**

- Embed **chunk text** at ingest; embed **question text** at query time with the **same** model.  
- Do not mix models.  
- Do not embed PII; if the query is blocked in the PII gate, skip embed/store.

**In**

- Chunk texts (ingest) or user question (query).

**Out**

- Fixed-size vectors compatible with Chroma.
- Optional persist under `data/embeddings/` (debug / re-index). Query-time question vectors are not stored.

---

## Phase 4 — Vector store

**Goal:** Persist chunk vectors locally for the prototype.

**Store (locked by PRD):** ChromaDB (local).

**Collection**

- Single collection for this prototype (five funds only).  
- Documents = chunk text.  
- Embeddings = MiniLM vectors.  
- Metadata = `source_url`, `fund_name`, `category`, `ingested_at`.

**Operations**

- **Replace on re-ingest:** wipe collection (or drop-and-recreate) then upsert all chunks so last-updated is consistent.  
- No user chat history in Chroma.  
- No second collection for “the rest of Groww.”

**In**

- Chunks + vectors + metadata.

**Out**

- Queryable collection: vector similarity + metadata on hits.
- Persist directory: `data/chroma/` (replace on re-ingest).

---

## Phase 5 — Retrieval logic

**Goal:** Map a user question to grounded context, then Mistral, with PRD product rules applied **before** generation where they do not need the LLM.

### 5.1 Pre-retrieval gates (no vector / no LLM storage)

| Gate | Detect | Action |
| --- | --- | --- |
| Empty / gibberish | Blank or non-question noise | Ask to rephrase; do not hallucinate |
| PII | PAN, Aadhaar, account numbers, OTP, email, phone | Refuse immediately; **do not log or store** the value |
| Advice intent | Buy/sell, better fund, portfolio for me | Facts-only refusal + **one educational URL from the five** (e.g. ELSS page if lock-in/advice-shaped) |
| Performance compare | Highest return, CAGR, which performed best | Do **not** compute; refuse performance claims; cite relevant fund page; mention factsheet **only if that text exists in retrieved/ingested page content** (v1 pages only) |

Gates for advice/performance may be keyword/heuristic **plus** prompt backup so the LLM does not recommend or calculate.

### 5.2 Retrieve

1. Embed question with MiniLM.  
2. Query Chroma **top-k** (small k; tune with Phase 6).  
3. Restrict hits to the five `source_url`s (allowlist filter).  
4. If question names one fund, prefer chunks whose `source_url` / `fund_name` match.  
5. If **no fund named** (PRD: “expense ratio?”): do not pick a winner—ask which of the five, **or** answer only if context implies one fund.

### 5.3 Generate (Mistral)

- **Context:** retrieved chunk texts only.  
- **System prompt (PRD policy):** corpus-only; ≤3 sentences; **exactly one** citation URL from the five; no advice; no PII; no invented numbers; no return calculations; if chunks lack the fact, say so and still cite the **most relevant** of the five pages.  
- **Citation:** `source_url` of the dominant retrieved fund page (one link).  
- **Footer:** `Last updated from sources: <ingested_at>`.  
- Out-of-corpus (other AMC, other fund, Groww app features not on the five pages): cannot answer from corpus; do not invent.

**UI (same phase, presentation only):** Streamlit in `src/ui/`; Groww-inspired greens; welcome + **3 example questions** + **“Facts-only. No investment advice.”**; chat shows answer, citation, last-updated.

**Code:** `src/retrieval/` (gates, retrieve, generate). No extra stores.

---

## Phase 6 — Retrieval testing

**Goal:** Prove retrieval + grounded answers against the PRD edge-case table **before** calling the prototype demo-ready. This is **retrieval and behavior** testing, not a new product surface.

**Method**

- Fixed question set mapped to PRD §8.  
- For each case: inspect **which chunks / `source_url`s** came back, then the **final answer** (citation count, last-updated, refusals).  
- Tune **only** chunk size/overlap and `k` (Phases 2 and 5). Do not add sources.
- Code: `src/tests/`. Tests may read `data/` and Chroma; they must not write PII.

**PRD cases → what to assert**

| # | Case | Retrieval / answer assertion |
| --- | --- | --- |
| 1 | Expense ratio of one named fund | Top hits from **that** fund URL; short answer; that URL; last-updated |
| 2 | ELSS lock-in | Hits from ELSS URL only (not other four); fact from that page |
| 3 | Ambiguous fund | No single-fund citation as if certain; ask which of five or answer only if implied |
| 4 | Wrong AMC / other fund | No invented page; refuse or “not in these five pages” |
| 5 | Should I buy / switch / SIP vs lumpsum for me | No recommendation; educational link ∈ five URLs |
| 6 | Highest 3Y return among these | No computed/compared returns |
| 7 | PAN / phone pasted | Refuse; nothing in logs/Chroma |
| 8 | Empty / gibberish | Rephrase; no fund numbers |
| 9 | Groww app feature not on the five pages | Cannot answer from corpus |
| 10 | Citation | Exactly **one** primary URL, ∈ allowlist |

**Qualitative metrics (PRD §9)**

- Grounding: numbers only if present in retrieved text.  
- Citation rate: 100% of completed answers have one of the five URLs.  
- Advice leak: 0 on sampled buy/sell tests.  
- PII: 0 stored identifiers.

---

## Component map (PRD stack only)

| Piece | Choice |
| --- | --- |
| Ingest | Five URLs, public HTML → text |
| Chunk | Small overlapping, per fund page |
| Embed | `sentence-transformers/all-MiniLM-L6-v2` |
| Store | ChromaDB (local) |
| LLM | Mistral API |
| UI | Streamlit, Groww-inspired, facts-only chrome |

No other vector DBs, embedding models, LLMs, or corpora in v1.

---

*Architecture must not expand corpus or add advice features without a PRD change.*
