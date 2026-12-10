# Banco de dados

## Criar um banco Postgres

Em Projeto > Banco de dados, clique em Criar Postgres. O Nimbus cria o banco e define a variável de ambiente `DATABASE_URL` no projeto automaticamente.

## Backups

O Nimbus faz backup diário do banco. No plano Pro os backups ficam guardados por 7 dias e no plano Equipe por 30 dias. O plano Grátis não tem backup.

## Restaurar um backup

Em Banco de dados > Backups, escolha a data e clique em Restaurar. A restauração cria um banco novo; o banco atual não é apagado.
