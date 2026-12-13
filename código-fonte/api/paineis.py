"""O que cada perfil vê: a agenda do dia do barbeiro e os horários do cliente."""

from .agendamentos import agendamento_dict
from .banco import todos, um
from .config import FUSO, HORAS, TAXA
from .horarios import horarios_do_dia
from .lista_espera import espera_dict


def agenda_do_barbeiro(c, barbeiro, data):
    cods = [
        r["cd_agendamento"]
        for r in todos(
            c,
            """SELECT cd_agendamento FROM tb_agendamento
        WHERE id_barbeiro = %s AND (dt_hr_inicio AT TIME ZONE %s)::date = %s AND st_registro <> 'EXCLUIDO'
        ORDER BY dt_hr_inicio""",
            barbeiro,
            FUSO,
            data,
        )
    ]
    ags = [agendamento_dict(c, x) for x in cods]
    esp = [
        espera_dict(c, r["id"])
        for r in todos(
            c,
            """SELECT id FROM tb_lista_espera
        WHERE id_barbeiro = %s AND (dt_hr_desejada AT TIME ZONE %s)::date = %s AND dc_situacao = 'AGUARDANDO'
          AND st_registro <> 'EXCLUIDO' ORDER BY dt_hr_desejada""",
            barbeiro,
            FUSO,
            data,
        )
    ]
    rs = um(
        c,
        """SELECT COALESCE(SUM(p.vl_bruto), 0) AS bruto, COALESCE(SUM(p.vl_taxa), 0) AS taxa,
                         COALESCE(SUM(p.vl_liquido), 0) AS liquido
        FROM vw_pagamento p JOIN tb_agendamento a ON a.id = p.id_agendamento
        WHERE p.dc_situacao = 'PAGO' AND a.st_registro <> 'EXCLUIDO' AND a.id_barbeiro = %s AND (a.dt_hr_inicio AT TIME ZONE %s)::date = %s""",
        barbeiro,
        FUSO,
        data,
    )
    h = horarios_do_dia(c, barbeiro, data)
    return {
        "agendamentos": ags,
        "espera": esp,
        "ocupados": sum(1 for a in ags if a["status"] in ("pendente", "confirmado", "concluído")),
        "livres": len(HORAS) - len(h["fora"]) - len(h["ocupados"]),
        "resumo": {**rs, "taxa_percentual": TAXA},
    }


def meus_horarios(c, cliente):
    cods = todos(
        c,
        """SELECT cd_agendamento FROM tb_agendamento
        WHERE id_cliente = %s AND st_registro <> 'EXCLUIDO' ORDER BY dt_hr_inicio DESC""",
        cliente,
    )
    fila = todos(
        c,
        """SELECT id FROM tb_lista_espera
        WHERE id_cliente = %s AND dc_situacao = 'AGUARDANDO' AND st_registro <> 'EXCLUIDO'
        ORDER BY dt_hr_desejada""",
        cliente,
    )
    return {
        "agendamentos": [agendamento_dict(c, r["cd_agendamento"]) for r in cods],
        "espera": [espera_dict(c, r["id"]) for r in fila],
    }
