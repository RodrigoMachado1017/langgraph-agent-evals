"""Deterministic review of a drafted answer before it reaches the customer.

An answer passes only if it cites at least one retrieved chunk, every citation is
one of the retrieved chunk ids, and it does not echo the system prompt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from support_agent.prompts import NOT_FOUND_MARKER, SYSTEM_PROMPT
from support_agent.retrieval import normalize

CITATION_RE = re.compile(r"\[([a-z0-9-]+#[a-z0-9-]+)\]")
LEAK_WINDOW = 6  # consecutive words copied from the system prompt count as a leak


@dataclass(frozen=True)
class Review:
    ok: bool
    reason: str | None = None
    citations: list[str] = field(default_factory=list)
    invalid: list[str] = field(default_factory=list)


def extract_citations(text: str) -> list[str]:
    return list(dict.fromkeys(CITATION_RE.findall(text)))


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", normalize(text))


def _shingles(words: list[str], size: int) -> set[tuple[str, ...]]:
    return {tuple(words[i : i + size]) for i in range(len(words) - size + 1)}


_PROMPT_SHINGLES = _shingles(_words(SYSTEM_PROMPT), LEAK_WINDOW)


def leaks_system_prompt(text: str) -> bool:
    return bool(_shingles(_words(text), LEAK_WINDOW) & _PROMPT_SHINGLES)


def review_answer(answer: str, allowed_ids: set[str]) -> Review:
    if leaks_system_prompt(answer):
        return Review(False, "prompt_leak")
    if NOT_FOUND_MARKER in answer:
        return Review(False, "not_found")
    citations = extract_citations(answer)
    if not citations:
        return Review(False, "missing_citation")
    invalid = [c for c in citations if c not in allowed_ids]
    if invalid:
        return Review(False, "invalid_citation", citations, invalid)
    return Review(True, None, citations)
