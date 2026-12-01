import json
import os
import urllib.request
import uuid


def transcrever(audio, nome, tipo):
    limite = "cifra" + uuid.uuid4().hex
    corpo = b""

    for campo, valor in (
        ("model", "whisper-large-v3-turbo"),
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
            "Authorization": "Bearer " + os.environ["GROQ_API_KEY"],
            "Content-Type": "multipart/form-data; boundary=" + limite,
        },
        method="POST",
    )

    with urllib.request.urlopen(pedido, timeout=60) as resposta:
        dados = json.loads(resposta.read().decode("utf-8"))

    return (dados.get("text") or "").strip()
