# Domínios

## Adicionar um domínio próprio

Em Projeto > Domínios, clique em Adicionar e informe o domínio. O painel mostra o registro DNS que precisa ser criado no seu provedor: um CNAME apontando para `cname.nimbus.app`.

## Certificado HTTPS

O certificado HTTPS é emitido automaticamente depois que o DNS propaga, o que costuma levar até 1 hora. Não é preciso comprar certificado.

## Domínio raiz

Para o domínio raiz (sem `www`), use um registro ALIAS ou ANAME, se o seu provedor oferecer. Se não oferecer, crie um registro A apontando para o IP exibido no painel.
