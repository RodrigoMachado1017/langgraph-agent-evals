"""Lexical retrieval with BM25, in pure Python (no numpy, no embeddings).

The relevance gate is deterministic: a query is "covered" by the docs only if the
best chunk scores at least MIN_RELEVANT_SCORE and contains at least MIN_COVERAGE of
the query terms (one shared generic word is not enough). That gate decides between answering,
rewriting the query once, or admitting the docs do not cover the question.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

from support_agent.kb import Chunk

MIN_RELEVANT_SCORE = 2.0
MIN_COVERAGE = 0.3

STOPWORDS = frozenset(
    """
    a o as os um uma uns umas de do da dos das no na nos nas em por para pra com sem
    e ou que se como qual quais quando onde quanto quantos quantas meu minha seu sua
    eu voce voces ele ela isso isto esse essa este esta ao aos sao ser foi tem ter
    mais menos muito ja nao sim me te lhe faco fazer posso pode preciso quero gostaria
    sobre ate depois antes the is how
    """.split()
)


def normalize(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def stem(token: str) -> str:
    for suffix in ("coes", "cao", "mente", "es", "s"):
        if len(token) > len(suffix) + 3 and token.endswith(suffix):
            return token[: -len(suffix)]
    return token


def tokenize(text: str) -> list[str]:
    return [stem(t) for t in re.findall(r"[a-z0-9_]+", normalize(text)) if t not in STOPWORDS]


@dataclass(frozen=True)
class ScoredChunk:
    chunk: Chunk
    score: float
    coverage: float = 0.0


class BM25Index:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75) -> None:
        self.chunks = chunks
        self.k1, self.b = k1, b
        # Section and document titles count twice: they describe the chunk best.
        self._docs = [tokenize(f"{c.doc_title} {c.section} {c.section} {c.text}") for c in chunks]
        self._tf = [Counter(doc) for doc in self._docs]
        self._avg_len = sum(len(d) for d in self._docs) / len(self._docs)
        df: Counter[str] = Counter()
        for doc in self._docs:
            df.update(set(doc))
        n = len(self._docs)
        self._idf = {
            term: math.log(1 + (n - freq + 0.5) / (freq + 0.5)) for term, freq in df.items()
        }

    def _score(self, index: int, terms: list[str]) -> float:
        tf, length = self._tf[index], len(self._docs[index])
        score = 0.0
        for term in terms:
            freq = tf.get(term, 0)
            if freq:
                norm = freq + self.k1 * (1 - self.b + self.b * length / self._avg_len)
                score += self._idf[term] * freq * (self.k1 + 1) / norm
        return score

    def _coverage(self, index: int, terms: list[str]) -> float:
        tf = self._tf[index]
        return sum(1 for term in terms if term in tf) / len(terms)

    def search(self, query: str, k: int = 3) -> list[ScoredChunk]:
        terms = list(dict.fromkeys(tokenize(query)))
        if not terms:
            return []
        scored = [
            ScoredChunk(c, self._score(i, terms), self._coverage(i, terms))
            for i, c in enumerate(self.chunks)
        ]
        scored = [s for s in scored if s.score > 0]
        scored.sort(key=lambda s: s.score, reverse=True)
        return scored[:k]


def passes_gate(score: float, coverage: float) -> bool:
    return score >= MIN_RELEVANT_SCORE and coverage >= MIN_COVERAGE


def is_relevant(results: list[ScoredChunk]) -> bool:
    return bool(results) and passes_gate(results[0].score, results[0].coverage)
