"""CLI to exercise retrieval. Usage:
    python -m src.retrieval "what is the expense ratio of HDFC Large Cap?"
    python -m src.retrieval "question" --detail     # also show top chunks
    python -m src.retrieval                          # interactive loop
"""

import sys

from src.retrieval.service import answer_question


def _render(result: dict, detail: bool) -> str:
    lines: list[str] = []
    lines.append(f"Q: {result['question']}")
    if result.get("named_funds"):
        lines.append(f"   detects funds: {', '.join(result['named_funds'])}")

    gate = result.get("gate")
    if gate:
        lines.append(f"[{gate['name']}] BLOCKED: {gate['message']}")
        if gate.get("educational_url"):
            lines.append(f"   facts-only link: {gate['educational_url']}")
        return "\n".join(lines)

    answer = result.get("answer")
    if result.get("clarification"):
        lines.append("CLARIFY:")
        lines.append(result["message"])
    elif answer is None:
        lines.append(f"({result['generation']}) {result['message']}")
        if result.get("generation") != "blocked":
            lines.append("   top context:")
            for hit in result["retrieval"]["hits"][:3]:
                lines.append(
                    f"   - {hit['distance']:.3f} {hit['source_url'].rsplit('/', 1)[-1]} "
                    f"[{hit['chunk_id']}]"
                )
    else:
        lines.append(f"A: {answer['text']}")
        lines.append(f"CITATION: {answer['citation']}")
        lines.append(f"LAST UPDATED FROM SOURCES: {answer['last_updated']}")
        if answer["factsheet"]:
            lines.append("   (official factsheet is discussed on the cited page)")

    if detail and result.get("retrieval"):
        lines.append("\nRETRIEVED CHUNKS (top 8):")
        for hit in result["retrieval"]["hits"][:8]:
            first = hit["text"].replace("\n", " ")[:120]
            lines.append(
                f"  {hit['distance']:.3f} {hit['source_url'].rsplit('/', 1)[-1]} "
                f"[{hit['fund_name']}] {first}"
            )
    return "\n".join(lines)


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    detail = "--detail" in sys.argv

    if args:
        print(_render(answer_question(args[0]), detail))
        return

    print("Retrieval console. Type a question, or 'quit'/Ctrl+C to exit.")
    while True:
        try:
            question = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if question.lower() in ("quit", "exit"):
            break
        print(_render(answer_question(question), detail))


if __name__ == "__main__":
    main()