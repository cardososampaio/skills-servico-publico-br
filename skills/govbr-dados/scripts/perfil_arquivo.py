"""Descreve um arquivo local sem exibir registros, nomes ou identificadores.

Para tabelas CSV, TSV ou XLSX, informa o número de linhas e, por coluna, o
preenchimento, a quantidade de valores distintos e sinais de dado pessoal.
Categorias só são listadas em colunas sem sinal de dado pessoal, com poucos
valores curtos; valores com menos de 5 ocorrências não são listados, só
contados. Para outros formatos, informa só tipo e tamanho.

Os sinais são uma triagem por nome de coluna e formato do valor: a ausência de
sinal não prova que o arquivo não tenha dado pessoal, sensível ou restrito.

Uso:
    python perfil_arquivo.py ARQUIVO [--separador ";"] [--codificacao latin-1]
        [--planilha NOME]
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import tabela  # noqa: E402

MAXIMO_CATEGORIAS = 20
TAMANHO_CATEGORIA = 40
CONTAGEM_MINIMA = 5
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
TELEFONE = re.compile(r"(\+55\s?)?\(\d{2}\)\s?9?\d{4}[-\s]?\d{4}|\d{2}\s9\d{4}-\d{4}")
CPF = re.compile(r"\d{3}\.?\d{3}\.?\d{3}-?\d{2}")


def cpf_valido(texto):
    if not CPF.fullmatch(texto):
        return False
    d = [int(c) for c in texto if c.isdigit()]
    if len(set(d)) == 1:
        return False
    for posicao in (9, 10):
        resto = sum(v * p for v, p in zip(d[:posicao], range(posicao + 1, 1, -1))) * 10 % 11
        if d[posicao] != resto % 10:
            return False
    return True


def sinais_da_coluna(nome, valores):
    """valores: Counter dos valores preenchidos."""
    preenchidos = sum(valores.values())
    sinais = []
    if tabela.sugere_identificador(nome):
        sinais.append("nome_sugere_identificador")
    if preenchidos:
        for rotulo, teste in (("valores_parecem_cpf", cpf_valido),
                              ("valores_parecem_email", lambda v: bool(EMAIL.fullmatch(v))),
                              ("valores_parecem_telefone", lambda v: bool(TELEFONE.fullmatch(v)))):
            if sum(n for v, n in valores.items() if teste(v.strip())) >= max(1, 0.2 * preenchidos):
                sinais.append(rotulo)
        if sum(len(v) * n for v, n in valores.items()) / preenchidos > TAMANHO_CATEGORIA:
            sinais.append("texto_livre")
    return sinais


def perfil(caminho, separador=None, codificacao="utf-8-sig", planilha=None):
    caminho = Path(caminho)
    base = {"ok": True, "problemas": [], "formato": caminho.suffix.lower().lstrip("."),
            "bytes": caminho.stat().st_size}
    if caminho.suffix.lower() not in (".csv", ".tsv", ".txt", ".xlsx", ".xlsm"):
        return {**base, "tabular": False,
                "avisos": ["Formato não lido: registre no manifesto e converta localmente se precisar analisar."]}
    with tabela.ler(caminho, separador, codificacao, planilha) as (colunas, linhas):
        contagens = [Counter() for _ in colunas]
        total = 0
        for linha in linhas:
            total += 1
            for i, valor in enumerate(linha[:len(colunas)]):
                if valor.strip():
                    contagens[i][valor] += 1
    saida, pessoal = [], False
    for nome, valores in zip(colunas, contagens):
        preenchidos, distintos = sum(valores.values()), len(valores)
        sinais = sinais_da_coluna(nome, valores)
        quase_unico = preenchidos >= 20 and distintos >= 0.95 * preenchidos
        item = {"coluna": nome, "preenchidos": preenchidos, "vazios": total - preenchidos,
                "distintos": distintos, "sinais": sinais + (["quase_unico"] if quase_unico else [])}
        if sinais:
            pessoal = True
        elif (not quase_unico and 0 < distintos <= MAXIMO_CATEGORIAS
              and all(len(v) <= TAMANHO_CATEGORIA for v in valores)):
            item["categorias"] = {v: n for v, n in sorted(valores.items()) if n >= CONTAGEM_MINIMA}
            item["categorias_com_menos_de_5"] = sum(n < CONTAGEM_MINIMA for n in valores.values())
        saida.append(item)
    avisos = ["A triagem não prova a ausência de dado pessoal, sensível ou restrito."]
    if pessoal:
        avisos.insert(0, "Há sinais de dado pessoal: processe só se o servidor tiver avaliado que pode "
                         "neste ambiente; não abra nem exiba linhas.")
    return {**base, "tabular": True, "linhas": total, "colunas": saida,
            "possivel_dado_pessoal": pessoal, "avisos": avisos}


def principal(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("arquivo")
    parser.add_argument("--separador")
    parser.add_argument("--codificacao", default="utf-8-sig")
    parser.add_argument("--planilha")
    args = parser.parse_args(argv)
    try:
        resultado = perfil(args.arquivo, args.separador, args.codificacao, args.planilha)
    except (OSError, ValueError, KeyError) as erro:
        resultado = {"ok": False, "problemas": [str(erro)]}
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0 if resultado["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(principal())
