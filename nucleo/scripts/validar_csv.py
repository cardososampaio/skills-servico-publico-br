"""Valida um CSV com contrato explícito de colunas, tipos e chaves.

Serve para arquivos pequenos e médios que caibam na memória. Para bases
grandes, aplique os mesmos controles em SQL ou em blocos.

Regras que o agente costuma esquecer, e que o script aplica:
  - zero e ausência são coisas diferentes (ausência em coluna obrigatória é erro);
  - código com zero à esquerda e identificador alfanumérico permanecem texto;
  - valores monetários não aceitam notação científica nem "NaN";
  - chave primária duplicada ou faltante é erro, não aviso.

O relatório traz tipo de problema, coluna e número da linha, nunca o valor.
Quando o cabeçalho diverge do contrato, o relatório lista as colunas
faltantes, extras e duplicadas, em vez de só registrar "schema". A leitura
usa utf-8-sig, para aceitar arquivo com marca de ordem de byte.
Arquivo interno, restrito ou com dado pessoal é validado quando o servidor
avaliar que pode; o contrato declara a classificação.

Tipos: string, integer, decimal (ponto decimal, sem separador de milhar),
date (AAAA-MM-DD) e boolean (true/false). O contrato é um JSON; use como
modelo assets/contrato-dados.json da skill que acompanha este script.
"""
import argparse
import csv
import json
import re
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

import contrato_saida

TIPOS = ("string", "integer", "decimal", "date", "boolean")
CLASSIFICACOES = ("publico_agregado_nao_pessoal", "publico_microdado_anonimizado", "interno", "restrito",
                  "pessoal", "sigiloso", "nao_informada")
PADRAO_INTEIRO = re.compile(r"[+-]?[0-9]+")
PADRAO_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)")
PADRAO_DATA = re.compile(r"\d{4}-\d{2}-\d{2}")


class Relatorio:
    """Acumula contagens por tipo de problema e até 30 exemplos, para que a
    saída seja curta o bastante para ser lida."""

    def __init__(self):
        self.contagens = {}
        self.exemplos = []

    def registrar(self, tipo, coluna=None, linha=None):
        self.contagens[tipo] = self.contagens.get(tipo, 0) + 1
        if len(self.exemplos) < 30:
            self.exemplos.append({"tipo": tipo, "coluna": coluna, "linha": linha})

    def resultado(self, linhas, colunas_faltantes=None, colunas_extras=None, colunas_duplicadas=None):
        saida = {
            "ok": not self.contagens,
            "linhas": linhas,
            "contagens": self.contagens,
            "exemplos": self.exemplos,
        }
        if colunas_faltantes is not None:
            saida["colunas_faltantes"] = colunas_faltantes
        if colunas_extras is not None:
            saida["colunas_extras"] = colunas_extras
        if colunas_duplicadas is not None:
            saida["colunas_duplicadas"] = colunas_duplicadas
        return saida


def _vazio(valor, espec):
    return not valor.strip() or valor in espec.get("missing_values", [])


