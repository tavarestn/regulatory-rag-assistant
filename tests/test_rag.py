import json
from pathlib import Path

import pytest

from regrag.answer import check_citations, extractive
from regrag.evaluate import evaluate
from regrag.fetch import split_articles
from regrag.retrieve import Index, tokenize

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def idx():
    return Index(ROOT / "data" / "corpus")


def test_tokenize_normalises_accents_and_stopwords():
    assert tokenize("Identificação do Cliente") == tokenize("identificacao cliente")


def test_split_handles_annex_numbering():
    text = "Art. 1º Fica aprovado. Art. 2º Vigência. REGULAMENTO ANEXO Art. 1º Objeto. Art. 2º Definições."
    arts = [a["article"] for a in split_articles(text, "x")]
    assert arts == ["Art. 1º", "Art. 2º", "Regulamento, Art. 1º", "Regulamento, Art. 2º"]


def test_corpus_loaded(idx):
    assert len(idx.items) > 250 and len(idx.meta) == 3


def test_known_question(idx):
    top = idx.search("conservar informações por dez anos conhecimento do cliente", k=1)[0]
    assert (top.doc_id, top.article) == ("circ3978", "Art. 67")


def test_retrieval_quality(idx):
    qs = json.loads((ROOT / "data" / "eval_questions.json").read_text())
    res = evaluate(idx, qs)
    assert res["hit@3"] >= 0.7 and res["mrr"] >= 0.6


def test_extractive_answer_cites(idx):
    out = extractive("Quem é considerado pessoa exposta politicamente?", idx)
    assert "Circular N° 3.978, Art." in out and "not legal advice" in out


def test_citation_guard(idx):
    hits = idx.search("pessoa exposta politicamente", k=2)
    check_citations(f"Answer [{hits[0].citation}].", hits)
    with pytest.raises(ValueError):
        check_citations("Answer [Lei Inventada, Art. 999].", hits)
    with pytest.raises(ValueError):
        check_citations("Answer without citations.", hits)
