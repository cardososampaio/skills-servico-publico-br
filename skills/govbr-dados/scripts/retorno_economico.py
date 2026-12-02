"""Cálculos de avaliação econômica e de diferenças em diferenças, sem rede.

Valor presente, valor presente líquido (VPL), razão benefício-custo (RBC), taxa
interna de retorno (TIR), pesos distributivos e a aritmética de diferenças em
diferenças. Usa Decimal; recusa float para não esconder arredondamento.

Os resultados valem só sob as premissas informadas (fluxos, taxas, horizonte,
estimativa de efeito). O script não escolhe taxa de desconto, não estima efeito
causal e não testa premissas de identificação: isso cabe à análise
(ver references/avaliacao-economica-e-eficiencia.md e metodos-causais.md).

Uso:
    python retorno_economico.py ENTRADA.json

Saída: JSON com os resultados de cada seção presente (acb, pesos, dd) e a lista
de problemas. Código 0 se a entrada foi válida e calculada; 1 caso contrário.
"""
import json
import sys
from decimal import Decimal, InvalidOperation, localcontext

PRECISAO = 50
CASAS = Decimal("0.000001")


def numero(valor, nome):
    """Converte texto decimal ou inteiro em Decimal finito."""
    if isinstance(valor, (float, bool)) or valor is None:
        raise ValueError(f"{nome}: use texto decimal ou inteiro, não {type(valor).__name__}")
    try:
        d = Decimal(str(valor))
    except InvalidOperation:
        raise ValueError(f"{nome}: valor não numérico ({valor!r})") from None
    if not d.is_finite():
        raise ValueError(f"{nome}: valor não finito")
    return d


def valor_presente(fluxo, taxa):
    """Soma de fluxo[t] / (1 + taxa)^t, com t = posição na lista (0 = hoje)."""
    if taxa <= -1:
        raise ValueError("taxa deve ser maior que -1")
    with localcontext() as ctx:
        ctx.prec = PRECISAO
        return sum((v / (1 + taxa) ** t for t, v in enumerate(fluxo)), Decimal(0))


def mudancas_de_sinal(fluxo):
    sinais = [v > 0 for v in fluxo if v != 0]
    return sum(a != b for a, b in zip(sinais, sinais[1:]))


def tir(fluxo, minimo=Decimal("-0.99"), maximo=Decimal("10"), iteracoes=200):
    """Taxa que zera o VPL, por bisseção. Devolve None quando o fluxo líquido não
    muda de sinal exatamente uma vez (TIR inexistente ou não única) ou quando a
    raiz está fora do intervalo pesquisado."""
    if mudancas_de_sinal(fluxo) != 1:
        return None
    baixo, alto = minimo, maximo
    f_baixo, f_alto = valor_presente(fluxo, baixo), valor_presente(fluxo, alto)
    if f_baixo == 0:
        return baixo
    if (f_baixo > 0) == (f_alto > 0):
        return None
    with localcontext() as ctx:
        ctx.prec = PRECISAO
        for _ in range(iteracoes):
            meio = (baixo + alto) / 2
            f_meio = valor_presente(fluxo, meio)
            if f_meio == 0 or alto - baixo < Decimal("1e-12"):
                return meio
            if (f_meio > 0) == (f_baixo > 0):
                baixo, f_baixo = meio, f_meio
            else:
                alto = meio
        return (baixo + alto) / 2


def texto(valor):
    return None if valor is None else str(valor.quantize(CASAS))


def calcular_acb(secao):
    beneficios = [numero(v, f"beneficios[{i}]") for i, v in enumerate(secao.get("beneficios", []))]
    custos = [numero(v, f"custos[{i}]") for i, v in enumerate(secao.get("custos", []))]
    taxas = [numero(v, f"taxas[{i}]") for i, v in enumerate(secao.get("taxas", []))]
    if not beneficios or len(beneficios) != len(custos):
        raise ValueError("acb: beneficios e custos precisam ter o mesmo número de períodos")
    if not taxas:
        raise ValueError("acb: informe ao menos uma taxa de desconto")
    if any(v < 0 for v in beneficios + custos):
        raise ValueError("acb: benefícios e custos são informados como valores não negativos")
    liquido = [b - c for b, c in zip(beneficios, custos)]
    cenarios, sinais = [], set()
    for taxa in taxas:
        vp_b, vp_c = valor_presente(beneficios, taxa), valor_presente(custos, taxa)
        with localcontext() as ctx:
            ctx.prec = PRECISAO
            rbc = vp_b / vp_c if vp_c > 0 else None
        if vp_b != vp_c:
            sinais.add(vp_b > vp_c)
        cenarios.append({"taxa": str(taxa), "vp_beneficios": texto(vp_b), "vp_custos": texto(vp_c),
                         "vpl": texto(vp_b - vp_c), "rbc": texto(rbc)})
    taxa_interna = tir(liquido)
    avisos = []
    if taxa_interna is None:
        avisos.append("TIR inexistente, não única ou fora de -99% a 1000%: decida pelo VPL")
    if len(sinais) > 1:
        avisos.append("o sinal do VPL muda entre as taxas testadas: a decisão depende da taxa")
    return {"periodos": len(beneficios), "periodo": secao.get("periodo"), "unidade": secao.get("unidade"),
            "cenarios": cenarios, "tir": texto(taxa_interna), "avisos": avisos}


