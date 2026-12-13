### 3.3.4 Processo 4: Pagamento

Depois do atendimento, o barbeiro libera e registra o pagamento. No caso de Pix, o cliente vê a chave em Meus agendamentos. O sistema não faz cobrança: só registra a situação.

##### Modelagem BPMN

Este processo é uma parte do modelo TO-BE completo do grupo.

![BPMN TO-BE](../imagem/bpmn-to-be.png)

##### Detalhamento das atividades

**Concluir e liberar pagamento**

| Comandos | Destino | Tipo |
|---|---|---|
| Concluir e liberar pagamento | Pagamento liberado | default |

![Concluir e liberar pagamento](../imagem/telas/barbeiro.png)

**Registrar pagamento**

| Campo | Tipo | Restrições | Valor default |
|---|---|---|---|
| Forma usada | Seleção única | Pix, Cartão ou Dinheiro | a do agendamento |

| Comandos | Destino | Tipo |
|---|---|---|
| Registrar pagamento | Pagamento pago | default |

![Registrar pagamento](../imagem/telas/barbeiro-pago.png)
