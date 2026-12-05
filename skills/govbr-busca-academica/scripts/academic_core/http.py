"""Bounded HTTPS transport, raw responses, cache and redactable audit trail.

Protecao de destino: so URLs http/https, sem credencial, com host publico.
Endereco literal privado, loopback, link-local ou de metadados de
infraestrutura e recusado; IPv4 mapeado em IPv6 (::ffff:a.b.c.d) vale o
IPv4 correspondente. Com o abridor padrao, o host tambem e resolvido por
DNS antes de cada pedido e o redirecionamento e validado antes de ser
seguido; com abridor injetado, a validacao de destino e responsabilidade
do abridor. O corpo da resposta de erro nunca e lido nem guardado para
diagnostico: bastam o codigo HTTP e o cabecalho WWW-Authenticate, quando
houver.

O que este transporte NAO garante sozinho, e precisa de controles fora dele:
  - isolamento e permissoes do sistema operacional: o transporte nao isola
    o pedido nem define dono, modo de acesso ou quarentena dos arquivos
    gravados em raw/; isso e configuracao do ambiente onde ele roda;
  - controles de rede externos: o bloqueio de destino privado vale para
    este processo; nao substitui firewall, proxy ou politica de egresso
    da rede, nem impede que outro programa acesse os mesmos destinos;
  - resolucao DNS entre a checagem e a conexao (TOCTOU): um nome pode
    resolver para um endereco publico na checagem e para um privado na
    conexao; so um controle de egresso na rede fecha essa brecha.
"""
from __future__ import annotations
import hashlib
import ipaddress
import json
import os
import socket
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

HOSTS_METADADOS = ("metadata.google.internal", "metadata.google.internal.")

def now():
    return datetime.now(timezone.utc).isoformat()

def atomic_json(path, obj):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, p)

def redacted_url(url):
    p = urlsplit(url)
    pairs = [(k, "REDACTED" if any(s in k.lower() for s in ("key", "token", "secret", "signature", "password")) else v) for k, v in parse_qsl(p.query, keep_blank_values=True)]
    return urlunsplit((p.scheme, p.netloc, p.path, urlencode(pairs), ""))

def allowed_url(url):
    try:
        p = urlsplit(url)
        if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
            return False
        host = p.hostname.lower()
        if host in ("localhost", "localhost.localdomain") or host.endswith(".local"):
            return False
        if host in HOSTS_METADADOS:
            return False
        try:
            ip = ipaddress.ip_address(host)
            # IPv4 mapeado em IPv6 (::ffff:a.b.c.d) vale o IPv4
            # correspondente; sem a normalizacao, o bloqueio dependia da
            # versao do Python.
            if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
                ip = ip.ipv4_mapped
            return ip.is_global
        except ValueError:
            return True
    except ValueError:
        return False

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

def _destino_privado_por_dns(url):
    """Resolve o host e devolve o motivo quando algum IP não é global, ou
    "dns_nao_resolvido" quando nada resolve. None quando todos os IPs
    resolvidos são globais."""
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return None
    if not host:
        return None
    ips = _resolver_ips(host)
    if not ips:
        return "dns_nao_resolvido"
    for texto in ips:
        try:
            ip = ipaddress.ip_address(texto)
        except ValueError:
            continue
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
            ip = ip.ipv4_mapped
        if not ip.is_global:
            return "destino_privado_bloqueado"
    return None

