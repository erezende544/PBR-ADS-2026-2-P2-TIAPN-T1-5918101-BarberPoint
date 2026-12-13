# Barber Point: sistema de agendamento para barbearia

Aplicação (front-end, back-end e banco de dados) que incorpora os processos do TO-BE mapeado e ataca os
problemas do AS-IS: agendamento por WhatsApp sem agenda central, conflitos de horário, vagas ociosas após
cancelamentos e faltas e demora no pagamento por falta de troco.

## Tecnologias
| Camada | Tecnologia |
|---|---|
| Front-end | HTML, CSS e JavaScript puro, em módulos (`public/`) |
| Back-end | Python 3.9+ (`http.server`), API REST em JSON (`server.py` e `api/`), driver `psycopg` |
| Banco de dados | PostgreSQL 15 ou mais novo, no Supabase (`db/`) |

## Organização
```
server.py            sobe o servidor
api/
  web.py             rotas, sessão do pedido e arquivos estáticos
  contas.py          cadastro, login e sessão
  agendamentos.py    criar, cancelar e mudar a situação
  lista_espera.py    entrar, desistir e reservar
  paineis.py         agenda do barbeiro e horários do cliente
  horarios.py        expediente e horários livres
  seguranca.py       senha, limite de tentativas, código e ID assinado
  correio.py         envio do código por e-mail
  banco.py, config.py, erros.py
public/
  index.html
  css/               um arquivo por área; celular.css por último
  js/
    app.js           início
    acoes.js         o que cada clique faz
    sincronizar.js   busca os dados do servidor
    desenho.js       escolhe a tela e redesenha
    telas/           capa, login, agendar, cliente e barbeiro
    api.js, estado.js, componentes.js, formato.js, telefone.js, config.js
db/                  scripts SQL
tests/               testes das regras
scripts/             utilitários
```

## Como executar

1. No Supabase, rode no editor SQL, nesta ordem: `db/03_ddl.sql`, `db/04_dados.sql` e `db/05_testes.sql`.
2. Copie `.env.example` para `.env` e preencha:
   - `DATABASE_URL`: no painel do Supabase, em **Connect** > **Direct** > **Session pooler**. A conexão direta
     (host `db.…`) só funciona em rede com IPv6. Use uma senha só com letras e números, para não quebrar a string. O usuário precisa ser o dono das tabelas (`postgres`), porque o RLS bloqueia os demais.
   - `SHOP_ID`: um código à sua escolha, pedido no cadastro de barbeiro. Vazio desliga o cadastro.
   - `SEGREDO_LISTA`: texto longo e aleatório que assina os ID da lista de espera. Sem ele, o servidor usa a
     `DATABASE_URL`, e trocar a senha ou o modo de conexão invalida os ID das telas já abertas.
3. Instale a dependência e suba o servidor:
   ```bash
   pip install -r requirements.txt
   python server.py
   # abra http://localhost:8000
   ```

Para confirmar o e-mail no cadastro, preencha também `SMTP_HOST`, `SMTP_PORT`, `SMTP_USUARIO` e `SMTP_SENHA`.
No Gmail: `smtp.gmail.com`, porta 587, com a verificação em duas etapas ligada e uma **senha de app**. Sem essas
linhas o cadastro não pede código.

O arquivo `.env` não vai para o Git. **Nunca coloque senha ou string de conexão em outro arquivo.**

O cliente cria a própria conta em "Sou cliente" > "Criar conta"; ela é obrigatória para agendar.

Os barbeiros dos dados de teste não têm senha. Para definir uma: `python scripts/definir_senha.py`
(e-mails `carlos@example.com`, `rafael@example.com` e `diego@example.com`). Um barbeiro novo se cadastra em
"Sou barbeiro" > "Criar conta", marca os serviços que faz e começa com o expediente de segunda a sábado,
das 9h às 12h e das 13h às 18h.

## Testes

Regras que não dependem do banco:
```bash
python -m unittest discover -s tests
```

## Processos do TO-BE implementados
| Processo mapeado | Onde está |
|---|---|
| Cadastro e login do cliente | Tela "Sou cliente" (senha com PBKDF2, sessão de 30 dias, forma de pagamento preferida) |
| Cliente seleciona serviços, barbeiro, data e horário | Tela "Agendar" |
| "Possui data e hora disponível?" | Horários ocupados riscados; o banco recusa atendimentos sobrepostos |
| Confirmar agendamento e avisar quando não há vaga | Código do agendamento; mensagem de horário ocupado |
| Cadastro e login do barbeiro com ID da barbearia | Tela "Sou barbeiro" (senha com PBKDF2, sessão de 8 horas) |
| Barbeiro confirma disponibilidade e atendimento | Agenda do barbeiro: Confirmar ou Recusar |
| Liberar e confirmar pagamento | "Concluir e liberar pagamento" e "Registrar pagamento", com a forma usada |
| Pagamento por Pix, cartão ou dinheiro | Passo 4 do agendamento |

Além do mapeado: lista de espera, lembretes (aviso na tela e botão de WhatsApp), troco, taxa de 20% da
barbearia (`TAXA`), expediente por barbeiro, duração por serviço e nome de quem será atendido.

## API (resumo)
Abertas: `GET /api/servicos`, `/api/barbeiros`, `/api/horarios?barbeiro=&data=` · `POST /api/cliente` (criar conta),
`/api/cadastro` (barbeiro), `/api/login`, `/api/logout` · `GET /api/me`.
O login recebe `papel` (`cliente` ou `barbeiro`) e recusa conta do outro tipo.
Cliente: `GET /api/meus` · `POST /api/agendamentos`, `/api/agendamentos/<codigo>/cancelar`, `/api/espera` ·
`DELETE /api/espera/<id>`.
Barbeiro: `GET /api/agenda?data=` · `POST /api/agendamentos/<codigo>/acao`.
Os dois, cada um no que é seu: `POST /api/espera/<id>/reservar`.

## Limitações
- Depois de 5 senhas ou IDs de barbearia errados, ou 5 cadastros de cliente com telefone ou e-mail já usado,
  o IP fica bloqueado por 15 minutos. A contagem fica na
  memória e zera quando o servidor reinicia. Atrás de um proxy, todos os acessos contam como um só IP.
- O telefone não é confirmado: alguém pode criar conta com o número de outra pessoa. O e-mail só é
  confirmado com o envio configurado.
- Código por e-mail: até 5 envios a cada 15 minutos por IP e por caixa de entrada; 5 códigos errados por IP ou
  10 por e-mail bloqueiam a conferência por 15 minutos.
- Telefone que já está no banco sem conta não pode se cadastrar; a barbearia precisa resolver.
- Não há recuperação nem troca de senha pelas telas.
- Lembretes automáticos e cobrança online não estão incluídos (o pagamento é registrado como situação).
- O servidor é o `http.server` do Python, sem HTTPS: serve para demonstração, não para uso em produção.

As telas estão em [Interface do Sistema](../documentação/6-Interface-Sistema.md).
