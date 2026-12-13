"""Cadastro, login e sessão de clientes e barbeiros."""

import re, secrets

from psycopg import errors

from .banco import todos, um
from .config import SESSAO_CLIENTE_HORAS, SESSAO_HORAS, SHOP_ID
from .erros import Erro
from .seguranca import contar_tentativa, hash_senha, senha_confere, tentativa_certa


def dono_da_sessao(c, token):
    """Dono da sessão: `id` é o do cliente ou o do barbeiro, conforme o `papel`."""
    return um(
        c,
        """SELECT COALESCE(b.id, cl.id) AS id, COALESCE(b.nm_nome, cl.nm_nome) AS nome,
               u.ds_email AS email, CASE WHEN b.id IS NULL THEN 'cliente' ELSE 'barbeiro' END AS papel,
               f.nm_nome AS forma
          FROM tb_sessao s
          JOIN tb_usuario u ON u.id = s.id_usuario
          LEFT JOIN tb_barbeiro b ON b.id = u.id_barbeiro AND b.st_registro = 'ATIVO'
          LEFT JOIN tb_cliente cl ON cl.id = u.id_cliente AND cl.st_registro = 'ATIVO'
          LEFT JOIN tb_forma_pagamento f ON f.id = cl.id_forma_pagamento
         WHERE s.cd_token = %s AND s.dt_hr_expiracao > now() AND s.st_registro = 'ATIVO'
           AND u.st_registro = 'ATIVO' AND COALESCE(b.id, cl.id) IS NOT NULL""",
        token,
    )


def entrar(c, d, ip):
    chave = ("login", ip)
    contar_tentativa(chave)
    u = um(
        c,
        """SELECT u.id, u.ds_email, u.ds_senha_hash, u.ds_salt, COALESCE(b.id, cl.id) AS dono,
               COALESCE(b.nm_nome, cl.nm_nome) AS nome, f.nm_nome AS forma,
               CASE WHEN b.id IS NULL THEN 'cliente' ELSE 'barbeiro' END AS papel
          FROM tb_usuario u
          LEFT JOIN tb_barbeiro b ON b.id = u.id_barbeiro AND b.st_registro = 'ATIVO'
          LEFT JOIN tb_cliente cl ON cl.id = u.id_cliente AND cl.st_registro = 'ATIVO'
          LEFT JOIN tb_forma_pagamento f ON f.id = cl.id_forma_pagamento
         WHERE lower(u.ds_email) = lower(%s) AND u.st_registro = 'ATIVO'
           AND COALESCE(b.id, cl.id) IS NOT NULL""",
        str(d.get("email", "")).strip(),
    )
    if not u or not senha_confere(str(d.get("senha", "")), u):
        raise Erro(401, "E-mail ou senha incorretos.")
    tentativa_certa(chave)
    return abrir_sessao(c, ip, u["id"], u["dono"], u["nome"], u["ds_email"], u["papel"], u["forma"])


def sair(c, token):
    c.execute("DELETE FROM tb_sessao WHERE cd_token = %s", (token,))


