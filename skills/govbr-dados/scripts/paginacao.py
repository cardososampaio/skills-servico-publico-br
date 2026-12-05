"""Confere, sem rede, os envelopes de uma API paginada antes de tratar os dados.

Recebe uma lista JSON de envelopes normalizados, um por página, na ordem:

    [{"page": 1, "status": 200, "total_pages": 3, "total_records": 250,
      "record_ids": ["chave-1", "chave-2"]}, ...]

Detecta página fora de sequência, status inesperado, totais que mudam
durante a coleta, página vazia com registros declarados, registro repetido
e total final diferente do declarado. Serve para APIs com total estável e
páginas numeradas a partir de 1; APIs com cursor ou com 204 precisam de
adaptador próprio. Os identificadores devem representar o grão correto:
um identificador de item não serve para detectar duplicidade de contrato.
"""
import argparse
import json
from pathlib import Path

import contrato_saida


def validar(paginas):
    problemas = []
    vistos = set()
    contagem = 0
    totais = None
    if not isinstance(paginas, list) or not paginas:
        return {"ok": False, "problemas": ["sem_paginas"], "contagens": {"sem_paginas": 1}, "registros": 0}
    for esperado, pagina in enumerate(paginas, 1):
        try:
            if type(pagina["page"]) is not int or pagina["page"] != esperado:
                problemas.append("sequencia_de_paginas")
            # Totais declarados são validados mesmo em página com status
            # não-200, quando presentes: uma coleta que muda o total no
            # meio de um erro não é a mesma coleta.
            total_paginas = pagina.get("total_pages")
            total_registros = pagina.get("total_records")
            if (type(total_paginas) is int and type(total_registros) is int
                    and total_paginas >= 1 and total_registros >= 0):
                if totais is None:
                    totais = (total_paginas, total_registros)
                elif totais != (total_paginas, total_registros):
                    problemas.append("total_alterado_durante_a_coleta")
            if pagina["status"] != 200:
                problemas.append("status_http_inesperado")
                continue
            ids = pagina["record_ids"]
            if (type(total_paginas) is not int or type(total_registros) is not int
                    or total_paginas < 1 or total_registros < 0 or not isinstance(ids, list)):
                raise ValueError
            if not ids and total_registros > 0:
                problemas.append("pagina_vazia_inesperada")
            for chave in ids:
                if not isinstance(chave, str) or not chave.strip():
                    problemas.append("identificador_invalido")
                    continue
                if chave in vistos:
                    problemas.append("registro_repetido")
                vistos.add(chave)
            contagem += len(ids)
        except (TypeError, ValueError, KeyError):
            problemas.append("envelope_invalido")
    if totais is None or len(paginas) != totais[0] or contagem != totais[1]:
        problemas.append("incompleto_ou_total_diferente")
    contagens = {}
    for problema in problemas:
        contagens[problema] = contagens.get(problema, 0) + 1
    return {
        "ok": not problemas,
        "problemas": sorted(set(problemas)),
        "contagens": contagens,
        "registros": contagem,
        "nota": "Só envelopes normalizados; 204 e cursor exigem contrato próprio.",
    }


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("envelopes", help="JSON com a lista de envelopes")
    parser.add_argument("--modo", choices=contrato_saida.MODOS, default="estrito")
    args = parser.parse_args()
    try:
        base = validar(json.loads(Path(args.envelopes).read_text(encoding="utf-8")))
        resultado = contrato_saida.montar_saida(
            execution_status="concluido",
            validation_status="valido" if base["ok"] else "invalido",
            verification_status="nao_aplicavel", coverage_status="desconhecida",
            blocking_issues=base["problemas"] if not base["ok"] else [],
            next_action=("Revisar a coleta paginada antes de tratar os dados."
                         if not base["ok"] else ""),
            dados=base)
    except (OSError, ValueError) as erro:
        resultado = contrato_saida.montar_saida(
            execution_status="falhou", validation_status="nao_verificado",
            verification_status="nao_aplicavel", coverage_status="inexistente",
            blocking_issues=["envelopes_invalidos"], next_action=str(erro)[:200],
            dados={"tipo_erro": type(erro).__name__, "mensagem": str(erro)})
    raise SystemExit(contrato_saida.imprimir(resultado, args.modo, exigir_verificacao=False,
                                             exigir_cobertura=False))


if __name__ == "__main__":
    principal()
