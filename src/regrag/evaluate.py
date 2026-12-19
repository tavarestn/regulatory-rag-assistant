"""Retrieval quality on a hand-labelled question set: hit@1, hit@3 and mean reciprocal rank."""
from __future__ import annotations

import json
from pathlib import Path

from .retrieve import Index

ROOT = Path(__file__).resolve().parents[2]


def evaluate(index: Index, questions: list[dict], k: int = 5) -> dict:
    rows = []
    for item in questions:
        hits = index.search(item["q"], k=k)
        ranks = [i + 1 for i, h in enumerate(hits) if h.doc_id == item["doc"] and h.article == item["article"]]
        rows.append({**item, "rank": ranks[0] if ranks else None, "top": hits[0].citation if hits else ""})
    n = len(rows)
    return {
        "hit@1": sum(r["rank"] == 1 for r in rows) / n,
        "hit@3": sum(bool(r["rank"]) and r["rank"] <= 3 for r in rows) / n,
        "mrr": sum(1 / r["rank"] for r in rows if r["rank"]) / n,
        "rows": rows,
    }


if __name__ == "__main__":
    idx = Index(ROOT / "data" / "corpus")
    res = evaluate(idx, json.loads((ROOT / "data" / "eval_questions.json").read_text()))
    print(f"hit@1 {res['hit@1']:.0%}  hit@3 {res['hit@3']:.0%}  MRR {res['mrr']:.2f}")
    for r in res["rows"]:
        print(f"{r['rank'] or '-':>2}  {r['article']:<24} {r['q'][:70]}")
