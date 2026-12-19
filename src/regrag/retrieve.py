"""BM25 retrieval over regulation articles, with light Portuguese normalisation.

No embeddings and no external service: the index is a few hundred kilobytes, builds in milliseconds
and gives results that are easy to inspect. Each search result is a whole article, so every answer
can cite exactly where it comes from.
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

STOP = set("""a o as os um uma uns umas de do da dos das em no na nos nas por pelo pela pelos pelas para com sem
sob sobre e ou que se ao aos à às é ser são deve devem pode podem como quando qual quais quem onde
este esta estes estas esse essa isso nesta neste desta deste sua seu suas seus mais menos não art
inciso caput referido referida referidos referidas mencionadas mencionados instituições instituicoes""".split())


def _strip(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def tokenize(text: str) -> list[str]:
    toks = re.findall(r"[a-z0-9]+", _strip(text.lower()))
    # Prefix truncation is a crude but robust stemmer for Portuguese (identificacao ~ identificar).
    return [t[:7] for t in toks if t not in {_strip(w) for w in STOP} and len(t) > 1]


# Everyday words and industry jargon mapped to the vocabulary regulations actually use.
SYNONYMS = {
    "guardar": "conservar manter", "armazenar": "conservar manter", "tempo": "prazo periodo anos",
    "kyc": "conhecer clientes identificacao qualificacao", "pep": "pessoa exposta politicamente",
    "ubo": "beneficiario final", "lavagem": "lavagem dinheiro", "golpe": "fraude", "bloquear": "bloqueados cautelarmente",
    "revisar": "revisados", "nuvem": "computacao nuvem", "cripto": "ativos virtuais",
}


def expand(query: str) -> str:
    extra = [SYNONYMS[w] for w in re.findall(r"[a-z]+", _strip(query.lower())) if w in SYNONYMS]
    return " ".join([query, *extra])


@dataclass
class Hit:
    doc_id: str
    title: str
    article: str
    text: str
    score: float
    source: str

    @property
    def citation(self) -> str:
        return f"{self.title}, {self.article}"


class Index:
    def __init__(self, corpus_dir: str | Path, k1: float = 1.4, b: float = 0.7):
        self.items, self.meta = [], {}
        for p in sorted(Path(corpus_dir).glob("*.json")):
            d = json.loads(p.read_text())
            self.meta[d["doc_id"]] = d
            for a in d["articles"]:
                self.items.append(a)
        self.k1, self.b = k1, b
        self.toks = [tokenize(a["text"]) for a in self.items]
        self.tf = [Counter(t) for t in self.toks]
        self.avgdl = sum(map(len, self.toks)) / len(self.toks)
        df = Counter(t for doc in self.toks for t in set(doc))
        n = len(self.toks)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def search(self, query: str, k: int = 5, doc_id: str | None = None) -> list[Hit]:
        q = tokenize(expand(query))
        scores = []
        for i, (tf, toks) in enumerate(zip(self.tf, self.toks)):
            if doc_id and self.items[i]["doc_id"] != doc_id:
                continue
            s = 0.0
            for t in q:
                if t in tf:
                    f = tf[t]
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * len(toks) / self.avgdl))
            if s > 0:
                scores.append((s, i))
        scores.sort(reverse=True)
        out = []
        for s, i in scores[:k]:
            a = self.items[i]
            m = self.meta[a["doc_id"]]
            out.append(Hit(a["doc_id"], m["title"], a["article"], a["text"], round(s, 2), m["source"]))
        return out
