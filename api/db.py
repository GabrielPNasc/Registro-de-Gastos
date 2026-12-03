"""Conexao com o Postgres do Supabase e utilidades de data.

Uma conexao por requisicao, aberta com a DATABASE_URL do ambiente da Vercel.
row_factory=dict_row faz as consultas voltarem como dicionario
(linha["coluna"]) e prepare_threshold=None desliga o cache de prepared
statements, que o pooler do Supabase nao mantem entre conexoes.
"""

import os
from datetime import datetime, timedelta, timezone

import psycopg
from psycopg.rows import dict_row

# America/Sao_Paulo hoje nao tem horario de verao: UTC-3 fixo.
FUSO = timezone(timedelta(hours=-3))

# Coluna de data detectada uma vez e reaproveitada (month ou created_at).
COLUNA_DATA = None


def conectar():
    return psycopg.connect(
        os.environ["DATABASE_URL"],
        sslmode="require",
        row_factory=dict_row,
        prepare_threshold=None,
        connect_timeout=10,
    )


def mes_atual():
    """Primeiro dia do mes corrente no horario de Brasilia.

    E a mesma regra do default da coluna month no banco, entao o que o
    Python grava e o que o banco gravaria sozinho caem no mesmo dia 1.
    """
    return datetime.now(FUSO).date().replace(day=1)


def coluna_data(cur):
    """Descobre qual coluna guarda o mes do lancamento.

    Devolve "month" (planejada), "created_at" (antiga) ou None. Se nenhuma
    existir, quem chama nao filtra por mes em vez de quebrar. O resultado
    fica em cache no processo: o schema nao muda entre requisicoes e assim
    evitamos uma consulta extra em toda listagem.
    """
    global COLUNA_DATA

    if COLUNA_DATA:
        return COLUNA_DATA

    cur.execute(
        "select column_name from information_schema.columns "
        "where table_name = 'transactions' "
        "and column_name in ('month', 'created_at')"
    )

    nomes = {linha["column_name"] for linha in cur.fetchall()}

    if "month" in nomes:
        COLUNA_DATA = "month"
    elif "created_at" in nomes:
        COLUNA_DATA = "created_at"

    return COLUNA_DATA
