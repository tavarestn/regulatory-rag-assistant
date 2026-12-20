"""Download regulations from the Central Bank of Brazil's public API and split them into articles.

Brazilian legal texts are in the public domain (Lei 9.610/1998, art. 8, IV).

    python -m regrag.fetch
"""
from __future__ import annotations

import html
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://www.bcb.gov.br/api/conteudo/app/normativos/exibenormativo?p1={tipo}&p2={numero}"

CORPUS = [
    ("Circular", "3978", "circ3978", "AML/CFT policy, procedures and internal controls"),
    ("Resolução BCB", "1", "resbcb1", "Pix payment scheme and its regulation"),
    ("Resolução CMN", "4893", "rescmn4893", "Cybersecurity policy and cloud/data processing outsourcing"),
]

ART_RE = re.compile(r"(?=\bArt\.\s?\d+[ºo°]?(?:-[A-Z])?\b)")


def clean(raw_html: str) -> str:
    t = re.sub(r"<(br|/p|/div|/li)[^>]*>", "\n", raw_html, flags=re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t).replace("\xa0", " ")
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n", t).strip()


def split_articles(text: str, doc_id: str) -> list[dict]:
    """Split into articles. A regulation annexed to a resolution restarts its numbering, so annex
    articles are labelled 'Regulamento, Art. N' to keep every citation unique."""
    m = re.search(r"REGULAMENTO ANEXO", text)
    if m:
        main = _split(text[:m.start()], doc_id, "")
        return main + _split(text[m.start():], doc_id, "Regulamento, ")
    return _split(text, doc_id, "")


def _split(text: str, doc_id: str, prefix: str) -> list[dict]:
    parts = [p.strip() for p in ART_RE.split(text) if p.strip()]
    out = []
    for p in parts:
        m = re.match(r"Art\.\s?(\d+[ºo°]?(?:-[A-Z])?)", p)
        if not m:
            continue  # preamble
        num = m.group(1).replace("o", "º").replace("°", "º")
        if not num.endswith("º") and int(re.sub(r"\D", "", num) or 0) < 10 and "-" not in num:
            num += "º"
        out.append({"doc_id": doc_id, "article": f"{prefix}Art. {num}", "text": re.sub(r"\s+", " ", p)})
    # Some texts repeat article numbers (e.g. annexes); keep the first occurrence of each.
    seen, unique = set(), []
    for a in out:
        if a["article"] not in seen:
            seen.add(a["article"]); unique.append(a)
    return unique


def fetch(out_dir: str | Path = "data/corpus") -> list[Path]:
    """Download the rules from the Central Bank API into out_dir (default: ./data/corpus)."""
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    paths = []
    for tipo, numero, doc_id, subject in CORPUS:
        url = API.format(tipo=urllib.parse.quote(tipo), numero=numero)
        with urllib.request.urlopen(url, timeout=60) as r:
            d = json.load(r)["conteudo"][0]
        text = clean(d["Texto"])
        doc = {"doc_id": doc_id, "title": d["Titulo"], "subject": subject, "published": d["DataTexto"],
               "source": f"https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?tipo={urllib.parse.quote(tipo)}&numero={numero}",
               "articles": split_articles(text, doc_id)}
        p = out / f"{doc_id}.json"
        p.write_text(json.dumps(doc, ensure_ascii=False, indent=1))
        paths.append(p)
        print(f"{d['Titulo']}: {len(doc['articles'])} articles -> {p}")
    return paths


def main() -> None:
    fetch()


if __name__ == "__main__":
    main()
