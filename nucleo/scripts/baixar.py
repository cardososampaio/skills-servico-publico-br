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
    arquivo de metadados; parâmetros de consulta com segredos são ocultados.

Os metadados vão para <destino>.meta.json. Este script não consulta APIs
que exijam credencial: cabeçalho de autenticação não deve passar pelo agente.
Código de saída 0 somente para os resultados "ok" e "vazio".
"""
import argparse
import hashlib
import http.client
import json
import random
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen

SEGREDOS = re.compile(r"token|key|sig|secret|senha|password|credencial", re.I)
TAMANHO_BLOCO = 1024 * 1024
NAO_REPETIR = (400, 401, 403, 404, 422)
RESULTADOS_OK = ("ok", "vazio")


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
           agente="govbr-skills/1.0"):
    """Baixa a URL para destino e devolve o dicionário de metadados."""
    if urlsplit(url).scheme != "https":
        raise ValueError("Somente HTTPS")
    if tentativas < 1 or max_bytes < 1:
        raise ValueError("tentativas_ou_limite_invalidos")
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(destino.name + ".parte")
    meta = {
        "url": url_sem_consulta(url),
        "consulta_redigida": redigir_consulta(url),
        "recuperado_em": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    }

    def encerrar(resultado, **campos):
        meta.update(resultado=resultado, **campos)

    for tentativa in range(1, tentativas + 1):
        meta["tentativas"] = tentativa
        try:
            pedido = Request(url, headers={"User-Agent": agente, **(cabecalhes or {})})
            with abridor(pedido, timeout=timeout) as resposta:
                status = resposta.status
                tipo = (resposta.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                meta.update(http_status=status, content_type=tipo)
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
    destino.with_name(destino.name + ".meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return meta


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("url")
    parser.add_argument("destino")
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--max-bytes", type=int, default=200_000_000)
    parser.add_argument("--tentativas", type=int, default=3)
    parser.add_argument("--tipo-esperado", help="por exemplo: application/json")
    args = parser.parse_args()
    try:
        meta = baixar(args.url, args.destino, timeout=args.timeout, max_bytes=args.max_bytes,
                      tentativas=args.tentativas, tipo_esperado=args.tipo_esperado)
    except ValueError as erro:
        meta = {"ok": False, "resultado": "falha", "mensagem": str(erro)}
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    raise SystemExit(0 if meta.get("ok") else 1)


if __name__ == "__main__":
    principal()
