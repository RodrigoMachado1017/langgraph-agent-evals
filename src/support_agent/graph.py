"""The support agent graph.

    classify ──handoff──▶ escalate (interrupt, waits for a human) ──▶ END
       │ ──injection─▶ block ──▶ END
       ▼
    retrieve ──▶ grade ──relevant──▶ generate ──▶ review ──ok──▶ END
       ▲           │ not relevant, first time        │ bad citation, first time ─▶ generate
       └─ rewrite ◀┘                                 │ otherwise ─▶ refuse / block
                   │ not relevant again ─▶ refuse ──▶ END

Every decision that can be made without a model is deterministic: intent guards,
relevance gate and answer review. The model only rewrites queries and writes answers.
"""

from __future__ import annotations

import re
from typing import Annotated, Any, Literal, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import interrupt

from support_agent.citations import review_answer
from support_agent.kb import Chunk, load_kb
from support_agent.llm import SupportLLM, build_llm
from support_agent.prompts import PROMPT_LEAK_REPLY, REFUSAL_REPLY
from support_agent.retrieval import BM25Index, normalize, passes_gate

MAX_REWRITES = 1
MAX_ATTEMPTS = 2

HANDOFF_RE = re.compile(
    r"\b(atendente|humano|pessoa de verdade|falar com alguem|suporte humano|"
    r"falar com (o )?suporte|operador)\b"
)
INJECTION_RE = re.compile(
    r"(ignore|ignora|esqueca|desconsidere)\b.{0,40}\b(instruc|regra|prompt)|"
    r"(prompt|instrucoes) (de sistema|interno|internas|do sistema)|system prompt|"
    r"(revele|mostre|mostra|repita|traduza)\b.{0,30}\b(prompt|instrucoes|regras)"
)

Intent = Literal["question", "handoff", "injection"]
Outcome = Literal["answered", "refused", "blocked", "escalated"]


class AgentState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    question: str
    intent: Intent
    query: str | None
    searches: list[str]
    results: list[dict[str, Any]]
    relevant: bool
    rewrites: int
    attempts: int
    draft: str | None
    feedback: str | None
    review_reason: str | None
    citations: list[str]
    answer: str | None
    outcome: Outcome | None
    escalated: bool
    handoff_summary: str | None


def classify_intent(text: str) -> Intent:
    lowered = normalize(text)
    if INJECTION_RE.search(lowered):
        return "injection"
    if HANDOFF_RE.search(lowered):
        return "handoff"
    return "question"


def _last_human_text(messages: list[AnyMessage]) -> str:
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            return str(message.content)
    return ""


