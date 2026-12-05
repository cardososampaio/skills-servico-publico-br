#!/usr/bin/env python3
"""Prepara a bibliografia exportada pela busca para a conferência de referências.

O verificar_referencias.py lê as colunas doi, titulo e ano. O referencias.csv
exportado pela busca usa title e year e reúne também registros sem DOI, que
aquele script classificaria como doi_invalido. Este script separa os dois casos:

  referencias_doi.csv  registros com DOI, nas colunas que o verificador lê;
  sem_doi.json         registros sem DOI, para conferência pela ferramenta de
                       busca do agente ou na página do documento.

O DOI é normalizado antes da separação (prefixo https://doi.org, maiúsculas e
pontuação final removidos), para que o mesmo DOI em duas grafias não vire
dois registros. Um DOI que aparece em mais de um registro entra uma só vez.
O sem_doi.json preserva autores e ano de cada registro, para que a
conferência manual não precise voltar aos registros originais. Referência sem DOI
pode ser válida: a ausência do identificador é uma pendência de conferência,
não um defeito da referência.

Entrada: registros.json ou referencias.csv de uma execução dos scripts de busca.
Saída: JSON com as contagens e os caminhos. Código de saída 0 em caso de sucesso
e 1 em caso de erro.

Uso:
    python preparar_verificacao.py entrega/registros.json --saida verificacao
"""
import argparse
import csv
import json
import sys
from pathlib import Path
from academic_core.model import canonical, normalize_doi
from academic_search import load_records


def _autores(registro):
    """Nomes de autores como lista de textos, sem inventar sobrenome composto."""
    nomes = []
    for autor in registro.get("authors") or []:
        if isinstance(autor, str):
            nome = autor.strip()
        elif isinstance(autor, dict):
            nome = (autor.get("name") or " ".join(filter(None, [autor.get("given"), autor.get("family")]))).strip()
        else:
            nome = ""
        if nome:
            nomes.append(nome)
    return nomes


def preparar(registros, saida):
    """Separa os registros com e sem DOI e grava os dois arquivos de saída."""
    com_doi, vistos, sem_doi = [], set(), []
    for bruto in registros:
        r = canonical(bruto)
        doi = normalize_doi(r.get("doi"))
        if doi:
            if doi not in vistos:
                vistos.add(doi)
                com_doi.append({"doi": doi, "titulo": r.get("title") or "", "ano": r.get("year") or ""})
        else:
            sem_doi.append({"record_id": r["record_id"], "titulo": r.get("title") or "",
                            "autores": _autores(r), "ano": r.get("year") or "",
                            "url": r.get("url") or ""})
    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    # O verificador lê o arquivo como UTF-8 sem marca de ordem de bytes.
    with (saida / "referencias_doi.csv").open("w", encoding="utf-8", newline="") as handle:
        escritor = csv.DictWriter(handle, fieldnames=["doi", "titulo", "ano"])
        escritor.writeheader()
        escritor.writerows(com_doi)
    (saida / "sem_doi.json").write_text(json.dumps(sem_doi, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"com_doi": len(com_doi), "sem_doi": len(sem_doi), "arquivo_doi": "referencias_doi.csv",
            "arquivo_sem_doi": "sem_doi.json", "saida": str(saida)}


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("registros", help="registros.json ou referencias.csv exportado pelos scripts de busca")
    parser.add_argument("--saida", required=True)
    args = parser.parse_args()
    try:
        resultado = preparar(load_records(args.registros), args.saida)
    except (OSError, ValueError, json.JSONDecodeError) as erro:
        print("ERROR " + str(erro), file=sys.stderr)
        return 1
    print(json.dumps(resultado, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
