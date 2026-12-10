# Tasks: Agente de suporte técnico com RAG e evals

> feature: agente-suporte-rag

## Projeto (inline)

- Pacote `src/support_agent/`, gerenciado com `uv`, Python 3.12+.
- O modelo de linguagem fica atrás de uma porta pequena (`SupportLLM`: classificar, reformular, responder). Há dois adaptadores: o falso, determinístico, usado em testes e no CI, e o OpenRouter, via `langchain-openai` com `base_url`.
- Guardas determinísticas rodam antes e depois do LLM: detecção de pedido de atendente, relevância por pontuação BM25, validação de citações e bloqueio de vazamento do prompt.
- Grafo: `classify` → (`escalate` | `retrieve`) → `grade` → (`rewrite` → `retrieve` | `generate` | `refuse`) → `review` → (`END` | `generate` uma vez | `refuse`). O nó `escalate` usa `interrupt()` e a resposta do atendente chega por `Command(resume=...)`.
- Eval: casos em `evals/cases.jsonl`, limites em `evals/thresholds.json`, relatório em `reports/eval.json` e `reports/eval.md`.

## T-001 — Projeto base, configuração e plugin de prova [concluida]
- Refs: US-007, AC-011, AC-013
- Arquivos: pyproject.toml, .env.example, .gitignore, src/support_agent/__init__.py, src/support_agent/config.py, tests/__init__.py, tests/onp_tap.py, tests/conftest.py, tests/test_spec_config.py
- Notas: o plugin TAP junta nodeid e docstring no título, para o `onp-spec verify` achar `@spec:AC-xxx`.

## T-002 — Base de conhecimento Nimbus e busca BM25 [concluida]
- Refs: US-001, AC-001, AC-004
- Arquivos: kb/nimbus/primeiros-passos.md, kb/nimbus/variaveis-de-ambiente.md, kb/nimbus/deploy.md, kb/nimbus/dominios.md, kb/nimbus/logs.md, kb/nimbus/banco-de-dados.md, kb/nimbus/faturamento.md, kb/nimbus/limites.md, src/support_agent/kb.py, src/support_agent/retrieval.py, tests/test_spec_retrieval.py
- Notas: trecho = seção `##` de um arquivo; id do trecho = `arquivo#secao`.

## T-003 — Porta do LLM, adaptadores e prompts [concluida]
- Refs: US-004, AC-007, AC-008, AC-011
- Arquivos: src/support_agent/llm.py, src/support_agent/prompts.py, tests/test_spec_prompts.py
- Notas: documentos entram no prompt dentro de `<documento id="...">`, com o texto escapado.

## T-004 — Citações e revisão da resposta [concluida]
- Refs: US-001, AC-001, AC-002, AC-007
- Arquivos: src/support_agent/citations.py, tests/test_spec_citations.py

## T-005 — Grafo LangGraph e configuração do Studio [concluida]
- Refs: US-001, US-002, US-003, US-004, US-006, AC-001, AC-002, AC-003, AC-004, AC-005, AC-006, AC-007, AC-008, AC-012
- Arquivos: src/support_agent/graph.py, langgraph.json, tests/test_spec_graph.py, tests/fixtures/kb_injection/faturamento.md
- Notas: depende de T-002, T-003 e T-004.

## T-006 — Evals com relatório e limites [concluida]
- Refs: US-005, AC-009, AC-010, AC-011
- Arquivos: src/support_agent/evals.py, evals/cases.jsonl, evals/thresholds.json, tests/test_spec_evals.py
- Notas: depende de T-005. CLI: `python -m support_agent.evals [--offline|--real] [--out reports]`.

## T-007 — CI e eval sob demanda no GitHub Actions [concluida]
- Refs: US-005, AC-011
- Arquivos: .github/workflows/ci.yml, .github/workflows/eval-real.yml
- Notas: o CI roda ruff, os testes e o eval offline; o eval real só roda por disparo manual, com o segredo `OPENROUTER_API_KEY`.

## T-008 — README em inglês com diagrama e números do eval [concluida]
- Refs: US-006, AC-012
- Arquivos: README.md, docs/architecture.md, LICENSE
- Notas: os números vêm do `reports/eval.md` gerado de verdade, nunca inventados.
