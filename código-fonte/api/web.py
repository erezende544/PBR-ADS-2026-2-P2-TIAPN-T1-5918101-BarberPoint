"""HTTP: recebe o pedido, confere quem está logado, chama a regra e responde."""

import json, sys
from http import cookies
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

import psycopg

from . import agendamentos, contas, lista_espera, paineis
from .banco import conectar, todos
from .config import PUBLICO
from .erros import Erro
from .horarios import horarios_do_dia, validar_data
from .seguranca import id_da_lista

CORPO_MAXIMO = 64 * 1024
TIPOS = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
}


class Pedido(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.despachar("GET")

    def do_POST(self):
        self.despachar("POST")

    def do_DELETE(self):
        self.despachar("DELETE")

    def despachar(self, metodo):
        try:
            self.tratar(metodo)
        except Erro as e:
            self.enviar(e.status, {"erro": e.msg})
        except (
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
            ArithmeticError,
            psycopg.DataError,
        ):
            self.enviar(400, {"erro": "Requisição inválida."})
        except psycopg.Error as e:
            print(
                f"Erro no banco: {type(e).__name__}: {e.diag.message_primary or 'sem conexão'}",
                file=sys.stderr,
            )
            self.enviar(500, {"erro": "Erro no banco de dados."})

    def tratar(self, metodo):
        u = urlparse(self.path)
        caminho = u.path
        qs = {k: v[0] for k, v in parse_qs(u.query).items()}
        if not caminho.startswith("/api/"):
            if metodo != "GET":
                raise Erro(405, "Método não permitido.")
            return self.estatico(caminho)
        corpo = {}
        if metodo in ("POST", "DELETE"):
            n = int(self.headers.get("Content-Length") or 0)
            # sem limite, um pedido só poderia encher a memória ou prender a thread
            if not 0 <= n <= CORPO_MAXIMO:
                raise Erro(413, "Requisição grande demais.")
            if n:
                corpo = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(corpo, dict):
                raise Erro(400, "Requisição inválida.")
        partes = caminho[5:].strip("/").split("/")
        with conectar() as c:
            r = self.rota(c, metodo, partes, qs, corpo)
        if r is not None:
            self.enviar(*r)

    def rota(self, c, m, s, qs, d):
        ip = self.client_address[0]
        if m == "GET" and s == ["servicos"]:
            return 200, todos(
                c,
                """SELECT id, nm_nome AS nome, vl_preco AS preco FROM tb_servico
                                     WHERE st_registro = 'ATIVO' ORDER BY id""",
            )
        if m == "GET" and s == ["barbeiros"]:
            return 200, todos(
                c,
                """SELECT b.id, b.nm_nome AS nome,
                          array_remove(array_agg(s.id_servico), NULL) AS servicos
                     FROM tb_barbeiro b
                     LEFT JOIN tb_barbeiro_servico s ON s.id_barbeiro = b.id AND s.st_registro = 'ATIVO'
                    WHERE b.st_registro = 'ATIVO'
                    GROUP BY b.id, b.nm_nome ORDER BY b.nm_nome""",
            )
        if m == "GET" and s == ["horarios"]:
            return 200, horarios_do_dia(
                c, int(qs.get("barbeiro", 0)), validar_data(qs.get("data", ""))
            )
        if m == "POST" and s == ["agendamentos"]:
            u = self.exigir(c, "cliente")
            return 201, {"codigo": agendamentos.criar_agendamento(c, d, u["id"], self.quem(c))[1]}
        if m == "POST" and s[0] == "agendamentos" and s[2:] in (["cancelar"], ["acao"]):
            return self.rota_situacao(c, s[1].upper(), s[2], d)
        if m == "POST" and s == ["espera"]:
            u = self.exigir(c, "cliente")
            return 201, {"id": lista_espera.entrar_na_lista(c, d, u["id"], self.quem(c))}
        if s[0] == "espera" and len(s) >= 2:
            resposta = self.rota_espera(c, m, s)
            if resposta:
                return resposta
        if m == "GET" and s == ["meus"]:
            return 200, paineis.meus_horarios(c, self.exigir(c, "cliente")["id"])
        if m == "POST" and s == ["cliente"]:
            return contas.cadastrar_cliente(c, d, ip)
        if m == "POST" and s == ["cadastro"]:
            return contas.cadastrar_barbeiro(c, d, ip)
        if m == "POST" and s == ["login"]:
            return contas.entrar(c, d, ip)
        if m == "POST" and s == ["logout"]:
            contas.sair(c, self.token())
            return 200, {"ok": True}
        if m == "GET" and s == ["me"]:
            u = self.usuario_logado(c)
            return 200, ({k: u[k] for k in ("id", "nome", "papel", "forma")} if u else None)
        if m == "GET" and s == ["agenda"]:
            data = validar_data(qs.get("data", ""))
            return 200, paineis.agenda_do_barbeiro(c, self.exigir(c, "barbeiro")["id"], data)
        raise Erro(404, "Rota não encontrada.")

    def rota_situacao(self, c, codigo, pedido, d):
        u = self.exigir(c, "cliente" if pedido == "cancelar" else "barbeiro")
        c.execute("SELECT 1 FROM tb_agendamento WHERE cd_agendamento = %s FOR UPDATE", (codigo,))
        a = agendamentos.agendamento_dict(c, codigo)
        if pedido == "cancelar":
            agendamentos.cancelar_pelo_cliente(c, a, u["id"], self.quem(c))
        else:
            if not a:
                raise Erro(404, "Agendamento não encontrado.")
            if a["barbeiro_id"] != u["id"]:
                raise Erro(403, "Este agendamento é de outro barbeiro.")
            agendamentos.acao_do_barbeiro(c, a, d.get("acao"), d.get("forma"), self.quem(c))
        return 200, {"ok": True}

    def rota_espera(self, c, m, s):
        u = self.usuario_logado(c)
        if not u:
            raise Erro(401, "Faça login.")
        eid = id_da_lista(s[1])
        e = lista_espera.espera_dict(c, eid, travar=True)
        if not e or u["id"] != e["cliente_id" if u["papel"] == "cliente" else "barbeiro_id"]:
            raise Erro(404, "Item não encontrado.")
        if m == "DELETE" and u["papel"] == "cliente":
            lista_espera.desistir(c, eid, self.quem(c))
            return 200, {"ok": True}
        if m == "POST" and s[2:] == ["reservar"]:
            return 201, {"codigo": lista_espera.reservar(c, eid, e, self.quem(c))}
        return None

    def token(self):
        ck = cookies.SimpleCookie(self.headers.get("Cookie", ""))
        return ck["bp_sess"].value if "bp_sess" in ck else ""

    def usuario_logado(self, c):
        """Dono da sessão: `id` é o do cliente ou o do barbeiro, conforme o `papel`."""
        u = contas.dono_da_sessao(c, self.token())
        # A aba diz de quem é a tela: se outra aba trocou de conta, o pedido não vale para a conta nova.
        conta = self.headers.get("X-Conta")
        return u if u and conta in (None, f"{u['papel']}:{u['id']}") else None

    def exigir(self, c, papel):
        u = self.usuario_logado(c)
        if not u or u["papel"] != papel:
            raise Erro(401, f"Faça login como {papel}.")
        return u

    def quem(self, c):
        """Login e IP gravados na auditoria."""
        u = self.usuario_logado(c)
        return (u["email"][:100] if u else None, self.client_address[0][:45])

    def enviar(self, status, obj, extra=None):
        corpo = json.dumps(obj, ensure_ascii=False, default=float).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corpo)

    def estatico(self, caminho):
        f = (PUBLICO / (caminho.lstrip("/") or "index.html")).resolve()
        if not f.is_relative_to(PUBLICO.resolve()) or not f.is_file():
            raise Erro(404, "Arquivo não encontrado.")
        corpo = f.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", TIPOS.get(f.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)
