"""Confere a forma de um registro de afirmações em JSON.

O registro é uma lista de afirmações. Cada uma precisa de: afirmacao, fonte,
url, citacao, localizacao, data_acesso, status, tipo e central. A url pode
ficar vazia quando a origem é um arquivo local: nesse caso, informe
origem "arquivo_local" e manifesto_hash com o SHA-256 do arquivo registrado
no manifesto (64 caracteres hexadecimais). O script confere a forma e a
coerência entre os campos:
  - status no vocabulário do núcleo: verificado, indicio, nao_verificado,
    indisponivel, bloqueado ou exige_credencial;
  - tipo: fato, estimativa, interpretacao ou recomendacao;
  - url em HTTPS e sem parâmetro de consulta que pareça credencial;
  - data_acesso no formato ISO (AAAA-MM-DD) e sem data futura;
  - afirmação com status "verificado" tem citacao e localizacao preenchidos;
  - afirmação central (central: true) tem status "verificado".

Para status que não seja "verificado", citacao e localizacao podem ficar vazios.

O script não abre a fonte nem confere se a citação está no documento. Essa
conferência é de quem pesquisa. O script também não detecta contradição entre
afirmações: quem pesquisa registra as duas e explica a diferença.

Entrada: arquivo JSON com a lista, ou um objeto com a lista no campo
"afirmacoes". Saída: JSON no console, com o resumo por status, a contagem de
afirmações centrais e a lista de problemas (índice da afirmação e códigos no
formato campo:problema). Código de saída 0 se não houver problema e houver ao
menos uma afirmação; 1 caso contrário, em particular se alguma afirmação
central não estiver verificada.

Uso:
    python registro_afirmacoes.py registro.json
"""
import argparse
import json
import re
from datetime import date, timedelta
from pathlib import Path

from verificar_links import problema_de_forma

STATUS = ("verificado", "indicio", "nao_verificado", "indisponivel", "bloqueado", "exige_credencial")
TIPOS = ("fato", "estimativa", "interpretacao", "recomendacao")
ORIGENS = ("url", "arquivo_local", "anexo")
CAMPOS = ("afirmacao", "fonte", "url", "citacao", "localizacao", "data_acesso", "status", "tipo",
          "origem", "manifesto_hash")
SEMPRE_PREENCHIDOS = ("afirmacao", "fonte", "data_acesso", "status", "tipo")
PADRAO_DATA = re.compile(r"\d{4}-\d{2}-\d{2}")
PADRAO_HASH = re.compile(r"[0-9a-f]{64}")
TOLERANCIA_DE_DIA = 1  # a data do agente e a da máquina podem diferir em um dia


def _texto(afirmacao, campo):
    valor = afirmacao.get(campo) if isinstance(afirmacao, dict) else None
    return valor.strip() if isinstance(valor, str) else ""


def conferir_afirmacao(afirmacao, hoje):
    """Devolve os problemas de uma afirmação, como códigos campo:problema."""
    if not isinstance(afirmacao, dict):
        return ["afirmacao:fora_do_formato"]
    campos = {campo: _texto(afirmacao, campo) for campo in CAMPOS}
    problemas = [f"{campo}:vazio" for campo in SEMPRE_PREENCHIDOS if not campos[campo]]
    if campos["status"] and campos["status"] not in STATUS:
        problemas.append("status:fora_do_vocabulario")
    if campos["tipo"] and campos["tipo"] not in TIPOS:
        problemas.append("tipo:fora_do_vocabulario")
    origem = campos["origem"]
    if origem and origem not in ORIGENS:
        problemas.append("origem:fora_do_vocabulario")
    hash_valido = bool(campos["manifesto_hash"]) and bool(PADRAO_HASH.fullmatch(campos["manifesto_hash"].lower()))
    if campos["manifesto_hash"] and not hash_valido:
        problemas.append("manifesto_hash:fora_do_formato")
    if origem == "arquivo_local":
        # Fonte local sem URL pública: a localização é o hash no manifesto.
        if not campos["manifesto_hash"]:
            problemas.append("manifesto_hash:vazio_em_arquivo_local")
    elif not campos["url"]:
        problemas.append("url:vazio")
    if campos["url"]:
        motivo = problema_de_forma(campos["url"])
        if motivo:
            codigo = {"somente_https_com_dominio": "nao_e_https",
                      "parametro_de_credencial": "com_parametro_de_credencial"}
            problemas.append(f"url:{codigo.get(motivo, motivo)}")
    if campos["data_acesso"]:
        try:
            data = date.fromisoformat(campos["data_acesso"]) if PADRAO_DATA.fullmatch(campos["data_acesso"]) else None
        except ValueError:
            data = None
        if data is None:
            problemas.append("data_acesso:fora_do_formato_iso")
        elif data > hoje + timedelta(days=TOLERANCIA_DE_DIA):
            problemas.append("data_acesso:no_futuro")
    central = afirmacao.get("central")
    if not isinstance(central, bool):
        problemas.append("central:nao_e_booleano")
    elif central and campos["status"] != "verificado":
        problemas.append("central:nao_verificada")
    if campos["status"] == "verificado":
        problemas += [f"{campo}:vazio_em_verificado" for campo in ("citacao", "localizacao") if not campos[campo]]
    return problemas


def validar_registro(afirmacoes, hoje=None):
    """Confere a lista. Devolve ok, total, resumo por status, contagem de
    centrais e a lista de problemas."""
    hoje = hoje or date.today()
    problemas = []
    for indice, afirmacao in enumerate(afirmacoes):
        achados = conferir_afirmacao(afirmacao, hoje)
        if achados:
            problemas.append({"indice": indice, "afirmacao": _texto(afirmacao, "afirmacao")[:80], "problemas": achados})
    status = [_texto(a, "status") for a in afirmacoes]
    centrais = [_texto(a, "status") == "verificado" for a in afirmacoes
                if isinstance(a, dict) and a.get("central") is True]
    return {
        "ok": bool(afirmacoes) and not problemas,
        "total": len(afirmacoes),
        "resumo": {s: status.count(s) for s in STATUS},
        "centrais": {"total": len(centrais), "verificadas": sum(centrais)},
        "problemas": problemas,
    }


def ler_registro(caminho):
    """Lê a lista no arquivo JSON, seja ele a lista ou um objeto com o campo afirmacoes."""
    dados = json.loads(Path(caminho).read_text(encoding="utf-8-sig"))
    if isinstance(dados, dict) and isinstance(dados.get("afirmacoes"), list):
        return dados["afirmacoes"]
    if isinstance(dados, list):
        return dados
    raise ValueError("registro_deve_ser_lista_ou_objeto_com_afirmacoes")


def principal(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("registro", help="arquivo JSON com a lista de afirmações")
    args = parser.parse_args(argv)
    try:
        resultado = validar_registro(ler_registro(args.registro))
    except (OSError, ValueError) as erro:
        resultado = {"ok": False, "mensagem": f"{type(erro).__name__}: {erro}"[:200]}
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(0 if resultado["ok"] else 1)


if __name__ == "__main__":
    principal()
