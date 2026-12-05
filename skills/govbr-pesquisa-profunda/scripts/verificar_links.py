"""Confere se uma lista de endereços responde, sem repetir erro 4xx.

Estados de cada endereço:
  ok                    respondeu com sucesso no endereço pedido;
  redirecionado         respondeu com sucesso em outro endereço (campo "para");
  indisponivel          não houve resposta HTTP: rede, nome de domínio ou tempo esgotado;
  erro_http             o servidor respondeu com código de erro (campo "http_status");
  falha_de_certificado  o servidor apresentou certificado de segurança inválido;
  invalida              endereço ou destino de redirecionamento fora da forma
                        exigida: HTTPS, com domínio e sem credencial na URL;
  nao_verificado        modo --offline: só a forma foi examinada.

Regras: limite de tempo por pedido; erro 4xx não é repetido; erro 5xx e falha
de rede têm mais uma tentativa; endereço repetido é conferido uma vez só. A
validação de certificado nunca é desativada: endereço com certificado inválido
é registrado como falha_de_certificado, não contornado. Com --offline não há
acesso à rede: use onde os scripts não acessam a internet e confira os
endereços pela ferramenta de busca do agente. Em erro 401/403, registra-se só
o código HTTP e o esquema anunciado em WWW-Authenticate (campo
"www_authenticate"); o corpo da resposta nunca é lido nem guardado.

Destinos privados, loopback, link-local e endpoints de metadados de
infraestrutura (169.254.169.254 e equivalentes) são recusados antes de
qualquer pedido, com verificação do endereço literal, do redirecionamento
e, com o abridor padrão, da resolução DNS. IPv4 mapeado em IPv6
(::ffff:a.b.c.d) vale o IPv4 correspondente. O corpo da resposta nunca é
lido nem guardado para diagnóstico: registram-se só o código HTTP e, em
401/403, o esquema de autenticação anunciado.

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
  - com um abridor injetado (abridor=...), a checagem de DNS não roda e o
    redirecionamento já pode ter sido seguido antes da checagem do
    destino final; a validação de destino é então responsabilidade do
    abridor injetado. A proteção completa vale com o abridor padrão.

"ok" só significa que o endereço respondeu. O conteúdo e a citação são
conferidos por quem pesquisa. No registro de afirmações, cada estado vira um
status do núcleo; a correspondência está em references/credibilidade-e-verificacao.md.

Entrada: arquivo de texto com um endereço por linha (linhas vazias e começadas
por # são ignoradas) ou arquivo JSON com a lista de endereços, ou de objetos
com o campo url. Saída: JSON no console. Código de saída 0 se todos os
endereços responderam (ok ou redirecionado); 1 caso contrário.

Uso:
    python verificar_links.py enderecos.txt [--offline] [--timeout 20]
"""
import argparse
import http.client
import ipaddress
import json
import re
import socket
import ssl
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qsl, urldefrag, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ESTADOS = ("ok", "redirecionado", "indisponivel", "erro_http", "falha_de_certificado",
           "invalida", "nao_verificado")
ACEITOS = ("ok", "redirecionado")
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
# Partes exatas de nome de parâmetro que indicam credencial. A comparação é por
# parte exata, nunca por substring: "keyword" e "signal" são parâmetros comuns
# de busca em órgãos públicos e não indicam credencial ("key" em "keyword" e
# "sig" em "signal" eram falsos positivos da comparação anterior).
PARTES_CREDENCIAL = frozenset({"token", "key", "secret", "senha", "password",
                               "passwd", "pwd", "credencial", "credential",
                               "auth", "apikey"})


def nome_de_credencial(nome):
    """Devolve True se o nome do parâmetro indica credencial.

    Divide camelCase ("apiKey") e separadores ("access_token", "access-token")
    e casa cada parte exatamente com PARTES_CREDENCIAL.
    """
    com_fronteiras = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", nome or "")
    partes = re.split(r"[^A-Za-z0-9]+", com_fronteiras.lower())
    return any(parte in PARTES_CREDENCIAL for parte in partes if parte)


