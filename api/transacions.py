"""Gravacao de um lancamento na tabela transactions.

O valor e gravado com sinal: expense negativo, income positivo. O mes e
gravado explicitamente como o dia 1 do mes corrente no horario de Brasilia,
que e a mesma regra do default da coluna month: mandar o valor deixa a regra
visivel no codigo e continua funcionando se o default for removido. Se o
banco ainda tiver a restricao antiga (amount > 0), grava positivo em vez de
falhar, e deixa o aviso no log para rodar o alter no Supabase.
"""

import psycopg

from db import conectar, coluna_data, mes_atual


def _gravar(cur, user_id, description, amount, type, nature, com_mes):
    """Insere uma linha.

    com_mes existe para o codigo rodar tambem num banco sem a coluna month:
    citar uma coluna inexistente no insert derrubaria a gravacao inteira.
    """
    if com_mes:
        cur.execute(
            "insert into transactions (user_id, description, amount, type, nature, month) "
            "values (%s, %s, %s, %s, %s, %s)",
            (user_id, description, amount, type, nature, mes_atual()),
        )
        return

    cur.execute(
        "insert into transactions (user_id, description, amount, type, nature) "
        "values (%s, %s, %s, %s, %s)",
        (user_id, description, amount, type, nature),
    )


def transacoes(user_id, description, amount, type, nature):
    """Insere o lancamento e devolve (mensagem, 201).

    Saida vira -valor, entrada vira +valor. O CheckViolation cobre o periodo
    de transicao: enquanto a coluna exigir amount > 0, o insert com negativo
    e desfeito pelo savepoint e repetido com o valor absoluto.
    """
    valor = -abs(amount) if type == "expense" else abs(amount)

    with conectar() as conn:
        # A coluna e detectada uma vez por requisicao, antes do insert.
        with conn.cursor() as cur:
            com_mes = coluna_data(cur) == "month"

        try:
            with conn.transaction():
                with conn.cursor() as cur:
                    _gravar(cur, user_id, description, valor, type, nature, com_mes)
        except psycopg.errors.CheckViolation:
            print("transacoes: banco ainda exige amount > 0; gravei positivo")
            with conn.cursor() as cur:
                _gravar(cur, user_id, description, abs(amount), type, nature, com_mes)

    return "Transação cadastrada com sucesso", 201
