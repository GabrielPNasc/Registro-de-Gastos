
import base64
import binascii

PREFIXOS = {
    "data:image/jpeg;base64,": b"\xff\xd8\xff",
    "data:image/jpg;base64,": b"\xff\xd8\xff",
    "data:image/png;base64,": b"\x89PNG\r\n\x1a\n",
}

LIMITE_BYTES = 30 * 1024

LADO_MINIMO = 180
LADO_MAXIMO = 720

TAMANHO_MAXIMO = 45_000

SOF = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def _dimensoes_png(imagem):
    if len(imagem) < 24:
        raise ValueError("Imagem inválida.")

    largura = int.from_bytes(imagem[16:20], "big")
    altura = int.from_bytes(imagem[20:24], "big")
    return largura, altura


def _dimensoes_jpeg(imagem):
    posicao = 2

    while posicao + 9 < len(imagem):
        if imagem[posicao] != 0xFF:
            posicao += 1
            continue

        marcador = imagem[posicao + 1]

        if marcador == 0x01 or 0xD0 <= marcador <= 0xD8:
            posicao += 2
            continue

        if marcador == 0xD9:
            break

        tamanho = int.from_bytes(imagem[posicao + 2:posicao + 4], "big")

        if marcador in SOF:
            altura = int.from_bytes(imagem[posicao + 5:posicao + 7], "big")
            largura = int.from_bytes(imagem[posicao + 7:posicao + 9], "big")
            return largura, altura

        if tamanho < 2:
            break

        posicao += 2 + tamanho

    raise ValueError("Imagem inválida.")


def validar(texto):
    if not isinstance(texto, str) or not texto.strip():
        raise ValueError("Envie uma imagem.")

    if len(texto) > TAMANHO_MAXIMO:
        raise ValueError("Imagem acima de 30 KB. Escolha uma foto menor.")

    for prefixo, assinatura in PREFIXOS.items():
        if texto.startswith(prefixo):
            break
    else:
        raise ValueError("Formato não aceito. Use JPG ou PNG.")

    try:
        imagem = base64.b64decode(texto[len(prefixo):], validate=True)
    except (binascii.Error, ValueError):
        raise ValueError("Imagem inválida.")

    if not imagem.startswith(assinatura):
        raise ValueError("Imagem inválida.")

    if len(imagem) > LIMITE_BYTES:
        raise ValueError("Imagem acima de 30 KB. Escolha uma foto menor.")

    if prefixo == "data:image/png;base64,":
        largura, altura = _dimensoes_png(imagem)
    else:
        largura, altura = _dimensoes_jpeg(imagem)

    if largura != altura:
        raise ValueError("A foto precisa ser quadrada.")

    if largura < LADO_MINIMO or largura > LADO_MAXIMO:
        raise ValueError(
            "A foto precisa ter entre %d e %d pixels de lado." % (LADO_MINIMO, LADO_MAXIMO)
        )

    return texto
