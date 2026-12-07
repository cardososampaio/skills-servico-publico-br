"""Funções comuns dos scripts da govbr-transparencia.

Todo pedido de rede passa por baixar.py (cópia do núcleo): só HTTPS, allowlist de hosts
vinda de references/fontes-oficiais.csv, novas tentativas em 429 e 5xx, bytes gravados
sem alteração e metadados em <arquivo>.meta.json.

Comportamentos observados em 7/12/2026 (references/downloads.md e references/api.md):
  - O repositório de downloads responde HTTP 403 com XML AccessDenied para arquivo que
    não existe (período ainda não publicado ou nome errado), e não 404.
  - As páginas do portal respondem com verificação humana (AWS WAF) a pedidos por
    script. Não há contorno: a coleta para e registra a recusa.
  - A API exige a chave do próprio usuário no cabeçalho chave-api-dados, devolve lista
    JSON de 15 registros por página, sem total, e lista vazia depois da última página.

A chave da API só é lida da variável de ambiente PORTAL_TRANSPARENCIA_CHAVE e nunca é
gravada: vai no cabeçalho do pedido, que baixar.py não registra, e é retirada de toda
mensagem antes de imprimir ou gravar.
"""
import csv
import json
import os
import re
import unicodedata
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

import baixar

AQUI = Path(__file__).resolve().parent
FONTES_CSV = AQUI.parent / "references" / "fontes-oficiais.csv"
CONJUNTOS_CSV = AQUI.parent / "references" / "conjuntos.csv"
CAMINHOS_API = AQUI.parent / "assets" / "api-caminhos.json"
BASE_DOWNLOAD = "https://dadosabertos-download.cgu.gov.br/PortalDaTransparencia/saida/"
BASE_API = "https://api.portaldatransparencia.gov.br/api-de-dados/"
VARIAVEL_CHAVE = "PORTAL_TRANSPARENCIA_CHAVE"
CABECALHO_CHAVE = "chave-api-dados"
CADASTRO_CHAVE = "https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email"
# Opções repassadas a baixar.baixar em todo pedido (os testes usam {"esperar": ...}).
OPCOES_BAIXAR = {}

# Sinais de página de verificação humana em lugar do dado.
SINAIS_DESAFIO = (b"Human Verification", b"awsWafCookieDomainList", b"gokuProps",
                  b"captcha", b"challenge-platform")


class ErroTransparencia(Exception):
    """Falha de acesso, de pedido ou de formato. rotulo vai para blocking_issues."""

    def __init__(self, rotulo, detalhe=""):
        super().__init__(f"{rotulo}: {detalhe}" if detalhe else rotulo)
        self.rotulo, self.detalhe = rotulo, detalhe


def agora_utc():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def pasta_da_execucao(pasta):
    """raw/<data e hora UTC>/ dentro do projeto: cada execução grava em pasta própria
    e nenhum dado bruto anterior é sobrescrito."""
    carimbo = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    destino = Path(pasta) / "raw" / carimbo
    destino.mkdir(parents=True, exist_ok=False)
    return destino


def nome_seguro(texto):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", str(texto)).strip("_")[:120] or "arquivo"


def normalizar(texto):
    sem = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", sem.lower())).strip()


# --------------------------------------------------------------------- chave da API

def obter_chave(ambiente=None):
    """Lê a chave do ambiente. Devolve None quando ausente ou vazia."""
    valor = (ambiente if ambiente is not None else os.environ).get(VARIAVEL_CHAVE, "")
    valor = valor.strip()
    return valor or None


def redigir(texto, chave):
    """Retira a chave de qualquer texto antes de imprimir ou gravar."""
    texto = str(texto)
    if chave:
        texto = texto.replace(chave, "[chave-redigida]")
    return texto


# --------------------------------------------------------------------- conjuntos

def ler_conjuntos(caminho=CONJUNTOS_CSV):
    with open(caminho, encoding="utf-8", newline="") as f:
        return {linha["conjunto"]: linha for linha in csv.DictReader(f)}


def validar_periodo(registro, periodo):
    """Confere o formato do período contra a periodicidade do conjunto."""
    per = registro["periodicidade"]
    periodo = (periodo or "").strip()
    if per == "unica":
        return ""
    if per == "diaria":
        if not re.fullmatch(r"\d{8}", periodo):
            raise ErroTransparencia("periodo_invalido", "use AAAAMMDD")
        datetime.strptime(periodo, "%Y%m%d")
    elif per == "mensal":
        formato = registro["formato_periodo"]
        if formato.startswith("AAAAMM_"):
            if not re.fullmatch(r"\d{6}_[A-Za-z_]+", periodo):
                raise ErroTransparencia("periodo_invalido", f"use {formato}")
            mes = int(periodo[4:6])
        else:
            if not re.fullmatch(r"\d{6}", periodo):
                raise ErroTransparencia("periodo_invalido", "use AAAAMM")
            mes = int(periodo[4:6])
        if not 1 <= mes <= 12:
            raise ErroTransparencia("periodo_invalido", "mês fora de 01 a 12")
    elif per == "anual":
        if not re.fullmatch(r"\d{4}", periodo):
            raise ErroTransparencia("periodo_invalido", "use AAAA")
    return periodo


