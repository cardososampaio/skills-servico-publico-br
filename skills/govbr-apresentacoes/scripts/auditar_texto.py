"""Triagem mecânica de prosa genérica em textos em português.

O script conta o que pode ser contado: frases e parágrafos longos, vocabulário
de enchimento, paralelismos automáticos e aberturas de parágrafo repetidas.
Ele não julga função nem raciocínio: um texto pode passar no script e continuar
genérico, ou receber aviso por uso legítimo de um termo. A decisão final é da
revisão humana.

Vocabulário de enchimento é erro (código de saída 1). Os demais achados são
avisos: ficam a cargo de quem revisa decidir se há problema.
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path

VOCABULARIO_VAZIO = (
    "é importante destacar", "é importante ressaltar", "importante destacar", "importante ressaltar",
    "cabe mencionar", "cabe destacar", "vale ressaltar", "vale destacar", "é preciso destacar",
    "é necessário reconhecer", "é fundamental compreender", "neste contexto", "em um mundo cada vez mais",
    "num mundo cada vez mais", "cada vez mais presente", "mais do que nunca", "ao longo dos últimos anos",
    "em constante evolução", "em última análise", "de modo geral", "sob essa perspectiva", "sem dúvida",
    "desempenha um papel crucial", "desempenham um papel crucial", "desempenha um papel importante",
    "tem o potencial de", "abre novas possibilidades", "representa um marco", "é um divisor de águas",
    "promove uma reflexão", "contribui para o debate", "lançar luz", "dar voz", "construir pontes",
    "pavimentar", "catalisar", "alavancar", "potencializar", "empoderar", "sinergia", "disruptivo",
    "o futuro dirá", "o caminho é longo", "é preciso continuar avançando", "diante desse cenário",
    "diante deste cenário", "na atualidade", "no cenário atual",
)
ADJETIVOS_AVALIATIVOS = (
    "importante", "relevante", "fundamental", "crucial", "essencial", "significativo", "robusto",
    "estratégico", "valioso", "notável", "notavelmente", "pivotal", "inovador", "eficaz",
)
PADRAO_PARALELISMO = re.compile(r"n[aã]o (?:apenas|só|somente) .{1,80},? (?:mas|como) (?:também|tamb[eé]m)", re.I)
PADRAO_FRASE = re.compile(r"(?<=[.!?])[\)\]”\"']*\s+(?=[A-ZÀ-Ú0-9\"“(])")
PADRAO_PALAVRA = re.compile(r"\w+(?:-\w+)*", re.UNICODE)


def _sem_acento(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", texto.lower()) if not unicodedata.combining(c))


def dividir_frases(paragrafo):
    return [s.strip() for s in PADRAO_FRASE.split(paragrafo) if s and s.strip()]


def analisar(texto, limite_frase=35, limite_paragrafo=6):
    """Analisa o texto. Devolve vocabulário_vazio (erros) e avisos."""
    paragrafos = [p.strip() for p in re.split(r"\n\s*\n", texto) if p.strip()]
    frases = [frase for paragrafo in paragrafos for frase in dividir_frases(paragrafo)]
    palavras = PADRAO_PALAVRA.findall(texto)
    texto_rido = _sem_acento(texto)

    vocabulario = []
    # Termos mais longos primeiro, para que "importante destacar" não seja
    # contado de novo dentro de "é importante destacar".
    cobertos = []
    for termo in sorted(VOCABULARIO_VAZIO, key=len, reverse=True):
        padrao = re.escape(_sem_acento(termo))
        ocorrencias = [m.span() for m in re.finditer(padrao, texto_rido)]
        proprios = [(i, f) for i, f in ocorrencias if not any(a <= i and f <= b for a, b in cobertos)]
        if proprios:
            cobertos.extend(proprios)
            trechos = [texto[max(0, i - 30):i + len(termo) + 30].replace("\n", " ") for i, _ in proprios[:3]]
            vocabulario.append({"termo": termo, "ocorrencias": len(proprios), "trechos": trechos})

    frases_longas = []
    numero = 0
    for paragrafo in paragrafos:
        for frase in dividir_frases(paragrafo):
            numero += 1
            n = len(PADRAO_PALAVRA.findall(frase))
            if n > limite_frase:
                frases_longas.append({"frase": numero, "palavras": n, "trecho": frase[:80]})

    paragrafos_longos = [
        {"paragrafo": i + 1, "frases": len(dividir_frases(p)), "trecho": p[:80]}
        for i, p in enumerate(paragrafos) if len(dividir_frases(p)) > limite_paragrafo
    ]

    aberturas_repetidas = []
    if paragrafos:
        # Compara as duas primeiras palavras: uma palavra só gera ruído em português.
        atual, sequencia = None, []
        for i, paragrafo in enumerate(paragrafos + [""]):
            palavras_iniciais = PADRAO_PALAVRA.findall(paragrafo)[:2]
            primeira = _sem_acento(" ".join(palavras_iniciais)) if palavras_iniciais else None
            if primeira == atual:
                sequencia.append(i + 1)
                continue
            if len(sequencia) >= 3:
                aberturas_repetidas.append({"abertura": atual, "paragrafos": sequencia})
            atual, sequencia = primeira, [i + 1] if primeira else []

    avaliativos = {a: len(re.findall(rf"\b{a}\b", texto, flags=re.I)) for a in ADJETIVOS_AVALIATIVOS}
    paralelismos = [m.group(0)[:90] for m in PADRAO_PARALELISMO.finditer(texto)]
    media = round(len(palavras) / len(frases), 1) if frases else 0
    return {
        "ok": not vocabulario,
        "vocabulario_vazio": vocabulario,
        "avisos": {
            "frases_longas": frases_longas,
            "paragrafos_longos": paragrafos_longos,
            "aberturas_repetidas": aberturas_repetidas,
            "paralelismos": paralelismos,
            "adjetivos_avaliativos": {k: v for k, v in avaliativos.items() if v},
        },
        "contagens": {
            "palavras": len(palavras),
            "frases": len(frases),
            "paragrafos": len(paragrafos),
            "media_palavras_por_frase": media,
            "travessoes": texto.count("—"),
            "reticencias": texto.count("...") + texto.count("…"),
        },
        "nota": "Triagem mecânica: não avalia função do parágrafo nem força do argumento.",
    }


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("arquivo")
    parser.add_argument("--limite-frase", type=int, default=35, help="palavras por frase acima do qual há aviso")
    parser.add_argument("--limite-paragrafo", type=int, default=6, help="frases por parágrafo acima do qual há aviso")
    args = parser.parse_args()
    try:
        resultado = analisar(Path(args.arquivo).read_text(encoding="utf-8"), args.limite_frase, args.limite_paragrafo)
    except OSError as erro:
        resultado = {"ok": False, "tipo_erro": type(erro).__name__, "mensagem": str(erro)}
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(0 if resultado.get("ok") else 1)


if __name__ == "__main__":
    principal()