def autenticacao(cabecalhos):
    """Resume o cabeçalho WWW-Authenticate sem expor segredo.

    Devolve só o esquema e, quando houver, o realm, truncado. O corpo da
    resposta nunca é lido para diagnosticar 401/403: só o código HTTP e este
    cabeçalho são registrados.
    """
    if not cabecalhos:
        return ""
    try:
        valor = cabecalhos.get("WWW-Authenticate", "")
    except (AttributeError, TypeError):
        return ""
    if not isinstance(valor, str) or not valor.strip():
        return ""
    esquema = re.match(r"\s*([A-Za-z][\w-]*)", valor)
    if not esquema:
        return ""
    resumo = esquema.group(1)
    realm = re.search(r"""realm="([^"]{0,80})\"""", valor)
    if realm:
        resumo += f' realm="{realm.group(1)}"'
    return resumo[:120]


def problema_de_forma(url):
    """Devolve None se o endereço está na forma exigida; senão, o motivo."""
    try:
        partes = urlsplit(url)
        if partes.scheme != "https" or not partes.hostname:
            return "somente_https_com_dominio"
        if partes.port == 0 or re.search(r"[\s\x00-\x1f\x7f\\]", url):
            return "endereco_malformado"
    except ValueError:
        return "endereco_malformado"
    if partes.username is not None:
        return "credencial_na_autoridade"
    if any(nome_de_credencial(nome) for nome, _ in parse_qsl(partes.query, keep_blank_values=True)):
        return "parametro_de_credencial"
    return None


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


def destino_bloqueado(url):
    """Devolve o motivo quando o destino literal é privado ou de metadados;
    None quando o literal não é bloqueado. Não resolve DNS: o nome é
    verificado por destino_privado_por_dns quando há rede de verdade."""
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return None
    if host in HOSTS_METADADOS:
        return "destino_metadados_bloqueado"
    if _ip_bloqueado(host):
        return "destino_privado_bloqueado"
    return None


def destino_privado_por_dns(url):
    """Resolve o host e devolve o motivo quando algum IP é privado, ou
    "dns_nao_resolvido" quando nada resolve. None quando todos os IPs
    resolvidos são públicos. Sem rede, nada é autorizado por aqui."""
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


