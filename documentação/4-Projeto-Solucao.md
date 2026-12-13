## 4. Projeto da Solução


## 4.1. Arquitetura da solução

```mermaid
flowchart LR
    N["Navegador<br>HTML, CSS e JavaScript"] -- "HTTP e JSON (/api)" --> S["Servidor Python<br>server.py e api/"]
    S -- "SQL (psycopg)" --> B[("PostgreSQL<br>Supabase")]
```

O navegador carrega as telas de `código-fonte/public/` e chama a API. O servidor confere a sessão, aplica as
regras e grava no banco. O banco também protege as regras principais: não aceita dois atendimentos
sobrepostos do mesmo barbeiro, e o RLS bloqueia o acesso pela API pública do Supabase.

| Módulo | Responsabilidade |
|---|---|
| `api/web.py` | rotas, sessão do pedido e arquivos das telas |
| `api/contas.py` | cadastro, login e sessão |
| `api/agendamentos.py` | agendar, cancelar e mudar a situação |
| `api/lista_espera.py` | entrar, desistir e reservar |
| `api/paineis.py` | agenda do barbeiro e horários do cliente |
| `public/js/` | telas e ações do navegador |


### 4.2. Protótipos de telas

As telas implementadas estão em [Interface do Sistema](6-Interface-Sistema.md).


## Diagrama de Classes

O sistema foi escrito em módulos com funções, sem classes de domínio, por isso o diagrama mostra a
dependência entre os módulos do servidor.

```mermaid
flowchart TD
    web[web.py] --> contas[contas.py]
    web --> agendamentos[agendamentos.py]
    web --> lista[lista_espera.py]
    web --> paineis[paineis.py]
    paineis --> agendamentos
    paineis --> lista
    lista --> agendamentos
    lista --> horarios[horarios.py]
    agendamentos --> horarios
    paineis --> horarios
    contas --> seguranca[seguranca.py]
    contas --> correio[correio.py]
    web --> seguranca
    contas --> banco[banco.py]
    agendamentos --> banco
    lista --> banco
    horarios --> banco
```

### 4.3. Modelo de dados

#### 4.3.1 Modelo ER

![Diagrama entidade-relacionamento](imagem/barberpoint-der.png)

Em amarelo, o que vai além do processo TO-BE.

#### 4.3.2 Esquema Relacional

Toda tabela tem `ID` como chave primária e os campos de auditoria (login, IP, data da alteração, versão,
status e data de criação). `*` marca coluna obrigatória.

| Tabela | Colunas | Chaves estrangeiras |
|---|---|---|
| TB_FORMA_PAGAMENTO | NM_NOME* | |
| TB_CLIENTE | NM_NOME*, NR_TELEFONE* | forma de pagamento preferida |
| TB_BARBEIRO | NM_NOME*, NR_TELEFONE* | |
| TB_USUARIO | DS_EMAIL*, DS_SENHA_HASH*, DS_SALT*, DT_HR_VALIDACAO | cliente ou barbeiro (só um) |
| TB_SESSAO | CD_TOKEN*, DT_HR_EXPIRACAO* | usuário* |
| TB_SERVICO | NM_NOME*, VL_PRECO*, NR_DURACAO_MINUTOS* | |
| TB_BARBEIRO_SERVICO | | barbeiro*, serviço* |
| TB_EXPEDIENTE | NR_DIA_SEMANA*, HR_INICIO*, HR_FIM* | barbeiro* |
| TB_AGENDAMENTO | CD_AGENDAMENTO*, DT_HR_INICIO*, DT_HR_FIM*, DC_SITUACAO*, NM_ATENDIDO, VL_TROCO_PARA | cliente*, barbeiro*, forma de pagamento* |
| TB_AGENDAMENTO_SERVICO | VL_PRECO_COBRADO*, NR_DURACAO_MINUTOS* | agendamento*, serviço* |
| TB_PAGAMENTO | DC_SITUACAO*, PC_TAXA*, DT_HR_PAGAMENTO | agendamento*, forma de pagamento usada |
| TB_LISTA_ESPERA | DT_HR_DESEJADA*, DC_SITUACAO*, NM_ATENDIDO, VL_TROCO_PARA | cliente*, barbeiro*, forma de pagamento*, agendamento |
| TB_LISTA_ESPERA_SERVICO | | lista de espera*, serviço* |

A visão `VW_PAGAMENTO` calcula valor bruto, taxa e líquido de cada pagamento.

#### 4.3.3 Modelo Físico

Os scripts estão em [`código-fonte/db/`](../código-fonte/db/): `03_ddl.sql` (estrutura), `04_dados.sql`
(dados fictícios) e `05_testes.sql` (testes das regras).


### 4.4. Tecnologias

| **Dimensão** | **Tecnologia** |
| --- | --- |
| SGBD | PostgreSQL (Supabase) |
| Front end | HTML, CSS e JavaScript puro, em módulos |
| Back end | Python 3.9+ (`http.server`) com o driver `psycopg` |
| Execução | local, com `python server.py` (sem publicação na internet) |

Um agendamento percorre: tela no navegador → `POST /api/agendamentos` → conferência da sessão e das regras no
servidor → gravação no PostgreSQL → resposta com o código → tela de confirmação.
