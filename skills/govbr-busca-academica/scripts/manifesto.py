"""Cria e verifica o manifesto de proveniência de uma coleta ou de uma análise.

O manifesto lista os arquivos de um projeto com hash SHA-256, tamanho, origem,
classificação e data de registro. Aceita arquivo de qualquer formato: baixado de
endereço público, presente em pasta ou anexado na conversa. O hash prova que o
arquivo local não mudou desde o registro; não prova autenticidade do produtor
nem completude da coleta. O script lê os bytes e não exibe o conteúdo.

Cada arquivo do manifesto tem: path (relativo à raiz, com barra simples),
sha256, bytes, origin (url, arquivo_local ou anexo), source_url (HTTPS sem
consulta nem credencial quando a origem é url; nulo nas demais), origin_note,
classification, retrieved_at (data e hora UTC em ISO 8601), reference_period,
query_redacted (parâmetros da consulta, sem segredos) e role (raw,
connector_snapshot, processed, metric, code, documentation).

Uso:
    python manifesto.py criar DADOS.csv --raiz PROJETO --url URL --periodo 2025
        --consulta "parametro=valor"
    python manifesto.py criar ARQUIVO_OU_PASTA [--origem anexo]
        [--descricao "exportação do formulário"] [--classificacao pessoal]
        [--raiz PASTA] [--manifesto CAMINHO/manifesto.json]
    python manifesto.py verificar RAIZ RAIZ/manifesto.json [--exigir-completo]

Sem --raiz, a raiz é a própria pasta informada, ou a pasta do arquivo. Sem
--manifesto, o manifesto.json é gravado na raiz. Registrar uma pasta inclui
todos os arquivos dela e devolve só contagens.
"""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

CLASSIFICACAO = "publico_agregado_nao_pessoal"
CLASSIFICACOES = (CLASSIFICACAO, "publico_microdado_anonimizado", "interno", "restrito",
                  "pessoal", "sigiloso", "nao_informada")
ORIGENS = ("url", "arquivo_local", "anexo")
PAPEIS = ("raw", "connector_snapshot", "processed", "metric", "code", "documentation")
COMPLETUDES = ("complete", "partial", "unknown")
PADRAO_HASH = re.compile(r"[a-f0-9]{64}")
NAO_INFORMADO = "nao_informado"


def _caminho_seguro(rel):
    """Rejeita caminho absoluto, com "..", com barra invertida ou com unidade,
    para que o manifesto só aponte para arquivos dentro da raiz do projeto."""
    p = PurePosixPath(rel)
    if (not isinstance(rel, str) or not rel or p.is_absolute() or ".." in p.parts
            or "\\" in rel or ":" in rel):
        raise ValueError("caminho_inseguro")
    return p


def _conferir_url(url):
    if not isinstance(url, str):
        raise ValueError("source_url_sem_https_com_credencial_ou_consulta")
    u = urlsplit(url)
    if u.scheme != "https" or not u.hostname or u.username or u.password or u.query or u.fragment:
        raise ValueError("source_url_sem_https_com_credencial_ou_consulta")


def _resumo(arquivo):
    h, tamanho = hashlib.sha256(), 0
    with arquivo.open("rb") as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloco)
            tamanho += len(bloco)
    return h.hexdigest(), tamanho


def entrada(arquivo, raiz, url=None, periodo=NAO_INFORMADO, consulta="nenhuma", papel="raw",
            recuperado_em=None, origem=None, descricao=None, classificacao=None):
    """Calcula hash e tamanho de um arquivo e monta o registro do manifesto.
    Com url, a origem é url; sem ela, arquivo_local, salvo indicação de anexo."""
    raiz = Path(raiz).resolve()
    alvo = Path(arquivo).resolve(strict=True)
    rel = PurePosixPath(alvo.relative_to(raiz).as_posix())
    _caminho_seguro(str(rel))
    if not alvo.is_file():
        raise ValueError("nao_e_arquivo")
    if papel not in PAPEIS:
        raise ValueError("papel_invalido")
    origem = origem or ("url" if url else "arquivo_local")
    if origem not in ORIGENS:
        raise ValueError("origem_invalida")
    if origem == "url":
        _conferir_url(url)
    elif url:
        raise ValueError("url_informada_para_origem_local")
    classificacao = classificacao or (CLASSIFICACAO if origem == "url" else "nao_informada")
    if classificacao not in CLASSIFICACOES:
        raise ValueError("classificacao_invalida")
    if recuperado_em is None:
        recuperado_em = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    if datetime.fromisoformat(recuperado_em.replace("Z", "+00:00")).utcoffset() is None:
        raise ValueError("data_sem_fuso")
    sha256, tamanho = _resumo(alvo)
    return {
        "path": str(rel),
        "sha256": sha256,
        "bytes": tamanho,
        "origin": origem,
        "source_url": url if origem == "url" else None,
        "origin_note": descricao or NAO_INFORMADO,
        "classification": classificacao,
        "retrieved_at": recuperado_em,
        "reference_period": periodo or NAO_INFORMADO,
        "query_redacted": consulta or "nenhuma",
        "role": papel,
    }


