"""Baixa um arquivo de fonte pública preservando os bytes originais.

Regras que o script aplica, para que a coleta seja defensiva e auditável:
  - somente HTTPS; nunca desative a validação de certificado para "fazer funcionar";
  - limite de tempo, de bytes e de tentativas: coleta sem limite não é reprodutível;
  - 429 e erros 5xx permitem novas tentativas com espera crescente; 400, 401, 403,
    404 e 422 não: indicam contrato, autorização ou endereço errado e exigem revisão;
  - 204 é registrado como resposta vazia, não como erro nem como zero;
  - corpo com tipo diferente do esperado (por exemplo, HTML num pedido de JSON)
    é salvo, mas marcado: HTTP 200 não é sucesso válido;
  - os bytes recebidos são gravados sem alteração, com hash, ao lado de um
    arquivo de metadados; parâmetros de consulta com segredos são ocultados;
  - allowlist de hosts (fail-closed): sem allowlist nao ha download. A
    allowlist vem de --hosts-permitidos ou de fontes-oficiais.csv; quando
    ela esta ausente, vazia ou e invalida, o download e recusado antes de
    qualquer pedido, com erro explicito (allowlist_ausente, allowlist_vazia
    ou allowlist_invalida). Redirecionamento para fora da lista e recusado
    e registrado como bloqueado, sem gravar o corpo;
  - destinos privados, loopback, link-local e endpoints de metadados de
    infraestrutura (169.254.169.254 e equivalentes) são bloqueados, com
    verificação do endereço literal, do redirecionamento e da resolução DNS;
  - o host final efetivo é registrado no .meta.json (host_final).

O que este script NÃO garante sozinho, e precisa de controles fora dele:
  - isolamento: baixar não isola o arquivo; não execute conteúdo baixado
    sem examinar, nem o trate como confiável por ter vindo de HTTPS;
  - permissões de sistema operacional: o script não define dono, modo de
    acesso nem quarentena do arquivo gravado; isso é configuração do
    ambiente onde ele roda;
  - controles de rede externos: allowlist e bloqueio de destino privado
    valem para este processo; não substituem firewall, proxy ou política
    de egresso da rede, nem impedem que outro programa acesse os mesmos
    destinos;
  - com um abridor injetado (abridor=...), o redirecionamento já pode ter
    sido seguido antes da checagem do host final; o bloqueio então descarta
    o corpo, mas o pedido ao destino já ocorreu. O bloqueio preventivo do
    redirecionamento só vale para o abridor padrão.

Mensagens de erro nunca trazem trechos do corpo HTTP: só códigos de
status, rótulos fixos e a URL sem consulta.

Os metadados vão para <destino>.meta.json. Pela linha de comando, este script
não envia credencial. Um script chamador pode passar cabeçalho de autenticação
em cabecalhes, lido de variável de ambiente do usuário: os cabeçalhos do pedido
nunca são gravados no .meta.json nem nas mensagens.
Código de saída 0 somente para os resultados "ok" e "vazio".
"""
import argparse
import csv
import hashlib
import http.client
import ipaddress
import json
import random
import re
import socket
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

import contrato_saida

SEGREDOS = re.compile(r"token|key|sig|secret|senha|password|credencial", re.I)
TAMANHO_BLOCO = 1024 * 1024
NAO_REPETIR = (400, 401, 403, 404, 422)
RESULTADOS_OK = ("ok", "vazio")
# Redes cujo acesso a partir de um coletor indica SSRF: RFC 1918, CGNAT,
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


def _localizar_fontes_oficiais():
    """Devolve o caminho do fontes-oficiais.csv, ou None quando ausente.

    O mesmo arquivo precisa ser encontrado nas duas localizacoes em que
    baixar.py existe: em nucleo/scripts/ o CSV esta em nucleo/; na copia
    sincronizada para a skill, em <skill>/references/. Procura tambem
    nucleo/fontes-oficiais.csv a partir de cada pasta ancestral, para
    copias instaladas fora da arvore da biblioteca. A ordem e fixa: o
    candidato vizinho ao script primeiro, depois o da arvore.
    """
    aqui = Path(__file__).resolve()
    candidatos = [
        aqui.parents[1] / "fontes-oficiais.csv",
        aqui.parents[1] / "references" / "fontes-oficiais.csv",
    ]
    candidatos += [base / "nucleo" / "fontes-oficiais.csv" for base in aqui.parents]
    for candidato in candidatos:
        if candidato.is_file():
            return candidato
    return None