def cadastrar_cliente(c, d, ip):
    nome, email, senha = (
        str(d.get("nome", "")).strip(),
        str(d.get("email", "")).strip().lower(),
        str(d.get("senha", "")),
    )
    tel = re.sub(r"\D", "", str(d.get("telefone", "")))
    if len(nome) < 2 or len(nome) > 60:
        raise Erro(400, "Informe seu nome.")
    if len(tel) not in (10, 11):
        raise Erro(400, "Informe um telefone com DDD.")
    if len(email) > 254 or not re.match(r"^\S+@\S+\.\S+$", email):
        raise Erro(400, "Informe um e-mail válido.")
    if len(senha) < 6:
        raise Erro(400, "A senha precisa de 6+ caracteres.")
    f = um(
        c,
        "SELECT id, nm_nome FROM tb_forma_pagamento WHERE nm_nome = %s AND st_registro = 'ATIVO'",
        d.get("forma"),
    )
    if not f:
        raise Erro(400, "Forma de pagamento inválida.")
    # Limita quem tenta descobrir quais telefones e e-mails já têm cadastro.
    chave = ("conta", ip)
    contar_tentativa(chave)
    salt, quem = secrets.token_hex(16), (email[:100], ip[:45])
    try:
        cid = um(
            c,
            """INSERT INTO tb_cliente (nm_nome, nr_telefone, id_forma_pagamento, cd_login_movimentacao,
                       ip_movimentacao) VALUES (%s, %s, %s, %s, %s) RETURNING id""",
            nome,
            tel,
            f["id"],
            *quem,
        )["id"]
        uid = um(
            c,
            """INSERT INTO tb_usuario (ds_email, ds_senha_hash, ds_salt, id_cliente,
                       cd_login_movimentacao, ip_movimentacao) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
            email,
            hash_senha(senha, salt),
            salt,
            cid,
            *quem,
        )["id"]
    except errors.UniqueViolation as e:
        if e.diag.constraint_name == "uk_usuario_email":
            raise Erro(409, "E-mail já cadastrado.")
        raise Erro(409, "Este telefone já tem cadastro. Fale com a barbearia.")
    tentativa_certa(chave)
    return abrir_sessao(c, ip, uid, cid, nome, email, "cliente", f["nm_nome"])


def servicos_escolhidos(c, pedidos):
    """Os serviços que o barbeiro marcou no cadastro, conferidos no catálogo."""
    ids = sorted({int(i) for i in pedidos or []})
    if not ids:
        raise Erro(400, "Escolha ao menos um serviço que você faz.")
    validos = todos(c, "SELECT id FROM tb_servico WHERE id = ANY(%s) AND st_registro = 'ATIVO'", ids)
    if len(validos) != len(ids):
        raise Erro(400, "Serviço inválido.")
    return ids


def cadastrar_barbeiro(c, d, ip):
    if not SHOP_ID:
        raise Erro(403, "O cadastro de barbeiro está desativado neste servidor.")
    chave = ("cadastro", ip)
    contar_tentativa(chave)
    if not secrets.compare_digest(str(d.get("shop", "")).encode(), SHOP_ID.encode()):
        raise Erro(403, "ID da barbearia inválido.")
    tentativa_certa(chave)
    nome, email, senha = (
        str(d.get("nome", "")).strip(),
        str(d.get("email", "")).strip().lower(),
        str(d.get("senha", "")),
    )
    tel = re.sub(r"\D", "", str(d.get("telefone", "")))
    if not nome or len(nome) > 120 or len(email) > 254 or not re.match(r"^\S+@\S+\.\S+$", email):
        raise Erro(400, "Informe nome e e-mail válidos.")
    if len(tel) not in (10, 11):
        raise Erro(400, "Informe um telefone com DDD.")
    if len(senha) < 6:
        raise Erro(400, "A senha precisa de 6+ caracteres.")
    ids = servicos_escolhidos(c, d.get("servicos"))
    salt, quem = secrets.token_hex(16), (email[:100], ip[:45])
    bid = um(
        c,
        """INSERT INTO tb_barbeiro (nm_nome, nr_telefone, cd_login_movimentacao, ip_movimentacao)
                   VALUES (%s, %s, %s, %s) RETURNING id""",
        nome,
        tel,
        *quem,
    )["id"]
    try:
        uid = um(
            c,
            """INSERT INTO tb_usuario (ds_email, ds_senha_hash, ds_salt, id_barbeiro,
                       cd_login_movimentacao, ip_movimentacao) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
            email,
            hash_senha(senha, salt),
            salt,
            bid,
            *quem,
        )["id"]
    except errors.UniqueViolation:
        raise Erro(409, "E-mail já cadastrado.")
    c.execute(
        """INSERT INTO tb_barbeiro_servico (id_barbeiro, id_servico, cd_login_movimentacao, ip_movimentacao)
                 SELECT %s, id, %s, %s FROM tb_servico WHERE id = ANY(%s)""",
        (bid, *quem, ids),
    )
    # Sem expediente o barbeiro não poderia ser agendado: começa de segunda a sábado.
    c.execute(
        """INSERT INTO tb_expediente (id_barbeiro, nr_dia_semana, hr_inicio, hr_fim,
                 cd_login_movimentacao, ip_movimentacao)
                 SELECT %s, dia, p.inicio, p.fim, %s, %s FROM generate_series(1, 6) AS dia
                 CROSS JOIN (VALUES (time '09:00', time '12:00'), (time '13:00', time '18:00')) AS p(inicio, fim)""",
        (bid, *quem),
    )
    return abrir_sessao(c, ip, uid, bid, nome, email, "barbeiro")


def abrir_sessao(c, ip, uid, dono, nome, email, papel, forma=None):
    t = secrets.token_urlsafe(32)
    horas = SESSAO_HORAS if papel == "barbeiro" else SESSAO_CLIENTE_HORAS
    c.execute(
        """INSERT INTO tb_sessao (id_usuario, cd_token, dt_hr_expiracao, cd_login_movimentacao,
                 ip_movimentacao) VALUES (%s, %s, now() + make_interval(hours => %s), %s, %s)""",
        (uid, t, horas, email[:100], ip[:45]),
    )
    return (
        200,
        {"id": dono, "nome": nome, "papel": papel, "forma": forma},
        {"Set-Cookie": f"bp_sess={t}; Path=/; HttpOnly; SameSite=Lax; Max-Age={horas * 3600}"},
    )
