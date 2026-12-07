"""Funções comuns dos scripts da govbr-ibge: acesso às APIs e leitura das respostas.

Todo pedido passa por baixar.py (cópia do núcleo): só HTTPS, allowlist de hosts
vinda de references/fontes-oficiais.csv, novas tentativas em 429 e 5xx e
registro de cada resposta com hash em <arquivo>.meta.json. Os bytes recebidos
ficam gravados na pasta raw/ do projeto, para que a consulta possa ser refeita
e auditada.

Comportamentos das APIs observados em 7/12/2026 (references/apis-ibge.md):
  - Agregados v3 devolve HTTP 500 genérico para tabela, variável ou nível
    inexistente e para consulta grande demais; período inexistente devolve
    lista vazia com HTTP 200. Por isso tudo é validado contra os metadados
    antes da consulta de valores.
  - SIDRA devolve HTTP 400 com mensagem em texto ("Parâmetro N6 (Nível
    territorial) incompatível com a tabela", "excedeu o limite: 100000").
"""
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import quote

import baixar

AQUI = Path(__file__).resolve().parent
FONTES_CSV = AQUI.parent / "references" / "fontes-oficiais.csv"
AGREGADOS = "https://servicodados.ibge.gov.br/api/v3/agregados"
LOCALIDADES = "https://servicodados.ibge.gov.br/api/v1/localidades"
SIDRA = "https://apisidra.ibge.gov.br/values"
LIMITE_SIDRA = 100_000
# O SIDRA recusa URL longa: 500 códigos de município (cerca de 4 mil caracteres) passam,
# 550 dão HTTP 400 e 600 ou mais voltam com página HTML de rejeição (observado em 7/12/2026).
MAX_CODIGOS_POR_URL = 400

# Códigos das UFs na Divisão Territorial Brasileira.
UFS = {"RO": "11", "AC": "12", "AM": "13", "RR": "14", "PA": "15", "AP": "16", "TO": "17",
       "MA": "21", "PI": "22", "CE": "23", "RN": "24", "PB": "25", "PE": "26", "AL": "27",
       "SE": "28", "BA": "29", "MG": "31", "ES": "32", "RJ": "33", "SP": "35", "PR": "41",
       "SC": "42", "RS": "43", "MS": "50", "MT": "51", "GO": "52", "DF": "53"}
# Opções repassadas a baixar.baixar em todo pedido (os testes usam {"esperar": ...}).
OPCOES_BAIXAR = {}

# Sinais convencionais do SIDRA. "-" é zero absoluto (valor); os demais não são número.
SIMBOLOS = {
    "-": "zero_absoluto",
    "..": "nao_se_aplica",
    "...": "nao_disponivel",
    "X": "omitido_sigilo",
    "x": "omitido_sigilo",
}


class ErroIBGE(Exception):
    """Falha de acesso ou de formato. rotulo vai para blocking_issues."""

    def __init__(self, rotulo, detalhe=""):
        super().__init__(f"{rotulo}: {detalhe}" if detalhe else rotulo)
        self.rotulo, self.detalhe = rotulo, detalhe


def pasta_da_execucao(pasta):
    """raw/<data e hora UTC>/ dentro do projeto: cada execução grava em pasta própria
    e nenhuma resposta bruta anterior é sobrescrita."""
    from datetime import datetime, timezone
    carimbo = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    destino = Path(pasta) / "raw" / carimbo
    destino.mkdir(parents=True, exist_ok=False)
    return destino


def nome_seguro(texto):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", texto).strip("_")[:120] or "resposta"


def obter_json(url, pasta_raw, nome, abridor=None, tentativas=3, timeout=120):
    """Baixa a URL para pasta_raw/nome.json e devolve (json, meta)."""
    destino = Path(pasta_raw) / f"{nome_seguro(nome)}.json"
    opcoes = {"fontes_csv": FONTES_CSV, "tentativas": tentativas, "timeout": timeout, **OPCOES_BAIXAR}
    if abridor is not None:
        opcoes["abridor"] = abridor
    try:
        meta = baixar.baixar(url, destino, **opcoes)
    except ValueError as erro:
        raise ErroIBGE("acesso_recusado", str(erro)) from erro
    if not meta.get("ok"):
        status = meta.get("http_status")
        raise ErroIBGE("consulta_falhou", f"{meta.get('resultado')} HTTP {status}" if status else str(meta.get("resultado")))
    try:
        return json.loads(destino.read_text(encoding="utf-8")), {**meta, "arquivo": destino}
    except (OSError, ValueError) as erro:
        # Ex.: página HTML de rejeição com HTTP 200. Renomeia para não passar por dado bruto.
        rejeitado = destino.with_name(destino.stem + ".rejeitada.txt")
        if destino.exists():
            destino.rename(rejeitado)
            meta_arq = destino.with_name(destino.name + ".meta.json")
            if meta_arq.exists():
                meta_arq.rename(rejeitado.with_name(rejeitado.name + ".meta.json"))
        raise ErroIBGE("resposta_nao_json", rejeitado.name) from erro


def normalizar(texto):
    sem = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", sem.lower())).strip()


def metadados(tabela, pasta_raw, abridor=None):
    dados, meta = obter_json(f"{AGREGADOS}/{int(tabela)}/metadados", pasta_raw, f"metadados_{tabela}", abridor)
    if not isinstance(dados, dict) or "variaveis" not in dados:
        raise ErroIBGE("metadados_inesperados", str(tabela))
    return dados, meta


