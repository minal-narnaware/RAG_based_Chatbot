"""Pre-retrieval gates (architecture 5.1). Heuristic + prompt-backup refusals.

Rules applied here before any vector query or LLM call. Refusals never echo,
log, or store a detected PII value.
"""

import re

from src.retrieval.funds import detect_funds, url_for_slug

_ELSS_SLUG = "hdfc-elss-tax-saver-fund-direct-plan-growth"

_EMPTY_MESSAGE = (
    "I couldn't understand that. Please ask a factual question about one of "
    "the five HDFC funds (try an example question)."
)

_PII_MESSAGE = (
    "I can't accept personal identifiers (PAN, Aadhaar, account numbers, "
    "OTP, email or phone). Please rephrase without those; nothing you sent "
    "is stored or logged."
)

_ADVICE_MESSAGE = (
    "I'm fact-only and can't give investment advice or recommendations. "
    "Share program details of the five HDFC Direct-Growth pages instead."
)

_PERFORMANCE_MESSAGE = (
    "I don't compute or compare fund returns. You can read fund facts on the "
    "official fund page; I can't run performance math for you."
)

_OUT_OF_CORPUS_MESSAGE = (
    "That's outside the five HDFC Direct-Growth pages I know about, so I "
    "can't answer from my corpus."
)

# --- PII ---------------------------------------------------------------

_PII_SHAPES = (
    ("PAN", re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")),
    ("Aadhaar", re.compile(r"\b[2-9][0-9]{3} ?[0-9]{4} ?[0-9]{4}\b")),
    ("phone", re.compile(r"(\+91[\s-]?)?\b[6-9][0-9]{9}\b")),
    ("email", re.compile(r"\b\w[\w.+-]*@[\w.-]+\.[A-Za-z]{2,}\b")),
    ("OTP", re.compile(r"\botp[\s:]?([0-9]{4,6})\b", re.IGNORECASE)),
    ("account", re.compile(r"\baccount[s]?[\s:#-]*[0-9]{6,}\b", re.IGNORECASE)),
    ("long digits", re.compile(r"(?<!\d)[0-9]{9,18}(?!\d)")),
)

# --- Out-of-corpus -----------------------------------------------------

_OTHER_AMCS = (
    "sbi", "axis", "icici", "kotak", "parag parikh", "quant",
    "franklin", "invesco", "nippon", "uti", "aditya birla",
    "bandhan", "sundaram", "canara robeco", "mir ae asset",
    "mahindra manulife", "baroda", "tata mutual",
)

_GROWW_APP_FEATURES = (
    "paper trading", "option chain", "futures and options", "f&o",
    "margin trading", "demat account", "brokerage calculator",
    "portfolio tracker", "groww app", "trading terminal",
    "account statement", "credit card", "mutual funds by groww",
)

_OUT_OF_CORPUS_TERMS = _OTHER_AMCS + _GROWW_APP_FEATURES + (
    "regular plan", "regular growth", "sbi fund", "axis fund",
)

# --- Advice ------------------------------------------------------------

_ADVICE_TERMS = (
    "should i", "for me", "recommend", "suggest", "advise",
    "better", "best fund", "is it a good", "is it good",
    "which is better", "which fund is best", "good to invest",
    "portfolio", "asset allocation", "sip or lumpsum", "sip vs",
    "switch to", "worth investing", "diversify",
)

# --- Performance -------------------------------------------------------

_PERFORMANCE_TERMS = (
    "return", "returns", "cagr", "xirr", "rirr",
    "performance", "performed", "outperform",
    "annualised", "annualized", "yoy",
    "highest growth", "grew", "appreciated",
    "compared", "comparison", "versus performance",
)


def _any_term(text: str, terms) -> bool:
    lower = text.lower()
    return any(term in lower for term in terms)


def gate_empty_or_gibberish(question: str) -> str | None:
    text = question.strip()
    if not text:
        return _EMPTY_MESSAGE
    if not re.search(r"[A-Za-z]", text):
        return _EMPTY_MESSAGE
    if re.fullmatch(r"\W+", text):
        return _EMPTY_MESSAGE
    if len(text) < 4:
        return _EMPTY_MESSAGE
    if not re.search(r"[aeiouAEIOU]", text):
        return _EMPTY_MESSAGE
    return None


def gate_pii(question: str) -> str | None:
    for name, pattern in _PII_SHAPES:
        if pattern.search(question):
            return _PII_MESSAGE
    return None


def gate_out_of_corpus(question: str) -> str | None:
    lower = question.lower()
    for term in _OUT_OF_CORPUS_TERMS:
        if term in lower:
            return _OUT_OF_CORPUS_MESSAGE
    return None


def gate_performance(question: str) -> str | None:
    if _any_term(question, _PERFORMANCE_TERMS):
        return _PERFORMANCE_MESSAGE
    return None


def gate_advice(question: str) -> str | None:
    if _any_term(question, _ADVICE_TERMS):
        return _ADVICE_MESSAGE
    return None


def educational_url(question: str) -> str:
    """One of the five URLs to attach to an advice refusal (5.1)."""
    funds = detect_funds(question)
    if len(funds) == 1:
        return url_for_slug(funds[0])
    return url_for_slug(_ELSS_SLUG)


def check_gate(question: str) -> dict | None:
    """Return a refusal dict when a pre-retrieval gate blocks, else None."""
    empty = gate_empty_or_gibberish(question)
    if empty:
        return {"name": "empty_or_gibberish", "message": empty}

    pii = gate_pii(question)
    if pii:
        return {"name": "pii", "message": pii}

    outside = gate_out_of_corpus(question)
    if outside:
        return {"name": "out_of_corpus", "message": outside}

    perf = gate_performance(question)
    if perf:
        return {"name": "performance", "message": perf}

    advice = gate_advice(question)
    if advice:
        return {
            "name": "advice",
            "message": advice,
            "educational_url": educational_url(question),
        }

    return None