# 1. Contexto

A NB Barbearia, identificada como Barber Point neste projeto, é um pequeno estabelecimento de cuidados
pessoais masculinos que oferece corte de cabelo, barba, lavagem e tintura. O atendimento depende da
disponibilidade dos barbeiros, da organização dos horários e da cobrança dos serviços.

## Problema

Hoje o cliente chega à barbearia, pergunta pela disponibilidade, espera quando preciso, é atendido e paga no
fim. Os agendamentos são tratados por WhatsApp ou telefone, sem uma agenda digital única. Os problemas
apontados no levantamento foram:

- demora nas respostas aos clientes;
- conflitos de horário;
- vagas ociosas depois de cancelamentos e faltas;
- demora no pagamento quando falta troco;
- falta de controle financeiro integrado.

Esses pontos fazem parte do diagnóstico inicial e ainda precisam ser validados com o estabelecimento.

## Objetivos

Objetivo geral: desenvolver um sistema web que organize o agendamento e o atendimento da barbearia.

Objetivos específicos:

- permitir que o cliente escolha serviços, barbeiro, data e horário sem depender de troca de mensagens;
- impedir dois atendimentos do mesmo barbeiro no mesmo horário;
- dar ao barbeiro uma agenda do dia, com confirmação dos atendimentos;
- registrar os pagamentos e mostrar o resumo financeiro do dia.

## Justificativa

Com o atendimento por mensagens, o barbeiro precisa parar o serviço para responder, e o cliente não sabe os
horários livres. Uma plataforma única reduz essa dependência e os desencontros de horário, além de deixar o
controle dos pagamentos em um só lugar.

## Público-alvo

- **Clientes da barbearia:** público masculino que usa o celular para se comunicar e quer marcar horário
  sem ligar nem esperar resposta.
- **Barbeiros:** atendem o dia todo e precisam consultar e atualizar a agenda em poucos toques.

As personas estão em [Especificação do Projeto](2-Especificação.md).
