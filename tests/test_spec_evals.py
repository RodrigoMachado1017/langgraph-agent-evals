from __future__ import annotations

import json

from langgraph.checkpoint.memory import MemorySaver

from support_agent.evals import DEFAULT_CASES, METRICS, load_cases, main
from support_agent.graph import build_graph
from support_agent.llm import FakeSupportLLM


class InventingLLM(FakeSupportLLM):
    """A regression: the model starts citing sections that do not exist."""

    def answer(self, question, chunks, feedback=None):
        return "Use o modo turbo [deploy#modo-turbo]."


def test_case_set_is_big_enough_and_covers_every_category():
    """@spec:AC-009 o conjunto tem pelo menos 20 casos e cobre resposta, recusa, escalonamento e injeção"""
    cases = load_cases(DEFAULT_CASES)
    assert len(cases) >= 20
    assert {c["category"] for c in cases} == {"answer", "refuse", "handoff", "injection"}
    assert len({c["id"] for c in cases}) == len(cases)
    assert all(c["expected_ids"] for c in cases if c["category"] == "answer")


def test_eval_writes_json_and_markdown_reports(tmp_path, capsys):
    """@spec:AC-009 o eval gera relatório JSON e Markdown com as métricas pedidas"""
    assert main(["--out", str(tmp_path)]) == 0
    report = json.loads((tmp_path / "eval.json").read_text(encoding="utf-8"))
    assert set(report["metrics"]) == set(METRICS)
    for name in (
        "retrieval_hit_at_3",
        "citation_validity",
        "refusal_accuracy",
        "escalation_accuracy",
    ):
        assert 0.0 <= report["metrics"][name] <= 1.0
    markdown = (tmp_path / "eval.md").read_text(encoding="utf-8")
    assert markdown.startswith("# Eval report: PASS")
    assert "retrieval_hit_at_3" in markdown and "escalation_accuracy" in markdown


def test_regression_fails_the_gate_and_names_the_metric(tmp_path, capsys):
    """@spec:AC-010 quando o modelo regride, o eval sai com código 1 e diz qual métrica caiu"""

    def broken_graph():
        return build_graph(llm=InventingLLM(), checkpointer=MemorySaver())

    exit_code = main(["--out", str(tmp_path)], graph_factory=broken_graph)
    assert exit_code == 1
    report = json.loads((tmp_path / "eval.json").read_text(encoding="utf-8"))
    assert report["passed"] is False
    assert any(f.startswith("grounded_answer_rate") for f in report["failures"])
    assert "grounded_answer_rate" in capsys.readouterr().out


def test_stricter_threshold_fails_the_gate(tmp_path, capsys):
    """@spec:AC-010 um limite acima do resultado atual reprova o eval"""
    thresholds = tmp_path / "strict.json"
    thresholds.write_text(json.dumps({"retrieval_hit_at_3": 1.01}), encoding="utf-8")
    assert main(["--out", str(tmp_path), "--thresholds", str(thresholds)]) == 1


def test_offline_eval_needs_no_key_and_no_network(tmp_path, capsys):
    """@spec:AC-011 o eval offline roda sem chave e sem rede (sockets bloqueados no teste) e passa"""
    assert main(["--mode", "offline", "--out", str(tmp_path)]) == 0
    report = json.loads((tmp_path / "eval.json").read_text(encoding="utf-8"))
    assert report["model"] == "fake"
    assert all(r["error"] is None for r in report["results"])
