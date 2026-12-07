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
        [--completude complete --justificativa-completude "criterio de cobertura"]
    python manifesto.py verificar RAIZ RAIZ/manifesto.json [--exigir-completo]
        [--conferir-pasta]
    python manifesto.py completude RAIZ/manifesto.json --completude complete
        --justificativa-completude "criterio de cobertura"

Sem --raiz, a raiz é a própria pasta informada, ou a pasta do arquivo. Sem
--manifesto, o manifesto.json é gravado na raiz. Registrar uma pasta inclui
todos os arquivos dela e devolve só contagens.

Classificação: sem classificação informada, classification é sempre
"nao_informada", qualquer que seja a origem. Nada neste script presume
que um arquivo é público ou não pessoal; a verificação reprova manifestos
com classificação não informada e o uso exige classificação explícita.

Arquivo baixado por baixar.py: quando existe <arquivo>.meta.json ao lado, o
registro usa dele a data e hora da coleta (recuperado_em), a URL, a consulta
redigida e o resultado do download, salvo valor informado explicitamente.
Sem esse arquivo, retrieved_at é a hora do registro, e o campo
retrieved_at_basis diz qual das duas é ("download" ou "registro"). Se o
hash do arquivo diferir do sha256 gravado no .meta.json, o registro é
recusado: o arquivo mudou depois do download.

