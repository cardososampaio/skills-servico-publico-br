"""Estimativas com pesos replicados a partir de microdados locais, sem rede.

Lê o arquivo no ambiente local e devolve só agregados: proporção ou média, erro
padrão, margem, intervalo e coeficiente de variação, no total e por grupo. A
escala das réplicas e o centro da variância são obrigatórios e vêm do produtor:
o script não assume padrão. Com valores publicados em "conferir", informa se os
reproduz.

Variância: escala × soma dos quadrados dos desvios das estimativas replicadas
em torno da média das réplicas (centro "media") ou da estimativa com o peso
final (centro "estimativa"). Há uma só escala para todas as réplicas; desenhos
com fator por réplica ou linearização de Taylor pedem pacote especializado.

Uso:
    python replicas.py ENTRADA.json

Saída: JSON. Código 0 se calculou e reproduziu o que foi pedido para conferir;
1 se a entrada é inválida ou algum valor publicado não foi reproduzido.
"""
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import tabela  # noqa: E402

CAMPOS = {"arquivo", "separador", "codificacao", "planilha", "decimal", "peso", "replicas", "quantidade",
          "escala", "centro", "variavel", "valores_caso", "excluir_da_base", "grupos", "multiplicador",
          "minimo_por_grupo", "conferir"}
CENTROS = ("media", "estimativa")
CONFERIVEIS = ("estimativa", "erro_padrao", "margem")


def numero(valor, nome, decimal="."):
    if isinstance(valor, bool) or valor is None:
        raise ValueError(f"{nome}: informe um número")
    texto = str(valor).strip()
    if decimal == ",":
        texto = texto.replace(".", "").replace(",", ".") if "," in texto else texto
    try:
        n = float(texto)
    except ValueError:
        raise ValueError(f"{nome}: valor não numérico") from None
    if not math.isfinite(n):
        raise ValueError(f"{nome}: valor não finito")
    return n


def lista(entrada, campo, obrigatoria=False):
    valor = entrada.get(campo, [])
    if not isinstance(valor, list) or (obrigatoria and not valor):
        raise ValueError(f"{campo}: informe uma lista")
    return [str(v) for v in valor]


def ler_configuracao(entrada):
    if not isinstance(entrada, dict):
        raise ValueError("entrada: informe um objeto JSON")
    extras = set(entrada) - CAMPOS
    if extras:
        raise ValueError(f"campos desconhecidos: {sorted(extras)}")
    for campo in ("arquivo", "peso", "replicas", "quantidade", "escala", "centro", "variavel"):
        if entrada.get(campo) in (None, ""):
            raise ValueError(f"{campo}: obrigatório; escala e centro vêm da documentação do produtor")
    if entrada["centro"] not in CENTROS:
        raise ValueError(f"centro: use um de {list(CENTROS)}")
    escala = numero(entrada["escala"], "escala")
    quantidade = int(numero(entrada["quantidade"], "quantidade"))
    multiplicador = numero(entrada.get("multiplicador", "1.96"), "multiplicador")
    if escala <= 0 or quantidade < 2 or multiplicador <= 0:
        raise ValueError("escala e multiplicador positivos e ao menos 2 réplicas")
    if entrada.get("decimal", ".") not in (".", ","):
        raise ValueError('decimal: use "." ou ","')
    return escala, quantidade, multiplicador


def acumular(entrada, pasta, quantidade):
    """Soma, por grupo, pesos e pesos vezes o desfecho, para o peso final e cada réplica."""
    decimal = entrada.get("decimal", ".")
    caso = {tabela.categoria(v) for v in lista(entrada, "valores_caso")}
    fora = {tabela.categoria(v) for v in lista(entrada, "excluir_da_base")}
    nomes_grupo = lista(entrada, "grupos")
    tabela.recusar_identificadores(nomes_grupo)
    caminho = Path(entrada["arquivo"])
    caminho = caminho if caminho.is_absolute() else pasta / caminho
    with tabela.ler(caminho, entrada.get("separador"), entrada.get("codificacao", "utf-8-sig"),
                    entrada.get("planilha")) as (colunas, linhas):
        padrao = re.compile(re.escape(entrada["replicas"]) + r"0*([0-9]+)", re.IGNORECASE)
        replicas = sorted(((int(m.group(1)), i) for i, c in enumerate(colunas) if (m := padrao.fullmatch(c))))
        if len(replicas) != quantidade:
            raise ValueError(f"encontradas {len(replicas)} colunas de réplica com o prefixo "
                             f"{entrada['replicas']!r}; esperadas {quantidade}")
        posicoes = [i for _, i in replicas]
        peso, variavel = tabela.indices(colunas, [entrada["peso"], entrada["variavel"]])
        grupos_em = tabela.indices(colunas, nomes_grupo)
        somas, lidas, excluidas = {}, 0, 0
        for linha in linhas:
            lidas += 1
            bruto = linha[variavel].strip()
            if not bruto or tabela.categoria(bruto) in fora:
                excluidas += 1
                continue
            if caso:
                y = 1.0 if tabela.categoria(bruto) in caso else 0.0
            else:
                y = numero(bruto, f"linha {lidas}: {entrada['variavel']}", decimal)
            pesos = [numero(linha[i], f"linha {lidas}: peso", decimal) for i in [peso] + posicoes]
            chaves = [()]
            if nomes_grupo:
                chaves.append(tuple(tabela.categoria(linha[i]) or "(vazio)" for i in grupos_em))
            for chave in chaves:
                g = somas.get(chave)
                if g is None:
                    if len(somas) > tabela.MAXIMO_GRUPOS:
                        raise ValueError("grupos demais: revise as variáveis de agrupamento")
                    g = somas[chave] = [0, [0.0] * len(pesos), [0.0] * len(pesos)]
                g[0] += 1
                g[1] = [a + w for a, w in zip(g[1], pesos)]
                if y:
                    g[2] = [a + w * y for a, w in zip(g[2], pesos)]
    if not somas:
        raise ValueError("nenhuma linha na base depois das exclusões")
    return somas, nomes_grupo, lidas, excluidas, bool(caso)


