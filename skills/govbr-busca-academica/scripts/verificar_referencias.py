"""Confere referências bibliográficas contra o registro oficial de cada DOI.

Uma referência só é verificada quando o DOI existe e o título e o ano
informados correspondem ao registro. DOI existente não prova que a
referência aponte para o documento certo, nem que a afirmação atribuída a ele
esteja no texto.

Entrada: CSV com as colunas doi,titulo,ano (ano pode ficar vazio).
Saída: verificacao.csv e verificacao.json na pasta indicada por --saida.

Situações possíveis:
  verificada              DOI encontrado, título semelhante e ano exato;
  parcialmente_verificada DOI encontrado, título semelhante e ano com
                          diferença de exatamente um ano (impresso e online
                          costumam diferir em um ano); exige conferência
                          humana da edição antes de citar;
  divergente              DOI encontrado, mas título ou ano não correspondem;
  nao_encontrada          DOI não existe no Crossref nem no OpenAlex;
  doi_invalido            fora do formato de DOI;
  erro                    falha de rede ou resposta inválida após a consulta;
  nao_verificado          modo --offline: só a forma do DOI foi examinada;
                          também quando título vazio ou ano vazio ou não
                          numérico: sem título e ano informados não há o que
                          conferir, por isso a referência nunca é "verificada".

A saída segue o contrato semântico de nucleo/contrato-saida.md. Em modo
--offline, verification_status é sempre nao_verificado, coverage_status é
inexistente e a pendência é declarada em blocking_issues; o modo estrito
sai com código 1 e o modo diagnóstico sai com 0 apenas com a pendência
declarada.

ok verdadeiro ou código de saída 0 NÃO significam aprovação
bibliográfica: atestam somente que o DOI existe e que título e ano
conferem com o registro consultado. A pertinência da citação, a
fidelidade da afirmação atribuída e a adequação da fonte ao argumento
dependem de leitura humana do documento.

O Crossref é consultado primeiro e o OpenAlex como alternativa. A ausência
em ambas não prova inexistência: documentos brasileiros e antigos podem
estar fora dessas bases. Sem rede (por exemplo, no sandbox do Copilot), use
--offline e confira cada referência pela ferramenta de busca do agente.

As consultas vão só para api.crossref.org e api.openalex.org, sempre por
HTTPS. Antes de cada pedido, o destino é verificado: endereço literal
privado, loopback, link-local ou de metadados de infraestrutura é recusado,
e, com o abridor padrão, o host resolvido por DNS também precisa ser
público; IPv4 mapeado em IPv6 (::ffff:a.b.c.d) vale o IPv4 correspondente.
Redirecionamento para destino privado ou não verificado é recusado antes
de o pedido ao alvo ser feito. O corpo da resposta de erro nunca é lido
nem guardado para diagnóstico: registram-se só o código HTTP e a mensagem
de erro truncada, sem trechos do corpo.

O que este script NÃO garante sozinho, e precisa de controles fora dele:
  - isolamento e permissões do sistema operacional: o script não isola o
    pedido nem define dono, modo de acesso ou quarentena de nada que a
    resposta traga; isso é configuração do ambiente onde ele roda;
  - controles de rede externos: o bloqueio de destino privado vale para
    este processo; não substitui firewall, proxy ou política de egresso
    da rede, nem impede que outro programa acesse os mesmos destinos;
  - resolução DNS entre a checagem e a conexão (TOCTOU): um nome pode
    resolver para um endereço público na checagem e para um privado na
    conexão; só um controle de egresso na rede fecha essa brecha;
  - com um abridor injetado (abridor=...), a checagem de DNS e do
    redirecionamento não roda; a validação de destino é então
    responsabilidade do abridor injetado. A proteção completa vale com
    o abridor padrão.
"""
import argparse
import csv
import ipaddress
import json
import re
import socket
import time
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

import contrato_saida

