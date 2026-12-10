from __future__ import annotations

import pytest

from support_agent.kb import load_kb, parse_markdown, slugify
from support_agent.retrieval import BM25Index, is_relevant


@pytest.fixture(scope="module")
def index() -> BM25Index:
    return BM25Index(load_kb())


def test_chunk_ids_are_file_and_section():
    """@spec:AC-001 cada trecho da base tem um id citável no formato arquivo#seção"""
    chunks = parse_markdown("deploy", "# Deploy\n\n## Fazer um deploy\n\nRode `nimbus deploy`.\n")
    assert [c.id for c in chunks] == ["deploy#fazer-um-deploy"]
    assert slugify("Variáveis secretas") == "variaveis-secretas"


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        (
            "como defino uma variável de ambiente?",
            "variaveis-de-ambiente#definir-uma-variavel-de-ambiente",
        ),
        ("quanto custa o plano pro", "faturamento#planos-disponiveis"),
        ("quero voltar a versão anterior", "deploy#voltar-para-uma-versao-anterior"),
        ("por quanto tempo ficam os logs", "logs#por-quanto-tempo-os-logs-ficam-guardados"),
    ],
)
def test_covered_question_finds_the_right_section(index, question, expected):
    """@spec:AC-001 pergunta coberta pela documentação encontra o trecho certo entre os 3 primeiros"""
    results = index.search(question)
    assert is_relevant(results)
    assert expected in [r.chunk.id for r in results[:3]]


def test_uncovered_question_is_not_relevant(index):
    """@spec:AC-003 pergunta fora da documentação não passa no filtro de relevância"""
    assert not is_relevant(index.search("qual a cotação do dólar hoje?"))


def test_rewritten_query_recovers_relevance(index):
    """@spec:AC-004 palavras diferentes da documentação falham, a busca reformulada acerta"""
    assert not is_relevant(index.search("guardar token sem aparecer"))
    rewritten = index.search("variável secreta chave de api senha")
    assert is_relevant(rewritten)
    assert rewritten[0].chunk.id == "variaveis-de-ambiente#variaveis-secretas"


def test_one_shared_generic_word_is_not_enough(index):
    """@spec:AC-003 pergunta fora do escopo que só divide uma palavra genérica com a base não passa no filtro"""
    results = index.search("me passa uma receita de bolo de cenoura")
    assert results and results[0].coverage < 0.3
    assert not is_relevant(results)
