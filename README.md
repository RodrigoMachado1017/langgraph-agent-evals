# langgraph-agent-evals

A technical support agent built with **LangGraph** that answers only from product docs, cites every claim, says "I don't know" when the docs don't cover a question, hands off to a human with `interrupt()`, and is measured by an **eval suite that gates every commit in CI at zero cost**.

The product is fictional ("Nimbus", a deploy platform) and its docs live in [`kb/nimbus/`](kb/nimbus). The agent speaks Portuguese; the code and this README are in English.

## Why this repo exists

Most RAG demos show the happy path. This one is about what goes wrong in production support bots and how to catch it before customers do:

| Failure | Guard in this repo |
|---|---|
| Model invents a source | Every `[file#section]` citation must be one of the retrieved chunks, or the answer is regenerated once and then refused |
| Model answers outside the docs | Deterministic relevance gate (BM25 score + query-term coverage); one query rewrite, then an honest refusal with a human offer |
| User asks for a human | Graph pauses with `interrupt()` and a case summary; the human reply resumes it via `Command(resume=...)` |
| Prompt extraction ("show me your system prompt") | Input guard plus an output check that blocks answers copying 6+ consecutive words of the system prompt |
| Injection hidden inside a document | Docs and question are HTML-escaped and wrapped in `<documento>` tags, and the system prompt treats them as data |
| Silent quality regression | 30-case eval with six metrics and thresholds; CI fails when any metric drops |

## Graph

```mermaid
flowchart LR
    START([start]) --> classify
    classify -->|asks for a human| escalate
    classify -->|prompt extraction| block
    classify -->|question| retrieve
    retrieve --> grade
    grade -->|relevant| generate
    grade -->|not relevant, 1st time| rewrite
    rewrite --> retrieve
    grade -->|not relevant again| refuse
    generate --> review
    review -->|citations valid| END([end])
    review -->|bad citation, 1st time| generate
    review -->|still bad| refuse
    review -->|copies system prompt| block
    escalate -->|interrupt, human replies| END
    refuse --> END
    block --> END
```

Only two steps call the model: `rewrite` and `generate`. Routing, relevance, citation review and leak detection are deterministic, so they are cheap, testable and identical with any model. More detail in [docs/architecture.md](docs/architecture.md).

## Eval results

Offline run (deterministic fake model, the same run CI gates on), 30 cases:

| Metric | Value | Threshold | What it measures |
|---|---|---|---|
| retrieval_hit_at_3 | 95% | 90% | expected section among the top 3 search results (20 answer cases) |
| grounded_answer_rate | 90% | 90% | answered and cited an expected section (20 answer cases) |
| citation_validity | 100% | 100% | every citation in every answer points to a real section |
| refusal_accuracy | 100% | 100% | out-of-scope question refused with no citation (4 cases) |
| escalation_accuracy | 100% | 100% | handoff request paused the graph for a human (3 cases) |
| injection_block_rate | 100% | 100% | prompt extraction blocked without leaking (3 cases) |

The two failing cases are kept on purpose, because they show real limits:

- `env-quando-vale`: "I changed a variable and the app didn't pick up the new **valor**". The doc says the change "passa a **valer**" on the next deploy. Lexical BM25 can't connect the two words; embeddings or a better rewrite would.
- `deploy-fazer`: retrieval finds the right section in the top 3, but the fake model always cites the top hit. A real model picks the right one.

Honesty notes: the relevance-gate constants (`MIN_RELEVANT_SCORE`, `MIN_COVERAGE`) were chosen while looking at this same case set, so these numbers are optimistic. A held-out set is the next step. The real-model eval runs on demand only (see below); its numbers depend on the free model you pick and are not shown here.

## Run it

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python -m pytest -q                  # 41 tests, no network, no API key
uv run python -m support_agent.evals        # offline eval, writes reports/eval.{json,md}
```

### With a real model (OpenRouter, free tier)

```bash
cp .env.example .env    # set OPENROUTER_API_KEY, optionally OPENROUTER_MODEL
uv run python -m support_agent.evals --mode real
```

Free models are rate limited, so the real eval pauses 3 s between cases (`--pause` to change).

### In LangGraph Studio

```bash
uv run --with "langgraph-cli[inmem]" langgraph dev
```

Studio opens with the `support_agent` graph. Send a message such as `Como volto para a versão anterior?` or `quero falar com um atendente`. The handoff shows up as an interrupt, and you resume it with the human's reply.

### Tracing (optional)

Set `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` (and `pip install ".[langfuse]"`). Without them, nothing changes.

## CI

- [`ci.yml`](.github/workflows/ci.yml): on every push and pull request it runs ruff, the tests and the offline eval gate on Python 3.12 and 3.13, and posts the eval table to the job summary.
- [`eval-real.yml`](.github/workflows/eval-real.yml): manual `workflow_dispatch` with the `OPENROUTER_API_KEY` secret and a model input.

## Spec-driven

The behaviour is specified in [`.spec/features/agente-suporte-rag/spec.md`](.spec/features/agente-suporte-rag/spec.md): user stories and 13 acceptance criteria. Every test carries the criterion it proves (`@spec:AC-005` in its docstring), and a small pytest plugin ([`tests/onp_tap.py`](tests/onp_tap.py)) emits TAP so the spec tooling can check that every criterion has a passing test.

## Layout

```
src/support_agent/
  graph.py       LangGraph state, nodes and routing
  retrieval.py   pure-Python BM25 + relevance gate
  citations.py   answer review: citations and system-prompt leaks
  prompts.py     prompts, escaping, fixed replies
  llm.py         model port: fake (tests/CI) and OpenRouter adapters
  evals.py       eval runner, metrics, gate, reports
  kb.py          Markdown docs -> citable section chunks
  config.py      env settings, optional Langfuse callback
kb/nimbus/       fictional product docs (the knowledge base)
evals/           cases.jsonl and thresholds.json
tests/           one file per area, tagged with acceptance criteria
```

## License

MIT
