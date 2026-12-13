"""Barber Point - back-end (Python 3 + PostgreSQL).
Serve o front-end estático e uma API JSON sobre o banco criado por db/03_ddl.sql.
Uso: defina DATABASE_URL (ambiente ou .env) e rode  python server.py  ->  http://localhost:8000
"""
import hashlib, hmac, json, os, re, secrets, sys, threading, time
from datetime import datetime, timedelta
from decimal import Decimal
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import psycopg
from psycopg import errors
from psycopg.rows import dict_row

BASE = Path(__file__).parent


def carregar_env():
    arquivo = BASE / ".env"
    if arquivo.is_file():
        for linha in arquivo.read_text(encoding="utf-8").splitlines():
            chave, sep, valor = linha.partition("=")
            if sep and not chave.strip().startswith("#") and valor.strip():
                os.environ.setdefault(chave.strip(), valor.strip().strip('"'))


carregar_env()
DATABASE_URL = os.environ.get("DATABASE_URL", "")
SHOP_ID = os.environ.get("SHOP_ID", "")          # código para cadastrar barbeiros; vazio desliga o cadastro
TAXA = float(os.environ.get("TAXA", "0.20"))     # taxa da barbearia (20%)
PORT = int(os.environ.get("PORT", "8000"))

FUSO = "America/Sao_Paulo"
HORAS = [f"{h:02d}:{m}" for h in range(9, 18) for m in ("00", "30")]
ALFA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
SESSAO_HORAS = 8                 # barbeiro
SESSAO_CLIENTE_HORAS = 24 * 30
MAX_ERROS, JANELA_SEGUNDOS = 5, 15 * 60      # tentativas erradas por IP antes de bloquear
# Sem coluna de código na lista de espera, o ID público leva uma assinatura para não ser adivinhado.
CHAVE_LISTA = hashlib.sha256(b"lista-de-espera|" + (os.environ.get("SEGREDO_LISTA") or DATABASE_URL).encode()).digest()

SITUACOES = {"PENDENTE": "pendente", "CONFIRMADO": "confirmado", "CONCLUIDO": "concluído",
             "CANCELADO": "cancelado", "RECUSADO": "recusado", "FALTOU": "faltou"}
ATIVOS = ["PENDENTE", "CONFIRMADO", "CONCLUIDO"]
PAGAMENTOS = {None: "aguardando", "LIBERADO": "liberado", "PAGO": "pago"}


class Erro(Exception):
    def __init__(self, status, msg):
        self.status, self.msg = status, msg


erros_por_chave, trava_erros = {}, threading.Lock()


def contar_tentativa(chave):
    """Conta a tentativa antes de conferir, para pedidos em paralelo não passarem do limite."""
    with trava_erros:
        agora = time.monotonic()
        recentes = [t for t in erros_por_chave.get(chave, []) if agora - t < JANELA_SEGUNDOS]
        erros_por_chave[chave] = recentes
        if len(recentes) >= MAX_ERROS:
            raise Erro(429, "Muitas tentativas erradas. Aguarde 15 minutos.")
        recentes.append(agora)


def tentativa_certa(chave):
    # Descarta só esta: acertar uma conta própria não zera os erros contra as outras.
    with trava_erros:
        if erros_por_chave.get(chave):
            erros_por_chave[chave].pop()


def conectar():
    # prepare_threshold=None: compatível com o pooler de transação do Supabase.
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, prepare_threshold=None)


def um(c, sql, *args):
    return c.execute(sql, args).fetchone()


def todos(c, sql, *args):
    return c.execute(sql, args).fetchall()


def hash_senha(senha, salt):
    return hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(salt), 120_000).hex()


def senha_confere(senha, usuario):
    try:
        return secrets.compare_digest(usuario["ds_senha_hash"], hash_senha(senha, usuario["ds_salt"]))
    except ValueError:      # usuários dos dados de teste não têm hash válido
        return False


def validar_data(data):
    try:
        return datetime.strptime(data, "%Y-%m-%d").date()
    except ValueError:
        raise Erro(400, "Data inválida.")


def id_publico(n):
    return f"{n}.{hmac.new(CHAVE_LISTA, str(n).encode(), hashlib.sha256).hexdigest()[:20]}"


def id_da_lista(publico):
    n = publico.partition(".")[0]
    if not n.isdigit() or not hmac.compare_digest(id_publico(int(n)).encode(), publico.encode()):
        raise Erro(404, "Item não encontrado.")
    return int(n)


