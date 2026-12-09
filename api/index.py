

import os
import sys

from datetime import date

sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask, request, redirect, send_file, jsonify
from itsdangerous import BadSignature, URLSafeTimedSerializer

from register import cadastrar
from login import entrar
from db import conectar, mes_atual
from foto import validar as validar_foto
from transacions import transacoes
from transcribe import transcrever, interpretar, valor_do_texto, natureza_do_texto, tipo_do_texto

app = Flask(__name__)

serializador = URLSafeTimedSerializer(os.environ["SECRET_KEY"])

SEMANA = 604800

DIA = 86400


def mes_pedido():
    pedido = (request.args.get("mes") or "").strip()

    try:
        ano, mes = pedido.split("-")
        return date(int(ano), int(mes), 1)
    except (ValueError, AttributeError):
        return mes_atual()


def sessao():
    token = request.cookies.get("sessao")

    if not token:
        return None

    try:
        return serializador.loads(token, max_age=SEMANA)
    except BadSignature:
        return None


@app.get("/home")
@app.get("/home.html")
def home():
    return _pagina("home.html")


@app.get("/novidades")
@app.get("/novidades.html")
def novidades():
    return _pagina("novidades.html")


@app.get("/perfil")
@app.get("/perfil.html")
def perfil_pagina():
    return _pagina("perfil.html")


def _pagina(arquivo):
    if not sessao():
        return redirect("/")
    return send_file(app.root_path + "/../" + arquivo)


@app.post("/api/auth/register")
def registrar():
    dados = request.get_json() or {}

    try:
        resultado = cadastrar(dados.get("nome"), dados.get("email"), dados.get("senha"))
    except ValueError as erro:
        return str(erro), 400

    if resultado[1] != 201:
        return resultado

    resposta = app.make_response(resultado)
    resposta.set_cookie("novo", "1", max_age=DIA, samesite="Lax")
    return resposta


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

    resposta = app.make_response("ok")
    resposta.set_cookie("sessao", serializador.dumps({"id": linha["id"]}), httponly=True, samesite="Lax", max_age=SEMANA)
    return resposta


@app.get("/api/sessao")
def verificar_sessao():
    if not sessao():
        return "Faça login", 401
    return "ok"


@app.get("/api/profile")
def perfil_dados():
    usuario = sessao()

    if not usuario:
        return "Faça login", 401

    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            "select name, email, to_jsonb(users)->>'photo_url' as foto "
            "from users where id = %s",
            (usuario["id"],),
        )
        linha = cur.fetchone()

    if not linha:
        return "Conta não encontrada", 404

    nome = (linha["name"] or "").strip()

    return jsonify({
        "nome": nome,
        "email": linha["email"] or "",
        "inicial": (nome[:1] or "?").upper(),
        "foto": linha["foto"] or "",
    })


@app.post("/api/profile/photo")
def salvar_foto():
    usuario = sessao()

    if not usuario:
        return "Faça login", 401

    dados = request.get_json(silent=True) or {}

    try:
        foto = validar_foto(dados.get("foto"))
    except ValueError as erro:
        return str(erro), 400

    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            "select 1 from information_schema.columns "
            "where table_schema = 'public' and table_name = 'users' "
            "and column_name = 'photo_url'"
        )

        if not cur.fetchone():
            return "Este banco não tem coluna para foto.", 501

        cur.execute(
            "update users set photo_url = %s where id = %s",
            (foto, usuario["id"]),
        )

    return "ok"


@app.delete("/api/profile/photo")
def remover_foto():
    usuario = sessao()

    if not usuario:
        return "Faça login", 401

    with conectar() as conn, conn.cursor() as cur:
        cur.execute("update users set photo_url = null where id = %s", (usuario["id"],))

    return "ok"


@app.delete("/api/profile")
def excluir_conta():
    usuario = sessao()

    if not usuario:
        return "Faça login", 401

    dados = request.get_json() or {}
    senha = dados.get("senha") or ""

    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            "select email, password from users where id = %s",
            (usuario["id"],),
        )
        linha = cur.fetchone()

        if not linha:
            return "Conta não encontrada", 404

        try:
            ok = entrar(linha["email"], senha, linha["password"])
        except ValueError as erro:
            return str(erro), 400

        if not ok:
            return "Senha incorreta", 403

        with conn.transaction():
            cur.execute("delete from transactions where user_id = %s", (usuario["id"],))
            cur.execute("delete from users where id = %s", (usuario["id"],))

    resposta = app.make_response("Conta excluída")
    resposta.delete_cookie("sessao")
    return resposta


@app.get("/api/transactions")
def listar():
    usuario = sessao()

    if not usuario:
        return "Faça login", 401

    primeiro = mes_pedido()

    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            "select id, description, amount, nature, type from transactions "
            "where user_id = %s and month = %s "
            "order by id desc",
            (usuario["id"], primeiro),
        )
        linhas = cur.fetchall()

        cur.execute(
            "select type, nature, sum(abs(amount)) as total from transactions "
            "where user_id = %s and month = %s "
            "group by type, nature",
            (usuario["id"], primeiro),
        )
        somas = cur.fetchall()

    entradas = 0.0
    saidas = 0.0
    naturezas = {"fixed": 0.0, "variable": 0.0, "impulse": 0.0}

    for linha in somas:
        total = float(linha["total"])

        if linha["type"] == "income":
            entradas += total
            continue

        saidas += total

        if linha["nature"] in naturezas:
            naturezas[linha["nature"]] += total

    return jsonify({
        "itens": [
            {
                "id": linha["id"],
                "descricao": linha["description"] or "",
                "valor": abs(float(linha["amount"])),
                "natureza": linha["nature"],
                "tipo": linha["type"],
            }
            for linha in linhas
        ],
        "entradas": entradas,
        "saidas": saidas,
        "naturezas": naturezas,
        "mes": primeiro.isoformat(),
    })


@app.post("/api/transcribe")
def transcrever_audio():
    usuario = sessao()

    if not usuario:
        return "Faça login", 401

    arquivo = request.files.get("audio")

    if not arquivo:
        return "Áudio não enviado", 400

    if (request.content_length or 0) > 25000000:
        return "Áudio muito grande", 413

    try:
        texto = transcrever(
            arquivo.read(),
            arquivo.filename or "fala.mp4",
            arquivo.mimetype or "audio/mp4",
        )
    except Exception:
        return "Transcrição indisponível", 502

    if not texto:
        return "Transcrição indisponível", 502

    return jsonify({"texto": texto, **interpretar(texto)})


@app.post("/api/transactions")
def transacao():
    dados = request.get_json() or {}

    usuario = sessao()

    if not usuario:
        return "Faça login", 401

    descricao = (dados.get("descricao") or "").strip()
    natureza = dados.get("natureza")
    tipo = dados.get("tipo")

    try:
        valor = float(dados.get("valor"))
    except (TypeError, ValueError):
        valor = 0

    if valor <= 0:
        valor = valor_do_texto(descricao)

    if valor <= 0:
        return "Informe um valor", 400

    if natureza not in ("fixed", "variable", "impulse"):
        natureza = natureza_do_texto(descricao)

    if tipo not in ("income", "expense"):
        tipo = tipo_do_texto(descricao)

    return transacoes(
        usuario["id"],
        descricao or ("entrada" if tipo == "income" else "lançamento"),
        valor,
        tipo,
        natureza,
    )