class RedirecionamentoHTTPS(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if problema_de_forma(newurl):
            raise ValueError("destino_de_redirecionamento_invalido")
        if destino_bloqueado(newurl) or destino_privado_por_dns(newurl):
            raise ValueError("destino_de_redirecionamento_invalido")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def verificar(url, abridor, timeout, tentativas=2, esperar=time.sleep, validar_rede=False):
    """Abre o endereço e devolve o resultado dele. Erro 4xx não é repetido.
    Destino literal privado ou de metadados é recusado antes de qualquer
    pedido. Com validar_rede=True, o host também é resolvido antes do
    pedido: IP privado bloqueia, e host sem resolução é registrado como
    indisponivel sem que o pedido seja feito. Com abridor injetado, a
    checagem de DNS não roda: a validação de destino é responsabilidade
    do abridor."""
    motivo = problema_de_forma(url)
    if motivo:
        return {"url": None, "estado": "invalida", "mensagem": motivo, "tentativas": 0}
    motivo = destino_bloqueado(url)
    if motivo:
        return {"url": None, "estado": "invalida", "mensagem": motivo, "tentativas": 0}
    if validar_rede:
        motivo = destino_privado_por_dns(url)
        if motivo == "destino_privado_bloqueado":
            return {"url": None, "estado": "invalida", "mensagem": motivo, "tentativas": 0}
        if motivo == "dns_nao_resolvido":
            return {"url": url, "estado": "indisponivel", "mensagem": motivo, "tentativas": 0}
    pedido = Request(url, headers={"User-Agent": "govbr-skills/1.0"})
    for tentativa in range(1, tentativas + 1):
        try:
            with abridor(pedido, timeout=timeout) as resposta:
                final = getattr(resposta, "url", None) or url
                resultado = {"url": url, "http_status": resposta.status, "tentativas": tentativa}
                if urldefrag(final)[0] != urldefrag(url)[0]:
                    resultado.update(estado="redirecionado", para=final)
                else:
                    resultado["estado"] = "ok"
                return resultado
        except HTTPError as erro:
            if not 500 <= erro.code < 600 or tentativa == tentativas:
                # O corpo da resposta de erro nunca é lido: registra-se só o
                # código e, em 401/403, o esquema de autenticação anunciado.
                resultado = {"url": url, "estado": "erro_http", "http_status": erro.code,
                             "tentativas": tentativa}
                if erro.code in (401, 403):
                    resumo = autenticacao(getattr(erro, "headers", None))
                    if resumo:
                        resultado["www_authenticate"] = resumo
                return resultado
        except ValueError:
            return {"url": url, "estado": "invalida", "mensagem": "destino_de_redirecionamento_invalido",
                    "tentativas": tentativa}
        # URLError é OSError; a falha de certificado vem dentro do motivo.
        except (OSError, http.client.HTTPException) as erro:
            motivo = getattr(erro, "reason", erro)
            if isinstance(motivo, ssl.SSLError) or isinstance(erro, ssl.SSLError):
                return {"url": url, "estado": "falha_de_certificado", "mensagem": str(motivo)[:200],
                        "tentativas": tentativa}
            if tentativa == tentativas:
                return {"url": url, "estado": "indisponivel", "mensagem": str(motivo)[:200],
                        "tentativas": tentativa}
        esperar(1)


def verificar_lista(urls, *, offline=False, abridor=None, timeout=20, pausa=0.2, esperar=time.sleep,
                    validar_rede=False):
    """Confere cada endereço uma vez. No modo offline, só a forma. Com o
    abridor padrão (abridor não informado), a resolução DNS do destino é
    validada antes de cada pedido; com abridor injetado, validar_rede
    precisa ser True para ativar a checagem de DNS."""
    resultados = []
    if not offline and abridor is None:
        abridor = build_opener(RedirecionamentoHTTPS()).open
        validar_rede = True
    for url in dict.fromkeys(urls):
        if offline:
            motivo = problema_de_forma(url)
            resultados.append({"url": None, "estado": "invalida", "mensagem": motivo} if motivo
                              else {"url": url, "estado": "nao_verificado"})
            continue
        resultados.append(verificar(url, abridor, timeout, esperar=esperar, validar_rede=validar_rede))
        esperar(pausa)
    return resultados


def ler_enderecos(caminho):
    """Lê um endereço por linha ou uma lista JSON (textos ou objetos com o campo url)."""
    caminho = Path(caminho)
    if caminho.suffix.lower() == ".json":
        itens = json.loads(caminho.read_text(encoding="utf-8-sig"))
        if not isinstance(itens, list):
            raise ValueError("json_deve_ser_uma_lista")
        bruto = [item.get("url") if isinstance(item, dict) else item for item in itens]
    else:
        bruto = caminho.read_text(encoding="utf-8-sig").splitlines()
    urls = [item.strip() for item in bruto if isinstance(item, str)]
    return [url for url in urls if url and not url.startswith("#")]


def principal(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("arquivo", help="texto com um endereço por linha ou JSON com a lista")
    parser.add_argument("--offline", action="store_true", help="só confere a forma dos endereços, sem rede")
    parser.add_argument("--timeout", type=float, default=20, help="segundos por pedido")
    args = parser.parse_args(argv)
    try:
        resultados = verificar_lista(ler_enderecos(args.arquivo), offline=args.offline, timeout=args.timeout)
    except (OSError, ValueError) as erro:
        resultados, mensagem = [], f"{type(erro).__name__}: {erro}"[:200]
    else:
        mensagem = None
    resumo = {estado: sum(1 for r in resultados if r["estado"] == estado) for estado in ESTADOS}
    ok = bool(resultados) and all(r["estado"] in ACEITOS for r in resultados)
    saida = {"ok": ok, "total": len(resultados), "resumo": resumo, "resultados": resultados}
    if mensagem:
        saida["mensagem"] = mensagem
    print(json.dumps(saida, ensure_ascii=False, indent=2))
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    principal()
