### 3.3.3 Processo 3: Gestão da agenda

O barbeiro vê os atendimentos do dia, confirma ou recusa os pedidos e acompanha a lista de espera. Começa no login do barbeiro e termina com o atendimento confirmado, recusado, cancelado ou marcado como falta.

##### Modelagem BPMN

Este processo é uma parte do modelo TO-BE completo do grupo.

![BPMN TO-BE](../imagem/bpmn-to-be.png)

##### Detalhamento das atividades

**Agenda do dia**

| Campo | Tipo | Restrições | Valor default |
|---|---|---|---|
| Dia | Seleção única | próximos dias de funcionamento | hoje |

| Comandos | Destino | Tipo |
|---|---|---|
| Confirmar | Agendamento confirmado | default |
| Recusar | Agendamento recusado | cancel |
| Cancelar | Agendamento cancelado | cancel |
| Faltou | Falta registrada | cancel |
| Lembrar no WhatsApp | WhatsApp | default |
| Reservar para o cliente da lista | Novo agendamento | default |

![Agenda do dia](../imagem/telas/barbeiro.png)
