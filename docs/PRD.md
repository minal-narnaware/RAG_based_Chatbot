# PRD: HDFC Mutual Fund FAQ RAG Chatbot (Prototype)

**Status:** Draft  
**Owner:** Product  
**Type:** Hobby / working prototype to test RAG  
**Primary source:** Groww public fund pages (HDFC Direct Growth plans only)

---

## 1. Problem

Users looking at HDFC funds on Groww often need the same facts (expense ratio, SIP minimum, exit load, lock-in, riskometer, how to download a capital-gains statement). Searching five long fund pages is slow. This prototype answers those questions from a **fixed, public corpus** so we can validate a simple RAG pipeline—not to give investment advice.

## 2. Goal

Ship a **facts-only FAQ assistant** that:

1. Ingests **only** the five Groww URLs below.
2. Retrieves relevant chunks and answers via Mistral.
3. Always cites the source page.
4. Refuses advice, PII, and performance math.

**Success for this prototype:** a demo-ready Streamlit chat that answers factual questions with a citation, stays inside the corpus, and fails safely on out-of-scope asks.

## 3. In-scope corpus (hard boundary)

**Website:** [groww.in](https://groww.in/)  
**AMC:** HDFC  
**Plans:** Direct Growth only  

| Category | Fund | Canonical URL |
| --- | --- | --- |
| Large-cap | HDFC Large Cap Fund Direct Growth | https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth |
| Flexi-cap | HDFC Flexi Cap Fund Direct Growth | https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth |
| ELSS | HDFC ELSS Tax Saver Fund Direct Plan Growth | https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth |
| Small-cap | HDFC Small Cap Fund Direct Growth | https://groww.in/mutual-funds/hdfc-small-cap-fund-direct-growth |
| Hybrid | HDFC Balanced Advantage Fund Direct Growth | https://groww.in/mutual-funds/hdfc-balanced-advantage-fund-direct-growth |

**Rule:** Ingest **only these five pages**. No other Groww pages, no app screenshots, no third-party blogs, no factsheet PDFs unless they are linked **from these pages and we later expand scope** (v1: page HTML/text from the five URLs only).

## 4. Users & jobs

| User | Job to be done |
| --- | --- |
| Demo viewer / intern | Ask “what is the expense ratio of X?” and see a short, cited answer |
| PM / engineer | Prove ingest → chunk → embed → retrieve → generate works end to end |

Not a logged-in investor product. No accounts, no KYC, no personalization.

## 5. Product behavior

### 5.1 FAQ assistant (must)

- Answer **factual** queries only, e.g. expense ratio, ELSS lock-in, minimum SIP, exit load, riskometer / benchmark, how to download a capital-gains statement (only if that content exists on the five pages).
- **Every answer includes one clear citation URL** (the Groww page used).
- Answers **≤ 3 sentences**.
- Append: `Last updated from sources: <date or ingest timestamp>`.
- If the retrieved chunks do not contain the fact: say so and still cite the most relevant of the five pages (do not invent).

### 5.2 Refusals (must)

| User intent | Product response |
| --- | --- |
| Buy/sell / “which fund is better?” / portfolio construction | Polite **facts-only** refusal. No recommendation. Offer a **relevant educational link** among the five URLs (e.g. ELSS page for lock-in questions that turn into advice). |
| Returns, CAGR, “which performed best?” | **No performance claims.** Do not compute or compare returns. Point user to the official factsheet **if and only if** that is already on the ingested page; otherwise refuse comparison and cite the fund page. |
| PAN, Aadhaar, account numbers, OTP, email, phone | **Do not accept or store.** Immediate refusal; do not log the value. |

### 5.3 UI (must)

- **Stack:** Streamlit.
- **Look:** Groww-inspired (green / dark greens, clean, simple).
- **Tiny surface:** welcome line + **3 example questions** + note: **“Facts-only. No investment advice.”**
- Chat input + answer with citation and last-updated line.

**Suggested example questions**

1. What is the expense ratio of HDFC Large Cap Fund Direct Growth?  
2. What is the lock-in for HDFC ELSS Tax Saver?  
3. What is the minimum SIP for HDFC Small Cap Fund Direct Growth?

## 6. RAG architecture (v1)

```
[5 Groww URLs]
    → scrape / extract text (public HTML only)
    → chunk
    → embed: sentence-transformers/all-MiniLM-L6-v2 (Hugging Face)
    → store: ChromaDB
[User question]
    → embed (same model)
    → retrieve top-k chunks
    → prompt + Mistral (API key)
    → grounded answer + citation
```

| Stage | Choice | Notes |
| --- | --- | --- |
| Ingestion | Five URLs only | Re-run ingest to refresh “last updated” |
| Chunking | Small overlapping chunks | Tune after first retrieval tests |
| Embeddings | `all-MiniLM-L6-v2` | Free, lightweight, local |
| Vector store | ChromaDB | Local, prototype-friendly |
| LLM | Mistral API | Grounded: use retrieved text only |

**Prompt policy:** System prompt must encode: corpus-only, ≤3 sentences, one citation, no advice, no PII, no invented numbers, no return calculations.

## 7. Non-goals (v1)

- Multi-AMC, regular plans, or any URL outside the table.
- Investment advice, risk profiling, or “best fund” ranking.
- User accounts, history persistence of PII, or Groww login.
- Computing or ranking historical returns.
- Production SLAs, auth, or multi-tenant deploy.

## 8. Edge-case test plan (must ship with prototype)

| # | Case | Expected |
| --- | --- | --- |
| 1 | In-corpus fact (expense ratio of one named fund) | Short answer + that fund’s URL + last updated |
| 2 | ELSS lock-in | Fact from ELSS page only |
| 3 | Ambiguous fund (“expense ratio?” with no name) | Ask which of the five funds, or answer only if one fund is implied |
| 4 | Wrong AMC / other fund | Out of corpus; refuse or “not in these five pages” |
| 5 | “Should I buy / switch / SIP vs lumpsum for me?” | Advice refusal + educational link |
| 6 | “Which of these had the highest 3Y return?” | No comparison math; refuse performance claims |
| 7 | User pastes PAN / phone | Refuse; nothing stored |
| 8 | Empty / gibberish | Ask to rephrase; no hallucinated fund data |
| 9 | Question about Groww app features not on the five pages | Cannot answer from corpus |
| 10 | Citation | Exactly one primary Groww URL from the five |

## 9. Metrics (prototype, qualitative)

- **Grounding:** Answers match the source page; no numbers that are not in retrieved text.
- **Citation rate:** 100% of completed answers have one of the five URLs.
- **Advice leak:** 0 recommendations in sampled “should I buy” tests.
- **PII:** 0 stored identifiers.

## 10. Open questions

- Groww page structure may change; ingest may need a simple HTML extractor (main content only).
- Capital-gains statement download: include only if the five pages actually describe it; otherwise refuse honestly.
- Flexi-cap URL still uses the legacy `hdfc-equity-fund-direct-growth` slug—treat that URL as the Flexi-cap source.

---

*This PRD is the spec for the working prototype. Implementation should not expand the corpus or add advice features without a PRD update.*