def estimar(grupo, escala, centro, multiplicador):
    n, pesos, ponderados = grupo
    if any(p == 0 for p in pesos):
        raise ValueError("há réplica com soma de pesos zero em um grupo: agregue o recorte")
    estimativa = ponderados[0] / pesos[0]
    replicadas = [a / b for a, b in zip(ponderados[1:], pesos[1:])]
    meio = sum(replicadas) / len(replicadas) if centro == "media" else estimativa
    erro = math.sqrt(escala * sum((r - meio) ** 2 for r in replicadas))
    return {"n": n, "estimativa": estimativa, "erro_padrao": erro, "margem": multiplicador * erro,
            "intervalo": [estimativa - multiplicador * erro, estimativa + multiplicador * erro],
            "cv": erro / abs(estimativa) if estimativa else None}


def conferir(pedidos, resultados):
    saida = []
    for i, pedido in enumerate(pedidos):
        grupo = {k: tabela.categoria(v) for k, v in (pedido.get("grupo") or {}).items()}
        achado = next((r for r in resultados if r["grupo"] == grupo), None)
        if achado is None or "estimativa" not in achado:
            raise ValueError(f"conferir[{i}]: grupo ausente ou suprimido")
        tolerancia = numero(pedido.get("tolerancia"), f"conferir[{i}].tolerancia")
        medidas = [m for m in CONFERIVEIS if m in pedido]
        if not medidas or tolerancia < 0:
            raise ValueError(f"conferir[{i}]: informe tolerância e ao menos uma de {list(CONFERIVEIS)}")
        for medida in medidas:
            publicado = numero(pedido[medida], f"conferir[{i}].{medida}")
            diferenca = achado[medida] - publicado
            saida.append({"grupo": grupo, "medida": medida, "publicado": publicado,
                          "calculado": round(achado[medida], 8), "diferenca": round(diferenca, 8),
                          "reproduz": abs(diferenca) <= tolerancia})
    return saida


def avaliar(entrada, pasta="."):
    try:
        escala, quantidade, multiplicador = ler_configuracao(entrada)
        minimo = int(numero(entrada.get("minimo_por_grupo", 5), "minimo_por_grupo"))
        somas, nomes, lidas, excluidas, proporcao = acumular(entrada, Path(pasta), quantidade)
        resultados, suprimidos = [], 0
        for chave in sorted(somas):
            grupo = dict(zip(nomes, chave)) if chave else {}
            if somas[chave][0] < minimo:
                suprimidos += 1
                continue
            resultados.append({"grupo": grupo, **estimar(somas[chave], escala, entrada["centro"], multiplicador)})
        conferencia = conferir(entrada.get("conferir") or [], resultados)
        reproduziu = all(c["reproduz"] for c in conferencia) if conferencia else None
        avisos = []
        if reproduziu is None:
            avisos.append("Nenhum valor publicado foi conferido: não apresente o erro como validado.")
        if reproduziu is False:
            avisos.append("O publicado não foi reproduzido: não publique o erro próprio; revise escala, "
                          "centro e base na documentação do produtor.")
        if suprimidos:
            avisos.append(f"{suprimidos} grupo(s) com menos de {minimo} registros foram suprimidos.")
        if any(0 < r.get("n", 0) < 30 for r in resultados):
            avisos.append("Há grupo com menos de 30 registros: estimativa instável.")
        if proporcao and any("intervalo" in r and (r["intervalo"][0] < 0 or r["intervalo"][1] > 1)
                             for r in resultados):
            avisos.append("Intervalo normal fora de 0 a 1: use outro método de intervalo para esse grupo.")
        for r in resultados:
            for campo in ("estimativa", "erro_padrao", "margem", "cv"):
                if r.get(campo) is not None:
                    r[campo] = round(r[campo], 8)
            if "intervalo" in r:
                r["intervalo"] = [round(v, 8) for v in r["intervalo"]]
        return {"ok": reproduziu is not False,
                "problemas": [] if reproduziu is not False else ["valor publicado não reproduzido"],
                "tipo": "proporcao" if proporcao else "media",
                "configuracao": {"escala": escala, "centro": entrada["centro"], "replicas": quantidade,
                                 "multiplicador": multiplicador},
                "linhas_lidas": lidas, "fora_da_base": excluidas, "resultados": resultados,
                "conferencia": conferencia, "reproduziu_publicado": reproduziu, "avisos": avisos}
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as erro:
        return {"ok": False, "problemas": [str(erro)]}


def principal(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(json.dumps({"ok": False, "problemas": ["uso: replicas.py ENTRADA.json"]}, ensure_ascii=False))
        return 1
    try:
        with open(argv[0], encoding="utf-8-sig") as arquivo:
            entrada = json.load(arquivo, parse_float=str)
    except (OSError, ValueError) as erro:
        print(json.dumps({"ok": False, "problemas": [f"entrada ilegível: {erro}"]}, ensure_ascii=False))
        return 1
    resultado = avaliar(entrada, Path(argv[0]).resolve().parent)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0 if resultado["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(principal())