def agendamento_dict(c, codigo):
    r = um(c, """
        SELECT a.id, a.id_cliente, a.id_barbeiro, a.dc_situacao, a.nm_atendido, a.vl_troco_para,
               to_char(a.dt_hr_inicio AT TIME ZONE %s, 'YYYY-MM-DD') AS data,
               to_char(a.dt_hr_inicio AT TIME ZONE %s, 'HH24:MI') AS hora,
               cl.nm_nome AS cliente, cl.nr_telefone AS telefone, b.nm_nome AS barbeiro,
               f.nm_nome AS forma, p.dc_situacao AS pagamento
          FROM tb_agendamento a
          JOIN tb_cliente cl ON cl.id = a.id_cliente
          JOIN tb_barbeiro b ON b.id = a.id_barbeiro
          JOIN tb_forma_pagamento f ON f.id = a.id_forma_pagamento
          LEFT JOIN tb_pagamento p ON p.id_agendamento = a.id AND p.st_registro <> 'EXCLUIDO'
         WHERE a.cd_agendamento = %s AND a.st_registro <> 'EXCLUIDO'""", FUSO, FUSO, codigo)
    if not r:
        return None
    sv = todos(c, """SELECT s.id, s.nm_nome AS nome, x.vl_preco_cobrado AS preco FROM tb_agendamento_servico x
        JOIN tb_servico s ON s.id = x.id_servico
        WHERE x.id_agendamento = %s AND x.st_registro <> 'EXCLUIDO' ORDER BY s.id""", r["id"])
    return {"id": r["id"], "codigo": codigo, "cliente_id": r["id_cliente"], "cliente": r["cliente"], "telefone": r["telefone"],
            "atendido": r["nm_atendido"], "barbeiro_id": r["id_barbeiro"], "barbeiro": r["barbeiro"],
            "data": r["data"], "hora": r["hora"], "status": SITUACOES[r["dc_situacao"]], "forma": r["forma"],
            "troco_para": r["vl_troco_para"], "pagamento": PAGAMENTOS[r["pagamento"]], "servicos": sv,
            "total": sum(s["preco"] for s in sv)}


def intervalos_ocupados(c, barbeiro_id, data):
    """Horários (início, fim) dos atendimentos ativos do barbeiro no dia, como 'HH:MM'."""
    return [(r["ini"], r["fim"]) for r in todos(c, """
        SELECT to_char(dt_hr_inicio AT TIME ZONE %s, 'HH24:MI') AS ini,
               to_char(dt_hr_fim AT TIME ZONE %s, 'HH24:MI') AS fim
          FROM tb_agendamento
         WHERE id_barbeiro = %s AND dc_situacao = ANY(%s) AND st_registro <> 'EXCLUIDO'
           AND (dt_hr_inicio AT TIME ZONE %s)::date = %s""", FUSO, FUSO, barbeiro_id, ATIVOS, FUSO, data)]


def expediente(c, barbeiro_id, data):
    return [(r["ini"], r["fim"]) for r in todos(c, """
        SELECT to_char(hr_inicio, 'HH24:MI') AS ini, to_char(hr_fim, 'HH24:MI') AS fim FROM tb_expediente
         WHERE id_barbeiro = %s AND nr_dia_semana = %s AND st_registro = 'ATIVO'""",
        barbeiro_id, data.isoweekday())]


def somar(hora, minutos):
    return (datetime.strptime(hora, "%H:%M") + timedelta(minutes=minutos)).strftime("%H:%M")


def horarios_do_dia(c, barbeiro_id, data):
    periodos, ocupados = expediente(c, barbeiro_id, data), intervalos_ocupados(c, barbeiro_id, data)
    dentro = [t for t in HORAS if any(i <= t and somar(t, 30) <= f for i, f in periodos)]
    return {"ocupados": [t for t in dentro if any(i < somar(t, 30) and t < f for i, f in ocupados)],
            "fora": [t for t in HORAS if t not in dentro]}


