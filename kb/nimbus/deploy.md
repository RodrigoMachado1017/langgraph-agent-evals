# Deploy

## Fazer um deploy

Rode `nimbus deploy` na pasta do projeto. O Nimbus constrói a aplicação, executa o healthcheck e só então troca a versão antiga pela nova, sem derrubar o serviço.

## Deploy automático pelo GitHub

Conecte o repositório em Projeto > Integrações > GitHub. Cada push na branch principal gera um deploy de produção, e cada pull request gera um ambiente de preview com URL própria.

## Healthcheck

Por padrão o Nimbus chama `GET /health` e espera resposta 200 em até 30 segundos. Se o healthcheck falhar, o deploy é cancelado e a versão anterior continua no ar. O caminho pode ser alterado no `nimbus.toml`, na chave `healthcheck_path`.

## Voltar para uma versão anterior

`nimbus rollback` volta para o deploy anterior em poucos segundos. Para escolher uma versão específica, use `nimbus rollback --deploy <id>`; os ids aparecem em `nimbus deploys`.
