### 3.3.2 Processo 2: Agendamento

O cliente escolhe os serviços, o barbeiro, a data e o horário, e confirma. Começa com o cliente logado e termina com o agendamento pendente e um código. Se o horário estiver ocupado, ele pode entrar na lista de espera.

##### Modelagem BPMN

Este processo é uma parte do modelo TO-BE completo do grupo.

![BPMN TO-BE](../imagem/bpmn-to-be.png)

##### Detalhamento das atividades

**Escolher serviços**

| Campo | Tipo | Restrições | Valor default |
|---|---|---|---|
| Serviços | Seleção múltipla | pelo menos um |  |

| Comandos | Destino | Tipo |
|---|---|---|
| Escolher barbeiro | Escolher barbeiro | default |

![Escolher serviços](../imagem/telas/servicos.png)

**Escolher data e horário**

| Campo | Tipo | Restrições | Valor default |
|---|---|---|---|
| Barbeiro | Seleção única | um |  |
| Data | Data | de hoje até um ano |  |
| Horário | Seleção única | de 30 em 30 minutos, dentro do expediente |  |

| Comandos | Destino | Tipo |
|---|---|---|
| Continuar | Confirmar | default |
| Voltar | Escolher barbeiro | cancel |

![Escolher data e horário](../imagem/telas/horario.png)

**Confirmar**

| Campo | Tipo | Restrições | Valor default |
|---|---|---|---|
| Forma de pagamento | Seleção única | Pix, Cartão ou Dinheiro | a preferida |
| Troco para | Número | só em dinheiro, no mínimo o total | vazio |
| Quem será atendido | Caixa de texto | até 60 caracteres | vazio |

| Comandos | Destino | Tipo |
|---|---|---|
| Confirmar agendamento | Agendamento enviado | default |
| Entrar na lista de espera | Meus agendamentos | default |
| Voltar | Data e horário | cancel |

![Confirmar](../imagem/telas/confirmar.png)
