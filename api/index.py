import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask, request

from register import cadastrar
from login import entrar
from db import conectar

app = Flask(__name__)
import traceback

@app.errorhandler(Exception)
def mostrar_erro(e):
    return traceback.format_exc(), 500

@app.errorhandler(Exception)
def mostrar_erro(e):
    return traceback.format_exc(), 500
@app.post("/api/auth/register")
def registrar():
    dados = request.get_json() or {}
    try:
        return cadastrar(dados.get("nome"), dados.get("email"), dados.get("senha"))
    except ValueError as erro:
        return str(erro), 400


@app.post("/api/auth/login")
def login():
    dados = request.get_json() or {}
    email = (dados.get("email") or "").strip().lower()

    with conectar() as conn, conn.cursor() as cur:
        cur.execute("select id, password from users where email = %s", (email,))
        linha = cur.fetchone()

    try:
        ok = entrar(email, dados.get("senha"), linha["password"] if linha else None)
    except ValueError as erro:
        return str(erro), 400

    if not ok:
        return "E-mail ou senha inválidos", 401

    return "ok"
