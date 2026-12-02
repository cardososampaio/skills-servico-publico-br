"""Operações de referência para métricas agregadas, sem rede.

Os cálculos usam Decimal para que valores monetários e razões não sofram
arredondamento de ponto flutuante. Ausência é preservada como None: um
denominador zero ou um valor faltante nunca viram zero.

A biblioteca não define o que cada indicador significa. A definição do
estimando, do numerador e do denominador cabe ao contrato de métricas da
análise (ver references/indicadores-e-comparacoes.md da skill que a usa).
"""
from collections import Counter
from decimal import Decimal, localcontext


def numero(valor):
    """Converte para Decimal. Recusa float e bool, que não representam
    exatamente valores decimais e podem esconder erro de arredondamento."""
    if valor is None:
        return None
    if isinstance(valor, (float, bool)):
        raise TypeError("Use Decimal, inteiro ou string decimal; não float/bool")
    d = Decimal(valor)
    if not d.is_finite():
        raise ValueError("Valor não finito")
    return d


def razao(numerador, denominador, escala=1, proporcao=False):
    """Razão, taxa ou proporção. Devolve None se um valor faltar ou se o
    denominador for zero: o resultado é indefinido, não zero.

    proporcao=True exige que o numerador seja subconjunto do denominador."""
    n, d, s = (numero(x) for x in (numerador, denominador, escala))
    if n is None or d is None or d == 0:
        return None
    if s is None or s <= 0 or d < 0:
        raise ValueError("Escala ou denominador inválido")
    if proporcao and not 0 <= n <= d:
        raise ValueError("Numerador não é subconjunto do denominador")
    with localcontext() as ctx:
        ctx.prec = 50
        return n / d * s


def deflacionar(nominal, indice_periodo, indice_base):
    """Valor real em moeda do período base: nominal × índice(base) / índice(t).
    Os dois índices devem vir da mesma série oficial."""
    n, t, b = (numero(x) for x in (nominal, indice_periodo, indice_base))
    if None in (n, t, b):
        return None
    if t <= 0 or b <= 0:
        raise ValueError("Índice deve ser positivo")
    with localcontext() as ctx:
        ctx.prec = 50
        return n * b / t


def variacao_relativa(inicial, final):
    """Variação percentual. Só definida com base positiva e final não negativo;
    com mudança de sinal, use diferença absoluta e explique."""
    a, b = (numero(x) for x in (inicial, final))
    if a is None or b is None or a == 0:
        return None
    if a < 0 or b < 0:
        raise ValueError("Mudança com sinal negativo exige interpretação própria")
    with localcontext() as ctx:
        ctx.prec = 50
        return (b - a) / a * 100


def perfil_juncao(chaves_esquerda, chaves_direita):
    """Diagnóstico de cardinalidade antes de uma junção por igualdade de chaves.

    Recebe as chaves normalizadas de cada lado (tuplas para chave composta;
    None para chave ausente). Não executa a junção nem valida equivalência
    semântica: mostra quantas linhas ficariam sem par e se a junção interna
    multiplicaria linhas."""
    esq, dir_ = Counter(chaves_esquerda), Counter(chaves_direita)
    nulo_esq, nulo_dir = esq.pop(None, 0), dir_.pop(None, 0)
    comuns = esq.keys() & dir_.keys()
    return {
        "linhas_esquerda": sum(esq.values()) + nulo_esq,
        "linhas_direita": sum(dir_.values()) + nulo_dir,
        "chaves_nulas_esquerda": nulo_esq,
        "chaves_nulas_direita": nulo_dir,
        "chaves_duplicadas_esquerda": sum(v > 1 for v in esq.values()),
        "chaves_duplicadas_direita": sum(v > 1 for v in dir_.values()),
        "chaves_muitos_para_muitos": sum(esq[k] > 1 and dir_[k] > 1 for k in comuns),
        "linhas_sem_par_esquerda": nulo_esq + sum(esq[k] for k in esq.keys() - dir_.keys()),
        "linhas_sem_par_direita": nulo_dir + sum(dir_[k] for k in dir_.keys() - esq.keys()),
        "linhas_juncao_interna": sum(esq[k] * dir_[k] for k in comuns),
    }