PADRAO_DOI = re.compile(r"10\.\d{4,9}/\S+", re.I)
# Redes cujo acesso a partir de um verificador indica SSRF: RFC 1918, CGNAT,
# loopback, link-local (onde vive 169.254.169.254, metadado de nuvem),
# único-local e reservado. 198.18.0.0/15 (benchmarking) fica fora: não
# alcança serviço interno e aparece em ambientes de sandbox.
REDES_BLOQUEADAS = (
    ipaddress.ip_network("10.0.0.0/8"), ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"), ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("127.0.0.0/8"), ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("::1/128"), ipaddress.ip_network("fe80::/10"),
    ipaddress.ip_network("fc00::/7"), ipaddress.ip_network("::/128"),
    ipaddress.ip_network("192.0.0.0/24"), ipaddress.ip_network("192.0.2.0/24"),
    ipaddress.ip_network("198.51.100.0/24"), ipaddress.ip_network("203.0.113.0/24"),
    ipaddress.ip_network("240.0.0.0/4"),
)
HOSTS_METADADOS = ("metadata.google.internal", "metadata.google.internal.")
# Os únicos hosts que este script consulta.
HOSTS_CONSULTADOS = ("api.crossref.org", "api.openalex.org")
SITUACOES = ("verificada", "parcialmente_verificada", "divergente", "nao_encontrada",
             "doi_invalido", "erro", "nao_verificado")
CAMPOS = ("doi", "situacao", "similaridade", "titulo_informado", "ano_informado",
          "titulo_registro", "anos_registro", "base", "mensagem")


def normalizar_doi(doi):
    doi = (doi or "").strip()
    doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", doi, flags=re.I)
    return doi.rstrip(".,;)")


def normalizar_titulo(texto):
    """Minúsculas, sem acentos e só com letras e dígitos, para comparar títulos."""
    sem_acento = unicodedata.normalize("NFKD", texto or "")
    apenas_letras = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", apenas_letras.lower()))


def similaridade(a, b):
    return SequenceMatcher(None, normalizar_titulo(a), normalizar_titulo(b)).ratio()


def _ip_bloqueado(endereco):
    """Devolve True quando o endereço literal está numa rede bloqueada.
    IPv4 mapeado em IPv6 (::ffff:a.b.c.d) vale o IPv4 correspondente."""
    try:
        ip = ipaddress.ip_address(endereco)
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return any(ip in rede for rede in REDES_BLOQUEADAS)


def _resolver_ips(host):
    """Devolve os IPs de um host; lista vazia quando não resolve ou é literal
    inválido. Não resolver não é autorização: o chamador registra o fato."""
    try:
        ipaddress.ip_address(host)
        return [host]
    except ValueError:
        pass
    try:
        return sorted({info[4][0] for info in socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)})
    except (OSError, UnicodeError):
        return []


def _destino_bloqueado(url):
    """Devolve o motivo quando o destino literal é privado ou de metadados;
    None quando o literal não é bloqueado."""
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return None
    if host in HOSTS_METADADOS:
        return "destino_metadados_bloqueado"
    if _ip_bloqueado(host):
        return "destino_privado_bloqueado"
    return None


def _destino_privado_por_dns(url):
    """Resolve o host e devolve o motivo quando algum IP é privado, ou
    "dns_nao_resolvido" quando nada resolve. None quando todos os IPs
    resolvidos são públicos."""
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return None
    if not host or _ip_bloqueado(host):
        return None
    ips = _resolver_ips(host)
    if not ips:
        return "dns_nao_resolvido"
    if any(_ip_bloqueado(ip) for ip in ips):
        return "destino_privado_bloqueado"
    return None