FONTES_OFICIAIS_PADRAO = _localizar_fontes_oficiais()


def redigir_consulta(url):
    """Devolve a consulta da URL com os valores de parâmetros sensíveis ocultos."""
    consulta = urlsplit(url).query
    if not consulta:
        return "nenhuma"
    pares = parse_qsl(consulta, keep_blank_values=True)
    ocultos = [(nome, "[oculto]") if SEGREDOS.search(nome) else (nome, valor) for nome, valor in pares]
    return urlencode(ocultos)


def url_sem_consulta(url):
    partes = urlsplit(url)
    return urlunsplit((partes.scheme, partes.netloc, partes.path, "", ""))


def hosts_de_fontes_oficiais(caminho):
    """Lê os hosts das colunas portal e documentacao de fontes-oficiais.csv."""
    hosts = set()
    with Path(caminho).open(encoding="utf-8-sig", newline="") as f:
        for linha in csv.DictReader(f):
            for coluna in ("portal", "documentacao"):
                valor = (linha.get(coluna) or "").strip()
                if valor:
                    host = urlsplit(valor).hostname
                    if host:
                        hosts.add(host.lower())
    return hosts


def _ip_bloqueado(endereco):
    try:
        ip = ipaddress.ip_address(endereco)
    except ValueError:
        return False
    # IPv4 mapeado em IPv6 (::ffff:a.b.c.d) vale o IPv4 correspondente:
    # sem a normalizacao, ::ffff:127.0.0.1 nao estava em 127.0.0.0/8 e
    # escapava do bloqueio de loopback/privado.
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


def host_permitido(host, hosts_permitidos):
    """Fail-closed: com allowlist ausente ou vazia, nenhum host passa.
    Com allowlist, vale o host exato ou um subdomínio dele."""
    if not hosts_permitidos:
        return False
    host = (host or "").lower().rstrip(".")
    return any(host == permitido or host.endswith("." + permitido)
               for permitido in hosts_permitidos)


def validar_destino(url, hosts_permitidos=None):
    """Valida esquema, allowlist e destino (literal, DNS e metadados).
    Devolve (host, ips). Levanta ValueError com rótulo fixo quando bloqueado.
    Allowlist ausente ou vazia bloqueia tudo, antes de qualquer outra
    checagem: allowlist_ausente quando nao informada, allowlist_vazia
    quando informada sem nenhum host."""
    partes = urlsplit(url)
    host = (partes.hostname or "").lower()
    if partes.scheme != "https":
        raise ValueError("somente_https")
    if not host:
        raise ValueError("host_ausente")
    if host in HOSTS_METADADOS:
        raise ValueError("destino_metadados_bloqueado")
    if hosts_permitidos is None:
        raise ValueError("allowlist_ausente")
    if not hosts_permitidos:
        raise ValueError("allowlist_vazia")
    if not host_permitido(host, hosts_permitidos):
        raise ValueError("host_nao_permitido")
    if _ip_bloqueado(host):
        raise ValueError("destino_privado_bloqueado")
    ips = _resolver_ips(host)
    if any(_ip_bloqueado(ip) for ip in ips):
        raise ValueError("destino_privado_bloqueado")
    return host, ips


class _RedirecionamentoSeguro(HTTPRedirectHandler):
    """Não segue redirecionamento para fora da allowlist nem para destino
    privado: o pedido ao alvo nunca é feito por este abridor."""

    def __init__(self, hosts_permitidos=None):
        super().__init__()
        self.hosts_permitidos = hosts_permitidos

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validar_destino(newurl, self.hosts_permitidos)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def espera_recomendada(cabecalhos, tentativa):
    """Respeita Retry-After quando existe (até 60 s); senão, espera que dobra."""
    if cabecalhos is not None:
        bruto = cabecalhos.get("Retry-After")
        if bruto and bruto.isdigit():
            return min(int(bruto), 60)
    return min(2 ** (tentativa - 1), 30)


