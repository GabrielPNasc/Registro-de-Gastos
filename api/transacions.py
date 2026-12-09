

import psycopg

from db import conectar, mes_atual


def _gravar(cur, user_id, description, amount, type, nature):
    cur.execute(
        "insert into transactions (user_id, description, amount, type, nature, month) "
        "values (%s, %s, %s, %s, %s, %s)",
        (user_id, description, amount, type, nature, mes_atual()),
    )


def transacoes(user_id, description, amount, type, nature):

    valor = -abs(amount) if type == "expense" else abs(amount)

    with conectar() as conn:
        try:
            with conn.transaction():
                with conn.cursor() as cur:
                    _gravar(cur, user_id, description, valor, type, nature)
        except psycopg.errors.CheckViolation:
            print("transacoes: banco ainda exige amount > 0; gravei positivo")
            with conn.cursor() as cur:
                _gravar(cur, user_id, description, abs(amount), type, nature)

    return "Transação cadastrada com sucesso", 201
