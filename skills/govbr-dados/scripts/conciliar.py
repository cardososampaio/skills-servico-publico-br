"""Compara métricas calculadas por dois caminhos independentes.

A conciliação só tem valor se o segundo conjunto não for uma cópia do
primeiro: recalcule por outro motor (por exemplo SQL e Python) antes de
comparar. A concordância não comprova independência nem validade do método.

Entrada: dois CSV com as colunas metric_id,value,unit,reference_period,scope.
IDs de métrica devem ser únicos e o scope deve codificar recorte e filtros
de forma canônica, para que duas linhas com o mesmo ID sejam comparáveis.

Tolerâncias vão em um JSON, uma por métrica, com unidade, tolerância
absoluta ou relativa, justificativa e regra de arredondamento, por exemplo:

    {"m1": {"unidade": "BRL", "tolerancia_absoluta": "0.01",
            "justificativa": "arredondamento de centavos na fonte A",
            "arredondamento": "meio_para_cima", "definida_em": "2026-12-01",
            "precisao_declarada": "0.01"}}

Regras da tolerância, aplicadas antes de qualquer comparação:
  - sem justificativa, a tolerância é rejeitada: tolerância sem motivo
    registrado é ajuste sob medida para o resultado;
  - tolerância acima da precisão declarada no contrato, quando essa
    precisão existir (campo precisao_declarada), é rejeitada;
  - a unidade declarada precisa ser a unidade da métrica;
  - tolerancia_absoluta e tolerancia_relativa não se somam: informe uma
    só; a relativa é fração do valor da esquerda (0.01 = 1%);
  - arredondamento vale meio_para_cima, para_cima, para_baixo ou
    meio_par (padrão: meio_para_cima) e é aplicado à diferença absoluta
    antes da comparação, com as casas da tolerância absoluta.

Pré-registro: o resultado registra, por métrica, se a tolerância foi
definida antes da comparação (campo definida_em ou pre_registrada no
arquivo de tolerâncias). Sem esse campo, o resultado avisa que não há
pré-registro. A tolerância NÃO pode ser alterada depois de conhecida a
divergência: mudar a tolerância para acomodar um resultado já visto
invalida a conciliação, e este script não tem como detectar a mudança
sozinho. Por isso a data de definição precisa constar do arquivo e a
alteração posterior à comparação precisa ser registrada fora dele, com
nova execução e novo registro. Sem tolerância, exige igualdade exata.
"""
import argparse
import csv
import json
from decimal import Decimal, InvalidOperation, ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, ROUND_UP, localcontext
from pathlib import Path

import contrato_saida

COLUNAS = ("metric_id", "value", "unit", "reference_period", "scope")
ARREDONDAMENTOS = {"meio_para_cima": ROUND_HALF_UP, "para_cima": ROUND_UP,
                   "para_baixo": ROUND_DOWN, "meio_par": ROUND_HALF_EVEN}


def carregar(caminho):
    """Lê um CSV de métricas. Valores não finitos ou metadados faltantes
    impedem a comparação, porque não dá para saber o que está sendo comparado."""
    saida = {}
    with open(caminho, encoding="utf-8", newline="") as f:
        leitor = csv.DictReader(f, strict=True)
        if not set(COLUNAS) <= set(leitor.fieldnames or []):
            raise ValueError("schema")
        for linha in leitor:
            chave = linha["metric_id"]
            meta = tuple(linha[c] for c in ("unit", "reference_period", "scope"))
            if not chave or chave in saida or not all(meta):
                raise ValueError("ID duplicado ou metadados faltantes")
            try:
                valor = Decimal(linha["value"])
            except InvalidOperation:
                raise ValueError("valor não decimal")
            if not valor.is_finite():
                raise ValueError("valor não finito")
            saida[chave] = (valor, meta)
    if not saida:
        raise ValueError("conjunto vazio")
    return saida