def url_conjunto(registro, periodo, extracao=None):
    caminho = registro["caminho"]
    periodo = validar_periodo(registro, periodo)
    if "{extracao}" in caminho:
        if not extracao:
            raise ErroTransparencia("extracao_ausente", "o nome do arquivo traz a data de extração")
        caminho = caminho.replace("{extracao}", extracao)
    return BASE_DOWNLOAD + caminho.replace("{periodo}", periodo)


# --------------------------------------------------------------------- respostas

def parece_desafio(caminho):
    """True se o arquivo é página de verificação humana, e não dado."""
    try:
        with open(caminho, "rb") as f:
            inicio = f.read(20000)
    except OSError:
        return False
    return any(sinal.lower() in inicio.lower() for sinal in SINAIS_DESAFIO)


def marcar_rejeitado(arquivo):
    """Renomeia resposta que não é dado para *.rejeitada.txt (com o .meta.json)."""
    arquivo = Path(arquivo)
    rejeitado = arquivo.with_name(arquivo.stem + ".rejeitada.txt")
    if arquivo.exists():
        arquivo.rename(rejeitado)
    meta = arquivo.with_name(arquivo.name + ".meta.json")
    if meta.exists():
        meta.rename(rejeitado.with_name(rejeitado.name + ".meta.json"))
    return rejeitado


def baixar_url(url, destino, *, cabecalhos=None, max_bytes=200_000_000, tentativas=3,
               timeout=120, abridor=None, tipo_esperado=None):
    opcoes = {"fontes_csv": FONTES_CSV, "tentativas": tentativas, "timeout": timeout,
              "max_bytes": max_bytes, **OPCOES_BAIXAR}
    if cabecalhos:
        opcoes["cabecalhes"] = cabecalhos
    if tipo_esperado:
        opcoes["tipo_esperado"] = tipo_esperado
    if abridor is not None:
        opcoes["abridor"] = abridor
    try:
        return baixar.baixar(url, destino, **opcoes)
    except ValueError as erro:
        raise ErroTransparencia("acesso_recusado", str(erro)) from erro


# --------------------------------------------------------------------- números e datas

def numero_br(texto):
    """'1.234,56' -> Decimal('1234.56'); '-275,00' -> Decimal('-275.00').
    Também aceita '1234.56'. Devolve None para vazio ou texto não numérico."""
    t = str(texto if texto is not None else "").strip().replace(" ", "").replace(" ", "")
    if not t:
        return None
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})*(,\d+)?|-?\d+(,\d+)?|-?,\d+", t):
        t = t.replace(".", "").replace(",", ".")
    elif not re.fullmatch(r"-?\d+(\.\d+)?", t):
        return None
    try:
        return Decimal(t)
    except InvalidOperation:
        return None


def data_br(texto):
    """'31/12/2026' ou '2026-12-31' -> date. Devolve None para vazio ou inválido."""
    t = str(texto or "").strip()
    for formato in ("%d/%m/%Y", "%Y-%m-%d", "%Y%m%d"):
        try:
            return datetime.strptime(t, formato).date()
        except ValueError:
            continue
    return None


def data_iso(d):
    return d.isoformat() if isinstance(d, date) else None


def so_digitos(texto):
    return re.sub(r"\D", "", str(texto or ""))


def brl(valor):
    """Decimal -> '1.234,56' (para relatório)."""
    q = Decimal(valor).quantize(Decimal("0.01"))
    s = f"{abs(q):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("-" if q < 0 else "") + s


# --------------------------------------------------------------------- manifesto

