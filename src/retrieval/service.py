"""Phase 5 service: gates → retrieve → generate → structured response."""

from src.embedding.embed import embed_text
from src.retrieval.funds import detect_funds
from src.retrieval.generate import generate
from src.retrieval.gates import check_gate
from src.retrieval.retrieve import implied_fund, retrieve
from src.retrieval.settings import TOP_K


def _clarification_message() -> str:
    from src.loading.corpus import ALLOWLIST

    names = [page.fund_name for page in ALLOWLIST]
    return (
        "Which of these five HDFC funds do you mean?\n"
        "1. " + "\n2. ".join(names)
    )


def answer_question(question: str, on_token=None) -> dict:
    """Gates → retrieve → generate. `on_token` receives answer text as it streams."""
    question = (question or "").strip()

    gate = check_gate(question)
    if gate:
        return {
            "question": question,
            "gate": gate,
            "refusal": True,
            "message": gate["message"],
            "educational_url": gate.get("educational_url"),
            "clarification": False,
            "named_funds": [],
            "retrieval": None,
            "answer": None,
            "generation": "blocked",
        }

    slugs = detect_funds(question)
    hits = retrieve(embed_text(question), question, top_k=TOP_K)

    if not hits:
        return {
            "question": question,
            "gate": None,
            "refusal": True,
            "message": "No relevant text found in the five pages; I can't "
                       "answer from my corpus.",
            "educational_url": None,
            "clarification": False,
            "named_funds": slugs,
            "retrieval": {"top_k": 0, "hits": []},
            "answer": None,
            "generation": "none-needed",
        }

    # 5.2.5: no fund named → answer only if context implies one fund.
    if not slugs and implied_fund(hits) is None:
        return {
            "question": question,
            "gate": None,
            "refusal": False,
            "message": _clarification_message(),
            "educational_url": None,
            "clarification": True,
            "named_funds": slugs,
            "retrieval": {"top_k": len(hits), "hits": hits},
            "answer": None,
            "generation": "none-needed",
        }

    answer = generate(hits, question, slugs, on_token=on_token)
    if answer is None:
        return {
            "question": question,
            "gate": None,
            "refusal": False,
            "message": "Retrieval OK; set MISTRAL_API_KEY to get a generated answer.",
            "educational_url": None,
            "clarification": False,
            "named_funds": slugs,
            "retrieval": {"top_k": len(hits), "hits": hits},
            "answer": None,
            "generation": "unavailable",
        }

    return {
        "question": question,
        "gate": None,
        "refusal": False,
        "message": None,
        "educational_url": None,
        "clarification": False,
        "named_funds": slugs,
        "retrieval": {"top_k": len(hits), "hits": hits},
        "answer": answer,
        "generation": "ok",
    }