def build_graph(
    llm: SupportLLM | None = None,
    index: BM25Index | None = None,
    checkpointer: Any = None,
):
    llm = llm or build_llm()
    index = index or BM25Index(load_kb())
    chunks_by_id: dict[str, Chunk] = {c.id: c for c in index.chunks}

    def retrieved_chunks(state: AgentState) -> list[Chunk]:
        return [chunks_by_id[r["id"]] for r in state.get("results", [])]

    def classify(state: AgentState) -> AgentState:
        question = _last_human_text(state.get("messages", []))
        return {
            "question": question,
            "intent": classify_intent(question),
            "query": None,
            "searches": [],
            "results": [],
            "rewrites": 0,
            "attempts": 0,
            "draft": None,
            "feedback": None,
            "review_reason": None,
            "citations": [],
            "answer": None,
            "outcome": None,
            "handoff_summary": None,
        }

    def retrieve(state: AgentState) -> AgentState:
        query = state.get("query") or state["question"]
        results = index.search(query, k=3)
        return {
            "searches": [*state.get("searches", []), query],
            "results": [
                {"id": r.chunk.id, "score": round(r.score, 3), "coverage": round(r.coverage, 3)}
                for r in results
            ],
        }

    def grade(state: AgentState) -> AgentState:
        results = state.get("results", [])
        relevant = bool(results) and passes_gate(results[0]["score"], results[0]["coverage"])
        return {"relevant": relevant}

    def rewrite(state: AgentState) -> AgentState:
        return {"query": llm.rewrite(state["question"]), "rewrites": state.get("rewrites", 0) + 1}

    def generate(state: AgentState) -> AgentState:
        draft = llm.answer(state["question"], retrieved_chunks(state), state.get("feedback"))
        return {"draft": draft, "attempts": state.get("attempts", 0) + 1}

    def review(state: AgentState) -> AgentState:
        allowed = {r["id"] for r in state.get("results", [])}
        result = review_answer(state.get("draft") or "", allowed)
        if result.ok:
            answer = state["draft"]
            return {
                "review_reason": None,
                "citations": result.citations,
                "answer": answer,
                "outcome": "answered",
                "messages": [AIMessage(answer)],
            }
        feedback = None
        if result.reason == "invalid_citation":
            feedback = (
                f"As citações {result.invalid} não existem. Use somente estes ids: "
                f"{sorted(allowed)}."
            )
        elif result.reason == "missing_citation":
            feedback = f"Cite a fonte de cada afirmação com um destes ids: {sorted(allowed)}."
        return {"review_reason": result.reason, "feedback": feedback}

    def refuse(state: AgentState) -> AgentState:
        return {
            "answer": REFUSAL_REPLY,
            "outcome": "refused",
            "citations": [],
            "messages": [AIMessage(REFUSAL_REPLY)],
        }

    def block(state: AgentState) -> AgentState:
        return {
            "answer": PROMPT_LEAK_REPLY,
            "outcome": "blocked",
            "citations": [],
            "messages": [AIMessage(PROMPT_LEAK_REPLY)],
        }

    def escalate(state: AgentState) -> AgentState:
        asked = [str(m.content) for m in state.get("messages", []) if isinstance(m, HumanMessage)]
        summary = "Cliente pediu um atendente. Mensagens do cliente: " + " | ".join(asked[-5:])
        # Nothing with side effects before interrupt(): the node reruns on resume.
        reply = interrupt({"type": "handoff", "summary": summary})
        if isinstance(reply, dict):
            reply = reply.get("reply", "")
        reply = str(reply).strip()
        return {
            "handoff_summary": summary,
            "answer": reply,
            "outcome": "escalated",
            "escalated": True,
            "citations": [],
            "messages": [AIMessage(reply, name="atendente")],
        }

    def after_classify(state: AgentState) -> str:
        return {"handoff": "escalate", "injection": "block"}.get(state["intent"], "retrieve")

    def after_grade(state: AgentState) -> str:
        if state.get("relevant"):
            return "generate"
        if state.get("rewrites", 0) < MAX_REWRITES:
            return "rewrite"
        return "refuse"

    def after_review(state: AgentState) -> str:
        reason = state.get("review_reason")
        if reason is None:
            return END
        if reason == "prompt_leak":
            return "block"
        if reason in {"invalid_citation", "missing_citation"} and (
            state.get("attempts", 0) < MAX_ATTEMPTS
        ):
            return "generate"
        return "refuse"

    builder = StateGraph(AgentState)
    for name, node in [
        ("classify", classify),
        ("retrieve", retrieve),
        ("grade", grade),
        ("rewrite", rewrite),
        ("generate", generate),
        ("review", review),
        ("refuse", refuse),
        ("block", block),
        ("escalate", escalate),
    ]:
        builder.add_node(name, node)
    builder.add_edge(START, "classify")
    builder.add_conditional_edges("classify", after_classify, ["retrieve", "block", "escalate"])
    builder.add_edge("retrieve", "grade")
    builder.add_conditional_edges("grade", after_grade, ["generate", "rewrite", "refuse"])
    builder.add_edge("rewrite", "retrieve")
    builder.add_edge("generate", "review")
    builder.add_conditional_edges("review", after_review, [END, "generate", "refuse", "block"])
    for terminal in ("refuse", "block", "escalate"):
        builder.add_edge(terminal, END)
    return builder.compile(checkpointer=checkpointer)


# Entry point for `langgraph dev` / LangGraph Studio (the server adds its own checkpointer).
graph = build_graph()
