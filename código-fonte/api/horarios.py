"""Datas, expediente e horários livres ou ocupados."""

from datetime import datetime, timedelta

from .banco import todos
from .config import ATIVOS, FUSO, HORAS
from .erros import Erro


def validar_data(data):
    try:
        return datetime.strptime(data, "%Y-%m-%d").date()
    except ValueError:
        raise Erro(400, "Data inválida.")


def somar(hora, minutos):
    return (datetime.strptime(hora, "%H:%M") + timedelta(minutes=minutos)).strftime("%H:%M")


def expediente(c, barbeiro_id, data):
    return [
        (r["ini"], r["fim"])
        for r in todos(
            c,
            """
        SELECT to_char(hr_inicio, 'HH24:MI') AS ini, to_char(hr_fim, 'HH24:MI') AS fim FROM tb_expediente
         WHERE id_barbeiro = %s AND nr_dia_semana = %s AND st_registro = 'ATIVO'""",
            barbeiro_id,
            data.isoweekday(),
        )
    ]


def intervalos_ocupados(c, barbeiro_id, data):
    """Horários (início, fim) dos atendimentos ativos do barbeiro no dia, como 'HH:MM'."""
    return [
        (r["ini"], r["fim"])
        for r in todos(
            c,
            """
        SELECT to_char(dt_hr_inicio AT TIME ZONE %s, 'HH24:MI') AS ini,
               to_char(dt_hr_fim AT TIME ZONE %s, 'HH24:MI') AS fim
          FROM tb_agendamento
         WHERE id_barbeiro = %s AND dc_situacao = ANY(%s) AND st_registro <> 'EXCLUIDO'
           AND (dt_hr_inicio AT TIME ZONE %s)::date = %s""",
            FUSO,
            FUSO,
            barbeiro_id,
            ATIVOS,
            FUSO,
            data,
        )
    ]


def horarios_do_dia(c, barbeiro_id, data):
    periodos, ocupados = expediente(c, barbeiro_id, data), intervalos_ocupados(c, barbeiro_id, data)
    dentro = [t for t in HORAS if any(i <= t and somar(t, 30) <= f for i, f in periodos)]
    return {
        "ocupados": [t for t in dentro if any(i < somar(t, 30) and t < f for i, f in ocupados)],
        "fora": [t for t in HORAS if t not in dentro],
    }
