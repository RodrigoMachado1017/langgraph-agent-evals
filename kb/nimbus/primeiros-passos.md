# Primeiros passos no Nimbus

O Nimbus é uma plataforma fictícia de deploy de aplicações web. Esta documentação existe só para demonstrar o agente de suporte.

## Criar uma conta

Acesse o painel do Nimbus e cadastre-se com e-mail ou com a conta do GitHub. A confirmação do e-mail é obrigatória antes do primeiro deploy.

## Instalar a CLI

Instale a CLI com `npm install -g nimbus-cli` e faça login com `nimbus login`. A CLI pede um código de seis dígitos exibido no painel.

## Criar o primeiro projeto

Dentro da pasta da aplicação, rode `nimbus init`. O comando detecta a linguagem (Node.js, Python ou Go) e cria o arquivo `nimbus.toml` com as configurações do projeto.