def validar_reserva(c, d):
    atendido = str(d.get("atendido") or "").strip() or None
    if atendido and len(atendido) > 60: raise Erro(400, "Nome de quem será atendido muito longo.")
    ids = sorted({int(i) for i in d.get("servicos", [])})
    servicos = todos(c, """SELECT id, vl_preco, nr_duracao_minutos FROM tb_servico
                            WHERE id = ANY(%s) AND st_registro = 'ATIVO' ORDER BY id""", ids)
    if not ids or len(servicos) != len(ids): raise Erro(400, "Escolha ao menos um serviço válido.")
    f = um(c, "SELECT id FROM tb_forma_pagamento WHERE nm_nome = %s AND st_registro = 'ATIVO'", d.get("forma"))
    if not f: raise Erro(400, "Forma de pagamento inválida.")
    barb = int(d.get("barbeiro_id") or 0)
    if not um(c, "SELECT 1 FROM tb_barbeiro WHERE id = %s AND st_registro = 'ATIVO'", barb):
        raise Erro(400, "Barbeiro inválido.")
    faz = um(c, """SELECT count(*) AS n FROM tb_barbeiro_servico
                    WHERE id_barbeiro = %s AND id_servico = ANY(%s) AND st_registro = 'ATIVO'""", barb, ids)["n"]
    if faz != len(ids): raise Erro(400, "Esse barbeiro não faz todos os serviços escolhidos.")
    data, hora = str(d.get("data", "")), str(d.get("hora", ""))
    dia = validar_data(data)
    fim = somar(hora, sum(s["nr_duracao_minutos"] for s in servicos)) if hora in HORAS else ""
    if not any(i <= hora and fim <= f_ and fim > hora for i, f_ in expediente(c, barb, dia)):
        raise Erro(400, "O atendimento não cabe no expediente nesse horário.")
    if um(c, "SELECT %s::timestamp AT TIME ZONE %s <= now() AS passou", f"{data} {hora}", FUSO)["passou"]:
        raise Erro(400, "Esse horário já passou.")
    troco = d.get("troco_para")
    troco = Decimal(str(float(troco))) if troco not in (None, "") else None
    if d.get("forma") != "Dinheiro": troco = None
    total = sum(s["vl_preco"] for s in servicos)
    if troco is not None and troco < total: raise Erro(400, "O valor para o troco precisa ser maior ou igual ao total.")
    return {"atendido": atendido, "servicos": servicos, "forma_id": f["id"],
            "barbeiro_id": barb, "inicio": f"{data} {hora}", "data": dia, "hora": hora, "fim": fim, "troco": troco}


def criar_agendamento(c, d, cliente, quem):
    """Grava o agendamento e os serviços na mesma transação. Devolve (id, código)."""
    v = validar_reserva(c, d)
    for _ in range(5):
        codigo = "".join(secrets.choice(ALFA) for _ in range(8))
        try:
            with c.transaction():
                aid = um(c, """
                    INSERT INTO tb_agendamento (cd_agendamento, id_cliente, id_barbeiro, id_forma_pagamento,
                           dt_hr_inicio, nm_atendido, vl_troco_para, cd_login_movimentacao, ip_movimentacao)
                    VALUES (%s, %s, %s, %s, %s::timestamp AT TIME ZONE %s, %s, %s, %s, %s) RETURNING id""",
                    codigo, cliente, v["barbeiro_id"], v["forma_id"], v["inicio"], FUSO,
                    v["atendido"], v["troco"], *quem)["id"]
                for s in v["servicos"]:
                    c.execute("""INSERT INTO tb_agendamento_servico (id_agendamento, id_servico, vl_preco_cobrado,
                                 nr_duracao_minutos, cd_login_movimentacao, ip_movimentacao)
                                 VALUES (%s, %s, %s, %s, %s, %s)""",
                              (aid, s["id"], s["vl_preco"], s["nr_duracao_minutos"], *quem))
            return aid, codigo
        except errors.ExclusionViolation:
            raise Erro(409, "Esse horário acabou de ser ocupado. Escolha outro ou entre na lista de espera.")
        except errors.UniqueViolation:
            continue
    raise Erro(500, "Não foi possível gerar o código. Tente de novo.")


def entrar_na_lista(c, d, cliente, quem):
    v = validar_reserva(c, d)
    eid = um(c, """INSERT INTO tb_lista_espera (id_cliente, id_barbeiro, id_forma_pagamento, dt_hr_desejada,
                   nm_atendido, vl_troco_para, cd_login_movimentacao, ip_movimentacao)
                   VALUES (%s, %s, %s, %s::timestamp AT TIME ZONE %s, %s, %s, %s, %s) RETURNING id""",
             cliente, v["barbeiro_id"], v["forma_id"], v["inicio"], FUSO, v["atendido"], v["troco"], *quem)["id"]
    for s in v["servicos"]:
        c.execute("""INSERT INTO tb_lista_espera_servico (id_lista_espera, id_servico, cd_login_movimentacao,
                     ip_movimentacao) VALUES (%s, %s, %s, %s)""", (eid, s["id"], *quem))
    return id_publico(eid)


