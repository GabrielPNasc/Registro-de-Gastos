"""Transcricao de audio no Groq e interpretacao do texto falado.

Duas responsabilidades:
  1. mandar o audio gravado no navegador para o Whisper (Groq);
  2. transformar a frase transcrita em descricao, valor e natureza.
"""

import json
import os
import re
import string
import unicodedata
import urllib.error
import urllib.request
import uuid

# Ordem de preferencia: precisao primeiro. O turbo e mais rapido, mas erra
# mais numero e palavra parecida ("cem" x "sem") em portugues.
MODELOS = ("whisper-large-v3", "whisper-large-v3-turbo")

# Frase de apoio enviada ao Whisper. Enviesa o modelo para o vocabulario de
# gastos e para escrever numero por extenso do jeito que o parser entende.
CONTEXTO = (
    "Registro de gastos em portugues do Brasil. "
    "Exemplos de frases: gastei cem reais no mercado; paguei trinta e cinco "
    "no onibus; recebi mil e duzentos de salario; comprei um lanche por quinze reais."
)

# Numeros escritos em portugues. Chaves sem acento: _sem_acento padroniza a entrada.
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

# Palavras que aparecem na fala mas nao sao o nome do gasto.
RUIDO = {
    "gastei", "paguei", "comprei", "foi", "de", "do", "da", "no", "na", "em",
    "um", "uma", "reais", "real", "pila", "conto", "contos", "por", "para",
    "o", "a", "os", "as", "e", "com", "recebi", "receber", "ganhei", "ganhar",
    "entrou", "entrada", "caiu", "receita", "reembolso", "estorno", "vendi",
    "vender", "perdi", "perder",
}

# Verbos que indicam dinheiro saindo.
SAIDAS = {"gastei", "paguei", "comprei", "perdi", "gasto", "pagar"}

# Verbos que indicam dinheiro entrando.
ENTRADAS = {
    "recebi", "receber", "ganhei", "ganhar", "entrou", "entrada", "receita",
    "reembolso", "estorno", "vendi", "vender", "caiu", "depositaram",
}

# Palavra-chave -> natureza provavel. A ordem e a prioridade de desempate.
PISTAS = {
    "impulse": ["delivery", "ifood", "lanche", "cerveja", "bar", "pizza", "doce", "sorvete", "cinema", "role"],
    "fixed": ["aluguel", "luz", "agua", "internet", "condominio", "escola", "faculdade", "plano", "seguro"],
    "variable": ["uber", "onibus", "metro", "gasolina", "combustivel", "mercado", "farmacia"],
}


def _sem_acento(texto):
    """Devolve o texto em minusculas e sem acento, para comparacao.

    NFD separa a letra do acento; a categoria "Mn" identifica os acentos,
    que sao jogados fora. Assim "Tres" e "tres" casam com a mesma chave.
    """
    decomposto = unicodedata.normalize("NFD", texto.lower())

    return "".join(letra for letra in decomposto if unicodedata.category(letra) != "Mn")


def _palavras(texto):
    """Gera as palavras do texto ja limpas: minusculas, sem pontuacao, sem acento.

    Gerador para nao montar lista quando so se precisa percorrer uma vez.
    texto None vira "" e resultaria em nada.
    """
    for parte in (texto or "").lower().split():
        yield _sem_acento(parte.strip(string.punctuation))


def valor_do_texto(texto):
    """Extrai o valor em reais de uma frase falada.

    Primeiro tenta digito ("45", "32,50"), que e mais confiavel.
    Se nao houver, soma os numeros escritos ("quarenta e cinco" -> 45),
    tratando "mil" como multiplicador ("mil e duzentos" -> 1200).
    Sem nenhum numero, devolve 0.0 e o chamador decide o que fazer.
    """
    achado = re.search(r"\d+(?:[.,]\d{1,2})?", texto or "")

    if achado:
        return float(achado.group(0).replace(",", "."))

    total = 0
    atual = 0
    achou = False

    for palavra in _palavras(texto):
        numero = NUMEROS.get(palavra)

        if numero is None:
            continue

        achou = True

        if numero == 1000:
            # "dois mil" = 2 * 1000; "mil" sozinho = (0 or 1) * 1000.
            total += (atual or 1) * 1000
            atual = 0
        else:
            atual += numero

    return float(total + atual) if achou else 0.0


