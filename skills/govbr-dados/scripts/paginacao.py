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


def validar(paginas):
    problemas = []
    vistos = set()
    contagem = 0
    totais = None
    if not isinstance(paginas, list) or not paginas:
        return {"ok": False, "problemas": ["sem_paginas"], "registros": 0}
    for esperado, pagina in enumerate(paginas, 1):
        try:
            if type(pagina["page"]) is not int or pagina["page"] != esperado:
                problemas.append("sequencia_de_paginas")
            if pagina["status"] != 200:
                problemas.append("status_http_inesperado")
                continue
            total_paginas = pagina["total_pages"]
            total_registros = pagina["total_records"]
            ids = pagina["record_ids"]
            if (type(total_paginas) is not int or type(total_registros) is not int
                    or total_paginas < 1 or total_registros < 0 or not isinstance(ids, list)):
                raise ValueError
            if totais is None:
                totais = (total_paginas, total_registros)
            elif totais != (total_paginas, total_registros):
                problemas.append("total_alterado_durante_a_coleta")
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
    return {
        "ok": not problemas,
        "problemas": sorted(set(problemas)),
        "registros": contagem,
        "nota": "Só envelopes normalizados; 204 e cursor exigem contrato próprio.",
    }


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("envelopes", help="JSON com a lista de envelopes")
    args = parser.parse_args()
    try:
        resultado = validar(json.loads(Path(args.envelopes).read_text(encoding="utf-8")))
    except (OSError, ValueError) as erro:
        resultado = {"ok": False, "tipo_erro": type(erro).__name__, "mensagem": str(erro)}
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(0 if resultado["ok"] else 1)


if __name__ == "__main__":
    principal()
