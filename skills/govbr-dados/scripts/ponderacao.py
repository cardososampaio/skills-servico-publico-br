"""Ajuste de respostas voluntárias pela composição conhecida da população, sem rede.

Recebe contagens agregadas por célula ("celulas") ou um arquivo local de
respostas ("arquivo"), que o próprio script agrega sem exibir linhas, e calcula
pesos por pós-estratificação (totais conjuntos conhecidos) ou raking (só os
totais de cada variável), com diagnósticos.

O ajuste corrige apenas o que as variáveis usadas explicam. As respostas não
vieram de sorteio: o script não calcula margem de erro amostral. Variância de
pesquisas probabilísticas, com pesos replicados ou desenho complexo, não é
feita aqui (ver references/amostras-e-pesquisas.md).

Uso:
    python ponderacao.py ENTRADA.json

Saída: JSON com resultado bruto e ajustado de uma proporção, pesos, diagnósticos,
conferência em variáveis não usadas, limites sem suposição e cenários sobre quem
não respondeu. Código 0 se a entrada foi válida e calculada; 1 caso contrário.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import tabela  # noqa: E402

METODOS = ("pos_estratificacao", "raking")
CELULA_PEQUENA = 30
ITERACOES = 1000
TOLERANCIA = 1e-10


def inteiro(valor, nome):
    """Contagem inteira não negativa, informada como inteiro ou texto."""
    if isinstance(valor, bool) or not isinstance(valor, (int, str)):
        raise ValueError(f"{nome}: use contagem inteira")
    try:
        n = int(valor)
    except ValueError:
        raise ValueError(f"{nome}: contagem não inteira ({valor!r})") from None
    if n < 0:
        raise ValueError(f"{nome}: contagem negativa")
    return n


def texto(registro, variavel, nome):
    if variavel not in registro or registro[variavel] in (None, ""):
        raise ValueError(f"{nome}: falta a variável {variavel!r}")
    return str(registro[variavel])


def totais(mapa, nome):
    if not isinstance(mapa, dict) or not mapa:
        raise ValueError(f"{nome}: informe os totais por categoria")
    return {str(k): inteiro(v, f"{nome}.{k}") for k, v in mapa.items()}


def ler_celulas(celulas, variaveis, conferidas):
    if not isinstance(celulas, list) or not celulas:
        raise ValueError("celulas: informe ao menos uma célula")
    saida, vistas = [], set()
    for i, celula in enumerate(celulas):
        nome = f"celulas[{i}]"
        valores = {v: texto(celula, v, nome) for v in variaveis + conferidas}
        n = inteiro(celula.get("n"), f"{nome}.n")
        casos = inteiro(celula.get("casos"), f"{nome}.casos")
        if casos > n:
            raise ValueError(f"{nome}: casos maior que n")
        chave = tuple(valores.values())
        if chave in vistas:
            raise ValueError(f"{nome}: célula repetida")
        vistas.add(chave)
        if n:
            saida.append({"valores": valores, "n": n, "casos": casos})
    if not saida:
        raise ValueError("celulas: nenhum respondente")
    return saida


def agregar_arquivo(config, variaveis, conferidas, pasta):
    """Lê as respostas no ambiente local e devolve só contagens por célula."""
    if not isinstance(config, dict):
        raise ValueError("arquivo: informe um objeto com caminho, desfecho e valores_caso")
    extras = set(config) - {"caminho", "desfecho", "valores_caso", "separador", "codificacao", "planilha"}
    if extras:
        raise ValueError(f"arquivo: campos desconhecidos {sorted(extras)}")
    casos = config.get("valores_caso")
    if not config.get("caminho") or not config.get("desfecho") or not isinstance(casos, list) or not casos:
        raise ValueError("arquivo: informe caminho, desfecho e a lista valores_caso")
    casos = {tabela.categoria(v) for v in casos}
    nomes = variaveis + conferidas
    tabela.recusar_identificadores(nomes + [config["desfecho"]])
    caminho = Path(config["caminho"])
    caminho = caminho if caminho.is_absolute() else Path(pasta) / caminho
    somas, lidas, excluidas = {}, 0, 0
    with tabela.ler(caminho, config.get("separador"), config.get("codificacao", "utf-8-sig"),
                    config.get("planilha")) as (colunas, linhas):
        posicoes = tabela.indices(colunas, nomes + [config["desfecho"]])
        for linha in linhas:
            lidas += 1
            valores = [tabela.categoria(linha[i]) if i < len(linha) else "" for i in posicoes]
            if not all(valores):
                excluidas += 1
                continue
            chave = tuple(valores[:-1])
            if chave not in somas and len(somas) >= tabela.MAXIMO_GRUPOS:
                raise ValueError("células demais: revise as variáveis de ajuste")
            soma = somas.setdefault(chave, [0, 0])
            soma[0] += 1
            soma[1] += valores[-1] in casos
    celulas = [{**dict(zip(nomes, chave)), "n": n, "casos": c} for chave, (n, c) in somas.items()]
    return celulas, {"linhas_lidas": lidas, "linhas_excluidas_por_vazio": excluidas}


def agrupar(celulas, variaveis):
    """Soma respondentes e casos por combinação das variáveis de ajuste."""
    grupos = {}
    for c in celulas:
        chave = tuple(c["valores"][v] for v in variaveis)
        g = grupos.setdefault(chave, {"n": 0, "casos": 0})
        g["n"] += c["n"]
        g["casos"] += c["casos"]
    return grupos


def pos_estratificar(grupos, variaveis, populacao):
    if not isinstance(populacao, list) or not populacao:
        raise ValueError("populacao: na pós-estratificação, informe uma lista de células com total")
    alvo = {}
    for i, linha in enumerate(populacao):
        chave = tuple(texto(linha, v, f"populacao[{i}]") for v in variaveis)
        if chave in alvo:
            raise ValueError(f"populacao[{i}]: célula repetida")
        alvo[chave] = inteiro(linha.get("total"), f"populacao[{i}].total")
    sem_cadastro = [k for k in grupos if alvo.get(k, 0) == 0]
    if sem_cadastro:
        raise ValueError(f"há respondentes em células ausentes ou zeradas na população: {sem_cadastro}")
    vazias = [k for k, t in alvo.items() if t and k not in grupos]
    if vazias:
        raise ValueError(f"células sem respondentes: {vazias}. Agrupe categorias com justificativa "
                         "ou use raking; não é possível ajustar o que ninguém respondeu")
    excesso = [k for k, g in grupos.items() if g["n"] > alvo[k]]
    if excesso:
        raise ValueError(f"mais respondentes que população em {excesso}: confira duplicidades e universo")
    return {k: alvo[k] / g["n"] for k, g in grupos.items()}, sum(alvo.values())


def rake(grupos, variaveis, populacao):
    if not isinstance(populacao, dict) or set(populacao) != set(variaveis):
        raise ValueError("populacao: no raking, informe os totais de cada variável de ajuste e só delas")
    margens = {v: totais(populacao[v], f"populacao.{v}") for v in variaveis}
    somas = {v: sum(m.values()) for v, m in margens.items()}
    if len(set(somas.values())) != 1:
        raise ValueError(f"os totais das variáveis não somam a mesma população: {somas}")
    for i, v in enumerate(variaveis):
        respondentes = {}
        for k, g in grupos.items():
            respondentes[k[i]] = respondentes.get(k[i], 0) + g["n"]
        fora = [c for c in respondentes if margens[v].get(c, 0) == 0]
        if fora:
            raise ValueError(f"{v}: respondentes em categorias ausentes ou zeradas na população: {fora}")
        vazias = [c for c, t in margens[v].items() if t and c not in respondentes]
        if vazias:
            raise ValueError(f"{v}: categorias sem respondentes: {vazias}")
        excesso = [c for c, n in respondentes.items() if n > margens[v][c]]
        if excesso:
            raise ValueError(f"{v}: mais respondentes que população em {excesso}")
    pesos = dict.fromkeys(grupos, 1.0)
    for _ in range(ITERACOES):
        for i, v in enumerate(variaveis):
            atual = {}
            for k, g in grupos.items():
                atual[k[i]] = atual.get(k[i], 0.0) + pesos[k] * g["n"]
            for k in grupos:
                pesos[k] *= margens[v][k[i]] / atual[k[i]]
        erro = 0.0
        for i, v in enumerate(variaveis):
            atual = {}
            for k, g in grupos.items():
                atual[k[i]] = atual.get(k[i], 0.0) + pesos[k] * g["n"]
            erro = max([erro] + [abs(atual[c] / t - 1) for c, t in margens[v].items() if t])
        if erro < TOLERANCIA:
            return pesos, next(iter(somas.values()))
    raise ValueError("raking não convergiu: há células vazias incompatíveis com os totais; "
                     "agrupe categorias ou revise as variáveis")


def conferir(celulas, pesos, variaveis, conferencia, populacao_total):
    """Compara a composição bruta e ajustada com a população em variáveis que não
    entraram no ajuste. É o teste disponível de que os pesos aproximam o público."""
    saida = {}
    for variavel, mapa in conferencia.items():
        alvo = totais(mapa, f"conferencia.{variavel}")
        if sum(alvo.values()) != populacao_total:
            raise ValueError(f"conferencia.{variavel}: totais somam {sum(alvo.values())}, "
                             f"população do ajuste é {populacao_total}")
        bruto, ajustado = {}, {}
        for c in celulas:
            cat = c["valores"][variavel]
            peso = pesos[tuple(c["valores"][v] for v in variaveis)]
            bruto[cat] = bruto.get(cat, 0) + c["n"]
            ajustado[cat] = ajustado.get(cat, 0.0) + peso * c["n"]
        fora = sorted(set(bruto) - set(alvo))
        if fora:
            raise ValueError(f"conferencia.{variavel}: categorias ausentes na população: {fora}")
        n, soma = sum(bruto.values()), sum(ajustado.values())
        saida[variavel] = [{
            "categoria": cat,
            "populacao_pct": round(100 * t / populacao_total, 4),
            "respondentes_bruto_pct": round(100 * bruto.get(cat, 0) / n, 4),
            "respondentes_ajustado_pct": round(100 * ajustado.get(cat, 0.0) / soma, 4),
            "diferenca_ajustado_pp": round(100 * (ajustado.get(cat, 0.0) / soma - t / populacao_total), 4),
        } for cat, t in alvo.items()]
    return saida


def cenarios(grupos, pesos, populacao_total, deltas):
    """Proporção na população se, em cada célula, quem não respondeu diferir de
    quem respondeu em delta pontos percentuais (limitado a 0% e 100%)."""
    saida = []
    for i, delta in enumerate(deltas):
        if isinstance(delta, bool) or not isinstance(delta, (int, float, str)):
            raise ValueError(f"cenarios_pp[{i}]: use número em pontos percentuais")
        d = float(delta) / 100
        if not -1 <= d <= 1:
            raise ValueError(f"cenarios_pp[{i}]: fora do intervalo de -100 a 100")
        total = 0.0
        for k, g in grupos.items():
            p = g["casos"] / g["n"]
            ausentes = (pesos[k] - 1) * g["n"]
            total += g["casos"] + ausentes * min(1.0, max(0.0, p + d))
        saida.append({"nao_respondentes_diferem_pp": float(delta),
                      "proporcao": round(total / populacao_total, 6)})
    return saida


def avaliar(entrada, pasta="."):
    try:
        if not isinstance(entrada, dict):
            raise ValueError("entrada: informe um objeto JSON")
        extras = set(entrada) - {"metodo", "variaveis", "celulas", "arquivo", "populacao", "conferencia",
                                 "cenarios_pp"}
        if extras:
            raise ValueError(f"campos desconhecidos: {sorted(extras)}")
        metodo, variaveis = entrada.get("metodo"), entrada.get("variaveis")
        if metodo not in METODOS:
            raise ValueError(f"metodo: use um de {list(METODOS)}")
        if (not isinstance(variaveis, list) or not variaveis
                or not all(isinstance(v, str) and v for v in variaveis)
                or len(set(variaveis)) != len(variaveis)):
            raise ValueError("variaveis: informe os nomes das variáveis de ajuste, sem repetir")
        conferencia = entrada.get("conferencia") or {}
        if not isinstance(conferencia, dict) or set(conferencia) & set(variaveis):
            raise ValueError("conferencia: use apenas variáveis que não entram no ajuste")
        reservados = {"n", "casos", "total"} & (set(variaveis) | set(conferencia))
        if reservados:
            raise ValueError(f"nomes reservados usados como variável: {sorted(reservados)}")
        origem, brutas = None, entrada.get("celulas")
        if "arquivo" in entrada:
            if "celulas" in entrada:
                raise ValueError("informe celulas ou arquivo, não os dois")
            brutas, origem = agregar_arquivo(entrada["arquivo"], variaveis, list(conferencia), pasta)
        celulas = ler_celulas(brutas, variaveis, list(conferencia))
        grupos = agrupar(celulas, variaveis)
        ajuste = pos_estratificar if metodo == "pos_estratificacao" else rake
        pesos, populacao = ajuste(grupos, variaveis, entrada.get("populacao"))

        n = sum(g["n"] for g in grupos.values())
        casos = sum(g["casos"] for g in grupos.values())
        soma = sum(pesos[k] * g["n"] for k, g in grupos.items())
        soma_quadrados = sum(pesos[k] ** 2 * g["n"] for k, g in grupos.items())
        n_efetivo = soma ** 2 / soma_quadrados
        bruto = casos / n
        ajustado = sum(pesos[k] * g["casos"] for k, g in grupos.items()) / soma
        pequenas = [dict(zip(variaveis, k)) for k, g in grupos.items() if g["n"] < CELULA_PEQUENA]

        avisos = [
            "Sem margem de erro amostral: as respostas não vieram de sorteio, e a fórmula de "
            "amostra aleatória não se aplica nem ao resultado bruto nem ao ajustado.",
            "O ajuste supõe que, dentro de cada célula, quem não respondeu se parece com quem "
            "respondeu, e corrige só o que as variáveis usadas explicam.",
        ]
        if not conferencia:
            avisos.append("Sem variável de conferência: o ajuste não foi testado contra um total "
                          "conhecido que tenha ficado fora do cálculo.")
        if pequenas:
            avisos.append(f"{len(pequenas)} célula(s) com menos de {CELULA_PEQUENA} respondentes: pesos "
                          "instáveis; avalie também o risco de reidentificação antes de divulgar.")

        if origem and origem["linhas_excluidas_por_vazio"]:
            avisos.append(f"{origem['linhas_excluidas_por_vazio']} linha(s) sem desfecho ou sem variável ficaram "
                          "fora: informe quantas e avalie se diferem das demais.")
        if origem and not casos:
            avisos.append("Nenhuma linha com os valores_caso informados: confira a grafia das categorias.")

        resultado = {
            "ok": True, "problemas": [], "metodo": metodo, "variaveis": variaveis,
            "bruto": {"proporcao": round(bruto, 6), "casos": casos, "respondentes": n},
            "ajustado": {"proporcao": round(ajustado, 6),
                         "diferenca_do_bruto_pp": round(100 * (ajustado - bruto), 4)},
            "pesos": [{**dict(zip(variaveis, k)), "respondentes": g["n"], "peso": round(pesos[k], 6)}
                      for k, g in grupos.items()],
            "diagnostico": {
                "populacao": populacao, "taxa_de_resposta": round(n / populacao, 6),
                "peso_minimo": round(min(pesos.values()), 6), "peso_maximo": round(max(pesos.values()), 6),
                "razao_maior_menor": round(max(pesos.values()) / min(pesos.values()), 4),
                "n_efetivo": round(n_efetivo, 1), "efeito_da_ponderacao": round(n / n_efetivo, 4),
                "celulas_pequenas": pequenas,
            },
            "limites_sem_suposicao": {"minimo": round(casos / populacao, 6),
                                      "maximo": round((casos + populacao - n) / populacao, 6)},
        }
        if origem:
            resultado["origem"] = origem
        if conferencia:
            resultado["conferencia"] = conferir(celulas, pesos, variaveis, conferencia, populacao)
        deltas = entrada.get("cenarios_pp")
        if deltas is not None:
            if not isinstance(deltas, list):
                raise ValueError("cenarios_pp: informe uma lista")
            if min(pesos.values()) < 1 - 1e-9:
                avisos.append("Cenários não calculados: há célula com peso menor que 1, em que a "
                              "população implícita é menor que o número de respondentes.")
            else:
                resultado["cenarios"] = cenarios(grupos, pesos, populacao, deltas)
        resultado["avisos"] = avisos
        return resultado
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as erro:
        return {"ok": False, "problemas": [str(erro)]}


def principal(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(json.dumps({"ok": False, "problemas": ["uso: ponderacao.py ENTRADA.json"]}, ensure_ascii=False))
        return 1
    try:
        with open(argv[0], encoding="utf-8-sig") as arquivo:
            entrada = json.load(arquivo)
    except (OSError, ValueError) as erro:
        print(json.dumps({"ok": False, "problemas": [f"entrada ilegível: {erro}"]}, ensure_ascii=False))
        return 1
    resultado = avaliar(entrada, Path(argv[0]).resolve().parent)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0 if resultado["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(principal())