def registrar_manifesto(pasta, run_id, *, periodo, classificacao, completa, justificativa=None,
                        gerados=(), origem_local=()):
    """Refaz PROJETO/manifesto.json com todo o raw/ do projeto (dados, respostas rejeitadas
    e .meta.json de baixar.py), os arquivos fornecidos (origem_local) e os gerados.
    gerados: [(nome_relativo, papel, descricao)]."""
    import manifesto

    pasta = Path(pasta)
    caminho = pasta / "manifesto.json"
    caminho.unlink(missing_ok=True)
    raw = pasta / "raw"
    arquivos = sorted(p for p in raw.rglob("*") if p.is_file()) if raw.is_dir() else []
    for arquivo in arquivos:
        if arquivo.name.endswith(".meta.json"):
            dado = arquivo.with_name(arquivo.name[:-len(".meta.json")])
            if not dado.is_file():
                # pedido que falhou: baixar.py grava os metadados mesmo sem corpo
                manifesto.adicionar(caminho, manifesto.entrada(
                    arquivo, pasta, periodo=periodo, papel="documentation",
                    descricao="metadados de pedido sem resposta aproveitável (não é dado)",
                    classificacao=classificacao, usar_meta=False), run_id)
            continue
        info = manifesto.ler_meta(arquivo)
        rejeitada = arquivo.name.endswith(".rejeitada.txt")
        if rejeitada:
            registro = manifesto.entrada(arquivo, pasta, periodo=periodo, papel="documentation",
                                         origem="arquivo_local", classificacao=classificacao,
                                         descricao="resposta recusada ou fora do formato (não é dado)")
        elif info is None and arquivo.parent.name == "fornecidos":
            registro = manifesto.entrada(arquivo, pasta, periodo=periodo, origem="anexo",
                                         classificacao=classificacao, descricao="arquivo fornecido pelo servidor")
        else:
            registro = manifesto.entrada(arquivo, pasta, periodo=periodo, classificacao=classificacao)
        manifesto.adicionar(caminho, registro, run_id)
        lateral = arquivo.with_name(arquivo.name + ".meta.json")
        if lateral.is_file():
            manifesto.adicionar(caminho, manifesto.entrada(
                lateral, pasta, periodo=periodo, papel="documentation",
                descricao="metadados da coleta gravados por baixar.py",
                recuperado_em=(info or {}).get("recuperado_em"), classificacao=classificacao,
                usar_meta=False), run_id)
    for nome, papel, descricao in gerados:
        arquivo = pasta / nome
        if arquivo.is_file():
            manifesto.adicionar(caminho, manifesto.entrada(arquivo, pasta, periodo=periodo, papel=papel,
                                                           descricao=descricao, classificacao=classificacao),
                                run_id)
    _registrar_restantes(pasta, caminho, run_id, periodo, classificacao)
    if not caminho.is_file():
        return None
    if completa:
        manifesto.definir_completude(caminho, "complete", justificativa)
    else:
        manifesto.definir_completude(caminho, "partial", justificativa)
    return caminho


def _registrar_restantes(pasta, caminho, run_id, periodo, classificacao):
    """Registra os arquivos da pasta fora de raw/ que nenhum registro cobre (conferências e extrações de
    execuções anteriores, descoberta de períodos, saídas de sancoes.py e conferir_csv.py)."""
    import manifesto

    registrados = set()
    if caminho.is_file():
        registrados = {i["path"] for i in json.loads(caminho.read_text(encoding="utf-8"))["files"]}
    for arquivo in sorted(Path(pasta).rglob("*")):
        rel = arquivo.relative_to(pasta)
        if (not arquivo.is_file() or arquivo.is_symlink() or rel.parts[0] == "raw" or arquivo.name == "manifesto.json"
                or "__pycache__" in rel.parts or rel.as_posix() in registrados):
            continue
        papel = "processed" if rel.parts[0] == "extraidos" else "documentation"
        manifesto.adicionar(caminho, manifesto.entrada(
            arquivo, pasta, periodo=periodo, papel=papel, classificacao=classificacao,
            descricao="gravado por script da skill nesta pasta", usar_meta=False), run_id)


def registrar_saidas(pasta, nomes, run_id, classificacao="nao_informada"):
    """Acrescenta as saídas de um script avulso ao manifesto do projeto (o da pasta ou o de até três
    pastas acima), sem mudar a completude declarada. Sem manifesto, cria um na pasta."""
    import manifesto

    pasta = Path(pasta).resolve()
    raiz = next((p for p in [pasta, *list(pasta.parents)[:3]] if (p / "manifesto.json").is_file()), pasta)
    caminho = raiz / "manifesto.json"
    registrados = set()
    if caminho.is_file():
        atual = json.loads(caminho.read_text(encoding="utf-8"))
        registrados = {i["path"] for i in atual["files"]}
        if classificacao == "nao_informada" and atual.get("classification") not in (None, "mista"):
            # conferência de arquivo do projeto herda a classificação do projeto
            classificacao = atual["classification"]
    for nome in nomes:
        arquivo = pasta / nome
        rel = arquivo.relative_to(raiz).as_posix()
        if not arquivo.is_file():
            continue
        registro = manifesto.entrada(arquivo, raiz, papel="documentation", classificacao=classificacao,
                                     descricao="saída de conferência gravada por script da skill", usar_meta=False)
        if rel in registrados:
            dados = json.loads(caminho.read_text(encoding="utf-8"))
            dados["files"] = [registro if i["path"] == rel else i for i in dados["files"]]
            caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        else:
            manifesto.adicionar(caminho, registro, run_id)
    return caminho
