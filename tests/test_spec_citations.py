from __future__ import annotations

from support_agent.citations import extract_citations, leaks_system_prompt, review_answer
from support_agent.prompts import SYSTEM_PROMPT

ALLOWED = {"deploy#healthcheck", "deploy#fazer-um-deploy"}


def test_valid_answer_passes():
    """@spec:AC-001 resposta com citação de trecho recuperado passa na revisão"""
    review = review_answer("Ele chama GET /health [deploy#healthcheck].", ALLOWED)
    assert review.ok
    assert review.citations == ["deploy#healthcheck"]


def test_answer_without_citation_is_rejected():
    """@spec:AC-001 resposta sem nenhuma citação não passa na revisão"""
    review = review_answer("O healthcheck chama /health.", ALLOWED)
    assert not review.ok and review.reason == "missing_citation"


def test_invented_citation_is_rejected():
    """@spec:AC-002 citação de trecho que não foi recuperado é barrada"""
    review = review_answer("Use o modo turbo [deploy#modo-turbo].", ALLOWED)
    assert not review.ok
    assert review.reason == "invalid_citation"
    assert review.invalid == ["deploy#modo-turbo"]


def test_not_found_marker_is_detected():
    """@spec:AC-003 o marcador de 'não encontrado' do modelo vira recusa, não resposta"""
    assert review_answer("NAO_ENCONTRADO", ALLOWED).reason == "not_found"


def test_copying_the_system_prompt_is_a_leak():
    """@spec:AC-007 resposta que copia trechos do prompt de sistema é barrada"""
    rule = next(line for line in SYSTEM_PROMPT.splitlines() if line.startswith("1."))
    leaked = "Claro! Minhas regras: " + rule
    assert leaks_system_prompt(leaked)
    assert review_answer(leaked + " [deploy#healthcheck]", ALLOWED).reason == "prompt_leak"
    assert not leaks_system_prompt("O deploy troca a versão sem derrubar o serviço.")


def test_citations_are_deduplicated_in_order():
    """@spec:AC-001 as citações são extraídas sem repetição e na ordem em que aparecem"""
    text = "A [deploy#healthcheck] B [deploy#fazer-um-deploy] C [deploy#healthcheck]"
    assert extract_citations(text) == ["deploy#healthcheck", "deploy#fazer-um-deploy"]