class _RedirecionamentoSeguro(HTTPRedirectHandler):
    """Não segue redirecionamento para URL não permitida nem para destino
    que resolve para IP não global ou sem resolução: o pedido ao alvo
    nunca é feito por este abridor."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed_url(newurl) or _destino_privado_por_dns(newurl):
            raise ValueError("nonpublic_redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

@dataclass
class Response:
    status: int
    body: bytes
    content_type: str = ""
    headers: dict | None = None
    url: str = ""
    raw_path: str = ""
    raw_ref: str = ""
    error: str = ""
    cached: bool = False
    def text(self):
        return self.body.decode("utf-8-sig", errors="replace")
    def json(self):
        return json.loads(self.text())

def blocked(body):
    text = body[:100000].decode("utf-8", errors="ignore").lower()
    return any(s in text for s in ("verify you are human", "verificando seu navegador", "validamos sua conexão", "cf-chl-", "just a moment...", "checking your browser", "captcha-container", "access denied"))

class Client:
    def __init__(self, root, timeout=20, retries=2, opener=None, sleeper=None):
        self.root = Path(root)
        self.timeout, self.retries = timeout, retries
        # Com o abridor padrão, o destino é validado por DNS antes de cada
        # pedido e o redirecionamento é validado antes de ser seguido. Com
        # abridor injetado, a validação de destino é responsabilidade do
        # abridor.
        self._validar_rede = opener is None
        self.opener = opener or build_opener(_RedirecionamentoSeguro()).open
        self.sleep = sleeper or time.sleep
        self.events = []

    def invalidate(self, response):
        if response.raw_path:
            Path(response.raw_path).with_suffix(".json").unlink(missing_ok=True)

    def get(self, base, params=None, headers=None, cache=True, max_bytes=12_000_000):
        url = base + (("&" if "?" in base else "?") + urlencode(params, doseq=True) if params else "")
        if not allowed_url(url):
            return Response(0, b"", url=redacted_url(url), error="unsupported_or_nonpublic_url")
        safe = redacted_url(url)
        # Tokens also identify pagination. Redact logs, but never collapse distinct
        # requests into the same cache key. Header values remain only in this hash.
        signature = json.dumps({"url": url, "headers": headers or {}}, sort_keys=True)
        ident = hashlib.sha256(signature.encode()).hexdigest()
        raw = self.root / "raw" / (ident + ".bin")
        meta = raw.with_suffix(".json")
        if cache and raw.exists() and meta.exists():
            m = json.loads(meta.read_text(encoding="utf-8"))
            response = Response(m["status"], raw.read_bytes(), m["content_type"], url=safe, raw_path=str(raw), raw_ref="raw/" + raw.name, cached=True)
            self.events.append({"url": safe, "at": now(), "status": response.status, "cached": True, "raw_path": "raw/" + raw.name})
            return response
        response = Response(0, b"", url=safe, error="not_attempted")
        if self._validar_rede:
            motivo = _destino_privado_por_dns(url)
            if motivo == "destino_privado_bloqueado":
                return Response(0, b"", url=safe, error="nonpublic_destination")
            if motivo == "dns_nao_resolvido":
                return Response(0, b"", url=safe, error="dns_nao_resolvido")
        for attempt in range(self.retries + 1):
            try:
                request = Request(url, headers={"User-Agent": "BuscaAcademica/1.0 (academic metadata research)", "Accept": "application/json, application/xml, text/html;q=0.8", **(headers or {})})
                with self.opener(request, timeout=self.timeout) as handle:
                    final_url = handle.geturl() if hasattr(handle, "geturl") else url
                    if not allowed_url(final_url):
                        response = Response(0, b"", url=safe, error="nonpublic_redirect")
                        break
                    body = handle.read(max_bytes + 1)
                    if len(body) > max_bytes:
                        response = Response(0, b"", url=safe, error="response_too_large")
                        break
                    response = Response(handle.status, body, handle.headers.get("Content-Type", ""), dict(handle.headers), safe)
            except HTTPError as exc:
                # O corpo da resposta de erro nunca é lido nem guardado: para
                # diagnosticar 401/403 bastam o código e o cabeçalho
                # WWW-Authenticate, quando houver. Ler o corpo poderia
                # persistir trechos de página de erro com dados sensíveis.
                headers = dict(exc.headers) if exc.headers else {}
                response = Response(exc.code, b"", headers.get("Content-Type", ""), headers, safe, error="http_error")
            except (URLError, TimeoutError, OSError) as exc:
                response = Response(0, b"", url=safe, error=type(exc).__name__)
            except ValueError:
                # Redirecionamento para destino não público, recusado pelo
                # abridor padrão antes do pedido ao alvo.
                response = Response(0, b"", url=safe, error="nonpublic_redirect")
            self.events.append({"url": safe, "at": now(), "status": response.status, "attempt": attempt + 1, "error": response.error})
            if response.error in ("nonpublic_redirect", "nonpublic_destination", "dns_nao_resolvido"):
                break
            if response.status not in (429, 500, 502, 503, 504, 0) or attempt == self.retries:
                break
            value = (response.headers or {}).get("Retry-After", "")
            try:
                delay = float(value)
            except (ValueError, TypeError):
                try:
                    delay = (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds()
                except (ValueError, TypeError, OverflowError):
                    delay = 2 ** attempt
            self.sleep(min(max(delay, 0), 30))
        # Só respostas de sucesso têm o corpo preservado em raw/. Respostas de
        # erro não geram arquivo bruto: o diagnóstico usa código, erro e
        # cabeçalhos, sem guardar trechos de página de erro.
        if 200 <= response.status < 300:
            raw.parent.mkdir(parents=True, exist_ok=True)
            raw.write_bytes(response.body)
            response.raw_path = str(raw)
            response.raw_ref = "raw/" + raw.name
            atomic_json(raw.with_suffix(".response.json"), {"url": safe, "status": response.status, "content_type": response.content_type, "error": response.error, "at": now()})
            # Reuse only successful non-challenge responses.
            if not blocked(response.body) and cache:
                atomic_json(meta, {"status": response.status, "content_type": response.content_type, "at": now()})
        return response
