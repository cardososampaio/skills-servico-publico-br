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
endereços pela ferramenta de busca do agente.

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
import json
import re
import ssl
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qsl, urldefrag, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ESTADOS = ("ok", "redirecionado", "indisponivel", "erro_http", "falha_de_certificado",
           "invalida", "nao_verificado")
ACEITOS = ("ok", "redirecionado")
PADRAO_SEGREDO = re.compile(r"token|key|sig|secret|senha|password|credencial", re.I)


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
    if any(PADRAO_SEGREDO.search(nome) for nome, _ in parse_qsl(partes.query, keep_blank_values=True)):
        return "parametro_de_credencial"
    return None


class RedirecionamentoHTTPS(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if problema_de_forma(newurl):
            raise ValueError("destino_de_redirecionamento_invalido")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def verificar(url, abridor, timeout, tentativas=2, esperar=time.sleep):
    """Abre o endereço e devolve o resultado dele. Erro 4xx não é repetido."""
    motivo = problema_de_forma(url)
    if motivo:
        return {"url": None, "estado": "invalida", "mensagem": motivo, "tentativas": 0}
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
                return {"url": url, "estado": "erro_http", "http_status": erro.code, "tentativas": tentativa}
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


def verificar_lista(urls, *, offline=False, abridor=None, timeout=20, pausa=0.2, esperar=time.sleep):
    """Confere cada endereço uma vez. No modo offline, só a forma."""
    resultados = []
    if not offline and abridor is None:
        abridor = build_opener(RedirecionamentoHTTPS()).open
    for url in dict.fromkeys(urls):
        if offline:
            motivo = problema_de_forma(url)
            resultados.append({"url": None, "estado": "invalida", "mensagem": motivo} if motivo
                              else {"url": url, "estado": "nao_verificado"})
            continue
        resultados.append(verificar(url, abridor, timeout, esperar=esperar))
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
