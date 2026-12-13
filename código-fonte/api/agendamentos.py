"""Criação, consulta e mudança de situação dos agendamentos."""

import secrets
from decimal import Decimal

from psycopg import errors

from .banco import todos, um
from .config import ALFA, FUSO, HORAS, PAGAMENTOS, SITUACOES, TAXA
from .erros import Erro
from .horarios import expediente, somar, validar_data


def agendamento_dict(c, codigo):
    r = um(
        c,
        """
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
         WHERE a.cd_agendamento = %s AND a.st_registro <> 'EXCLUIDO'""",
        FUSO,
        FUSO,
        codigo,
    )
    if not r:
        return None
    sv = todos(
        c,
        """SELECT s.id, s.nm_nome AS nome, x.vl_preco_cobrado AS preco FROM tb_agendamento_servico x
        JOIN tb_servico s ON s.id = x.id_servico
        WHERE x.id_agendamento = %s AND x.st_registro <> 'EXCLUIDO' ORDER BY s.id""",
        r["id"],
    )
    return {
        "id": r["id"],
        "codigo": codigo,
        "cliente_id": r["id_cliente"],
        "cliente": r["cliente"],
        "telefone": r["telefone"],
        "atendido": r["nm_atendido"],
        "barbeiro_id": r["id_barbeiro"],
        "barbeiro": r["barbeiro"],
        "data": r["data"],
        "hora": r["hora"],
        "status": SITUACOES[r["dc_situacao"]],
        "forma": r["forma"],
        "troco_para": r["vl_troco_para"],
        "pagamento": PAGAMENTOS[r["pagamento"]],
        "servicos": sv,
        "total": sum(s["preco"] for s in sv),
    }


def validar_reserva(c, d):
    atendido = str(d.get("atendido") or "").strip() or None
    if atendido and len(atendido) > 60:
        raise Erro(400, "Nome de quem será atendido muito longo.")
    ids = sorted({int(i) for i in d.get("servicos", [])})
    servicos = todos(
        c,
        """SELECT id, vl_preco, nr_duracao_minutos FROM tb_servico
                            WHERE id = ANY(%s) AND st_registro = 'ATIVO' ORDER BY id""",
        ids,
    )
    if not ids or len(servicos) != len(ids):
        raise Erro(400, "Escolha ao menos um serviço válido.")
    f = um(
        c,
        "SELECT id FROM tb_forma_pagamento WHERE nm_nome = %s AND st_registro = 'ATIVO'",
        d.get("forma"),
    )
    if not f:
        raise Erro(400, "Forma de pagamento inválida.")
    barb = int(d.get("barbeiro_id") or 0)
    if not um(c, "SELECT 1 FROM tb_barbeiro WHERE id = %s AND st_registro = 'ATIVO'", barb):
        raise Erro(400, "Barbeiro inválido.")
    faz = um(
        c,
        """SELECT count(*) AS n FROM tb_barbeiro_servico
                    WHERE id_barbeiro = %s AND id_servico = ANY(%s) AND st_registro = 'ATIVO'""",
        barb,
        ids,
    )["n"]
    if faz != len(ids):
        raise Erro(400, "Esse barbeiro não faz todos os serviços escolhidos.")
    data, hora = str(d.get("data", "")), str(d.get("hora", ""))
    dia = validar_data(data)
    fim = somar(hora, sum(s["nr_duracao_minutos"] for s in servicos)) if hora in HORAS else ""
    if not any(i <= hora and fim <= f_ and fim > hora for i, f_ in expediente(c, barb, dia)):
        raise Erro(400, "O atendimento não cabe no expediente nesse horário.")
    if um(c, "SELECT %s::timestamp AT TIME ZONE %s <= now() AS passou", f"{data} {hora}", FUSO)[
        "passou"
    ]:
        raise Erro(400, "Esse horário já passou.")
    troco = d.get("troco_para")
    troco = Decimal(str(float(troco))) if troco not in (None, "") else None
    if d.get("forma") != "Dinheiro":
        troco = None
    total = sum(s["vl_preco"] for s in servicos)
    if troco is not None and troco < total:
        raise Erro(400, "O valor para o troco precisa ser maior ou igual ao total.")
    return {
        "atendido": atendido,
        "servicos": servicos,
        "forma_id": f["id"],
        "barbeiro_id": barb,
        "inicio": f"{data} {hora}",
        "data": dia,
        "hora": hora,
        "fim": fim,
        "troco": troco,
    }