Completude: "complete" só é aceita com justificativa registrada
(--justificativa-completude ou campo completeness_justification); declarar
completude sem dizer segundo qual critério não é completude. A
justificativa fica no manifesto e a verificação confere a presença dela.
"""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

import contrato_saida

CLASSIFICACAO = "publico_agregado_nao_pessoal"
CLASSIFICACOES = (CLASSIFICACAO, "publico_microdado_anonimizado", "interno", "restrito",
                  "pessoal", "sigiloso", "nao_informada")
ORIGENS = ("url", "arquivo_local", "anexo")
PAPEIS = ("raw", "connector_snapshot", "processed", "metric", "code", "documentation")
COMPLETUDES = ("complete", "partial", "unknown")
PADRAO_HASH = re.compile(r"[a-f0-9]{64}")
NAO_INFORMADO = "nao_informado"
BASES_DATA = ("download", "registro", "informada")
# Completude declarada no manifesto -> coverage_status do contrato de saída.
COBERTURA = {"complete": "completa", "partial": "parcial", "unknown": "desconhecida"}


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


def ler_meta(arquivo):
    """Lê o <arquivo>.meta.json gravado por baixar.py, se existir e tiver o formato
    dele (campo recuperado_em). Devolve o dicionário ou None. Um .meta.json não tem
    .meta.json próprio."""
    arquivo = Path(arquivo)
    if arquivo.name.endswith(".meta.json"):
        return None
    lateral = arquivo.with_name(arquivo.name + ".meta.json")
    if not lateral.is_file():
        return None
    try:
        meta = json.loads(lateral.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(meta, dict) or not isinstance(meta.get("recuperado_em"), str):
        return None
    return meta


def entrada(arquivo, raiz, url=None, periodo=NAO_INFORMADO, consulta="nenhuma", papel="raw",
            recuperado_em=None, origem=None, descricao=None, classificacao=None, usar_meta=True):
    """Calcula hash e tamanho de um arquivo e monta o registro do manifesto.
    Com url, a origem é url; sem ela, arquivo_local, salvo indicação de anexo.
    Com usar_meta, o .meta.json de baixar.py ao lado do arquivo preenche data da
    coleta, URL, consulta e nota de origem que não foram informadas."""
    raiz = Path(raiz).resolve()
    alvo = Path(arquivo).resolve(strict=True)
    rel = PurePosixPath(alvo.relative_to(raiz).as_posix())
    _caminho_seguro(str(rel))
    if not alvo.is_file():
        raise ValueError("nao_e_arquivo")
    if papel not in PAPEIS:
        raise ValueError("papel_invalido")
    sha256, tamanho = _resumo(alvo)
    meta = ler_meta(alvo) if usar_meta else None
    base_data = "informada" if recuperado_em is not None else "registro"
    if meta is not None:
        if meta.get("sha256") and meta["sha256"] != sha256:
            raise ValueError("arquivo_alterado_desde_o_download")
        if recuperado_em is None:
            recuperado_em, base_data = meta["recuperado_em"], "download"
        if url is None and origem in (None, "url") and isinstance(meta.get("url"), str):
            url = meta["url"]
        if consulta in (None, "nenhuma") and meta.get("consulta_redigida"):
            consulta = meta["consulta_redigida"]
        if descricao is None:
            descricao = (f"baixado por baixar.py; resultado {meta.get('resultado', NAO_INFORMADO)}; "
                         f"HTTP {meta.get('http_status', NAO_INFORMADO)}; "
                         f"host final {meta.get('host_final', NAO_INFORMADO)}")
    origem = origem or ("url" if url else "arquivo_local")
    if origem not in ORIGENS:
        raise ValueError("origem_invalida")
    if origem == "url":
        _conferir_url(url)
    elif url:
        raise ValueError("url_informada_para_origem_local")
    classificacao = classificacao or "nao_informada"
    if classificacao not in CLASSIFICACOES:
        raise ValueError("classificacao_invalida")
    if recuperado_em is None:
        recuperado_em = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    if datetime.fromisoformat(recuperado_em.replace("Z", "+00:00")).utcoffset() is None:
        raise ValueError("data_sem_fuso")
    return {
        "path": str(rel),
        "sha256": sha256,
        "bytes": tamanho,
        "origin": origem,
        "source_url": url if origem == "url" else None,
        "origin_note": descricao or NAO_INFORMADO,
        "classification": classificacao,
        "retrieved_at": recuperado_em,
        "retrieved_at_basis": base_data,
        "reference_period": periodo or NAO_INFORMADO,
        "query_redacted": consulta or "nenhuma",
        "role": papel,
    }


def definir_completude(manifesto, completude, justificativa=None):
    """Define a completude declarada de um manifesto existente. "complete"
    exige justificativa registrada (o critério de cobertura); sem ela, a
    declaração é recusada em vez de registrada como completa."""
    if completude not in COMPLETUDES:
        raise ValueError("completude_invalida")
    if completude == "complete" and not (justificativa or "").strip():
        raise ValueError("completude_complete_exige_justificativa")
    caminho = Path(manifesto)
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    dados["completeness"] = completude
    if justificativa:
        dados["completeness_justification"] = justificativa
    elif completude != "complete":
        dados.pop("completeness_justification", None)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dados


def adicionar(manifesto, novo, run_id, completude=None, justificativa=None):
    """Acrescenta um registro ao manifesto, criando o arquivo se necessário.
    Um mesmo caminho não pode aparecer duas vezes: atualize o registro existente.
    Classificações diferentes deixam o manifesto marcado como mista.
    Sem classificação no registro, o manifesto fica "nao_informada": nada
    aqui presume que o conteúdo é público ou não pessoal."""
    caminho = Path(manifesto)
    classe = novo.get("classification", "nao_informada")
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
    if completude is not None:
        dados = definir_completude(caminho, completude, justificativa)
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


def verificar(raiz, manifesto, exigir_completo=False, conferir_pasta=False, manifesto_caminho=None):
    """Confere cada registro: caminho seguro, metadados, hash e tamanho.
    --exigir-completo só verifica a declaração de completude; a completude
    real depende de auditoria externa a este script. Classificação não
    informada reprova: o uso exige classificação explícita, e nenhum
    padrão aqui presume conteúdo público ou não pessoal. Com
    conferir_pasta, arquivos presentes na pasta e ausentes do manifesto
    são contados como problema (só a contagem é devolvida, não os nomes)."""
    raiz = Path(raiz).resolve()
    problemas, vistos, conferidos = [], set(), 0
    arquivos = manifesto.get("files")
    if manifesto.get("classification") not in CLASSIFICACOES + ("mista",):
        problemas.append("classificacao")
    if manifesto.get("classification") == "nao_informada":
        problemas.append("classificacao_nao_informada")
    if manifesto.get("completeness") == "complete" and not (manifesto.get("completeness_justification") or "").strip():
        problemas.append("completude_sem_justificativa")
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
            classe_item = item.get("classification", "nao_informada")
            if classe_item not in CLASSIFICACOES:
                raise ValueError("classificacao_invalida")
            if "classification" in item and classe_item == "nao_informada":
                # Campo presente sem classificação: uso exige declaração
                # explícita. Manifesto legado sem o campo continua válido.
                raise ValueError("classificacao_nao_informada")
            if datetime.fromisoformat(item["retrieved_at"].replace("Z", "+00:00")).utcoffset() is None:
                raise ValueError("data_sem_fuso")
            if "retrieved_at_basis" in item and item["retrieved_at_basis"] not in BASES_DATA:
                raise ValueError("base_da_data_invalida")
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
    nao_registrados = 0
    if conferir_pasta:
        registrados = set()
        for item in arquivos if isinstance(arquivos, list) else []:
            try:
                registrados.add(str(_caminho_seguro(item["path"])))
            except (ValueError, TypeError, KeyError):
                continue
        proprio = Path(manifesto_caminho).resolve() if manifesto_caminho else None
        for arquivo in sorted(raiz.rglob("*")):
            if "__pycache__" in arquivo.parts or arquivo.is_symlink() or not arquivo.is_file():
                continue
            if proprio is not None and arquivo.resolve() == proprio:
                continue
            if arquivo.relative_to(raiz).as_posix() not in registrados:
                nao_registrados += 1
        if nao_registrados:
            problemas.append(f"arquivos_nao_registrados:{nao_registrados}")
    return {
        "ok": not problemas,
        "conferidos": conferidos,
        "problemas": problemas,
        "nao_registrados": nao_registrados,
        "completude_declarada": manifesto.get("completeness"),
        "nota": "O hash verifica a integridade local; a completude declarada exige auditoria.",
    }


def _cobertura(dados):
    """coverage_status a partir da completude declarada no manifesto."""
    return COBERTURA.get(dados.get("completeness"), "desconhecida")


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
    c.add_argument("--completude", choices=COMPLETUDES,
                   help="completude declarada; complete exige --justificativa-completude")
    c.add_argument("--justificativa-completude",
                   help="criterio de cobertura que sustenta a completude declarada")
    c.add_argument("--modo", choices=contrato_saida.MODOS, default="estrito")
    v = sub.add_parser("verificar", help="confere hashes e metadados")
    v.add_argument("raiz")
    v.add_argument("manifesto")
    v.add_argument("--exigir-completo", action="store_true")
    v.add_argument("--conferir-pasta", action="store_true",
                   help="conta arquivos da pasta ausentes do manifesto")
    v.add_argument("--modo", choices=contrato_saida.MODOS, default="estrito")
    d = sub.add_parser("completude", help="define a completude declarada do manifesto")
    d.add_argument("manifesto")
    d.add_argument("--completude", choices=COMPLETUDES, required=True)
    d.add_argument("--justificativa-completude",
                   help="obrigatoria quando --completude complete")
    d.add_argument("--modo", choices=contrato_saida.MODOS, default="estrito")
    args = parser.parse_args(argv)
    modo = getattr(args, "modo", "estrito")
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
                dados = definir_completude(destino, args.completude, args.justificativa_completude) \
                    if args.completude else json.loads(Path(destino).read_text(encoding="utf-8"))
                resultado = contrato_saida.montar_saida(
                    execution_status="concluido", validation_status="valido",
                    verification_status="nao_aplicavel", coverage_status=_cobertura(dados),
                    dados={"manifesto": destino, "arquivos": len(dados["files"]),
                           "completeness": dados.get("completeness"), **resumo})
            else:
                novo = entrada(alvo, raiz, **campos)
                dados = adicionar(destino, novo, run_id, args.completude, args.justificativa_completude)
                resultado = contrato_saida.montar_saida(
                    execution_status="concluido", validation_status="valido",
                    verification_status="nao_aplicavel", coverage_status=_cobertura(dados),
                    dados={"manifesto": destino, "arquivos": len(dados["files"]),
                           "completeness": dados.get("completeness"), "registro": novo})
        elif args.comando == "completude":
            dados = definir_completude(args.manifesto, args.completude, args.justificativa_completude)
            resultado = contrato_saida.montar_saida(
                execution_status="concluido", validation_status="valido",
                verification_status="nao_aplicavel", coverage_status=_cobertura(dados),
                dados={"manifesto": args.manifesto, "completeness": dados["completeness"]})
        else:
            dados = json.loads(Path(args.manifesto).read_text(encoding="utf-8"))
            base = verificar(args.raiz, dados, args.exigir_completo,
                             conferir_pasta=args.conferir_pasta, manifesto_caminho=args.manifesto)
            resultado = contrato_saida.montar_saida(
                execution_status="concluido",
                validation_status="valido" if base["ok"] else "invalido",
                verification_status="verificado" if base["ok"] else "nao_verificado",
                # Integridade conferida não é cobertura completa: vale a completude declarada.
                coverage_status=_cobertura(dados) if base["ok"] else "parcial",
                blocking_issues=base["problemas"],
                next_action=("Resolver os problemas listados antes de usar o manifesto."
                             if base["problemas"] else ""),
                dados={k: v for k, v in base.items() if k != "ok"})
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as erro:
        resultado = contrato_saida.montar_saida(
            execution_status="falhou", validation_status="nao_verificado",
            verification_status="erro", coverage_status="inexistente",
            blocking_issues=[f"erro:{type(erro).__name__}"], next_action=str(erro)[:200],
            dados={"tipo_erro": type(erro).__name__, "mensagem": str(erro)})
    # coverage_status informa a completude declarada; não é falha do comando. Quem
    # precisa exigir completude usa verificar --exigir-completo.
    raise SystemExit(contrato_saida.imprimir(resultado, modo, exigir_cobertura=False))


if __name__ == "__main__":
    principal()
