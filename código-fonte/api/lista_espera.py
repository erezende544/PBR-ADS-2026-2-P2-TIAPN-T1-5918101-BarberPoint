"""Lista de espera: entrar, consultar, desistir e reservar."""

from .agendamentos import criar_agendamento, validar_reserva
from .banco import todos, um
from .config import FUSO
from .horarios import intervalos_ocupados, somar
from .seguranca import id_publico


def entrar_na_lista(c, d, cliente, quem):
    v = validar_reserva(c, d)
    eid = um(
        c,
        """INSERT INTO tb_lista_espera (id_cliente, id_barbeiro, id_forma_pagamento, dt_hr_desejada,
                   nm_atendido, vl_troco_para, cd_login_movimentacao, ip_movimentacao)
                   VALUES (%s, %s, %s, %s::timestamp AT TIME ZONE %s, %s, %s, %s, %s) RETURNING id""",
        cliente,
        v["barbeiro_id"],
        v["forma_id"],
        v["inicio"],
        FUSO,
        v["atendido"],
        v["troco"],
        *quem
    )["id"]
    for s in v["servicos"]:
        c.execute(
            """INSERT INTO tb_lista_espera_servico (id_lista_espera, id_servico, cd_login_movimentacao,
                     ip_movimentacao) VALUES (%s, %s, %s, %s)""",
            (eid, s["id"], *quem),
        )
    return id_publico(eid)


def espera_dict(c, eid, travar=False):
    """Entrada da lista que ainda está aguardando, ou None."""
    r = um(
        c,
        """
        SELECT e.id, e.id_cliente, e.id_barbeiro, e.nm_atendido, e.vl_troco_para,
               to_char(e.dt_hr_desejada AT TIME ZONE %s, 'YYYY-MM-DD') AS data,
               to_char(e.dt_hr_desejada AT TIME ZONE %s, 'HH24:MI') AS hora,
               cl.nm_nome AS cliente, cl.nr_telefone AS telefone, f.nm_nome AS forma
          FROM tb_lista_espera e
          JOIN tb_cliente cl ON cl.id = e.id_cliente
          JOIN tb_forma_pagamento f ON f.id = e.id_forma_pagamento
         WHERE e.id = %s AND e.dc_situacao = 'AGUARDANDO' AND e.st_registro <> 'EXCLUIDO'"""
        + (" FOR UPDATE OF e" if travar else ""),
        FUSO,
        FUSO,
        eid,
    )
    if not r:
        return None
    sv = todos(
        c,
        """SELECT s.id, s.nm_nome AS nome, s.vl_preco AS preco, s.nr_duracao_minutos AS minutos
        FROM tb_lista_espera_servico x JOIN tb_servico s ON s.id = x.id_servico
        WHERE x.id_lista_espera = %s AND x.st_registro <> 'EXCLUIDO' ORDER BY s.id""",
        eid,
    )
    fim = somar(r["hora"], sum(s["minutos"] for s in sv))
    ocupado = any(
        i < fim and r["hora"] < f for i, f in intervalos_ocupados(c, r["id_barbeiro"], r["data"])
    )
    return {
        "id": id_publico(eid),
        "cliente_id": r["id_cliente"],
        "cliente": r["cliente"],
        "telefone": r["telefone"],
        "atendido": r["nm_atendido"],
        "barbeiro_id": r["id_barbeiro"],
        "data": r["data"],
        "hora": r["hora"],
        "forma": r["forma"],
        "troco_para": r["vl_troco_para"],
        "servicos": sv,
        "livre": not ocupado,
    }


def desistir(c, eid, quem):
    c.execute(
        """UPDATE tb_lista_espera SET dc_situacao = 'DESISTIU', cd_login_movimentacao = %s,
                 ip_movimentacao = %s WHERE id = %s""",
        (*quem, eid),
    )


def reservar(c, eid, e, quem):
    """Transforma a entrada `e` da lista em agendamento e devolve o código."""
    aid, cod = criar_agendamento(
        c,
        {
            "atendido": e["atendido"],
            "barbeiro_id": e["barbeiro_id"],
            "data": e["data"],
            "hora": e["hora"],
            "servicos": [x["id"] for x in e["servicos"]],
            "forma": e["forma"],
            "troco_para": e["troco_para"],
        },
        e["cliente_id"],
        quem,
    )
    c.execute(
        """UPDATE tb_lista_espera SET dc_situacao = 'ATENDIDA', id_agendamento = %s,
                 cd_login_movimentacao = %s, ip_movimentacao = %s WHERE id = %s""",
        (aid, *quem, eid),
    )
    return cod
