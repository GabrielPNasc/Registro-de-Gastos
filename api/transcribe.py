
import json
import os
import string
import unicodedata
import urllib.error
import urllib.request
import uuid

MODELOS = ("whisper-large-v3", "whisper-large-v3-turbo")

CONTEXTO = (
    "Registro de gastos em portugues do Brasil. "
    "Exemplos de frases: gastei cem reais no mercado; paguei trinta e cinco "
    "no onibus; recebi mil e duzentos de salario; comprei um lanche por quinze reais."
)

NUMEROS = {
    "zero": 0, "um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4,
    "cinco": 5, "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10,
    "onze": 11, "doze": 12, "treze": 13, "quatorze": 14, "catorze": 14,
    "quinze": 15, "dezesseis": 16, "dezessete": 17, "dezoito": 18,
    "dezenove": 19, "vinte": 20, "trinta": 30, "quarenta": 40, "cinquenta": 50,
    "sessenta": 60, "setenta": 70, "oitenta": 80, "noventa": 90, "cem": 100,
    "cento": 100, "duzentos": 200, "trezentos": 300, "quatrocentos": 400,
    "quinhentos": 500, "seiscentos": 600, "setecentos": 700, "oitocentos": 800,
    "novecentos": 900, "mil": 1000,
}

RUIDO = {
    "gastei", "paguei", "comprei", "foi", "de", "do", "da", "no", "na", "em",
    "um", "uma", "reais", "real", "pila", "conto", "contos", "por", "para",
    "o", "a", "os", "as", "e", "com", "recebi", "receber", "ganhei", "ganhar",
    "entrou", "entrada", "caiu", "receita", "reembolso", "estorno", "vendi",
    "vender", "perdi", "perder",
}

SAIDAS = {"gastei", "paguei", "comprei", "perdi", "gasto", "pagar"}

ENTRADAS = {
    "recebi", "receber", "ganhei", "ganhar", "entrou", "entrada", "receita",
    "reembolso", "estorno", "vendi", "vender", "caiu", "depositaram",
}

PISTAS = {
    "impulse": ["delivery", "ifood", "lanche", "cerveja", "bar", "pizza", "doce", "sorvete", "cinema", "role"],
    "fixed": ["aluguel", "luz", "agua", "internet", "condominio", "escola", "faculdade", "plano", "seguro"],
    "variable": ["uber", "onibus", "metro", "gasolina", "combustivel", "mercado", "farmacia"],
}


def _sem_acento(texto):
    decomposto = unicodedata.normalize("NFD", texto.lower())

    return "".join(letra for letra in decomposto if unicodedata.category(letra) != "Mn")


def _palavras(texto):
    for parte in (texto or "").lower().split():
        yield _sem_acento(parte.strip(string.punctuation))


def _numero_escrito(trecho):
    limpo = trecho.strip().rstrip(".,")

    if not limpo:
        return 0.0

    if "," in limpo:
        inteiro, _, decimal = limpo.rpartition(",")
        inteiro = inteiro.replace(".", "")

        if len(decimal) == 3:
            return float((inteiro or "0") + decimal)

        return float((inteiro or "0") + "." + (decimal or "0"))

    if "." in limpo:
        inteiro, _, decimal = limpo.rpartition(".")

        if decimal and len(decimal) <= 2:
            return float((inteiro.replace(".", "") or "0") + "." + decimal)

    return float(limpo.replace(".", "") or 0)


def _numero_da_palavra(palavra):
    if palavra in NUMEROS:
        return float(NUMEROS[palavra])

    if palavra and palavra[0].isdigit():
        return _numero_escrito(palavra)

    return None


def _blocos_do_texto(texto):
    palavras = list(_palavras(texto))
    blocos = []
    atual = None
    ultimo = 0.0

    for indice, palavra in enumerate(palavras):
        numero = _numero_da_palavra(palavra)

        if numero is None:
            if palavra != "e" or atual is None:
                continue

            proximo = None

            if indice + 1 < len(palavras):
                proximo = _numero_da_palavra(palavras[indice + 1])

            if proximo is None:
                continue

            if 20 <= ultimo <= 90 and ultimo % 10 == 0 and 1 <= proximo <= 9:
                continue

            blocos.append(atual)
            atual = None
            ultimo = 0.0
            continue

        if palavra == "mil":
            atual = (atual or 1.0) * 1000
        else:
            atual = (atual or 0.0) + numero

        ultimo = numero

    if atual is not None:
        blocos.append(atual)

    return blocos


def valor_do_texto(texto):
    blocos = _blocos_do_texto(texto)

    if not blocos:
        return 0.0

    if len(blocos) == 1:
        return float(blocos[0])

    inteiro = sum(blocos[:-1])
    centavos = blocos[-1]

    if 10 <= centavos <= 99 and blocos[-2] < 1000:
        return round(float(inteiro) + centavos / 100, 2)

    return float(inteiro + centavos)


def descricao_do_texto(texto):
    palavras = []

    for palavra in _palavras(texto):
        if not palavra or palavra in NUMEROS or palavra in RUIDO:
            continue

        if palavra[0].isdigit():
            continue

        palavras.append(palavra)

    return " ".join(palavras) or "lançamento"


def natureza_do_texto(texto):
    limpo = _sem_acento(texto or "")

    for tipo, pistas in PISTAS.items():
        if any(pista in limpo for pista in pistas):
            return tipo

    return "variable"


def tipo_do_texto(texto):
    palavras = set(_palavras(texto))

    if palavras & SAIDAS:
        return "expense"

    if palavras & ENTRADAS:
        return "income"

    return "expense"


def interpretar(texto):
    texto = (texto or "").strip()
    tipo = tipo_do_texto(texto)
    descricao = descricao_do_texto(texto)

    if tipo == "income" and descricao == "lançamento":
        descricao = "entrada"

    return {
        "descricao": descricao,
        "valor": valor_do_texto(texto),
        "natureza": natureza_do_texto(texto),
        "tipo": tipo,
    }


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


def _enviar(modelo, audio, nome, tipo, chave):
    limite = "cifra" + uuid.uuid4().hex
    corpo = b""

    for campo, valor in (
        ("model", modelo),
        ("language", "pt"),
        ("response_format", "json"),
        ("temperature", "0"),
        ("prompt", CONTEXTO),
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