def calcular_pesos(secao):
    referencia = numero(secao.get("renda_mediana_populacao"), "renda_mediana_populacao")
    epsilons = [numero(v, f"epsilons[{i}]") for i, v in enumerate(secao.get("epsilons", []))]
    grupos = secao.get("grupos", [])
    if referencia <= 0 or not epsilons or not grupos:
        raise ValueError("pesos: informe renda de referência positiva, epsilons e grupos")
    if any(e < 0 for e in epsilons):
        raise ValueError("pesos: epsilon não pode ser negativo")
    saida = []
    for i, grupo in enumerate(grupos):
        renda = numero(grupo.get("renda_mediana"), f"grupos[{i}].renda_mediana")
        beneficio = numero(grupo.get("beneficio"), f"grupos[{i}].beneficio")
        if renda <= 0:
            raise ValueError(f"pesos: renda mediana do grupo {i} deve ser positiva")
        por_epsilon = []
        with localcontext() as ctx:
            ctx.prec = PRECISAO
            for e in epsilons:
                peso = (referencia / renda) ** e
                por_epsilon.append({"epsilon": str(e), "peso": texto(peso),
                                    "beneficio_ponderado": texto(beneficio * peso)})
        saida.append({"nome": grupo.get("nome", f"grupo {i}"), "beneficio_sem_peso": str(beneficio),
                      "ponderacoes": por_epsilon})
    return {"renda_mediana_populacao": str(referencia), "grupos": saida}


def calcular_dd(secao):
    campos = ("tratados_antes", "tratados_depois", "comparacao_antes", "comparacao_depois")
    v = {c: numero(secao.get(c), c) for c in campos}
    var_t = v["tratados_depois"] - v["tratados_antes"]
    var_c = v["comparacao_depois"] - v["comparacao_antes"]
    return {"variacao_tratados": str(var_t), "variacao_comparacao": str(var_c),
            "diferenca_em_diferencas": str(var_t - var_c),
            "aviso": ("Aritmética de médias de grupo: não testa tendências paralelas nem dá "
                      "erro-padrão. Só é efeito causal se o desenho sustentar o contrafactual.")}


SECOES = {"acb": calcular_acb, "pesos": calcular_pesos, "dd": calcular_dd}


def avaliar(entrada):
    if not isinstance(entrada, dict) or not set(entrada) & set(SECOES):
        return {"ok": False, "problemas": ["informe ao menos uma seção: acb, pesos ou dd"]}
    resultado, problemas = {}, []
    for nome, funcao in SECOES.items():
        if nome in entrada:
            try:
                resultado[nome] = funcao(entrada[nome])
            except (ValueError, TypeError, AttributeError) as erro:
                problemas.append(f"{nome}: {erro}")
    desconhecidas = sorted(set(entrada) - set(SECOES))
    if desconhecidas:
        problemas.append(f"seções desconhecidas: {desconhecidas}")
    return {"ok": not problemas, "problemas": problemas, **resultado}


def principal(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(json.dumps({"ok": False, "problemas": ["uso: retorno_economico.py ENTRADA.json"]},
                         ensure_ascii=False))
        return 1
    try:
        with open(argv[0], encoding="utf-8") as arquivo:
            entrada = json.load(arquivo, parse_float=str)
    except (OSError, ValueError) as erro:
        print(json.dumps({"ok": False, "problemas": [f"entrada ilegível: {erro}"]}, ensure_ascii=False))
        return 1
    resultado = avaliar(entrada)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0 if resultado["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(principal())