def _gravar(resposta, parcial, max_bytes):
    """Grava o corpo no arquivo parcial. Devolve hash, tamanho e se excedeu o limite."""
    h, tamanho = hashlib.sha256(), 0
    excedeu = False
    with parcial.open("wb") as f:
        for bloco in iter(lambda: resposta.read(TAMANHO_BLOCO), b""):
            tamanho += len(bloco)
            if tamanho > max_bytes:
                excedeu = True
                break
            h.update(bloco)
            f.write(bloco)
    return h.hexdigest(), tamanho, excedeu


def baixar(url, destino, *, timeout=30, max_bytes=200_000_000, tentativas=3,
           tipo_esperado=None, cabecalhes=None, abridor=urlopen, esperar=time.sleep,
           agente="govbr-skills/1.0", hosts_permitidos=None, fontes_csv=None):
    """Baixa a URL para destino e devolve o dicionário de metadados.
    Fail-closed: sem allowlist nao ha download. hosts_permitidos precisa
    ser um conjunto nao vazio de hosts aceitos; fontes_csv, um caminho de
    um CSV no formato de fontes-oficiais.csv cujos hosts viram a allowlist
    quando hosts_permitidos nao for informado. Sem nenhum dos dois, levanta
    ValueError("allowlist_ausente"); com allowlist vazia, ValueError
    ("allowlist_vazia"); com CSV ilegivel ou fora do formato, ValueError
    ("allowlist_invalida"). Nao ha como desligar a allowlist."""
    if fontes_csv is not None and hosts_permitidos is None:
        try:
            hosts_permitidos = hosts_de_fontes_oficiais(fontes_csv)
        except (OSError, csv.Error, UnicodeDecodeError) as erro:
            raise ValueError("allowlist_invalida") from erro
    host_solicitado, _ips = validar_destino(url, hosts_permitidos)
    if tentativas < 1 or max_bytes < 1:
        raise ValueError("tentativas_ou_limite_invalidos")
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(destino.name + ".parte")
    meta = {
        "url": url_sem_consulta(url),
        "consulta_redigida": redigir_consulta(url),
        "host_solicitado": host_solicitado,
        "host_final": host_solicitado,
        "recuperado_em": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    }
    if abridor is urlopen:
        abridor = build_opener(_RedirecionamentoSeguro(hosts_permitidos)).open

    def encerrar(resultado, **campos):
        meta.update(resultado=resultado, **campos)

    def _registrar_meta():
        destino.with_name(destino.name + ".meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for tentativa in range(1, tentativas + 1):
        meta["tentativas"] = tentativa
        url_corrente = url
        try:
            pedido = Request(url, headers={"User-Agent": agente, **(cabecalhes or {})})
            with abridor(pedido, timeout=timeout) as resposta:
                final = getattr(resposta, "geturl", lambda: url)() or url
                url_corrente = final
                host_final, ips_finais = validar_destino(final, hosts_permitidos)
                meta["host_final"] = host_final
                if not ips_finais and not _ip_bloqueado(host_final):
                    meta["dns_nao_resolvido"] = True
                status = resposta.status
                tipo = (resposta.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                meta.update(http_status=status, content_type=tipo)
                # Cabeçalhos da resposta que datam a versão publicada (os do pedido nunca são gravados).
                for cabecalho, campo in (("Last-Modified", "last_modified"), ("ETag", "etag")):
                    valor = resposta.headers.get(cabecalho)
                    if valor:
                        meta[campo] = str(valor)[:200]
                if status == 204:
                    encerrar("vazio", bytes=0, sha256=None)
                else:
                    hash_final, tamanho, excedeu = _gravar(resposta, parcial, max_bytes)
                    if excedeu:
                        parcial.unlink(missing_ok=True)
                        encerrar("limite_excedido", bytes=tamanho, sha256=None)
                    else:
                        resultado = "ok"
                        if tipo_esperado and not tipo.startswith(tipo_esperado):
                            resultado = "tipo_inesperado"
                        parcial.replace(destino)
                        encerrar(resultado, bytes=tamanho, sha256=hash_final)
            break
        except ValueError as erro:
            # Bloqueio de destino ou de redirecionamento: sem repetição, sem corpo.
            parcial.unlink(missing_ok=True)
            meta["host_final"] = urlsplit(url_corrente).hostname or meta["host_final"]
            encerrar("bloqueado", bytes=0, sha256=None, mensagem=str(erro))
            break
        except HTTPError as erro:
            parcial.unlink(missing_ok=True)
            meta.update(http_status=erro.code)
            if erro.code in NAO_REPETIR or tentativa == tentativas:
                encerrar("erro_http", bytes=0, sha256=None, mensagem=f"HTTP {erro.code}")
                break
            esperar(espera_recomendada(erro.headers, tentativa) + random.uniform(0, 0.5))
        except (URLError, TimeoutError, OSError, http.client.HTTPException) as erro:
            parcial.unlink(missing_ok=True)
            if tentativa == tentativas:
                encerrar("falha", bytes=0, sha256=None, mensagem=str(erro)[:200])
                break
            esperar(espera_recomendada(None, tentativa) + random.uniform(0, 0.5))
    meta["ok"] = meta.get("resultado") in RESULTADOS_OK
    _registrar_meta()
    return meta


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("url")
    parser.add_argument("destino")
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--max-bytes", type=int, default=200_000_000)
    parser.add_argument("--tentativas", type=int, default=3)
    parser.add_argument("--tipo-esperado", help="por exemplo: application/json")
    parser.add_argument("--hosts-permitidos",
                        help="hosts aceitos, separados por virgula; sem ele, usa --fontes-oficiais")
    parser.add_argument("--fontes-oficiais",
                        help="CSV no formato de fontes-oficiais.csv; padrao: o do nucleo, se existir")
    parser.add_argument("--modo", choices=contrato_saida.MODOS, default="estrito")
    args = parser.parse_args()

    def sair_bloqueado(mensagem, acao):
        resultado = contrato_saida.montar_saida(
            execution_status="bloqueado", validation_status="nao_aplicavel",
            verification_status="nao_aplicavel", coverage_status="inexistente",
            blocking_issues=[mensagem], next_action=acao,
            dados={"ok": False, "resultado": "bloqueado", "mensagem": mensagem,
                   "host_final": urlsplit(args.url).hostname})
        raise SystemExit(contrato_saida.imprimir(resultado, args.modo, exigir_verificacao=False,
                                                 exigir_cobertura=False))

    hosts = None
    try:
        if args.hosts_permitidos:
            hosts = {h.strip().lower() for h in args.hosts_permitidos.split(",") if h.strip()}
        elif args.fontes_oficiais:
            hosts = hosts_de_fontes_oficiais(args.fontes_oficiais)
        elif FONTES_OFICIAIS_PADRAO is not None:
            hosts = hosts_de_fontes_oficiais(FONTES_OFICIAIS_PADRAO)
    except (OSError, csv.Error, UnicodeDecodeError):
        sair_bloqueado("allowlist_invalida",
                       "Informar --hosts-permitidos ou um --fontes-oficiais legivel antes de nova tentativa.")
    if hosts is None:
        sair_bloqueado("allowlist_ausente",
                       "Informar --hosts-permitidos ou --fontes-oficiais antes de nova tentativa.")
    try:
        meta = baixar(args.url, args.destino, timeout=args.timeout, max_bytes=args.max_bytes,
                      tentativas=args.tentativas, tipo_esperado=args.tipo_esperado,
                      hosts_permitidos=hosts)
        resultado = contrato_saida.montar_saida(
            execution_status="concluido",
            validation_status="valido" if meta.get("ok") else "invalido",
            verification_status="nao_aplicavel", coverage_status="desconhecida",
            blocking_issues=[] if meta.get("ok") else [meta.get("resultado", "falha")],
            next_action="" if meta.get("ok") else "Revisar o endereco ou a fonte antes de nova tentativa.",
            dados=meta)
    except ValueError as erro:
        resultado = contrato_saida.montar_saida(
            execution_status="bloqueado", validation_status="nao_aplicavel",
            verification_status="nao_aplicavel", coverage_status="inexistente",
            blocking_issues=[str(erro)], next_action="Revisar o endereco ou a allowlist antes de nova tentativa.",
            dados={"ok": False, "resultado": "bloqueado", "mensagem": str(erro),
                   "host_final": urlsplit(args.url).hostname})
    raise SystemExit(contrato_saida.imprimir(resultado, args.modo, exigir_verificacao=False,
                                             exigir_cobertura=False))


if __name__ == "__main__":
    principal()
