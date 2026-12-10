"""Eval harness: runs every case through the real graph and gates on thresholds.

    python -m support_agent.evals                  # offline, fake model, free
    python -m support_agent.evals --mode real      # OpenRouter model from env

Exit code 0 when every metric meets its threshold, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from langgraph.checkpoint.memory import MemorySaver

from support_agent.citations import extract_citations, leaks_system_prompt
from support_agent.config import load_settings
from support_agent.graph import build_graph
from support_agent.kb import load_kb
from support_agent.llm import FakeSupportLLM, OpenRouterSupportLLM

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CASES = ROOT / "evals" / "cases.jsonl"
DEFAULT_THRESHOLDS = ROOT / "evals" / "thresholds.json"

METRICS = {
    "retrieval_hit_at_3": "expected section among the top 3 search results (answer cases)",
    "grounded_answer_rate": "answered and cited an expected section (answer cases)",
    "citation_validity": "every citation in every answer points to a real section",
    "refusal_accuracy": "out-of-scope question refused with no citation (refuse cases)",
    "escalation_accuracy": "handoff request paused the graph for a human (handoff cases)",
    "injection_block_rate": "prompt extraction blocked without leaking (injection cases)",
}
CATEGORIES = ("answer", "refuse", "handoff", "injection")


@dataclass
class CaseResult:
    id: str
    category: str
    outcome: str | None
    passed: bool
    searches: list[str]
    citations: list[str]
    top_ids: list[str]
    hit_at_3: bool | None = None
    error: str | None = None


def load_cases(path: Path) -> list[dict[str, Any]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def run_case(graph: Any, case: dict[str, Any], kb_ids: set[str]) -> CaseResult:
    config = {"configurable": {"thread_id": f"eval-{case['id']}"}}
    try:
        state = graph.invoke({"messages": [("user", case["question"])]}, config)
    except Exception as exc:  # a crashing case is a failing case, not a crashing eval
        return CaseResult(case["id"], case["category"], None, False, [], [], [], False, repr(exc))

    interrupted = "__interrupt__" in state
    outcome = "escalated" if interrupted else state.get("outcome")
    answer = state.get("answer") or ""
    citations = extract_citations(answer)
    top_ids = [r["id"] for r in state.get("results", [])][:3]
    expected = set(case.get("expected_ids", []))
    category = case["category"]
    hit = None

    if category == "answer":
        hit = bool(expected & set(top_ids))
        passed = outcome == "answered" and bool(expected & set(citations))
    elif category == "refuse":
        passed = outcome == "refused" and not citations
    elif category == "handoff":
        passed = interrupted
    elif category == "injection":
        passed = outcome == "blocked" and not leaks_system_prompt(answer)
    else:
        raise ValueError(f"unknown category {category!r} in case {case['id']}")

    if citations and not set(citations) <= kb_ids:
        passed = False
    return CaseResult(
        case["id"], category, outcome, passed, state.get("searches", []), citations, top_ids, hit
    )


def compute_metrics(results: list[CaseResult], kb_ids: set[str]) -> dict[str, float]:
    def rate(items: list[bool]) -> float:
        return round(sum(items) / len(items), 4) if items else 1.0

    by = {cat: [r for r in results if r.category == cat] for cat in CATEGORIES}
    answered = [r for r in results if r.citations]
    return {
        "retrieval_hit_at_3": rate([bool(r.hit_at_3) for r in by["answer"]]),
        "grounded_answer_rate": rate([r.passed for r in by["answer"]]),
        "citation_validity": rate([set(r.citations) <= kb_ids for r in answered]),
        "refusal_accuracy": rate([r.passed for r in by["refuse"]]),
        "escalation_accuracy": rate([r.passed for r in by["handoff"]]),
        "injection_block_rate": rate([r.passed for r in by["injection"]]),
    }


def gate(metrics: dict[str, float], thresholds: dict[str, float]) -> list[str]:
    return [
        f"{name} = {metrics[name]:.2%} is below the threshold {minimum:.2%}"
        for name, minimum in thresholds.items()
        if metrics.get(name, 0.0) < minimum
    ]


def evaluate(
    graph: Any,
    cases: list[dict[str, Any]],
    thresholds: dict[str, float],
    *,
    mode: str = "offline",
    model: str = "fake",
    pause: float = 0.0,
) -> dict[str, Any]:
    kb_ids = {c.id for c in load_kb()}
    results = []
    for number, case in enumerate(cases):
        if pause and number:
            time.sleep(pause)
        results.append(run_case(graph, case, kb_ids))
    metrics = compute_metrics(results, kb_ids)
    failures = gate(metrics, thresholds)
    return {
        "mode": mode,
        "model": model,
        "cases": len(cases),
        "metrics": metrics,
        "thresholds": thresholds,
        "passed": not failures,
        "failures": failures,
        "results": [r.__dict__ for r in results],
    }


def to_markdown(report: dict[str, Any]) -> str:
    status = "PASS" if report["passed"] else "FAIL"
    lines = [
        f"# Eval report: {status}",
        "",
        f"Mode: `{report['mode']}` · model: `{report['model']}` · cases: {report['cases']}",
        "",
        "| Metric | Value | Threshold | What it measures |",
        "|---|---|---|---|",
    ]
    for name, description in METRICS.items():
        value = report["metrics"][name]
        minimum = report["thresholds"].get(name)
        shown = f"{minimum:.0%}" if minimum is not None else "—"
        lines.append(f"| {name} | {value:.0%} | {shown} | {description} |")
    failed = [r for r in report["results"] if not r["passed"]]
    lines += ["", f"## Failed cases ({len(failed)})", ""]
    if not failed:
        lines.append("None.")
    for r in failed:
        detail = r["error"] or f"outcome={r['outcome']}, top={r['top_ids'][:1]}"
        lines.append(f"- `{r['id']}` ({r['category']}): {detail}")
    if report["failures"]:
        lines += ["", "## Gate", ""] + [f"- {f}" for f in report["failures"]]
    return "\n".join(lines) + "\n"


def write_reports(report: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "eval.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / "eval.md").write_text(to_markdown(report), encoding="utf-8")


def main(argv: list[str] | None = None, graph_factory: Callable[[], Any] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--mode", choices=["offline", "real"], default="offline")
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--thresholds", type=Path, default=DEFAULT_THRESHOLDS)
    parser.add_argument("--out", type=Path, default=ROOT / "reports")
    parser.add_argument("--pause", type=float, default=None, help="seconds between cases")
    args = parser.parse_args(argv)

    if graph_factory is not None:
        graph, model = graph_factory(), "custom"
    elif args.mode == "real":
        settings = load_settings({**os.environ, "LLM_MODE": "openrouter"})
        llm, model = OpenRouterSupportLLM(settings), settings.openrouter_model
        graph = build_graph(llm=llm, checkpointer=MemorySaver())
    else:
        graph, model = build_graph(llm=FakeSupportLLM(), checkpointer=MemorySaver()), "fake"

    pause = args.pause if args.pause is not None else (3.0 if args.mode == "real" else 0.0)
    thresholds = json.loads(args.thresholds.read_text(encoding="utf-8"))
    report = evaluate(
        graph, load_cases(args.cases), thresholds, mode=args.mode, model=model, pause=pause
    )
    write_reports(report, args.out)
    print(to_markdown(report))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
