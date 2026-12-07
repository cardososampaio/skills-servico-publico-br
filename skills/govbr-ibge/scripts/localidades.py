"""Converte nomes de municípios em códigos do IBGE e conta municípios pela lista oficial vigente.

Comandos:
    python localidades.py resolver "Recife" "Caruaru" [--uf PE] --pasta PROJETO
        Busca exata sem acentos nem maiúsculas. Nome que existe em mais de uma
        UF (por exemplo, "Bom Jesus") volta como ambíguo, com as UFs, até que
        --uf resolva. Nome não encontrado volta com sugestões parecidas. Nomes
        compostos que começam igual ("Bom Jesus da Lapa") vêm em
        nomes_que_comecam_igual, como informação.
    python localidades.py contar [--uf PE] --pasta PROJETO
        Conta os municípios na API de Localidades. A lista inclui Brasília (DF)
        e Fernando de Noronha (PE), que entram na contagem de registros.

Nunca fixe o número de municípios no código nem no texto: ele muda com criações e
instalações (Boa Esperança do Norte, MT, entrou na Divisão Territorial de 2024).
"""
import argparse
import difflib
import sys

import contrato_saida
import ibge_comum as ib

ESPECIAIS = {"5300108": "Brasília (Distrito Federal)", "2605459": "Fernando de Noronha (distrito estadual de PE)"}


def resolver(nomes, pasta, uf=None, abridor=None):
    lista, _ = ib.municipios(ib.pasta_da_execucao(pasta), uf=uf, abridor=abridor)
    indice = {}
    for m in lista:
        indice.setdefault(ib.normalizar(m["nome"]), []).append(m)
    resolvidos, ambiguos, ausentes = [], [], []
    for nome in nomes:
        chave = ib.normalizar(nome)
        achados = indice.get(chave, [])
        # Nomes compostos que começam igual ("Bom Jesus da Lapa") não são o mesmo
        # município, mas podem ser o que a pessoa quis dizer: vão como informação.
        compostos = [m for k, ms in indice.items() if k.startswith(chave + " ") for m in ms][:15]
        if len(achados) == 1:
            resolvidos.append({"pedido": nome, **achados[0], "nomes_que_comecam_igual": compostos})
        elif len(achados) > 1:
            ambiguos.append({"pedido": nome, "opcoes": achados, "nomes_que_comecam_igual": compostos})
        else:
            parecidos = difflib.get_close_matches(ib.normalizar(nome), list(indice), n=5, cutoff=0.8)
            ausentes.append({"pedido": nome, "sugestoes": [m for p in parecidos for m in indice[p]][:5]})
    pendencias = (["nome_ambiguo"] if ambiguos else []) + (["nome_nao_encontrado"] if ausentes else [])
    return contrato_saida.montar_saida(
        execution_status="concluido", validation_status="valido", verification_status="verificado",
        coverage_status="parcial" if pendencias else "completa", blocking_issues=pendencias,
        next_action="Peça a UF dos nomes ambíguos e confirme as sugestões; não escolha uma UF por conta própria." if pendencias else "",
        dados={"uf": uf, "resolvidos": resolvidos, "ambiguos": ambiguos, "nao_encontrados": ausentes})


def contar(pasta, uf=None, abridor=None):
    lista, meta = ib.municipios(ib.pasta_da_execucao(pasta), uf=uf, abridor=abridor)
    especiais = [{"codigo": c, "nota": ESPECIAIS[c]} for c in ESPECIAIS if any(m["codigo"] == c for m in lista)]
    return contrato_saida.montar_saida(
        execution_status="concluido", validation_status="valido", verification_status="verificado",
        coverage_status="completa",
        dados={"uf": uf, "registros": len(lista), "consultado_em": meta.get("recuperado_em"),
               "registros_especiais": especiais,
               "nota": "Contagem de registros da API de Localidades na data da consulta; Brasília e Fernando de "
                       "Noronha aparecem como registros e precisam ser tratados conforme a pergunta."})


def principal(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="comando", required=True)
    p = sub.add_parser("resolver")
    p.add_argument("nomes", nargs="+")
    p = sub.add_parser("contar")
    for nome in ("resolver", "contar"):
        sub.choices[nome].add_argument("--uf")
        sub.choices[nome].add_argument("--pasta", required=True)
        sub.choices[nome].add_argument("--modo", choices=contrato_saida.MODOS, default="estrito")
    args = parser.parse_args(argv)
    try:
        resultado = resolver(args.nomes, args.pasta, args.uf) if args.comando == "resolver" else contar(args.pasta, args.uf)
    except ib.ErroIBGE as erro:
        resultado = contrato_saida.montar_saida(
            execution_status="falhou", validation_status="nao_verificado", verification_status="erro",
            coverage_status="desconhecida", blocking_issues=[erro.rotulo],
            next_action="Confira a conexão e a sigla da UF.", dados={"detalhe": erro.detalhe})
    return contrato_saida.imprimir(resultado, modo=args.modo)


if __name__ == "__main__":
    sys.exit(principal())
