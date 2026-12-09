

import os
from datetime import datetime, timedelta, timezone

import psycopg
from psycopg.rows import dict_row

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
    return datetime.now(FUSO).date().replace(day=1)