def adicionar(manifesto, novo, run_id):
    """Acrescenta um registro ao manifesto, criando o arquivo se necessário.
    Um mesmo caminho não pode aparecer duas vezes: atualize o registro existente.
    Classificações diferentes deixam o manifesto marcado como mista."""
    caminho = Path(manifesto)
    classe = novo.get("classification", CLASSIFICACAO)
    if caminho.is_file():
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        if dados["classification"] != classe:
            dados["classification"] = "mista"
    else:
        dados = {"run_id": run_id, "classification": classe, "completeness": "unknown", "files": []}
        caminho.parent.mkdir(parents=True, exist_ok=True)
    if any(item["path"] == novo["path"] for item in dados["files"]):
        raise ValueError("caminho_ja_registrado")
    dados["files"].append(novo)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dados


def adicionar_pasta(manifesto, pasta, raiz, run_id, **campos):
    """Registra todos os arquivos de uma pasta. Ignora o próprio manifesto, atalhos
    simbólicos e cache de Python. Arquivo já registrado e inalterado é mantido;
    arquivo já registrado e alterado reprova, porque dado bruto não é sobrescrito."""
    pasta, destino = Path(pasta).resolve(strict=True), Path(manifesto).resolve()
    anteriores = {}
    if destino.is_file():
        anteriores = {i["path"]: i["sha256"]
                      for i in json.loads(destino.read_text(encoding="utf-8"))["files"]}
    novos, mantidos, alterados, ignorados, total = [], 0, 0, 0, 0
    for arquivo in sorted(pasta.rglob("*")):
        if "__pycache__" in arquivo.parts or arquivo.resolve() == destino:
            continue
        if arquivo.is_symlink():
            ignorados += 1
            continue
        if not arquivo.is_file():
            continue
        registro = entrada(arquivo, raiz, **campos)
        if registro["path"] in anteriores:
            mantidos += registro["sha256"] == anteriores[registro["path"]]
            alterados += registro["sha256"] != anteriores[registro["path"]]
            continue
        novos.append(registro)
    if alterados:
        raise ValueError(f"{alterados}_arquivo_alterado_desde_o_registro: grave nova execução em outro manifesto")
    if not novos and not mantidos:
        raise ValueError("pasta_sem_arquivos")
    for registro in novos:
        adicionar(destino, registro, run_id)
        total += registro["bytes"]
    return {"novos": len(novos), "ja_registrados": mantidos, "atalhos_ignorados": ignorados,
            "bytes_novos": total}


def verificar(raiz, manifesto, exigir_completo=False):
    """Confere cada registro: caminho seguro, metadados, hash e tamanho.
    --exigir-completo só verifica a declaração de completude; a completude
    real depende de auditoria externa a este script."""
    raiz = Path(raiz).resolve()
    problemas, vistos, conferidos = [], set(), 0
    arquivos = manifesto.get("files")
    if manifesto.get("classification") not in CLASSIFICACOES + ("mista",):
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
            origem = item.get("origin", "url")
            if origem not in ORIGENS:
                raise ValueError("origem_invalida")
            obrigatorios = ["retrieved_at", "reference_period", "query_redacted", "role"]
            obrigatorios.append("source_url" if origem == "url" else "origin_note")
            for chave in obrigatorios:
                if not isinstance(item[chave], str) or not item[chave].strip():
                    raise ValueError("metadados")
            if origem == "url":
                _conferir_url(item["source_url"])
            elif item.get("source_url"):
                raise ValueError("url_informada_para_origem_local")
            if item.get("classification", CLASSIFICACAO) not in CLASSIFICACOES:
                raise ValueError("classificacao_invalida")
            if datetime.fromisoformat(item["retrieved_at"].replace("Z", "+00:00")).utcoffset() is None:
                raise ValueError("data_sem_fuso")
            if item["role"] not in PAPEIS:
                raise ValueError("papel")
            sha256, tamanho = _resumo(alvo)
            conferidos += 1
            if sha256 != item["sha256"] or tamanho != item["bytes"]:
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


def principal(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="comando", required=True)
    c = sub.add_parser("criar", help="calcula hash e acrescenta ao manifesto")
    c.add_argument("arquivo", help="arquivo ou pasta")
    c.add_argument("--raiz")
    c.add_argument("--url")
    c.add_argument("--origem", choices=ORIGENS)
    c.add_argument("--descricao")
    c.add_argument("--classificacao", choices=CLASSIFICACOES)
    c.add_argument("--periodo", default=NAO_INFORMADO)
    c.add_argument("--consulta", default="nenhuma")
    c.add_argument("--papel", default="raw", choices=PAPEIS)
    c.add_argument("--run-id")
    c.add_argument("--manifesto")
    v = sub.add_parser("verificar", help="confere hashes e metadados")
    v.add_argument("raiz")
    v.add_argument("manifesto")
    v.add_argument("--exigir-completo", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.comando == "criar":
            alvo = Path(args.arquivo).resolve(strict=True)
            raiz = Path(args.raiz) if args.raiz else (alvo if alvo.is_dir() else alvo.parent)
            destino = args.manifesto or str(raiz / "manifesto.json")
            run_id = args.run_id or datetime.now(timezone.utc).strftime("execucao-%Y%m%dT%H%M%SZ")
            campos = {"url": args.url, "periodo": args.periodo, "consulta": args.consulta,
                      "papel": args.papel, "origem": args.origem, "descricao": args.descricao,
                      "classificacao": args.classificacao}
            if alvo.is_dir():
                if args.url:
                    raise ValueError("url_vale_para_um_arquivo_por_vez")
                resumo = adicionar_pasta(destino, alvo, raiz, run_id, **campos)
                resultado = {"ok": True, "manifesto": destino, **resumo}
            else:
                novo = entrada(alvo, raiz, **campos)
                dados = adicionar(destino, novo, run_id)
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