def criar_agendamento(c, d, cliente, quem):
    """Grava o agendamento e os serviços na mesma transação. Devolve (id, código)."""
    v = validar_reserva(c, d)
    for _ in range(5):
        codigo = "".join(secrets.choice(ALFA) for _ in range(8))
        try:
            with c.transaction():
                aid = um(
                    c,
                    """
                    INSERT INTO tb_agendamento (cd_agendamento, id_cliente, id_barbeiro, id_forma_pagamento,
                           dt_hr_inicio, nm_atendido, vl_troco_para, cd_login_movimentacao, ip_movimentacao)
                    VALUES (%s, %s, %s, %s, %s::timestamp AT TIME ZONE %s, %s, %s, %s, %s) RETURNING id""",
                    codigo,
                    cliente,
                    v["barbeiro_id"],
                    v["forma_id"],
                    v["inicio"],
                    FUSO,
                    v["atendido"],
                    v["troco"],
                    *quem,
                )["id"]
                for s in v["servicos"]:
                    c.execute(
                        """INSERT INTO tb_agendamento_servico (id_agendamento, id_servico, vl_preco_cobrado,
                                 nr_duracao_minutos, cd_login_movimentacao, ip_movimentacao)
                                 VALUES (%s, %s, %s, %s, %s, %s)""",
                        (aid, s["id"], s["vl_preco"], s["nr_duracao_minutos"], *quem),
                    )
            return aid, codigo
        except errors.ExclusionViolation:
            raise Erro(
                409,
                "Esse horário acabou de ser ocupado. Escolha outro ou entre na lista de espera.",
            )
        except errors.UniqueViolation:
            continue
    raise Erro(500, "Não foi possível gerar o código. Tente de novo.")


def mudar_situacao(c, a, situacao, quem):
    c.execute(
        """UPDATE tb_agendamento SET dc_situacao = %s, cd_login_movimentacao = %s, ip_movimentacao = %s
                 WHERE id = %s""",
        (situacao, *quem, a["id"]),
    )


def acao_do_barbeiro(c, a, acao, forma, quem):
    st = a["status"]
    regras = {
        "confirmar": ("pendente", "CONFIRMADO"),
        "recusar": ("pendente", "RECUSADO"),
        "cancelar": ("confirmado", "CANCELADO"),
        "faltou": ("confirmado", "FALTOU"),
        "concluir": ("confirmado", "CONCLUIDO"),
    }
    if acao in regras:
        de, para = regras[acao]
        if st != de:
            raise Erro(400, "Ação indisponível para este status.")
        mudar_situacao(c, a, para, quem)
        if acao == "concluir":
            c.execute(
                """INSERT INTO tb_pagamento (id_agendamento, pc_taxa, cd_login_movimentacao,
                         ip_movimentacao) VALUES (%s, %s, %s, %s)""",
                (a["id"], round(TAXA * 100, 2), *quem),
            )
    elif acao == "pagar":
        if a["pagamento"] != "liberado":
            raise Erro(400, "Pagamento ainda não liberado.")
        f = um(
            c,
            "SELECT id FROM tb_forma_pagamento WHERE nm_nome = %s AND st_registro = 'ATIVO'",
            forma or a["forma"],
        )
        if not f:
            raise Erro(400, "Forma de pagamento inválida.")
        c.execute(
            """UPDATE tb_pagamento SET dc_situacao = 'PAGO', id_forma_pagamento = %s, dt_hr_pagamento = now(),
                     cd_login_movimentacao = %s, ip_movimentacao = %s
                     WHERE id_agendamento = %s AND st_registro <> 'EXCLUIDO'""",
            (f["id"], *quem, a["id"]),
        )
    else:
        raise Erro(400, "Ação inválida.")


def cancelar_pelo_cliente(c, a, cliente, quem):
    # o de outro cliente responde como inexistente, para o código não confirmar nada
    if not a or a["cliente_id"] != cliente:
        raise Erro(404, "Agendamento não encontrado.")
    if a["status"] not in ("pendente", "confirmado"):
        raise Erro(400, "Este agendamento não pode ser cancelado.")
    mudar_situacao(c, a, "CANCELADO", quem)
