import os
import psycopg
from psycopg.rows import dict_row


def conectar():
    return psycopg.connect(
        os.environ["URL"].removeprefix("jdbc:"),
        user=os.environ["USERNAME"],
        password=os.environ["password"],
        sslmode="require",
        row_factory=dict_row,
        prepare_threshold=None,
    )