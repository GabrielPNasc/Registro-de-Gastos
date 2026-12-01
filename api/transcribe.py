import json
import os
import urllib.error
import urllib.request
import uuid

MODELOS = ("whisper-large-v3-turbo", "whisper-large-v3")

NOMES_DA_CHAVE = ("GROQ_API_KEY", "GROQ_SECRET_KEY", "GROSECRET_KEY", "GROQ_KEY")


def _chave():
    for nome in NOMES_DA_CHAVE:
        valor = os.environ.get(nome)

        if valor:
            return valor.strip()

    return None


def _cabecalhos(chave):
    return {
        "Authorization": "Bearer " + chave,
        "User-Agent": "cifra/1.0",
        "Accept": "application/json",
    }


def amostra():
    import io
    import wave

    buffer = io.BytesIO()

    with wave.open(buffer, "wb") as arquivo:
        arquivo.setnchannels(1)
        arquivo.setsampwidth(2)
        arquivo.setframerate(16000)
        arquivo.writeframes(b"\x00\x00" * 16000)

    return buffer.getvalue()


def testar_audio():
    try:
        texto = transcrever(amostra(), "teste.wav", "audio/wav")
        return "audio ok"
    except Exception:
        return "audio falhou"


def checar():
    chave = _chave()

    if not chave:
        return "chave ausente"

    pedido = urllib.request.Request(
        "https://api.groq.com/openai/v1/models",
        headers=_cabecalhos(chave),
    )

    try:
        with urllib.request.urlopen(pedido, timeout=15) as resposta:
            return "chave valida"
    except urllib.error.HTTPError as erro:
        print("checagem: groq", erro.code)
        return "chave recusada " + str(erro.code)
    except Exception as erro:
        print("checagem:", type(erro).__name__)
        return "sem acesso a groq"


def _enviar(modelo, audio, nome, tipo, chave):
    limite = "cifra" + uuid.uuid4().hex
    corpo = b""

    for campo, valor in (
        ("model", modelo),
        ("language", "pt"),
        ("response_format", "json"),
    ):
        corpo += (
            f"--{limite}\r\n"
            f'Content-Disposition: form-data; name="{campo}"\r\n\r\n'
            f"{valor}\r\n"
        ).encode("utf-8")

    corpo += (
        f"--{limite}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{nome}"\r\n'
        f"Content-Type: {tipo}\r\n\r\n"
    ).encode("utf-8")
    corpo += audio
    corpo += f"\r\n--{limite}--\r\n".encode("utf-8")

    pedido = urllib.request.Request(
        "https://api.groq.com/openai/v1/audio/transcriptions",
        data=corpo,
        headers={
            **_cabecalhos(chave),
            "Content-Type": "multipart/form-data; boundary=" + limite,
        },
        method="POST",
    )

    with urllib.request.urlopen(pedido, timeout=60) as resposta:
        dados = json.loads(resposta.read().decode("utf-8"))

    return (dados.get("text") or "").strip()


def transcrever(audio, nome, tipo):
    chave = _chave()

    if not chave:
        print("transcricao: nenhuma variavel com a chave do Groq")
        raise ValueError("configuracao")

    for modelo in MODELOS:
        try:
            return _enviar(modelo, audio, nome, tipo, chave)
        except urllib.error.HTTPError as erro:
            detalhe = erro.read().decode("utf-8", "ignore")
            print("transcricao:", modelo, erro.code, detalhe[:300])

            if erro.code == 400 and "model" in detalhe:
                continue

            raise ValueError("groq")
        except Exception as erro:
            print("transcricao:", modelo, type(erro).__name__, str(erro)[:200])
            raise ValueError("groq")

    raise ValueError("groq")