def descricao_do_texto(texto):
    """Extrai o nome do gasto, descartando numero, ruido e digito.

    "gastei 45 no mercado" -> "mercado". Se tudo for descartado, usa
    "lancamento" porque a coluna description aceita nulo, mas vazio fica feio na tela.
    """
    palavras = []

    for palavra in _palavras(texto):
        if not palavra or palavra in NUMEROS or palavra in RUIDO:
            continue

        if palavra[0].isdigit():
            continue

        palavras.append(palavra)

    return " ".join(palavras) or "lançamento"


def natureza_do_texto(texto):
    """Classifica o gasto em fixed, variable ou impulse por palavra-chave.

    Compara por trecho, entao "pizzaria" tambem casa com "pizza".
    Sem pista nenhuma, assume variable, que e o caso mais comum.
    """
    limpo = _sem_acento(texto or "")

    for tipo, pistas in PISTAS.items():
        if any(pista in limpo for pista in pistas):
            return tipo

    return "variable"


def tipo_do_texto(texto):
    """Decide se a frase e entrada (income) ou saida (expense).

    Compara palavra inteira, nao trecho. Saida tem prioridade: se a frase
    misturar ("recebi e paguei"), o gasto e o que foi registrado.
    Sem verbo nenhum, assume expense, que e o uso mais comum.
    """
    palavras = set(_palavras(texto))

    if palavras & SAIDAS:
        return "expense"

    if palavras & ENTRADAS:
        return "income"

    return "expense"


def interpretar(texto):
    """Junta as leituras da frase em um dicionario pronto para o JSON.

    Quando e entrada e nao sobrou nenhum nome ("recebi 130"), a descricao
    vira "entrada", que e mais legivel na lista do que "lancamento".
    """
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


# Nomes aceitos para a chave, absorvendo como ela pode ter sido criada na Vercel.
NOMES_DA_CHAVE = ("GROQ_API_KEY", "GROQ_SECRET_KEY", "GROSECRET_KEY", "GROQ_KEY")


def _chave():
    """Le a chave do Groq do ambiente, ou None se nenhuma variavel existir.

    strip() remove espaco ou quebra de linha que vem junto no copiar/colar.
    """
    for nome in NOMES_DA_CHAVE:
        valor = os.environ.get(nome)

        if valor:
            return valor.strip()

    return None


def _cabecalhos(chave):
    """Cabecalhos HTTP da chamada ao Groq.

    O User-Agent proprio e obrigatorio: o padrao do urllib (Python-urllib/3.x)
    e bloqueado pela borda do Groq com 403, antes mesmo de validar a chave.
    """
    return {
        "Authorization": "Bearer " + chave,
        "User-Agent": "cifra/1.0",
        "Accept": "application/json",
    }


def _enviar(modelo, audio, nome, tipo, chave):
    """Faz o POST multipart com o audio e devolve o texto transcrito.

    O multipart e montado na mao para nao depender de biblioteca externa.
    Cada campo tem: "--boundary", cabecalho, linha vazia, valor, quebra.
    O arquivo vai com filename (o Groq deduz o formato pela extensao) e
    os bytes crus, sem encode. O "--boundary--" fecha o corpo.
    """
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
    """Transcreve o audio tentando os modelos em ordem.

    Sem chave, falha antes de gastar requisicao. So troca de modelo quando
    o Groq recusa o proprio modelo; erro de chave, cota ou rede nao melhora
    com outro modelo, entao aborta. Todo erro vira ValueError generico para
    a rota responder 502 sem expor detalhe ao navegador.
    """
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
