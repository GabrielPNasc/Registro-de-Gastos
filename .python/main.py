import json
import os
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

from login import entrar
from register import cadastrar

load_dotenv(override=True)

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def conectar():
    url = os.environ.get("DATABASE_URL")
    if url:
        return psycopg.connect(
            url,
            row_factory=dict_row,
            prepare_threshold=None,
            connect_timeout=10,
        )

    return psycopg.connect(
        os.environ["url"].removeprefix("jdbc:"),
        user=os.environ["username"],
        password=os.environ["password"],
        row_factory=dict_row,
        prepare_threshold=None,
        connect_timeout=10,
    )


class App(BaseHTTPRequestHandler):
    def do_GET(self):
        arquivo = self.path.split("?")[0].lstrip("/") or "index.html"

        if arquivo == "favicon.ico":
            self.send_response(204)
            self.end_headers()
            return

        caminho = os.path.join(RAIZ, arquivo)

        if not arquivo.endswith(".html") or not os.path.isfile(caminho):
            return self.responder("Não encontrado", 404)

        with open(caminho, encoding="utf-8") as pagina:
            html = pagina.read()

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html.encode("utf-8"))))
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def do_POST(self):
        rota = self.path.split("?")[0]

        if rota == "/api/auth/register":
            return self.register()
        if rota == "/api/auth/login":
            return self.login()
        self.responder("Não encontrado", 404)

    def corpo(self):
        tamanho = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(tamanho) or b"{}")

    def responder(self, texto, status):
        dados = texto.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def register(self):
        try:
            dados = self.corpo()
        except ValueError:
            return self.responder("JSON inválido", 400)

        try:
            pessoa = cadastrar(dados.get("nome"), dados.get("email"), dados.get("senha"))
        except ValueError as erro:
            return self.responder(str(erro), 400)

        try:
            with conectar() as conn:
                with conn.cursor() as cur:
                    cur.execute("select id from users where email = %s", (pessoa["email"],))
                    if cur.fetchone():
                        return self.responder("E-mail já cadastrado", 409)

                    cur.execute(
                        "insert into users (name, email, password, email_verified, active) "
                        "values (%s, %s, %s, %s, %s)",
                        (
                            pessoa["name"],
                            pessoa["email"],
                            pessoa["password"],
                            pessoa["email_verified"],
                            pessoa["active"],
                        ),
                    )
        except Exception:
            traceback.print_exc()
            return self.responder("Erro ao cadastrar: " + traceback.format_exc(limit=1).strip().splitlines()[-1], 500)

        self.responder("Conta criada", 200)

    def login(self):
        try:
            dados = self.corpo()
        except ValueError:
            return self.responder("JSON inválido", 400)

        email = (dados.get("email") or "").strip().lower()

        try:
            with conectar() as conn:
                with conn.cursor() as cur:
                    cur.execute("select password from users where email = %s", (email,))
                    linha = cur.fetchone()
        except Exception:
            traceback.print_exc()
            return self.responder("Erro ao entrar: " + traceback.format_exc(limit=1).strip().splitlines()[-1], 500)

        try:
            ok = entrar(dados.get("email"), dados.get("senha"), linha["password"] if linha else None)
        except ValueError as erro:
            return self.responder(str(erro), 400)

        if not ok:
            return self.responder("E-mail ou senha inválidos", 401)

        self.responder("ok", 200)

    def log_message(self, formato, *args):
        print("%s - %s" % (self.address_string(), formato % args), flush=True)


if __name__ == "__main__":
    print("http://127.0.0.1:8000", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8000), App).serve_forever()
