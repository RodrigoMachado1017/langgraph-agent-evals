# Plano de execução — agente-suporte-rag

> gerado por `onp-spec plano` em 2026-12-10 14:37 — NÃO edite à mão;
> mudou tasks.md ou a config? Regenere: `onp-spec plano agente-suporte-rag --sequencial`

## Resumo — o que vai acontecer

- **modo SEQUENCIAL (escolha do usuário)**: 8 tarefa(s) pendente(s), UMA APÓS A OUTRA, na árvore principal
- sem worktrees e sem paralelismo — cada tarefa roda numa janela de contexto limpa, na ordem do tasks.md
- tudo acontece na branch de trabalho `spec/agente-suporte-rag`; levar para a main é decisão sua

## Ordem de execução (uma tarefa após a outra)

| tarefa | título | modelo | esforço |
|---|---|---|---|
| T-001 | Projeto base, configuração e plugin de prova | `claude-sonnet-5-5` | medium |
| T-002 | Base de conhecimento Nimbus e busca BM25 | `claude-sonnet-5-5` | medium |
| T-003 | Porta do LLM, adaptadores e prompts | `claude-sonnet-5-5` | medium |
| T-004 | Citações e revisão da resposta | `claude-sonnet-5-5` | medium |
| T-005 | Grafo LangGraph e configuração do Studio | `claude-sonnet-5-5` | medium |
| T-006 | Evals com relatório e limites | `claude-sonnet-5-5` | medium |
| T-007 | CI e eval sob demanda no GitHub Actions | `claude-sonnet-5-5` | medium |
| T-008 | README em inglês com diagrama e números do eval | `claude-sonnet-5-5` | medium |

## Gestão de branches e commits

1. branch de trabalho `spec/agente-suporte-rag` criada do ponto atual (se ainda não existir)
2. as tarefas rodam nela mesma, na ordem — **1 tarefa = 1 commit** (`T-xxx feature: título`), marcada `[concluida]` só com trabalho feito
3. gate final na branch de trabalho: `onp-spec verify agente-suporte-rag` + `onp-spec audit --ci` — **exit 0 ou não está pronto**

## Como executar

### ▶ Execução — Claude Code headless

```bash
bash .spec/features/agente-suporte-rag/executar-tarefas.sh
```

Cada tarefa roda `claude -p` com **janela de contexto limpa**, na árvore principal,
uma após a outra, com `--model` e `--effort` já definidos por tarefa e permissões `acceptEdits`.
Os prompts exatos estão embutidos no script.
Logs: `../onp-worktrees/langgraph-agent-evals-agente-suporte-rag-logs/`.

### 📣 Acompanhamento — tabela + resumo no chat (a cada 1 min)

O script roda em **background**: o agente AVISA o usuário antes de iniciar e,
enquanto roda, posta no chat a cada ~1 minuto a **tabela de andamento** (qual
tarefa está rodando, qual não está, o que concluiu/falhou) junto com o
**resumo geral de andamento** (escrito por IA; sem IA, o motor resume). Ao
final, o usuário recebe o resumo completo da execução. A qualquer momento:

```bash
onp-spec resumo agente-suporte-rag --tabela   # a tabela de andamento
onp-spec resumo agente-suporte-rag            # o resumo em texto
```

