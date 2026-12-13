# 3. Modelagem dos Processos de Negócio

## 3.1. Modelagem da situação atual (AS-IS)

O atendimento é presencial: o cliente chega à barbearia, pergunta pela disponibilidade, aguarda se preciso,
recebe o serviço, paga e vai embora. Os agendamentos são feitos por WhatsApp ou telefone, sem agenda
central, o que causa atrasos nas respostas, conflitos de horário, vagas ociosas e demora no pagamento.

![BPMN AS-IS](imagem/bpmn-as-is.png)

## 3.2. Descrição geral da proposta (TO-BE)

Um site em que o cliente cria a conta, escolhe serviços, barbeiro, data e horário, e o barbeiro organiza a
agenda e libera o pagamento. A proposta reduz a dependência de mensagens individuais e os desencontros de
horário.

![BPMN TO-BE](imagem/bpmn-to-be.png)

### Limites da solução

- Valida o e-mail, por código, quando o envio está configurado; o telefone não é validado.
- O barbeiro escolhe os serviços no cadastro, mas não muda depois nem edita o expediente pelas telas.
- O pagamento é apenas registrado.

Lembretes, lista de espera e controle dos pagamentos foram discutidos no levantamento, mas não estão no
diagrama TO-BE. Os três foram implementados como complemento.

## 3.3. Modelagem dos processos

1. [Cadastro e acesso](processo/processo-1-cadastro-e-acesso.md)
2. [Agendamento](processo/processo-2-agendamento.md)
3. [Gestão da agenda](processo/processo-3-agenda-do-barbeiro.md)
4. [Pagamento](processo/processo-4-pagamento.md)
