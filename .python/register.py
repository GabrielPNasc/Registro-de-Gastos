import re

import bcrypt


def cadastrar(nome, email, senha):
    nome = (nome or "").strip()
    email = (email or "").strip().lower()
    senha = senha or ""

    if not nome:
        raise ValueError("Informe seu nome.")

    if "@" not in email or "." not in email.split("@")[-1]:
        raise ValueError("Informe um e-mail válido.")

    if len(senha) < 6:
        raise ValueError("A senha precisa ter 6 caracteres ou mais.")

    hash_senha = bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    return {
        "name": nome,
        "email": email,
        "password": hash_senha,
        "email_verified": False,
        "active": True,
    }