def periodos(tabela, pasta_raw, abridor=None):
    dados, meta = obter_json(f"{AGREGADOS}/{int(tabela)}/periodos", pasta_raw, f"periodos_{tabela}", abridor)
    return [str(p["id"]) for p in dados], meta


def localidades_da_tabela(tabela, nivel, pasta_raw, abridor=None):
    """Localidades com dado na tabela, no nível pedido (ex.: N6). Devolve {codigo: nome}."""
    nivel = nivel.upper()
    dados, meta = obter_json(f"{AGREGADOS}/{int(tabela)}/localidades/{nivel}", pasta_raw,
                             f"localidades_{tabela}_{nivel}", abridor)
    return {str(item["id"]): item["nome"] for item in dados}, meta


def niveis_da_tabela(meta_tabela):
    niveis = []
    for grupo in (meta_tabela.get("nivelTerritorial") or {}).values():
        niveis += [str(n).upper() for n in grupo]
    return niveis


def municipios(pasta_raw, uf=None, abridor=None):
    """Municípios da Divisão Territorial vigente na API de Localidades: [{codigo, nome, uf}]."""
    url = f"{LOCALIDADES}/estados/{quote(str(uf))}/municipios" if uf else f"{LOCALIDADES}/municipios"
    dados, meta = obter_json(url, pasta_raw, f"municipios_{uf or 'brasil'}", abridor)
    saida = []
    for m in dados:
        sigla = None
        micro = m.get("microrregiao") or {}
        try:
            sigla = micro["mesorregiao"]["UF"]["sigla"]
        except (KeyError, TypeError):
            try:
                sigla = m["regiao-imediata"]["regiao-intermediaria"]["UF"]["sigla"]
            except (KeyError, TypeError):
                sigla = None
        saida.append({"codigo": str(m["id"]), "nome": m["nome"], "uf": sigla})
    return saida, meta


def classificar_valor(bruto):
    """Separa número e sinal convencional. Devolve (valor_texto, situacao)."""
    texto = str(bruto if bruto is not None else "").strip()
    if texto in SIMBOLOS:
        return ("0" if texto == "-" else ""), SIMBOLOS[texto]
    if re.fullmatch(r"-?\d+(\.\d+)?", texto):
        return texto, "valor"
    return "", "nao_numerico"


def expandir_periodos(pedido, disponiveis):
    """Resolve o pedido de períodos contra a lista oficial.
    Aceita: all, last N, first N, lista com vírgula e faixas com hífen (202501-202503).
    Devolve (selecionados, ausentes)."""
    disponiveis = [str(p) for p in disponiveis]
    texto = (pedido or "").strip().lower()
    if texto in ("all", "todos"):
        return list(disponiveis), []
    m = re.fullmatch(r"(last|first|ultimos|primeiros)\s*(\d*)", texto)
    if m:
        n = int(m.group(2) or 1)
        if n < 1:
            return [], [texto]
        return (disponiveis[-n:] if m.group(1) in ("last", "ultimos") else disponiveis[:n]), []
    selecionados, ausentes = [], []
    for parte in [p.strip() for p in texto.split(",") if p.strip()]:
        if "-" in parte:
            inicio, fim = [x.strip() for x in parte.split("-", 1)]
            if inicio > fim or len(inicio) != len(fim):
                ausentes.append(parte)  # faixa invertida ou com formatos diferentes
                continue
            faixa = [p for p in disponiveis if inicio <= p <= fim and len(p) == len(inicio)]
            if not faixa or inicio not in disponiveis or fim not in disponiveis:
                ausentes += [x for x in (inicio, fim) if x not in disponiveis]
            selecionados += faixa
        elif parte in disponiveis:
            selecionados.append(parte)
        else:
            ausentes.append(parte)
    vistos = []
    for p in selecionados:
        if p not in vistos:
            vistos.append(p)
    return vistos, ausentes


def buracos_nas_faixas(pedido, disponiveis):
    """Anos que caem dentro de uma faixa anual pedida (AAAA-AAAA) e que a tabela não tem.
    Ex.: 2001-2026 na 6579 não tem 2007, 2010, 2022 e 2023."""
    buracos = []
    for parte in (pedido or "").split(","):
        m = re.fullmatch(r"\s*(\d{4})\s*-\s*(\d{4})\s*", parte)
        if m and m.group(1) <= m.group(2):
            buracos += [str(a) for a in range(int(m.group(1)), int(m.group(2)) + 1) if str(a) not in disponiveis]
    return buracos


def url_sidra(tabela, nivel, localidades, variaveis, periodos_sel, classificacoes=(), decimais="s"):
    """Monta a URL da API de valores do SIDRA. localidades: 'all', 'in N3 26' ou lista de códigos."""
    n = nivel.lower()
    if isinstance(localidades, str):
        loc = localidades.strip().lower()
        loc = quote(loc, safe=",") if loc.startswith("in ") else loc
    else:
        loc = ",".join(localidades)
    partes = [f"t/{int(tabela)}", f"{n}/{loc}", f"v/{','.join(variaveis)}", f"p/{','.join(periodos_sel)}"]
    for c in classificacoes:
        cid, cats = c.split("/", 1)
        partes.append(f"{cid.lower()}/{quote(cats, safe=',')}")
    partes += [f"d/{decimais}", "f/a", "h/y"]
    return f"{SIDRA}/" + "/".join(partes)
