# 8. Conclusão

O projeto levantou o processo atual da barbearia, propôs um processo com apoio de um sistema web e
implementou esse sistema: conta de cliente e de barbeiro, agendamento com bloqueio de horários sobrepostos,
agenda do barbeiro, lista de espera e registro dos pagamentos, com os dados em PostgreSQL.

## Limitações

- O sistema ainda não foi usado pela barbearia, então os ganhos esperados não foram medidos.
- O diagnóstico inicial precisa ser validado com o estabelecimento.
- O telefone não é validado, e não há recuperação de senha nem cobrança online.
- O servidor roda localmente e sem HTTPS.

## Próximos passos

- Validar o processo com a barbearia e testar o sistema com clientes.
- Permitir que o barbeiro altere os serviços e edite o expediente depois do cadastro.
- Confirmar o telefone e recuperar a senha.
- Publicar o sistema com HTTPS e gerar os gráficos dos indicadores com dados reais.