def normalizar_tolerancias(tolerancias):
    """Valida o arquivo de tolerâncias antes da comparação e devolve
    (regras, avisos). Rejeita tolerância sem justificativa, sem unidade
    compatível, com valor inválido ou acima da precisão declarada.
    Formato legado ({"m1": "0.01"}) é rejeitado: não traz justificativa
    nem pré-registro, e aceitar seria validar um ajuste sem motivo."""
    regras, avisos = {}, []
    if not isinstance(tolerancias, dict):
        raise ValueError("tolerancias_devem_ser_um_objeto_por_metrica")
    for chave, espec in tolerancias.items():
        if not isinstance(espec, dict):
            raise ValueError(
                f"tolerancia_sem_justificativa: {chave} precisa de unidade, tolerancia e "
                "justificativa; o formato antigo sem justificativa nao e aceito")
        if not (espec.get("justificativa") or "").strip():
            raise ValueError(
                f"tolerancia_sem_justificativa: {chave} nao traz justificativa; "
                "a tolerancia nao pode ser alterada depois de conhecida a divergencia")
        if not (espec.get("unidade") or "").strip():
            raise ValueError(f"tolerancia_sem_unidade: {chave}")
        absoluta = espec.get("tolerancia_absoluta")
        relativa = espec.get("tolerancia_relativa")
        if (absoluta is None) == (relativa is None):
            raise ValueError(f"tolerancia_invalida: {chave} precisa de tolerancia_absoluta ou tolerancia_relativa")
        try:
            valor = Decimal(str(absoluta if absoluta is not None else relativa))
        except InvalidOperation:
            raise ValueError(f"tolerancia_invalida: {chave}")
        if not valor.is_finite() or valor < 0:
            raise ValueError(f"tolerancia_invalida: {chave}")
        precisao = espec.get("precisao_declarada")
        if precisao is not None:
            try:
                precisao = Decimal(str(precisao))
            except InvalidOperation:
                raise ValueError(f"precisao_declarada_invalida: {chave}")
            if absoluta is not None and valor > precisao:
                raise ValueError(
                    f"tolerancia_acima_da_precisao_declarada: {chave} tolera {valor} "
                    f"acima da precisao declarada {precisao}")
        arredondamento = espec.get("arredondamento", "meio_para_cima")
        if arredondamento not in ARREDONDAMENTOS:
            raise ValueError(f"arredondamento_invalido: {chave}")
        pre_registrada = bool(espec.get("definida_em") or espec.get("pre_registrada"))
        if not pre_registrada:
            avisos.append(f"tolerancia_sem_pre_registro: {chave} nao traz definida_em nem "
                          "pre_registrada; nao ha como atestar que foi definida antes da comparacao")
        regras[chave] = {
            "unidade": espec["unidade"],
            "tipo": "absoluta" if absoluta is not None else "relativa",
            "tolerancia": str(valor),
            "justificativa": espec["justificativa"],
            "arredondamento": arredondamento,
            "pre_registrada": pre_registrada,
            "definida_em": espec.get("definida_em"),
        }
    return regras, avisos


def comparar(esquerda, direita, tolerancias):
    regras, avisos = normalizar_tolerancias(tolerancias)
    a, b = carregar(esquerda), carregar(direita)
    problemas = []
    if set(a) != set(b):
        problemas.append({
            "tipo": "conjunto_de_metricas_diferente",
            "faltando_na_esquerda": sorted(set(b) - set(a)),
            "faltando_na_direita": sorted(set(a) - set(b)),
        })
    with localcontext() as ctx:
        ctx.prec = 100
        for chave in sorted(set(a) & set(b)):
            x, meta_a = a[chave]
            y, meta_b = b[chave]
            if meta_a != meta_b:
                problemas.append({"metric_id": chave, "tipo": "metadados_diferentes"})
                continue
            regra = regras.get(chave)
            if regra is not None and regra["unidade"] != meta_a[0]:
                raise ValueError(f"tolerancia_com_unidade_diferente_da_metrica: {chave}")
            diferenca = abs(x - y)
            if regra is None:
                tolerancia = Decimal("0")
            elif regra["tipo"] == "absoluta":
                tolerancia = Decimal(regra["tolerancia"])
                casas = -tolerancia.as_tuple().exponent if tolerancia.as_tuple().exponent < 0 else 0
                passo = Decimal(1).scaleb(-casas)
                diferenca = diferenca.quantize(passo, rounding=ARREDONDAMENTOS[regra["arredondamento"]])
            else:
                tolerancia = abs(x) * Decimal(regra["tolerancia"])
            if diferenca > tolerancia:
                problemas.append({
                    "metric_id": chave,
                    "tipo": "valor_diferente",
                    "diferenca": str(x - y),
                    "tolerancia": str(tolerancia),
                })
    return {
        "ok": not problemas,
        "comparadas": len(set(a) & set(b)),
        "problemas": problemas,
        "avisos": avisos,
        "tolerancias": regras,
        "nota": ("Concordância não comprova independência do cálculo nem validade metodológica. "
                 "A tolerância não pode ser alterada depois de conhecida a divergência."),
    }


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("esquerda")
    parser.add_argument("direita")
    parser.add_argument("--tolerancias", help="JSON com tolerância por metric_id (ver docstring)")
    parser.add_argument("--modo", choices=contrato_saida.MODOS, default="estrito")
    args = parser.parse_args()
    try:
        tolerancias = json.loads(Path(args.tolerancias).read_text(encoding="utf-8")) if args.tolerancias else {}
        base = comparar(args.esquerda, args.direita, tolerancias)
        resultado = contrato_saida.montar_saida(
            execution_status="concluido",
            validation_status="valido" if base["ok"] else "invalido",
            verification_status="verificado" if base["ok"] else "divergente",
            coverage_status="completa" if base["ok"] else "parcial",
            blocking_issues=[p.get("tipo", "problema") for p in base["problemas"]],
            next_action=("Revisar as divergencias ou o calculo antes de usar os valores."
                         if base["problemas"] else ""),
            dados=base)
    except (OSError, ValueError, TypeError, KeyError, InvalidOperation, csv.Error) as erro:
        resultado = contrato_saida.montar_saida(
            execution_status="falhou", validation_status="nao_verificado",
            verification_status="erro", coverage_status="inexistente",
            blocking_issues=["tolerancia_ou_entrada_invalida"], next_action=str(erro)[:200],
            dados={"tipo_erro": type(erro).__name__, "mensagem": str(erro)})
    raise SystemExit(contrato_saida.imprimir(resultado, args.modo))


if __name__ == "__main__":
    principal()
