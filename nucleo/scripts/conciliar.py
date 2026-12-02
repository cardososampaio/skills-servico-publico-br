"""Compara métricas calculadas por dois caminhos independentes.

A conciliação só tem valor se o segundo conjunto não for uma cópia do
primeiro: recalcule por outro motor (por exemplo SQL e Python) antes de
comparar. A concordância não comprova independência nem validade do método.

Entrada: dois CSV com as colunas metric_id,value,unit,reference_period,scope.
IDs de métrica devem ser únicos e o scope deve codificar recorte e filtros
de forma canônica, para que duas linhas com o mesmo ID sejam comparáveis.
Tolerâncias absolutas por métrica vão em um JSON, por exemplo {"m1": "0.01"};
sem tolerância, exige igualdade exata.
"""
import argparse
import csv
import json
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path

COLUNAS = ("metric_id", "value", "unit", "reference_period", "scope")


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


def comparar(esquerda, direita, tolerancias):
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
            tolerancia = Decimal(str(tolerancias.get(chave, "0")))
            if not tolerancia.is_finite() or tolerancia < 0:
                raise ValueError("tolerância inválida")
            if abs(x - y) > tolerancia:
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
        "nota": "Concordância não comprova independência do cálculo nem validade metodológica.",
    }


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("esquerda")
    parser.add_argument("direita")
    parser.add_argument("--tolerancias", help="JSON com tolerância absoluta por metric_id")
    args = parser.parse_args()
    try:
        tolerancias = json.loads(Path(args.tolerancias).read_text(encoding="utf-8")) if args.tolerancias else {}
        resultado = comparar(args.esquerda, args.direita, tolerancias)
    except (OSError, ValueError, TypeError, KeyError, InvalidOperation, csv.Error) as erro:
        resultado = {"ok": False, "tipo_erro": type(erro).__name__, "mensagem": str(erro)}
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(0 if resultado["ok"] else 1)


if __name__ == "__main__":
    principal()
