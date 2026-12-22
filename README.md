# Regulatory RAG Assistant (Brazil)

[![PyPI](https://img.shields.io/pypi/v/regulatory-rag-assistant)](https://pypi.org/project/regulatory-rag-assistant/)
![tests](https://github.com/tavarestn/regulatory-rag-assistant/actions/workflows/ci.yml/badge.svg)
![python](https://img.shields.io/badge/python-3.12-blue)
![llm](https://img.shields.io/badge/LLM-optional-purple)
![data](https://img.shields.io/badge/data-Banco%20Central%20do%20Brasil-009c3b)
![license](https://img.shields.io/badge/license-MIT-green)

**Ask a question about Brazilian AML, Pix or cybersecurity rules and get an answer that cites the
exact article it came from.**

| | |
|---|---|
| **Problem** | Generic chatbots answer regulatory questions confidently and cite nothing. |
| **Solution** | BM25 retrieval over 329 articles of three Central Bank rules (AML/KYC, Pix, cybersecurity); the answer comes only from retrieved articles, each cited. |
| **Result** | Correct article in the top 3 for 80% of 15 hand-labelled questions (MRR 0.73), no embeddings or API key needed. |
| **Try it** | `pip install regulatory-rag-assistant` then `regrag "Por quanto tempo devo guardar as informações de KYC?"` |

Compliance analysts spend a lot of time looking up "what does the rule actually say". Generic chatbots
answer confidently and cite nothing. This assistant retrieves the relevant articles first and only
answers from them, with a citation for every claim.

## Example

```
$ regrag "Por quanto tempo devo guardar as informações de KYC?"

> As instituições referidas no art. 1º devem manter à disposição do Banco Central do Brasil e
> conservar pelo período mínimo de dez anos:
> I - as informações coletadas nos procedimentos destinados a conhecer os clientes [...]
> — Circular N° 3.978, Art. 67
```

Note that the question says "guardar" and "KYC", while the rule says "conservar" and "conhecer os
clientes". A small synonym layer bridges everyday and industry vocabulary to regulatory language.

## Corpus

Downloaded from the Central Bank of Brazil's public API (Brazilian legal texts are public domain):

| Regulation | Subject | Articles |
|---|---|---|
| Circular 3.978/2020 | AML/CFT policy, KYC, PEPs, beneficial owners, monitoring, record keeping | 72 |
| Resolução BCB 1/2020 | Pix payment scheme and its Regulation (annex numbered separately) | 226 |
| Resolução CMN 4.893/2021 | Cybersecurity policy, incident response, cloud outsourcing | 31 |

## How it works

```mermaid
flowchart LR
    A[BCB public API] --> B[Clean HTML<br/>split into articles<br/>annex numbered apart]
    B --> C[(Article index<br/>BM25)]
    Q[Question] --> E[Synonym expansion] --> C
    C --> T[Top articles]
    T --> X[Extractive answer<br/>offline]
    T --> L[LLM answer<br/>optional]
    L --> V{Every citation<br/>in retrieved set?}
    V -- no --> R[Rejected]
    V -- yes --> OK[Answer + citations]
```

- **Retrieval:** BM25 with accent folding, stopwords and light stemming. No embeddings, no external
  service, fully inspectable.
- **Extractive mode** (default, offline): the article's main sentence plus its most relevant
  paragraphs, each with its citation.
- **Generative mode** (optional, `ANTHROPIC_API_KEY`): the model answers only from the retrieved
  excerpts, and any answer that cites an article it was not given is rejected.

## Evaluation

15 hand-labelled questions with the article that answers them ([data/eval_questions.json](data/eval_questions.json)):

| Metric | Score |
|---|---|
| Correct article ranked first | 67% |
| Correct article in top 3 | 80% |
| Mean reciprocal rank | 0.73 |

Misses come from long, list-shaped articles (for example "what must the cybersecurity policy contain")
and broad questions. Next steps: hybrid retrieval with embeddings, and indexing paragraphs as well as articles.

## Run it

Install from [PyPI](https://pypi.org/project/regulatory-rag-assistant/) (the corpus ships inside the package):

```bash
pip install regulatory-rag-assistant
regrag "Quem é considerado pessoa exposta politicamente?"
regrag-eval                                  # retrieval quality on the labelled questions
regrag-fetch                                 # download a fresh corpus from the BCB API into ./data/corpus
```

Add `[llm]` to the install and set `ANTHROPIC_API_KEY` for generated answers; every citation is still
checked against the retrieved articles.

Or work from a clone:

```bash
git clone https://github.com/tavarestn/regulatory-rag-assistant.git
cd regulatory-rag-assistant
pip install -e ".[dev]"
pytest -q
```

> Informational only, not legal advice. Always check the consolidated text on the Central Bank website.

---
Built by **Antonio Tavares**: KYC, financial crime, data and AI automation.
