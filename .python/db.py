import os
import psycopg
from psycopg.rows import dict_row


def conectar():
    return psycopg.connect(
        os.environ["url"].removeprefix("jdbc:"),
        user=os.environ["username"],
        password=os.environ["password"],
        row_factory=dict_row,
        prepare_threshold=None,
    )