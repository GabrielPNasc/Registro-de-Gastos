import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask, request, redirect, send_file, jsonify

from register import cadastrar
from login import entrar
from db import conectar
from transacions import transacoes
from transcribe import transcrever, checar, testar_audio

app = Flask(__name__)



import os
from itsdangerous import BadSignature, URLSafeTimedSerializer

serializador = URLSafeTimedSerializer(os.environ["SECRET_KEY"])


def sessao():
    token = request.cookies.get("sessao")
    if not token:
        return None
    try:
        return serializador.loads(token, max_age=604800)
    except BadSignature:
        return None


@app.get("/home")
@app.get("/home.html")
def home():
    if not sessao():
        return redirect("/")
    return send_file(app.root_path + "/../home.html")

    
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

    resposta = app.make_response("ok")
    resposta.set_cookie("sessao", serializador.dumps({"id": linha["id"]}), httponly=True, samesite="Lax", max_age=604800)
    return resposta

@app.get("/api/transactions")
def listar():
    usuario = sessao()

    if not usuario:
        return "Faça login", 401

    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            "select id, description, amount, nature, type from transactions "
            "where user_id = %s "
            "order by id desc",
            (usuario["id"],),
        )
        linhas = cur.fetchall()

    return jsonify([
        {
            "id": linha["id"],
            "descricao": linha["description"] or "",
            "valor": float(linha["amount"]),
            "natureza": linha["nature"],
            "tipo": linha["type"],
        }
        for linha in linhas
    ])


@app.get("/api/transcribe/status")
def transcrever_status():
    return checar()


@app.get("/api/transcribe/teste")
def transcrever_teste():
    return testar_audio()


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

    return texto


@app.post("/api/transactions")
def transacao():
    dados = request.get_json() or {}

    usuario = sessao()

    if not usuario:
        return "Faça login", 401

    return transacoes(
        usuario["id"],
        dados.get("descricao"),
        dados.get("valor"),
        "expense",
        dados.get("natureza"),
    )
