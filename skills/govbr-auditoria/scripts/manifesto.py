"""Cria e verifica o manifesto de proveniência de uma coleta ou de uma análise.

O manifesto lista os arquivos de um projeto com hash SHA-256, tamanho, origem
e data de coleta. O hash prova que o arquivo local não mudou desde o registro;
não prova autenticidade do produtor nem completude da coleta.

Cada arquivo do manifesto tem: path (relativo à raiz do projeto, com barra
simples), sha256, bytes, source_url (HTTPS, sem consulta nem credencial),
retrieved_at (data e hora UTC em ISO 8601), reference_period, query_redacted
(parâmetros da consulta, sem segredos) e role (raw, connector_snapshot,
processed, metric, code, documentation).

Uso:
    python manifesto.py criar DADOS.csv --raiz PROJETO --url URL --periodo 2025
        --consulta "parametro=valor" --papel raw --run-id ID [--manifesto PROJETO/manifesto.json]
    python manifesto.py verificar PROJETO PROJETO/manifesto.json [--exigir-completo]
"""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

CLASSIFICACAO = "publico_agregado_nao_pessoal"
PAPEIS = ("raw", "connector_snapshot", "processed", "metric", "code", "documentation")
COMPLETUDES = ("complete", "partial", "unknown")
PADRAO_HASH = re.compile(r"[a-f0-9]{64}")


def _caminho_seguro(rel):
    """Rejeita caminho absoluto, com "..", com barra invertida ou com unidade,
    para que o manifesto só aponte para arquivos dentro da raiz do projeto."""
    p = PurePosixPath(rel)
    if (not isinstance(rel, str) or not rel or p.is_absolute() or ".." in p.parts
            or "\\" in rel or ":" in rel):
        raise ValueError("caminho_inseguro")
    return p


def entrada(arquivo, raiz, url, periodo, consulta, papel, recuperado_em=None):
    """Calcula hash e tamanho de um arquivo e monta o registro do manifesto."""
    raiz = Path(raiz).resolve()
    alvo = Path(arquivo).resolve(strict=True)
    rel = PurePosixPath(alvo.relative_to(raiz).as_posix())
    _caminho_seguro(str(rel))
    if not alvo.is_file():
        raise ValueError("nao_e_arquivo")
    if papel not in PAPEIS:
        raise ValueError("papel_invalido")
    u = urlsplit(url)
    if u.scheme != "https" or not u.hostname or u.username or u.password or u.query or u.fragment:
        raise ValueError("source_url_sem_https_com_credencial_ou_consulta")
    if recuperado_em is None:
        recuperado_em = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    if datetime.fromisoformat(recuperado_em.replace("Z", "+00:00")).utcoffset() is None:
        raise ValueError("data_sem_fuso")
    h, tamanho = hashlib.sha256(), 0
    with alvo.open("rb") as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloco)
            tamanho += len(bloco)
    return {
        "path": str(rel),
        "sha256": h.hexdigest(),
        "bytes": tamanho,
        "source_url": url,
        "retrieved_at": recuperado_em,
        "reference_period": periodo,
        "query_redacted": consulta,
        "role": papel,
    }


def adicionar(manifesto, novo, run_id):
    """Acrescenta um registro ao manifesto, criando o arquivo se necessário.
    Um mesmo caminho não pode aparecer duas vezes: atualize o registro existente."""
    caminho = Path(manifesto)
    if caminho.is_file():
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    else:
        dados = {"run_id": run_id, "classification": CLASSIFICACAO, "completeness": "unknown", "files": []}
        caminho.parent.mkdir(parents=True, exist_ok=True)
    if any(item["path"] == novo["path"] for item in dados["files"]):
        raise ValueError("caminho_ja_registrado")
    dados["files"].append(novo)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dados


