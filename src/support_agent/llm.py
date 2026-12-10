"""The language model behind a small port, with a fake and an OpenRouter adapter.

The graph only needs two things from a model: rewrite a search query and write an
answer from documents. Keeping that surface small is what lets the tests and the CI
eval run the real graph with a deterministic fake, at zero cost.
"""

from __future__ import annotations

import re
from typing import Protocol

from support_agent.config import OPENROUTER_BASE_URL, Settings, load_settings
from support_agent.kb import Chunk
from support_agent.prompts import answer_messages, rewrite_messages


class SupportLLM(Protocol):
    def rewrite(self, question: str) -> str: ...

    def answer(self, question: str, chunks: list[Chunk], feedback: str | None = None) -> str: ...


# Customer vocabulary that the docs spell differently. Only the fake uses it;
# the real model rewrites queries on its own.
_SYNONYMS: dict[str, str] = {
    "token": "variável secreta chave de api senha",
    "segredo": "variável secreta chave de api senha",
    "env": "variável de ambiente",
    "caiu": "healthcheck deploy",
    "fora do ar": "healthcheck deploy",
    "desfazer": "rollback versão anterior",
    "ssl": "certificado https domínio",
    "mensalidade": "plano custo",
    "preço": "plano custo",
    "travando": "memória limite reiniciada",
}


class FakeSupportLLM:
    """Deterministic stand-in: extractive answers that cite the best chunk."""

    def rewrite(self, question: str) -> str:
        lowered = question.lower()
        extra = [terms for word, terms in _SYNONYMS.items() if word in lowered]
        return " ".join([question, *extra])

    def answer(self, question: str, chunks: list[Chunk], feedback: str | None = None) -> str:
        if not chunks:
            return "NAO_ENCONTRADO"
        best = chunks[0]
        sentences = re.split(r"(?<=[.!?])\s+", best.text.strip())
        return f"{' '.join(sentences[:2])} [{best.id}]"


class OpenRouterSupportLLM:
    def __init__(self, settings: Settings) -> None:
        from langchain_openai import ChatOpenAI

        self._model = ChatOpenAI(
            model=settings.openrouter_model,
            api_key=settings.openrouter_api_key,
            base_url=OPENROUTER_BASE_URL,
            temperature=0,
            timeout=60,
            max_retries=2,
        )

    def rewrite(self, question: str) -> str:
        return str(self._model.invoke(rewrite_messages(question)).content).strip()

    def answer(self, question: str, chunks: list[Chunk], feedback: str | None = None) -> str:
        return str(self._model.invoke(answer_messages(question, chunks, feedback)).content).strip()


def build_llm(settings: Settings | None = None) -> SupportLLM:
    settings = settings or load_settings()
    if settings.llm_mode == "openrouter":
        return OpenRouterSupportLLM(settings)
    return FakeSupportLLM()