def espera_dict(c, eid, travar=False):
    """Entrada da lista que ainda está aguardando, ou None."""
    r = um(c, """
        SELECT e.id, e.id_cliente, e.id_barbeiro, e.nm_atendido, e.vl_troco_para,
               to_char(e.dt_hr_desejada AT TIME ZONE %s, 'YYYY-MM-DD') AS data,
               to_char(e.dt_hr_desejada AT TIME ZONE %s, 'HH24:MI') AS hora,
               cl.nm_nome AS cliente, cl.nr_telefone AS telefone, f.nm_nome AS forma
          FROM tb_lista_espera e
          JOIN tb_cliente cl ON cl.id = e.id_cliente
          JOIN tb_forma_pagamento f ON f.id = e.id_forma_pagamento
         WHERE e.id = %s AND e.dc_situacao = 'AGUARDANDO' AND e.st_registro <> 'EXCLUIDO'"""
        + (" FOR UPDATE OF e" if travar else ""), FUSO, FUSO, eid)
    if not r:
        return None
    sv = todos(c, """SELECT s.id, s.nm_nome AS nome, s.vl_preco AS preco, s.nr_duracao_minutos AS minutos
        FROM tb_lista_espera_servico x JOIN tb_servico s ON s.id = x.id_servico
        WHERE x.id_lista_espera = %s AND x.st_registro <> 'EXCLUIDO' ORDER BY s.id""", eid)
    fim = somar(r["hora"], sum(s["minutos"] for s in sv))
    ocupado = any(i < fim and r["hora"] < f for i, f in intervalos_ocupados(c, r["id_barbeiro"], r["data"]))
    return {"id": id_publico(eid), "cliente_id": r["id_cliente"], "cliente": r["cliente"], "telefone": r["telefone"], "atendido": r["nm_atendido"],
            "barbeiro_id": r["id_barbeiro"], "data": r["data"], "hora": r["hora"], "forma": r["forma"],
            "troco_para": r["vl_troco_para"], "servicos": sv, "livre": not ocupado}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def enviar(self, status, obj, extra=None):
        body = json.dumps(obj, ensure_ascii=False, default=float).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)

    def token(self):
        ck = cookies.SimpleCookie(self.headers.get("Cookie", ""))
        return ck["bp_sess"].value if "bp_sess" in ck else ""

    def usuario_logado(self, c):
        """Dono da sessão: `id` é o do cliente ou o do barbeiro, conforme o `papel`."""
        u = um(c, """SELECT COALESCE(b.id, cl.id) AS id, COALESCE(b.nm_nome, cl.nm_nome) AS nome,
                   u.ds_email AS email, CASE WHEN b.id IS NULL THEN 'cliente' ELSE 'barbeiro' END AS papel,
                   f.nm_nome AS forma
              FROM tb_sessao s
              JOIN tb_usuario u ON u.id = s.id_usuario
              LEFT JOIN tb_barbeiro b ON b.id = u.id_barbeiro AND b.st_registro = 'ATIVO'
              LEFT JOIN tb_cliente cl ON cl.id = u.id_cliente AND cl.st_registro = 'ATIVO'
              LEFT JOIN tb_forma_pagamento f ON f.id = cl.id_forma_pagamento
             WHERE s.cd_token = %s AND s.dt_hr_expiracao > now() AND s.st_registro = 'ATIVO'
               AND u.st_registro = 'ATIVO' AND COALESCE(b.id, cl.id) IS NOT NULL""", self.token())
        # A aba diz de quem é a tela: se outra aba trocou de conta, o pedido não vale para a conta nova.
        conta = self.headers.get("X-Conta")
        return u if u and conta in (None, f"{u['papel']}:{u['id']}") else None

    def exigir(self, c, papel):
        u = self.usuario_logado(c)
        if not u or u["papel"] != papel: raise Erro(401, f"Faça login como {papel}.")
        return u

    def quem(self, c):
        """Login e IP gravados na auditoria."""
        u = self.usuario_logado(c)
        return (u["email"][:100] if u else None, self.client_address[0][:45])

    def tratar(self, metodo):
        u = urlparse(self.path); p = u.path; qs = {k: v[0] for k, v in parse_qs(u.query).items()}
        if not p.startswith("/api/"):
            if metodo != "GET": raise Erro(405, "Método não permitido.")
            return self.estatico(p)
        corpo = {}
        if metodo in ("POST", "DELETE"):
            n = int(self.headers.get("Content-Length") or 0)
            if n: corpo = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(corpo, dict): raise Erro(400, "Requisição inválida.")
        seg = p[5:].strip("/").split("/")
        with conectar() as c:
            r = self.rota(c, metodo, seg, qs, corpo)
        if r is not None: self.enviar(*r)

    def rota(self, c, m, s, qs, d):
        if m == "GET" and s == ["servicos"]:
            return 200, todos(c, """SELECT id, nm_nome AS nome, vl_preco AS preco FROM tb_servico
                                     WHERE st_registro = 'ATIVO' ORDER BY id""")
        if m == "GET" and s == ["barbeiros"]:
            return 200, todos(c, "SELECT id, nm_nome AS nome FROM tb_barbeiro WHERE st_registro = 'ATIVO' ORDER BY nm_nome")
        if m == "GET" and s == ["horarios"]:
            return 200, horarios_do_dia(c, int(qs.get("barbeiro", 0)), validar_data(qs.get("data", "")))
        if m == "POST" and s == ["agendamentos"]:
            u = self.exigir(c, "cliente")
            return 201, {"codigo": criar_agendamento(c, d, u["id"], self.quem(c))[1]}
        if m == "POST" and s[0] == "agendamentos" and s[2:] in (["cancelar"], ["acao"]):
            cod = s[1].upper()
            u = self.exigir(c, "cliente" if s[2] == "cancelar" else "barbeiro")
            c.execute("SELECT 1 FROM tb_agendamento WHERE cd_agendamento = %s FOR UPDATE", (cod,))
            a = agendamento_dict(c, cod)
            if s[2] == "cancelar":
                # o de outro cliente responde como inexistente, para o código não confirmar nada
                if not a or a["cliente_id"] != u["id"]: raise Erro(404, "Agendamento não encontrado.")
                if a["status"] not in ("pendente", "confirmado"): raise Erro(400, "Este agendamento não pode ser cancelado.")
                self.mudar_situacao(c, a, "CANCELADO", self.quem(c))
            else:
                if not a: raise Erro(404, "Agendamento não encontrado.")
                if a["barbeiro_id"] != u["id"]: raise Erro(403, "Este agendamento é de outro barbeiro.")
                self.acao(c, a, d.get("acao"), d.get("forma"))
            return 200, {"ok": True}
        if m == "POST" and s == ["espera"]:
            u = self.exigir(c, "cliente")
            return 201, {"id": entrar_na_lista(c, d, u["id"], self.quem(c))}
        if s[0] == "espera" and len(s) >= 2:
            u = self.usuario_logado(c)
            if not u: raise Erro(401, "Faça login.")
            eid = id_da_lista(s[1])
            e = espera_dict(c, eid, travar=True)
            if not e or u["id"] != e["cliente_id" if u["papel"] == "cliente" else "barbeiro_id"]:
                raise Erro(404, "Item não encontrado.")
            login, ip = self.quem(c)
            if m == "DELETE" and u["papel"] == "cliente":
                c.execute("""UPDATE tb_lista_espera SET dc_situacao = 'DESISTIU', cd_login_movimentacao = %s,
                             ip_movimentacao = %s WHERE id = %s""", (login, ip, eid))
                return 200, {"ok": True}
            if m == "POST" and s[2:] == ["reservar"]:
                aid, cod = criar_agendamento(c, {
                    "atendido": e["atendido"], "barbeiro_id": e["barbeiro_id"], "data": e["data"],
                    "hora": e["hora"], "servicos": [x["id"] for x in e["servicos"]], "forma": e["forma"],
                    "troco_para": e["troco_para"]}, e["cliente_id"], (login, ip))
                c.execute("""UPDATE tb_lista_espera SET dc_situacao = 'ATENDIDA', id_agendamento = %s,
                             cd_login_movimentacao = %s, ip_movimentacao = %s WHERE id = %s""", (aid, login, ip, eid))
                return 201, {"codigo": cod}
        if m == "GET" and s == ["meus"]:
            return 200, self.meus(c, self.exigir(c, "cliente")["id"])
        if m == "POST" and s == ["cliente"]:
            return self.cadastrar_cliente(c, d)
        if m == "POST" and s == ["cadastro"]:
            return self.cadastrar(c, d)
        if m == "POST" and s == ["login"]:
            chave = ("login", self.client_address[0])
            contar_tentativa(chave)
            u = um(c, """SELECT u.id, u.ds_email, u.ds_senha_hash, u.ds_salt, COALESCE(b.id, cl.id) AS dono,
                       COALESCE(b.nm_nome, cl.nm_nome) AS nome, f.nm_nome AS forma,
                       CASE WHEN b.id IS NULL THEN 'cliente' ELSE 'barbeiro' END AS papel
                  FROM tb_usuario u
                  LEFT JOIN tb_barbeiro b ON b.id = u.id_barbeiro AND b.st_registro = 'ATIVO'
                  LEFT JOIN tb_cliente cl ON cl.id = u.id_cliente AND cl.st_registro = 'ATIVO'
                  LEFT JOIN tb_forma_pagamento f ON f.id = cl.id_forma_pagamento
                 WHERE lower(u.ds_email) = lower(%s) AND u.st_registro = 'ATIVO'
                   AND COALESCE(b.id, cl.id) IS NOT NULL""", str(d.get("email", "")).strip())
            if not u or not senha_confere(str(d.get("senha", "")), u): raise Erro(401, "E-mail ou senha incorretos.")
            tentativa_certa(chave)
            return self.abrir_sessao(c, u["id"], u["dono"], u["nome"], u["ds_email"], u["papel"], u["forma"])
        if m == "POST" and s == ["logout"]:
            c.execute("DELETE FROM tb_sessao WHERE cd_token = %s", (self.token(),))
            return 200, {"ok": True}
        if m == "GET" and s == ["me"]:
            u = self.usuario_logado(c)
            return 200, ({k: u[k] for k in ("id", "nome", "papel", "forma")} if u else None)
        if m == "GET" and s == ["agenda"]:
            return 200, self.agenda(c, validar_data(qs.get("data", "")))
        raise Erro(404, "Rota não encontrada.")

    def agenda(self, c, data):
        b = self.exigir(c, "barbeiro")
        cods = [r["cd_agendamento"] for r in todos(c, """SELECT cd_agendamento FROM tb_agendamento
            WHERE id_barbeiro = %s AND (dt_hr_inicio AT TIME ZONE %s)::date = %s AND st_registro <> 'EXCLUIDO'
            ORDER BY dt_hr_inicio""", b["id"], FUSO, data)]
        ags = [agendamento_dict(c, x) for x in cods]
        esp = [espera_dict(c, r["id"]) for r in todos(c, """SELECT id FROM tb_lista_espera
            WHERE id_barbeiro = %s AND (dt_hr_desejada AT TIME ZONE %s)::date = %s AND dc_situacao = 'AGUARDANDO'
              AND st_registro <> 'EXCLUIDO' ORDER BY dt_hr_desejada""", b["id"], FUSO, data)]
        rs = um(c, """SELECT COALESCE(SUM(p.vl_bruto), 0) AS bruto, COALESCE(SUM(p.vl_taxa), 0) AS taxa,
                             COALESCE(SUM(p.vl_liquido), 0) AS liquido
            FROM vw_pagamento p JOIN tb_agendamento a ON a.id = p.id_agendamento
            WHERE p.dc_situacao = 'PAGO' AND a.st_registro <> 'EXCLUIDO' AND a.id_barbeiro = %s AND (a.dt_hr_inicio AT TIME ZONE %s)::date = %s""",
            b["id"], FUSO, data)
        h = horarios_do_dia(c, b["id"], data)
        return {"agendamentos": ags, "espera": esp,
                "ocupados": sum(1 for a in ags if a["status"] in ("pendente", "confirmado", "concluído")),
                "livres": len(HORAS) - len(h["fora"]) - len(h["ocupados"]),
                "resumo": {**rs, "taxa_percentual": TAXA}}

    def meus(self, c, cliente):
        cods = todos(c, """SELECT cd_agendamento FROM tb_agendamento
            WHERE id_cliente = %s AND st_registro <> 'EXCLUIDO' ORDER BY dt_hr_inicio DESC""", cliente)
        fila = todos(c, """SELECT id FROM tb_lista_espera
            WHERE id_cliente = %s AND dc_situacao = 'AGUARDANDO' AND st_registro <> 'EXCLUIDO'
            ORDER BY dt_hr_desejada""", cliente)
        return {"agendamentos": [agendamento_dict(c, r["cd_agendamento"]) for r in cods],
                "espera": [espera_dict(c, r["id"]) for r in fila]}

    def cadastrar_cliente(self, c, d):
        nome, email, senha = str(d.get("nome", "")).strip(), str(d.get("email", "")).strip().lower(), str(d.get("senha", ""))
        tel = re.sub(r"\D", "", str(d.get("telefone", "")))
        if len(nome) < 2 or len(nome) > 60: raise Erro(400, "Informe seu nome.")
        if len(tel) not in (10, 11): raise Erro(400, "Informe um telefone com DDD.")
        if len(email) > 254 or not re.match(r"^\S+@\S+\.\S+$", email): raise Erro(400, "Informe um e-mail válido.")
        if len(senha) < 6: raise Erro(400, "A senha precisa de 6+ caracteres.")
        f = um(c, "SELECT id, nm_nome FROM tb_forma_pagamento WHERE nm_nome = %s AND st_registro = 'ATIVO'", d.get("forma"))
        if not f: raise Erro(400, "Forma de pagamento inválida.")
        # Limita quem tenta descobrir quais telefones e e-mails já têm cadastro.
        chave = ("conta", self.client_address[0])
        contar_tentativa(chave)
        salt, quem = secrets.token_hex(16), (email[:100], self.client_address[0][:45])
        try:
            cid = um(c, """INSERT INTO tb_cliente (nm_nome, nr_telefone, id_forma_pagamento, cd_login_movimentacao,
                           ip_movimentacao) VALUES (%s, %s, %s, %s, %s) RETURNING id""", nome, tel, f["id"], *quem)["id"]
            uid = um(c, """INSERT INTO tb_usuario (ds_email, ds_senha_hash, ds_salt, id_cliente,
                           cd_login_movimentacao, ip_movimentacao) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
                     email, hash_senha(senha, salt), salt, cid, *quem)["id"]
        except errors.UniqueViolation as e:
            if e.diag.constraint_name == "uk_usuario_email": raise Erro(409, "E-mail já cadastrado.")
            raise Erro(409, "Este telefone já tem cadastro. Fale com a barbearia.")
        tentativa_certa(chave)
        return self.abrir_sessao(c, uid, cid, nome, email, "cliente", f["nm_nome"])

    def cadastrar(self, c, d):
        if not SHOP_ID: raise Erro(403, "O cadastro de barbeiro está desativado neste servidor.")
        chave = ("cadastro", self.client_address[0])
        contar_tentativa(chave)
        if not secrets.compare_digest(str(d.get("shop", "")).encode(), SHOP_ID.encode()):
            raise Erro(403, "ID da barbearia inválido.")
        tentativa_certa(chave)
        nome, email, senha = str(d.get("nome", "")).strip(), str(d.get("email", "")).strip().lower(), str(d.get("senha", ""))
        tel = re.sub(r"\D", "", str(d.get("telefone", "")))
        if not nome or len(nome) > 120 or len(email) > 254 or not re.match(r"^\S+@\S+\.\S+$", email):
            raise Erro(400, "Informe nome e e-mail válidos.")
        if len(tel) not in (10, 11): raise Erro(400, "Informe um telefone com DDD.")
        if len(senha) < 6: raise Erro(400, "A senha precisa de 6+ caracteres.")
        salt, quem = secrets.token_hex(16), (email[:100], self.client_address[0][:45])
        bid = um(c, """INSERT INTO tb_barbeiro (nm_nome, nr_telefone, cd_login_movimentacao, ip_movimentacao)
                       VALUES (%s, %s, %s, %s) RETURNING id""", nome, tel, *quem)["id"]
        try:
            uid = um(c, """INSERT INTO tb_usuario (ds_email, ds_senha_hash, ds_salt, id_barbeiro,
                           cd_login_movimentacao, ip_movimentacao) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
                     email, hash_senha(senha, salt), salt, bid, *quem)["id"]
        except errors.UniqueViolation:
            raise Erro(409, "E-mail já cadastrado.")
        # Sem serviços e expediente o barbeiro não poderia ser agendado: começa com todos, seg a sáb.
        c.execute("""INSERT INTO tb_barbeiro_servico (id_barbeiro, id_servico, cd_login_movimentacao, ip_movimentacao)
                     SELECT %s, id, %s, %s FROM tb_servico WHERE st_registro = 'ATIVO'""", (bid, *quem))
        c.execute("""INSERT INTO tb_expediente (id_barbeiro, nr_dia_semana, hr_inicio, hr_fim,
                     cd_login_movimentacao, ip_movimentacao)
                     SELECT %s, dia, p.inicio, p.fim, %s, %s FROM generate_series(1, 6) AS dia
                     CROSS JOIN (VALUES (time '09:00', time '12:00'), (time '13:00', time '18:00')) AS p(inicio, fim)""",
                  (bid, *quem))
        return self.abrir_sessao(c, uid, bid, nome, email, "barbeiro")

    def abrir_sessao(self, c, uid, dono, nome, email, papel, forma=None):
        t = secrets.token_urlsafe(32)
        horas = SESSAO_HORAS if papel == "barbeiro" else SESSAO_CLIENTE_HORAS
        c.execute("""INSERT INTO tb_sessao (id_usuario, cd_token, dt_hr_expiracao, cd_login_movimentacao,
                     ip_movimentacao) VALUES (%s, %s, now() + make_interval(hours => %s), %s, %s)""",
                  (uid, t, horas, email[:100], self.client_address[0][:45]))
        return 200, {"id": dono, "nome": nome, "papel": papel, "forma": forma}, {
            "Set-Cookie": f"bp_sess={t}; Path=/; HttpOnly; SameSite=Lax; Max-Age={horas * 3600}"}

    def mudar_situacao(self, c, a, situacao, quem):
        c.execute("""UPDATE tb_agendamento SET dc_situacao = %s, cd_login_movimentacao = %s, ip_movimentacao = %s
                     WHERE id = %s""", (situacao, *quem, a["id"]))

    def acao(self, c, a, acao, forma):
        st, quem = a["status"], self.quem(c)
        regras = {"confirmar": ("pendente", "CONFIRMADO"), "recusar": ("pendente", "RECUSADO"),
                  "cancelar": ("confirmado", "CANCELADO"), "faltou": ("confirmado", "FALTOU"),
                  "concluir": ("confirmado", "CONCLUIDO")}
        if acao in regras:
            de, para = regras[acao]
            if st != de: raise Erro(400, "Ação indisponível para este status.")
            self.mudar_situacao(c, a, para, quem)
            if acao == "concluir":
                c.execute("""INSERT INTO tb_pagamento (id_agendamento, pc_taxa, cd_login_movimentacao,
                             ip_movimentacao) VALUES (%s, %s, %s, %s)""", (a["id"], round(TAXA * 100, 2), *quem))
        elif acao == "pagar":
            if a["pagamento"] != "liberado": raise Erro(400, "Pagamento ainda não liberado.")
            f = um(c, "SELECT id FROM tb_forma_pagamento WHERE nm_nome = %s AND st_registro = 'ATIVO'",
                   forma or a["forma"])
            if not f: raise Erro(400, "Forma de pagamento inválida.")
            c.execute("""UPDATE tb_pagamento SET dc_situacao = 'PAGO', id_forma_pagamento = %s, dt_hr_pagamento = now(),
                         cd_login_movimentacao = %s, ip_movimentacao = %s
                         WHERE id_agendamento = %s AND st_registro <> 'EXCLUIDO'""", (f["id"], *quem, a["id"]))
        else: raise Erro(400, "Ação inválida.")

    def estatico(self, p):
        f = (BASE / "public" / (p.lstrip("/") or "index.html")).resolve()
        if not f.is_relative_to((BASE / "public").resolve()) or not f.is_file():
            raise Erro(404, "Arquivo não encontrado.")
        tipos = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml"}
        b = f.read_bytes()
        self.send_response(200); self.send_header("Content-Type", tipos.get(f.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def despachar(self, m):
        try: self.tratar(m)
        except Erro as e: self.enviar(e.status, {"erro": e.msg})
        except (ValueError, KeyError, TypeError, AttributeError, ArithmeticError, psycopg.DataError):
            self.enviar(400, {"erro": "Requisição inválida."})
        except psycopg.Error as e:
            print(f"Erro no banco: {type(e).__name__}: {e.diag.message_primary or 'sem conexão'}", file=sys.stderr)
            self.enviar(500, {"erro": "Erro no banco de dados."})

    def do_GET(self): self.despachar("GET")
    def do_POST(self): self.despachar("POST")
    def do_DELETE(self): self.despachar("DELETE")


if __name__ == "__main__":
    if not DATABASE_URL:
        sys.exit("Defina DATABASE_URL (variável de ambiente ou arquivo .env). Veja o README.")
    with conectar() as c:
        c.execute("SELECT 1 FROM tb_servico LIMIT 1")
    print(f"Barber Point em http://localhost:{PORT}")
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