def verificar(raiz, manifesto, exigir_completo=False):
    """Confere cada registro: caminho seguro, metadados, hash e tamanho.
    --exigir-completo só verifica a declaração de completude; a completude
    real depende de auditoria externa a este script."""
    raiz = Path(raiz).resolve()
    problemas, vistos, conferidos = [], set(), 0
    arquivos = manifesto.get("files")
    if manifesto.get("classification") != CLASSIFICACAO:
        problemas.append("classificacao")
    if not isinstance(manifesto.get("run_id"), str) or not manifesto["run_id"].strip():
        problemas.append("run_id")
    if manifesto.get("completeness") not in COMPLETUDES:
        problemas.append("completude_invalida")
    if exigir_completo and manifesto.get("completeness") != "complete":
        problemas.append("completude_nao_declarada")
    if not isinstance(arquivos, list) or not arquivos:
        return {"ok": False, "problemas": problemas + ["sem_arquivos"], "conferidos": 0}
    for i, item in enumerate(arquivos):
        try:
            rel = item["path"]
            p = _caminho_seguro(rel)
            alvo = (raiz / p).resolve(strict=True)
            partes = [raiz.joinpath(*p.parts[:j]) for j in range(1, len(p.parts) + 1)]
            if not alvo.is_relative_to(raiz) or not alvo.is_file() or any(q.is_symlink() for q in partes):
                raise ValueError("caminho_inseguro")
            if alvo in vistos:
                raise ValueError("caminho_repetido")
            vistos.add(alvo)
            if not PADRAO_HASH.fullmatch(item["sha256"]):
                raise ValueError("formato_de_hash")
            if type(item["bytes"]) is not int or item["bytes"] < 0:
                raise ValueError("formato_de_tamanho")
            for chave in ("source_url", "retrieved_at", "reference_period", "query_redacted", "role"):
                if not isinstance(item[chave], str) or not item[chave].strip():
                    raise ValueError("metadados")
            u = urlsplit(item["source_url"])
            if (u.scheme != "https" or not u.hostname or u.username or u.password
                    or u.query or u.fragment):
                raise ValueError("source_url_sem_https_com_credencial_ou_consulta")
            if datetime.fromisoformat(item["retrieved_at"].replace("Z", "+00:00")).utcoffset() is None:
                raise ValueError("data_sem_fuso")
            if item["role"] not in PAPEIS:
                raise ValueError("papel")
            h, tamanho = hashlib.sha256(), 0
            with alvo.open("rb") as f:
                for bloco in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(bloco)
                    tamanho += len(bloco)
            conferidos += 1
            if h.hexdigest() != item["sha256"] or tamanho != item["bytes"]:
                problemas.append(f"arquivo_{i}:integridade")
        except (ValueError, TypeError, KeyError, OSError) as erro:
            # Mensagens de ValueError são rótulos fixos (por exemplo, caminho_inseguro);
            # para os demais erros, o nome da exceção identifica a falha.
            rotulo = str(erro) if isinstance(erro, ValueError) else type(erro).__name__
            problemas.append(f"arquivo_{i}:{rotulo}")
    return {
        "ok": not problemas,
        "conferidos": conferidos,
        "problemas": problemas,
        "completude_declarada": manifesto.get("completeness"),
        "nota": "O hash verifica a integridade local; a completude declarada exige auditoria.",
    }


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="comando", required=True)
    c = sub.add_parser("criar", help="calcula hash e acrescenta ao manifesto")
    c.add_argument("arquivo")
    c.add_argument("--raiz", required=True)
    c.add_argument("--url", required=True)
    c.add_argument("--periodo", required=True)
    c.add_argument("--consulta", default="nenhuma")
    c.add_argument("--papel", default="raw", choices=PAPEIS)
    c.add_argument("--run-id", required=True)
    c.add_argument("--manifesto")
    v = sub.add_parser("verificar", help="confere hashes e metadados")
    v.add_argument("raiz")
    v.add_argument("manifesto")
    v.add_argument("--exigir-completo", action="store_true")
    args = parser.parse_args()
    try:
        if args.comando == "criar":
            novo = entrada(args.arquivo, args.raiz, args.url, args.periodo, args.consulta, args.papel)
            destino = args.manifesto or str(Path(args.raiz) / "manifesto.json")
            dados = adicionar(destino, novo, args.run_id)
            resultado = {"ok": True, "manifesto": destino, "arquivos": len(dados["files"]), "registro": novo}
        else:
            dados = json.loads(Path(args.manifesto).read_text(encoding="utf-8"))
            resultado = verificar(args.raiz, dados, args.exigir_completo)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as erro:
        resultado = {"ok": False, "tipo_erro": type(erro).__name__, "mensagem": str(erro)}
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(0 if resultado["ok"] else 1)


if __name__ == "__main__":
    principal()
