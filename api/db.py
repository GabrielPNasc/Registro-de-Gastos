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

    O banco usa a mesma regra no default da coluna month, entao o que o
    Python grava e o que o banco gravaria sozinho caem no mesmo dia 1.
    """
    return datetime.now(FUSO).date().replace(day=1)
