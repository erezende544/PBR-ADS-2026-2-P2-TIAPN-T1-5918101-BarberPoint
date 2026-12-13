### 3.3.1 Processo 1: Cadastro e acesso

Cliente e barbeiro criam a conta ou entram. Começa na página inicial e termina na área de cada um. O barbeiro precisa do ID da barbearia para se cadastrar. A validação do e-mail ou telefone, prevista no TO-BE, não foi implementada.

##### Modelagem BPMN

Este processo é uma parte do modelo TO-BE completo do grupo.

![BPMN TO-BE](../imagem/bpmn-to-be.png)

##### Detalhamento das atividades

**Criar conta**

| Campo | Tipo | Restrições | Valor default |
|---|---|---|---|
| ID da barbearia (barbeiro) | Caixa de texto | igual ao configurado |  |
| Nome | Caixa de texto | 2 a 60 caracteres (cliente) |  |
| Telefone | Caixa de texto | DDD e número |  |
| E-mail | Caixa de texto | formato de e-mail, único |  |
| Senha e confirmação | Caixa de texto | mínimo de 6 caracteres |  |
| Forma de pagamento (cliente) | Seleção única | Pix, Cartão ou Dinheiro | Pix |

| Comandos | Destino | Tipo |
|---|---|---|
| Cadastrar | Área da conta | default |
| Já tenho conta | Entrar | default |

![Criar conta](../imagem/telas/conta.png)

**Entrar**

| Campo | Tipo | Restrições | Valor default |
|---|---|---|---|
| E-mail | Caixa de texto | formato de e-mail |  |
| Senha | Caixa de texto |  |  |

| Comandos | Destino | Tipo |
|---|---|---|
| Entrar | Área da conta | default |
| Criar conta | Criar conta | default |
| Voltar | Página inicial | cancel |

![Entrar](../imagem/telas/entrar.png)
