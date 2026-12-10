# Constituição — v1.1.0

<!--
  Princípios inegociáveis do projeto. Não são estilo: são restrições.
  P-xxx = princípio (código de rastreio, como US/AC/T).
  Níveis: [DEVE] obrigatório · [RECOMENDADO] forte · [PODE] permitido/explícito.
  Todo [DEVE] precisa de verificação executável — senão o audit acusa
  "princípio sem verificação" (PRINCIPIO_SEM_VERIFICACAO). Formatos:
    - verificação(gate): satisfeita pelo próprio audit (só p/ princípios "meta")
    - verificação(teste): @principle:P-xxx
    - verificação(proibido): `regex` em `glob`
    - verificação(obrigatório): `regex` em `glob`
-->

## P-001 [DEVE] Todo requisito tem prova executável

Nenhuma feature é declarada pronta sem o audit em modo CI sair limpo (exit 0).
Este princípio é verificado pelo próprio mecanismo do audit (AC_SEM_TESTE,
AC_SEM_PROVA, TASK_CONCLUIDA_SEM_PROVA) — não precisa de teste extra seu.

- verificação(gate): intrínseca ao audit

## P-002 [RECOMENDADO] Segredos nunca em código

Chaves e senhas vêm de variáveis de ambiente, nunca hard-coded.

- verificação(proibido): `(api[_-]?key|senha|password|token)\s*[:=]\s*['"][^'"]{8,}` em `src/**/*.py`

## P-003 [DEVE] Nada de projetos privados no repositório público

Nenhum código, dado ou nome de projeto privado (Radar de Repasse, Megan, CNF) entra no código nem na base de conhecimento.

- verificação(proibido): `[Rr]adar [Dd]e [Rr]epasse|[Rr]adarderepasse|[Mm]egan|CNF [Ss]olar` em `src/**/*.py`

## P-004 [DEVE] Teste e CI nunca chamam API externa

Os testes usam o modelo falso; só o eval disparado manualmente usa modelo real.

- verificação(proibido): `[Oo]pen[Rr]outer\.ai` em `tests/**/*.py`
