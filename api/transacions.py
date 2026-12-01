from db import conectar

def transacoes(user_id, description, amount, type, nature):
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            "insert into transactions (user_id, description, amount, type, nature) "
            "values (%s, %s, %s, %s, %s)",
            (user_id, description, amount, type, nature),
        )

    return "Transação cadastrada com sucesso", 201