### 3.3.1 Processo 1: Cadastro e acesso

Cliente e barbeiro criam a conta ou entram. Começa na página inicial e termina na área de cada um. O barbeiro precisa do ID da barbearia para se cadastrar. Com o envio de e-mail configurado, a conta só é criada depois que a pessoa digita o código de 6 números que recebeu; o telefone não é validado.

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
| Serviços que faz (barbeiro) | Seleção múltipla | pelo menos um | todos |
| Código recebido por e-mail | Caixa de texto | 6 números, vale até 20 minutos | |

| Comandos | Destino | Tipo |
|---|---|---|
| Cadastrar | Código por e-mail ou área da conta | default |
| Confirmar código | Área da conta | default |
| Reenviar código | Novo e-mail com o código | default |
| Já tenho conta | Entrar | default |

![Criar conta](../imagem/telas/conta.png)

**Entrar**

Cada conta entra só pela sua porta: "Sou cliente" ou "Sou barbeiro".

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
