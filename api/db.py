import os

import psycopg
from psycopg.rows import dict_row


def conectar():
    return psycopg.connect(
        os.environ["DATABASE_URL"],
        sslmode="require",
        row_factory=dict_row,
        prepare_threshold=None,
        connect_timeout=10,
    )