class _RedirecionamentoSeguro(HTTPRedirectHandler):
    """Não segue redirecionamento para destino fora da forma exigida
    (HTTPS, com domínio) nem para destino privado, de metadados ou sem
    resolução: o pedido ao alvo nunca é feito por este abridor."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        try:
            partes = urlsplit(newurl)
            forma_ok = partes.scheme == "https" and bool(partes.hostname)
        except ValueError:
            forma_ok = False
        if not forma_ok or _destino_bloqueado(newurl) or _destino_privado_por_dns(newurl):
            raise ValueError("destino_de_redirecionamento_invalido")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _abrir(url, abridor, timeout):
    pedido = Request(url, headers={"User-Agent": "govbr-skills/1.0"})
    with abridor(pedido, timeout=timeout) as resposta:
        return json.loads(resposta.read().decode("utf-8"))


def registrar_crossref(doi, abridor, timeout, email=""):
    """Devolve (títulos, anos) do registro Crossref do DOI."""
    contato = f"?mailto={quote(email)}" if email else ""
    dados = _abrir(f"https://api.crossref.org/works/{quote(doi, safe='')}{contato}", abridor, timeout)
    mensagem = dados.get("message", {})
    datas = mensagem.get("issued", {}).get("date-parts") or []
    return list(mensagem.get("title") or [""]), [parte[0] for parte in datas if parte]


def registrar_openalex(doi, abridor, timeout):
    """Devolve (títulos, anos) do registro OpenAlex do DOI."""
    dados = _abrir(f"https://api.openalex.org/works/doi:{quote(doi, safe='')}", abridor, timeout)
    return [dados.get("title") or ""], [dados.get("publication_year")]


def buscadores_padrao(abridor, timeout, email=""):
    """Ordem de consulta: Crossref, depois OpenAlex."""
    return (
        ("crossref", lambda doi: registrar_crossref(doi, abridor, timeout, email)),
        ("openalex", lambda doi: registrar_openalex(doi, abridor, timeout)),
    )


def verificar_referencia(referencia, buscadores, limite_similaridade=0.85):
    """Compara uma referência (doi, titulo, ano) com os registros das bases.
    Um 404 em uma base faz a consulta seguir para a próxima; outro erro de
    rede interrompe a verificação da referência. Título vazio ou ano vazio
    ou não numérico nunca resulta em "verificada": o resultado é
    "nao_verificado". Diferença de exatamente um ano no ano, com título
    semelhante, resulta em "parcialmente_verificada", nunca "verificada"."""
    doi = normalizar_doi(referencia.get("doi"))
    if not PADRAO_DOI.fullmatch(doi):
        return {"doi": doi or referencia.get("doi"), "situacao": "doi_invalido"}
    titulo = (referencia.get("titulo") or "").strip()
    ano = str(referencia.get("ano") or "").strip()
    incompleta = not titulo or not ano.isdigit()
    resultado = {"doi": doi, "titulo_informado": titulo, "ano_informado": ano or None}
    try:
        for nome, consultar in buscadores:
            try:
                titulos, anos = consultar(doi)
            except HTTPError as erro:
                if erro.code == 404:
                    continue
                raise
            encontrado = next((t for t in titulos if t), "")
            if not encontrado:
                continue
            anos_registro = sorted({int(a) for a in anos if str(a).isdigit()})
            resultado.update(
                titulo_registro=encontrado,
                anos_registro=anos_registro,
                similaridade=round(similaridade(titulo, encontrado), 3),
                base=nome,
            )
            if incompleta:
                resultado.update(
                    situacao="nao_verificado",
                    mensagem="titulo_vazio_ou_ano_ausente_ou_nao_numerico: informe titulo e ano para verificar",
                )
                return resultado
            titulo_igual = resultado["similaridade"] >= limite_similaridade
            ano_exato = int(ano) in anos_registro
            ano_um_ano = any(abs(int(ano) - a) == 1 for a in anos_registro)
            if titulo_igual and ano_exato:
                resultado["situacao"] = "verificada"
            elif titulo_igual and ano_um_ano:
                resultado.update(
                    situacao="parcialmente_verificada",
                    mensagem="ano_com_diferenca_de_um: conferir a edicao antes de citar",
                )
            else:
                resultado["situacao"] = "divergente"
            return resultado
        resultado["situacao"] = "nao_encontrada"
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError, AttributeError) as erro:
        resultado.update(situacao="erro", mensagem=str(erro)[:200])
    return resultado


def ler_referencias(caminho):
    """Lê CSV ou JSON com as colunas doi, titulo e ano."""
    caminho = Path(caminho)
    if caminho.suffix.lower() == ".json":
        itens = json.loads(caminho.read_text(encoding="utf-8"))
        return [{"doi": i.get("doi", ""), "titulo": i.get("titulo", ""), "ano": i.get("ano", "")} for i in itens]
    with caminho.open(encoding="utf-8", newline="") as f:
        return [{"doi": r.get("doi", ""), "titulo": r.get("titulo", ""), "ano": r.get("ano", "")}
                for r in csv.DictReader(f)]


def verificar_lista(referencias, *, offline=False, abridor=urlopen, timeout=30,
                    email="", pausa=0.2, esperar=time.sleep, limite_similaridade=0.85):
    """Verifica cada referência, com uma pequena pausa entre consultas para
    respeitar os limites das bases. No modo offline, só a forma do DOI é
    examinada e nenhuma referência sai como verificada."""
    if offline:
        return [{"doi": normalizar_doi(r.get("doi")),
                 "situacao": "nao_verificado" if PADRAO_DOI.fullmatch(normalizar_doi(r.get("doi"))) else "doi_invalido"}
                for r in referencias]
    if abridor is urlopen:
        # Abridor padrão: redirecionamento validado e hosts consultados
        # verificados por DNS antes de qualquer pedido. Com abridor
        # injetado, a validação de destino é responsabilidade do abridor.
        abridor = build_opener(_RedirecionamentoSeguro()).open
        for host in HOSTS_CONSULTADOS:
            if _destino_privado_por_dns(f"https://{host}") == "destino_privado_bloqueado":
                return [{"doi": normalizar_doi(r.get("doi")), "situacao": "erro",
                         "mensagem": "destino_privado_bloqueado"} for r in referencias]
    buscadores = buscadores_padrao(abridor, timeout, email)
    resultados = []
    for referencia in referencias:
        resultados.append(verificar_referencia(referencia, buscadores, limite_similaridade))
        esperar(pausa)
    return resultados


def resumir(resultados, offline=False):
    """Monta a saída do contrato semântico a partir dos resultados."""
    resumo = {s: sum(1 for r in resultados if r["situacao"] == s) for s in SITUACOES}
    pendencias = []
    if offline:
        pendencias.append("verificacao_offline_pendente")
    for situacao, rotulo in (("divergente", "referencias_divergentes"),
                             ("nao_encontrada", "referencias_nao_encontradas"),
                             ("doi_invalido", "dois_invalidos"),
                             ("erro", "erros_de_consulta"),
                             ("nao_verificado", "referencias_nao_verificadas"),
                             ("parcialmente_verificada", "referencias_parcialmente_verificadas")):
        if resumo[situacao]:
            pendencias.append(rotulo)
    if offline:
        verificacao, cobertura = "nao_verificado", "inexistente"
    elif not resultados:
        verificacao, cobertura = "nao_verificado", "inexistente"
    elif resumo["verificada"] == len(resultados):
        verificacao, cobertura = "verificado", "completa"
    elif resumo["verificada"] or resumo["parcialmente_verificada"]:
        verificacao, cobertura = "parcialmente_verificado", "parcial"
    elif resumo["divergente"]:
        verificacao, cobertura = "divergente", "parcial"
    elif resumo["nao_encontrada"]:
        verificacao, cobertura = "nao_encontrado", "parcial"
    else:
        verificacao, cobertura = "nao_verificado", "inexistente"
    return contrato_saida.montar_saida(
        execution_status="concluido",
        validation_status="valido" if resultados else "nao_verificado",
        verification_status=verificacao, coverage_status=cobertura,
        blocking_issues=pendencias,
        next_action=("Conferir cada referencia nao verificada pela ferramenta de busca "
                     "antes de citar; codigo 0 nao significa aprovacao bibliografica."
                     if pendencias else ""),
        dados={"total": len(resultados), "resumo": resumo, "resultados": resultados})


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("referencias", help="CSV ou JSON com doi, titulo e ano")
    parser.add_argument("--saida", required=True)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--email", default="", help="contato para o Crossref")
    parser.add_argument("--limite", type=float, default=0.85, help="similaridade mínima de título")
    parser.add_argument("--modo", choices=contrato_saida.MODOS, default="estrito",
                        help="diagnostico: exit 0 com pendencias declaradas; estrito: exit 1 (padrao)")
    args = parser.parse_args()
    try:
        resultados = verificar_lista(ler_referencias(args.referencias), offline=args.offline,
                                     limite_similaridade=args.limite)
    except (OSError, ValueError, KeyError, csv.Error) as erro:
        resultado = contrato_saida.montar_saida(
            execution_status="falhou", validation_status="nao_verificado",
            verification_status="erro", coverage_status="inexistente",
            blocking_issues=["falha_de_leitura_da_entrada"], next_action=str(erro)[:200],
            dados={"total": 0, "resumo": {}, "resultados": []})
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
        raise SystemExit(1)
    pasta = Path(args.saida)
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "verificacao.json").write_text(
        json.dumps(resultados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (pasta / "verificacao.csv").open("w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=CAMPOS, extrasaction="ignore")
        escritor.writeheader()
        escritor.writerows(resultados)
    resultado = resumir(resultados, offline=args.offline)
    raise SystemExit(contrato_saida.imprimir(resultado, args.modo))


if __name__ == "__main__":
    principal()
