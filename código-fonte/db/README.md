## Scripts do banco (PostgreSQL 15 ou mais novo)

Rode no editor SQL do Supabase, nesta ordem:

1. `03_ddl.sql`: tabelas, gatilhos, visão e segurança. Só uma vez, num banco sem essas tabelas.
2. `04_dados.sql`: dados de teste, todos fictícios.
3. `05_testes.sql`: testa as regras. Sem erro, passou. Não grava nada.
