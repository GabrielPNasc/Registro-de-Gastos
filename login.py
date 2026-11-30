import bcrypt


def entrar(email, senha, hash_salvo):
    email = (email or "").strip().lower()
    senha = senha or ""

    if not email:
        raise ValueError("Informe seu e-mail.")

    if not senha:
        raise ValueError("Informe sua senha.")

    if not hash_salvo:
        return False

    return bcrypt.checkpw(senha.encode("utf-8"), hash_salvo.encode("utf-8"))