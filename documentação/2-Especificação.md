# 2. Especificações do Projeto

A especificação parte do processo TO-BE (ver [Modelagem dos Processos](3-Modelagem-Processos-Negócio.md))
e das decisões tomadas na modelagem do banco.

## Personas

Personas fictícias, criadas para representar os dois perfis de uso.

**Lucas, 27 anos, cliente.** Trabalha em horário comercial e corta o cabelo a cada três semanas. Costuma
mandar mensagem à barbearia e só recebe resposta horas depois. Quer ver os horários livres e marcar na hora.

**André, 38 anos, barbeiro.** Atende o dia inteiro e responde mensagens entre um cliente e outro. Já marcou
duas pessoas no mesmo horário. Quer uma agenda que ele confira no celular e um resumo do que recebeu no dia.

## Histórias de Usuários

| EU COMO... | QUERO... | PARA... |
|---|---|---|
| Cliente | criar uma conta e entrar | agendar e acompanhar meus horários |
| Cliente | escolher serviços, barbeiro, data e hora | marcar sem depender de mensagem |
| Cliente | cancelar um agendamento | liberar o horário quando não puder ir |
| Cliente | entrar na lista de espera | conseguir um horário ocupado se ele vagar |
| Barbeiro | me cadastrar com o ID da barbearia | ter acesso à área restrita |
| Barbeiro | confirmar ou recusar pedidos | controlar minha agenda |
| Barbeiro | concluir o atendimento e registrar o pagamento | saber quanto recebi |
| Barbeiro | enviar lembrete pelo WhatsApp | reduzir faltas |

## Requisitos

Prioridade: **Alta** para o que está no processo TO-BE, **Média** para o que foi acrescentado a ele.

### Requisitos Funcionais

| ID | Descrição do Requisito | Prioridade | Implementado |
|---|---|---|---|
| RF-001 | Cadastro e login do cliente | Alta | Sim |
| RF-002 | Cadastro do barbeiro com ID da barbearia e login | Alta | Sim |
| RF-003 | Escolha de serviços, barbeiro, data e horário | Alta | Sim |
| RF-004 | Mostrar a disponibilidade e impedir conflito de horário | Alta | Sim |
| RF-005 | Barbeiro confirmar ou recusar o atendimento | Alta | Sim |
| RF-006 | Liberar e registrar o pagamento | Alta | Sim |
| RF-007 | Validar e-mail ou telefone no cadastro | Alta | Sim, por e-mail (quando o envio está configurado) |
| RF-008 | Barbeiro escolher os serviços que presta | Alta | Sim, no cadastro |
| RF-009 | Cadastrar meio e dados de pagamento | Alta | Em parte (só a forma preferida) |
| RF-010 | Cliente acompanhar e cancelar agendamentos | Média | Sim |
| RF-011 | Lista de espera | Média | Sim |
| RF-012 | Lembrete na tela e por WhatsApp | Média | Sim |
| RF-013 | Troco para pagamento em dinheiro | Média | Sim |
| RF-014 | Resumo financeiro com a taxa da barbearia | Média | Sim |

**RF-009:** o sistema não faz cobrança, só registra o pagamento. Por isso guarda apenas a forma preferida e
não pede dados de cartão nem de conta, que seriam um risco sem uso.

### Requisitos não Funcionais

| ID | Descrição do Requisito | Prioridade | Implementado |
|---|---|---|---|
| RNF-001 | Telas que se ajustam ao celular | Alta | Sim |
| RNF-002 | Senhas guardadas com hash (PBKDF2) | Alta | Sim |
| RNF-003 | Bloqueio depois de 5 tentativas erradas em 15 minutos | Média | Sim |
| RNF-004 | O banco recusar atendimentos sobrepostos | Alta | Sim |
| RNF-005 | Sessão com validade (30 dias cliente, 8 horas barbeiro) | Média | Sim |
| RNF-006 | Acesso por HTTPS | Média | Não |

## Restrições

| ID | Restrição |
|---|---|
| 01 | O projeto deve ser entregue até o fim do semestre |
| 02 | Uma única barbearia |
| 03 | O sistema roda localmente, sem publicação na internet |
| 04 | O pagamento é registrado, sem cobrança online |
