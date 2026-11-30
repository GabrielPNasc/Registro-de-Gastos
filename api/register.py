import re
import bcrypt
from api.db import conectar


def cadastrar(nome, email, senha):
    nome = (nome or "").strip()
    email = (email or "").strip().lower()
    senha = senha or ""

    if not nome:
        raise ValueError("Informe seu nome.")
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        raise ValueError("Informe um e-mail válido.")
    if len(senha) < 6:
        raise ValueError("A senha precisa ter 6 caracteres ou mais.")

    hash_senha = bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    with conectar() as conn, conn.cursor() as cur:
        cur.execute("select id from users where email = %s", (email,))
        if cur.fetchone():
            return "E-mail já cadastrado", 409

        cur.execute(
            "insert into users (name, email, password, email_verified, active) "
            "values (%s, %s, %s, false, true)",
            (nome, email, hash_senha),
        )

    return "Cadastrado com sucesso", 201