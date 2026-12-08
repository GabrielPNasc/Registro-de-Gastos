"""API do cifra: sessao, login, cadastro, lancamentos e transcricao.

Na Vercel, tudo que nao e arquivo estatico cai nesta funcao (ver vercel.json).
"""

import os
import sys

from datetime import date

# A pasta api/ nao e pacote Python; sem isso, "from db import conectar" falha.
sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask, request, redirect, send_file, jsonify
from itsdangerous import BadSignature, URLSafeTimedSerializer

from register import cadastrar
from login import entrar
from db import conectar, mes_atual
from transacions import transacoes
from transcribe import transcrever, interpretar, valor_do_texto, natureza_do_texto, tipo_do_texto

app = Flask(__name__)

# Assina o cookie de sessao com a chave que vem do ambiente da Vercel.
serializador = URLSafeTimedSerializer(os.environ["SECRET_KEY"])

# Sete dias, em segundos. Usado na validacao e na criacao do cookie.
SEMANA = 604800

# Um dia, em segundos. Tempo de vida do aviso "conta nova".
DIA = 86400


def mes_pedido():
    """Primeiro dia do mes pedido em ?mes=2026-12. Sem parametro, mes atual."""
    pedido = (request.args.get("mes") or "").strip()

    try:
        ano, mes = pedido.split("-")
        return date(int(ano), int(mes), 1)
    except (ValueError, AttributeError):
        return mes_atual()


def sessao():
    """Quem esta logado nesta requisicao, ou None.

    Le o cookie "sessao", confere a assinatura e a idade (7 dias). Cookie
    adulterado, expirado ou assinado com outra chave cai em BadSignature.
    E a unica fonte de identidade: nenhuma rota aceita user_id do navegador.
    """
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
    """Entrega a home apenas para quem tem sessao.

    Sem sessao, redireciona para o login: impede abrir /home.html pela barra
    de endereco. O arquivo viaja no bundle da funcao (includeFiles no
    vercel.json), por isso e lido do disco em vez de vir da CDN.
    """
    return _pagina("home.html")


@app.get("/novidades")
@app.get("/novidades.html")
def novidades():
    """Entrega a lista de atualizacoes do app, so para quem tem sessao."""
    return _pagina("novidades.html")


@app.get("/perfil")
@app.get("/perfil.html")
def perfil_pagina():
    """Entrega a pagina de perfil, so para quem tem sessao."""
    return _pagina("perfil.html")


def _pagina(arquivo):
    """Devolve uma pagina do app, ou manda para o login se nao houver sessao.

    Todas as paginas passam por aqui: e a unica checagem de sessao para
    arquivo, entao nao adianta abrir /perfil.html direto pela URL.
    """
    if not sessao():
        return redirect("/")
    return send_file(app.root_path + "/../" + arquivo)


@app.post("/api/auth/register")
def registrar():
    """Cadastro. Validacao e hash de senha ficam em cadastrar().

    Quando o cadastro da certo, grava o cookie "novo": e o sinal que a home
    usa para mostrar o cartao de boas-vindas uma unica vez. Ele nao carrega
    dado sensivel (so "1") e fica fora do httponly de proposito, porque
    quem le e o JavaScript da home.
    """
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
    """Autentica e grava o cookie de sessao.

    E-mail normalizado para casar com o cadastro. A senha e comparada em
    entrar() com bcrypt, contra o hash guardado. E-mail inexistente recebe
    a mesma resposta de senha errada, para nao revelar quem tem conta.
    """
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
    # httponly: JavaScript nao le o cookie. samesite Lax: nao viaja de outro site.
    resposta.set_cookie("sessao", serializador.dumps({"id": linha["id"]}), httponly=True, samesite="Lax", max_age=SEMANA)
    return resposta


@app.get("/api/profile")
def perfil_dados():
    """Devolve nome e e-mail de quem esta logado.

    So as colunas que o cadastro ja usa (name, email). A tabela users pode
    nao ter created_at em todas as instalacoes, e uma coluna inexistente
    derrubaria a pagina inteira com 500; "membro desde" fica de fora ate
    que a data exista de verdade.

    A inicial e calculada aqui para o avatar nao depender de o JavaScript
    saber lidar com nome vazio ou com acento.
    """
    usuario = sessao()

    if not usuario:
        return "Faça login", 401

    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            "select name, email from users where id = %s",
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
    })


@app.delete("/api/profile")
def excluir_conta():
    """Apaga a conta e todos os lancamentos, depois de conferir a senha.

    A senha e exigida mesmo com sessao valida: a sessao fica aberta por sete
    dias, e um celular emprestado nao pode ser suficiente para apagar tudo.
    Os lancamentos saem antes do usuario para nao esbarrar na chave
    estrangeira, mesmo que ela nao tenha ON DELETE CASCADE.
    """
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

    # A sessao aponta para um id que nao existe mais: apaga o cookie junto.
    resposta = app.make_response("Conta excluída")
    resposta.delete_cookie("sessao")
    return resposta


@app.get("/api/transactions")
def listar():
    """Devolve os lancamentos do mes pedido e os totais ja somados.

    Duas consultas: a lista completa (para a tela) e o agregado por tipo e
    natureza (para o resumo e o donut). As duas filtram pelo mesmo mes, senao
    a lista e o saldo mostrariam meses diferentes. Somar no Postgres evita
    baixar tudo e somar no celular. Decimal do banco vira float para poder
    virar JSON. O valor vai sempre em modulo (abs): o sinal e decidido pelo
    tipo e aplicado na tela, entao dado antigo gravado positivo continua
    certo. naturezas nasce com as tres chaves zeradas para o front nunca
    receber undefined.
    """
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
    """Recebe o audio, transcreve no Groq e devolve os campos ja interpretados.

    Quatro barreiras antes de gastar cota: sessao (401), arquivo presente
    (400), tamanho (413) e texto vazio (502). Qualquer falha vira 502 com
    mensagem generica; o motivo real vai para o log da Vercel.

    filename e mimetype importam: o Groq deduz o formato do audio pela
    extensao. Os "or" cobrem navegador que nao envie esses dados.
    """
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

    # O ** espalha descricao, valor e natureza dentro da mesma resposta.
    return jsonify({"texto": texto, **interpretar(texto)})


@app.post("/api/transactions")
def transacao():
    """Grava um lancamento resolvendo no servidor o que o navegador nao mandar.

    Valor vazio ou invalido e extraido da descricao; sem valor possivel, 400.
    Natureza fora dos tres permitidos e deduzida do texto. O tipo tambem:
    "recebi" e "ganhei" viram income. Sem verbo de entrada, e expense.
    """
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