def validar(caminho, contrato):
    """Devolve um dicionário com ok, linhas, contagens por tipo de problema e
    exemplos sem valores."""
    if contrato.get("classification") not in CLASSIFICACOES:
        raise ValueError(f"Declare a classificação do arquivo: {', '.join(CLASSIFICACOES)}")
    colunas = contrato["columns"]
    chaves = contrato["primary_key"]
    if not colunas or not chaves or len(set(chaves)) != len(chaves) or not set(chaves) <= set(colunas):
        raise ValueError("Contrato sem colunas ou sem chave válida")
    for nome, espec in colunas.items():
        if espec["type"] not in TIPOS:
            raise ValueError(f"Tipo não suportado: {nome}")
        if "pattern" in espec:
            re.compile(espec["pattern"])

    relatorio = Relatorio()
    vistas = set()
    linhas = 0
    with Path(caminho).open(encoding=contrato.get("encoding", "utf-8-sig"), newline="") as f:
        leitor = csv.DictReader(f, delimiter=contrato.get("delimiter", ","), strict=True)
        cabecalho = leitor.fieldnames or []
        duplicadas = sorted({c for c in cabecalho if cabecalho.count(c) > 1})
        faltantes = sorted(set(colunas) - set(cabecalho))
        extras = sorted(set(cabecalho) - set(colunas)) if not contrato.get("allow_extra_columns", False) else []
        if duplicadas or faltantes or extras:
            relatorio.registrar("schema")
            return relatorio.resultado(0, colunas_faltantes=faltantes,
                                       colunas_extras=extras, colunas_duplicadas=duplicadas)
        for linha in leitor:
            linhas += 1
            if None in linha or any(v is None for v in linha.values()):
                relatorio.registrar("linha_irregular", linha=linhas)
                continue
            chave = tuple(linha[k] for k in chaves)
            if any(_vazio(v, colunas[k]) for k, v in zip(chaves, chave)):
                relatorio.registrar("chave_faltante", linha=linhas)
            elif chave in vistas:
                relatorio.registrar("chave_duplicada", linha=linhas)
            else:
                vistas.add(chave)
            for coluna, espec in colunas.items():
                valor, tipo, numero = linha[coluna], espec["type"], None
                if _vazio(valor, espec):
                    if not espec.get("nullable", False):
                        relatorio.registrar("nulo", coluna, linhas)
                    continue
                try:
                    if tipo == "integer":
                        if not PADRAO_INTEIRO.fullmatch(valor):
                            raise ValueError
                        numero = Decimal(valor)
                    elif tipo == "decimal":
                        if not PADRAO_DECIMAL.fullmatch(valor):
                            raise ValueError
                        numero = Decimal(valor)
                        if not numero.is_finite():
                            raise ValueError
                    elif tipo == "date":
                        if not PADRAO_DATA.fullmatch(valor):
                            raise ValueError
                        date.fromisoformat(valor)
                    elif tipo == "boolean" and valor not in ("true", "false"):
                        raise ValueError
                except (ValueError, InvalidOperation):
                    relatorio.registrar("tipo", coluna, linhas)
                    continue
                if "pattern" in espec and not re.fullmatch(espec["pattern"], valor):
                    relatorio.registrar("padrao", coluna, linhas)
                if "allowed" in espec and valor not in espec["allowed"]:
                    relatorio.registrar("dominio", coluna, linhas)
                if numero is not None:
                    if "min" in espec and numero < Decimal(str(espec["min"])):
                        relatorio.registrar("faixa", coluna, linhas)
                    if "max" in espec and numero > Decimal(str(espec["max"])):
                        relatorio.registrar("faixa", coluna, linhas)
    if contrato.get("expected_rows") is not None and linhas != contrato["expected_rows"]:
        relatorio.registrar("contagem_de_linhas")
    if linhas < contrato.get("min_rows", 1):
        relatorio.registrar("minimo_de_linhas")
    return relatorio.resultado(linhas)


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv")
    parser.add_argument("contrato")
    parser.add_argument("--modo", choices=contrato_saida.MODOS, default="estrito")
    args = parser.parse_args()
    try:
        base = validar(args.csv, json.loads(Path(args.contrato).read_text(encoding="utf-8")))
        resultado = contrato_saida.montar_saida(
            execution_status="concluido",
            validation_status="valido" if base["ok"] else "invalido",
            verification_status="nao_aplicavel", coverage_status="desconhecida",
            blocking_issues=list(base["contagens"]) if not base["ok"] else [],
            next_action=("Corrigir os problemas listados em contagens antes de usar o arquivo."
                         if not base["ok"] else ""),
            dados=base)
    except (OSError, ValueError, KeyError, TypeError, csv.Error, InvalidOperation) as erro:
        resultado = contrato_saida.montar_saida(
            execution_status="falhou", validation_status="nao_verificado",
            verification_status="nao_aplicavel", coverage_status="inexistente",
            blocking_issues=["entrada_ou_contrato_invalido"], next_action=str(erro)[:200],
            dados={"tipo_erro": type(erro).__name__, "mensagem": str(erro)})
    raise SystemExit(contrato_saida.imprimir(resultado, args.modo, exigir_verificacao=False,
                                             exigir_cobertura=False))


if __name__ == "__main__":
    principal()
