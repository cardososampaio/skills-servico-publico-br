"""Calcula a nota e a decisão de encaminhamento a partir de um parecer em JSON.

Entrada: um JSON com três campos.
  dimensoes: nota de 0 a 1 para cada dimensão aplicável da rubrica;
  nao_aplicaveis: motivo, por dimensão, para a que não se aplica ao produto;
  bloqueios: lista de {"nome": "...", "falhou": true ou false}.

A nota bruta é a soma de nota × peso, com peso total 100. O peso das
dimensões não aplicáveis é redistribuído: a nota normalizada leva a bruta à
escala de 100 sobre o peso aplicável. Cada dimensão precisa receber nota ou
um motivo para ser não aplicável, nunca os dois. A rubrica e os pesos estão
em references/rubrica-e-bloqueios.md.

Decisão, nesta ordem:
  bloqueado                  algum bloqueio falhou, seja qual for a nota;
  reprovado                  nota normalizada abaixo de 80;
  revisao_necessaria         nota normalizada de 80 a 89,99;
  apto_para_revisao_humana   nota normalizada de 90 ou mais, sem bloqueio.

As duas notas são arredondadas a duas casas antes da comparação. A decisão é
uma proposta de encaminhamento: nenhuma saída deste script equivale a
aprovação, que cabe à revisão de uma pessoa.

Entrada inválida (nota fora do intervalo, dimensão desconhecida ou faltando,
item não aplicável sem motivo, bloqueio mal formado) devolve ok false e a
mensagem do problema. Os demais campos do parecer, como os achados, são
ignorados e podem permanecer no arquivo.

Saída: JSON. ok é verdadeiro apenas quando a decisão é apto_para_revisao_humana.
Código de saída 0 nesse caso e 1 nos demais.

Uso:
    python calcular_rubrica.py parecer.json
"""
import argparse
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

DIMENSOES = {
    "exatidao_numerica": 25,
    "fontes_proveniencia": 20,
    "rigor_metodologico": 15,
    "integridade_dados": 10,
    "interpretacao": 10,
    "visualizacao": 10,
    "reprodutibilidade": 5,
    "seguranca_conformidade": 5,
}
APTO = "apto_para_revisao_humana"
DUAS_CASAS = Decimal("0.01")


def validar(entrada):
    """Confere o parecer e devolve (notas, nao_aplicaveis, bloqueios_falhos).
    Levanta ValueError com uma mensagem que nomeia o campo a corrigir."""
    if not isinstance(entrada, dict):
        raise ValueError("o parecer deve ser um objeto JSON")
    notas = entrada.get("dimensoes")
    nao_aplicaveis = entrada.get("nao_aplicaveis", {})
    if not isinstance(notas, dict):
        raise ValueError("dimensoes ausentes ou fora do formato de objeto")
    if not isinstance(nao_aplicaveis, dict):
        raise ValueError("nao_aplicaveis fora do formato de objeto")
    for nome in sorted(set(notas) | set(nao_aplicaveis)):
        if nome not in DIMENSOES:
            raise ValueError(f"dimensao desconhecida: {nome}")
    for nome, motivo in nao_aplicaveis.items():
        if not isinstance(motivo, str) or not motivo.strip():
            raise ValueError(f"item nao aplicavel sem motivo: {nome}")
    for nome, valor in notas.items():
        if nome in nao_aplicaveis:
            raise ValueError(f"dimensao com nota e nao aplicavel ao mesmo tempo: {nome}")
        # bool é subclasse de int em Python: True não é uma nota.
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise ValueError(f"nota fora do formato numerico: {nome}")
        nota = Decimal(str(valor))
        if not nota.is_finite() or not 0 <= nota <= 1:
            raise ValueError(f"nota fora do intervalo de 0 a 1: {nome}")
    faltando = sorted(set(DIMENSOES) - set(notas) - set(nao_aplicaveis))
    if faltando:
        raise ValueError(f"dimensao faltando: {faltando[0]}")
    if not notas:
        raise ValueError("nenhuma dimensao com nota")
    bloqueios = entrada.get("bloqueios")
    if not isinstance(bloqueios, list):
        raise ValueError("bloqueios ausentes ou fora do formato de lista")
    falhos = []
    for item in bloqueios:
        if (not isinstance(item, dict) or not isinstance(item.get("nome"), str)
                or not item["nome"].strip() or not isinstance(item.get("falhou"), bool)):
            raise ValueError("cada bloqueio precisa de nome e de falhou verdadeiro ou falso")
        if item["falhou"]:
            falhos.append(item["nome"])
    return {nome: Decimal(str(valor)) for nome, valor in notas.items()}, nao_aplicaveis, falhos


def calcular(notas):
    """Devolve (nota bruta, nota normalizada), com duas casas. Decimal evita
    que 79,999999... apareça onde o auditor calculou 80."""
    peso_aplicavel = sum(DIMENSOES[nome] for nome in notas)
    bruta = sum(nota * DIMENSOES[nome] for nome, nota in notas.items())
    normalizada = bruta * 100 / peso_aplicavel
    return bruta.quantize(DUAS_CASAS, rounding=ROUND_HALF_UP), normalizada.quantize(DUAS_CASAS, rounding=ROUND_HALF_UP)


def decidir(normalizada, falhos):
    if falhos:
        return "bloqueado"
    if normalizada < 80:
        return "reprovado"
    if normalizada < 90:
        return "revisao_necessaria"
    return APTO


def avaliar(entrada):
    """Parecer validado -> dicionário de saída."""
    notas, nao_aplicaveis, falhos = validar(entrada)
    bruta, normalizada = calcular(notas)
    decisao = decidir(normalizada, falhos)
    return {
        "ok": decisao == APTO,
        "nota_bruta": float(bruta),
        "nota_normalizada": float(normalizada),
        "peso_aplicavel": 100 - sum(DIMENSOES[nome] for nome in nao_aplicaveis),
        "nao_aplicaveis": nao_aplicaveis,
        "bloqueios_falhos": falhos,
        "decisao": decisao,
        "nota": "Decisão proposta pelo cálculo. Aprovação cabe à revisão humana.",
    }


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("parecer", help="JSON com dimensoes, nao_aplicaveis e bloqueios")
    args = parser.parse_args()
    try:
        resultado = avaliar(json.loads(Path(args.parecer).read_text(encoding="utf-8")))
    except (OSError, ValueError) as erro:
        # JSON inválido e encoding inválido também chegam aqui como ValueError.
        resultado = {"ok": False, "tipo_erro": type(erro).__name__, "mensagem": str(erro)}
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(0 if resultado["ok"] else 1)


if __name__ == "__main__":
    principal()
