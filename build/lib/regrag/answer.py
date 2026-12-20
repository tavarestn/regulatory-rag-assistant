"""Answer a question from retrieved articles, always with citations.

Two modes:
- extractive (default, offline): returns the most relevant sentences of the top articles, each cited.
- generative (optional): an LLM writes the answer from the retrieved articles only. Every citation
  in the answer is checked against the retrieved set; an answer that cites anything else is rejected.

    python -m regrag.answer "Por quanto tempo devo guardar as informações de KYC?"
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from .paths import data_dir
from .retrieve import Hit, Index, tokenize

DISCLAIMER = "Informational only, not legal advice. Check the consolidated text on the Central Bank website."


def best_sentences(hit: Hit, question: str, n: int = 2) -> list[str]:
    q = set(tokenize(question))
    body = re.sub(r"^Art\.\s?[\wº°-]+\.?\s*", "", hit.text)
    sents = re.split(r"(?<=[.;:])\s+(?=[A-Z§IVX])", body)
    # The caput (first sentence) carries the rule; add the most relevant paragraphs after it.
    rest = sorted(sents[1:], key=lambda s: -len(q & set(tokenize(s))))
    keep = [sents[0]] + [s for s in rest[:n - 1] if q & set(tokenize(s))]
    return [s.strip()[:600] for s in sorted(keep, key=sents.index)]


def extractive(question: str, index: Index, k: int = 3) -> str:
    hits = index.search(question, k=k)
    if not hits:
        return "No relevant article found in the corpus."
    lines = [f"**Q:** {question}", ""]
    for h in hits:
        for s in best_sentences(h, question):
            lines.append(f"> {s}")
        lines.append(f"> — *{h.citation}* (relevance {h.score})")
        lines.append("")
    lines.append(f"_{DISCLAIMER}_")
    return "\n".join(lines)


PROMPT = """Answer the question using ONLY the regulation excerpts below. Write in the language of the question.
After each claim, cite the excerpt in square brackets exactly as labelled, e.g. [Circular N° 3.978, Art. 27].
If the excerpts do not answer the question, say so. Do not give legal advice.

Question: {q}

Excerpts:
{ctx}"""


def generative(question: str, index: Index, k: int = 4, model: str = "claude-sonnet-4-5") -> str:
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise RuntimeError("Set ANTHROPIC_API_KEY for generative answers, or use extractive mode.")
    import anthropic

    hits = index.search(question, k=k)
    ctx = "\n\n".join(f"[{h.citation}]\n{h.text[:3000]}" for h in hits)
    msg = anthropic.Anthropic().messages.create(model=model, max_tokens=800,
                                                messages=[{"role": "user", "content": PROMPT.format(q=question, ctx=ctx)}])
    text = msg.content[0].text
    check_citations(text, hits)
    return text + f"\n\n_{DISCLAIMER}_"


def check_citations(text: str, hits: list[Hit]) -> None:
    allowed = {h.citation for h in hits}
    cited = set(re.findall(r"\[([^\]]+Art\.[^\]]+)\]", text))
    unknown = cited - allowed
    if unknown:
        raise ValueError(f"Answer cites articles that were not retrieved: {sorted(unknown)}")
    if not cited:
        raise ValueError("Answer has no citations.")


def main() -> None:
    idx = Index(data_dir() / "corpus")
    q = " ".join(sys.argv[1:]) or "Quem é considerado pessoa exposta politicamente?"
    print(generative(q, idx) if os.getenv("ANTHROPIC_API_KEY") else extractive(q, idx))


if __name__ == "__main__":
    main()
