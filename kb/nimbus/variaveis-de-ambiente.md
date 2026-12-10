# Variáveis de ambiente

## Definir uma variável de ambiente

Use `nimbus env set NOME=valor` para definir uma variável de ambiente no projeto. A variável vale para todos os ambientes, a menos que você informe `--ambiente producao` ou `--ambiente preview`.

## Variáveis secretas

Valores sensíveis, como chaves de API e senhas, devem ser definidos com `nimbus env set --secreta NOME=valor`. Variáveis secretas ficam criptografadas, não aparecem no painel depois de salvas e não são enviadas para os logs.

## Quando a mudança vale

Uma variável nova ou alterada só passa a valer no próximo deploy. Para aplicar sem mudar o código, rode `nimbus redeploy`.

## Listar e remover variáveis

`nimbus env list` mostra os nomes das variáveis do projeto. `nimbus env rm NOME` remove uma variável; a remoção também só vale no próximo deploy.
