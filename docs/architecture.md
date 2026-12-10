# Architecture and decisions

## State

`AgentState` (in `graph.py`) keeps the chat `messages` (with the `add_messages` reducer, so Studio's chat view works) plus a per-turn trace: `searches`, `results` (chunk id, BM25 score, coverage), `rewrites`, `attempts`, `review_reason`, `citations`, `outcome`. `classify` resets the per-turn fields at the start of every turn, so a thread can hold many questions. `escalated` is sticky for the whole conversation.

Results are stored as plain dicts (`id`, `score`, `coverage`), not chunk objects, so checkpoints stay small and JSON-serialisable. Nodes look chunks up by id.

## Decisions

**Deterministic guards around a small model surface.** The model port (`SupportLLM`) has two methods: `rewrite` and `answer`. Everything else is plain Python. That keeps the routing identical across models, makes every branch unit-testable, and lets CI run the whole graph with a fake model.

**BM25 instead of embeddings.** The knowledge base is small and technical (commands, error codes, plan names), where lexical match is strong. It needs no embedding provider, no vector DB and no numpy. The known cost is synonyms: see the `env-quando-vale` eval case.

**Relevance gate = score and coverage.** A high BM25 score from one rare shared word is not enough. The best chunk must also contain at least 30% of the query terms. Both constants were set on the current eval set, so the README calls the numbers optimistic.

**One rewrite, one regeneration.** Each retry is bounded (`MAX_REWRITES = 1`, `MAX_ATTEMPTS = 2`), so a bad question or a stubborn model ends in an honest refusal instead of a loop.

**Citations are checked, not trusted.** The review rejects an answer that has no citation, cites a chunk that wasn't retrieved, contains the not-found marker, or copies six consecutive words of the system prompt.

**Handoff via `interrupt()`.** The `escalate` node does nothing with side effects before `interrupt()`, because LangGraph reruns the node from the top on resume. The resume value may be a string or `{"reply": "..."}`.

**Untrusted text is data.** Retrieved docs and the user question are HTML-escaped before they are wrapped in tags, so a document can't close its own `<documento>` tag and smuggle instructions outside it (`tests/fixtures/kb_injection`).

## Out of scope

Real messaging channels (WhatsApp etc.), an HTTP API of its own, Docker images, embeddings. LangGraph Studio / `langgraph dev` is the interface.
