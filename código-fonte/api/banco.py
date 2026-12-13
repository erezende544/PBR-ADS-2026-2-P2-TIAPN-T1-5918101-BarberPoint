"""Conexão e atalhos de consulta."""

import psycopg
from psycopg.rows import dict_row

from .config import DATABASE_URL


def conectar():
    # prepare_threshold=None: compatível com o pooler de transação do Supabase.
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, prepare_threshold=None)


def um(c, sql, *args):
    return c.execute(sql, args).fetchone()


def todos(c, sql, *args):
    return c.execute(sql, args).fetchall()
