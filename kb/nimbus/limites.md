# Limites

## Tamanho do build

O resultado do build pode ter até 500 MB. Builds maiores falham com o erro `BUILD_TOO_LARGE`; remova dependências de desenvolvimento ou arquivos de teste do pacote final.

## Memória e CPU

No plano Grátis cada instância tem 512 MB de memória. No plano Pro, até 2 GB. Quando a aplicação passa do limite de memória, a instância é reiniciada e o evento aparece nos logs com o código `OOM_KILLED`.

## Tempo máximo de requisição

Cada requisição HTTP pode durar até 60 segundos. Requisições mais longas são encerradas com o erro 504; para tarefas demoradas, use uma fila e processe em segundo plano.
