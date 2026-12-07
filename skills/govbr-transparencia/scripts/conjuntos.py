"""Lista os conjuntos de download do Portal da Transparência e descobre o período publicado.

O registro dos conjuntos está em references/conjuntos.csv (caminho, periodicidade,
último período encontrado e data da verificação). O repositório de downloads responde
HTTP 403 com AccessDenied para arquivo que não existe, inclusive período ainda não
publicado; por isso "descobrir" testa os períodos do mais recente para o mais antigo,
com pedido de 1 byte, e para no primeiro que existe.

Uso:
    python conjuntos.py listar [TERMO]
    python conjuntos.py url CONJUNTO PERIODO [--extracao AAAAMMDD]
    python conjuntos.py descobrir CONJUNTO --pasta PROJETO [--ate PERIODO] [--tentativas 12]

"descobrir" sonda com 1 byte numa pasta temporária, apagada no fim, e grava o resultado em
PROJETO/descoberta/<data e hora UTC>-<conjunto>.json (documentação, não dado).
"""
import argparse
import json
import tempfile
import sys
from datetime import date, timedelta
from pathlib import Path

import contrato_saida
import transparencia_comum as tc

ESPERAR = None  # os testes podem trocar; sem pausa entre sondas de 1 byte no repositório


def listar(termo=None):
    conjuntos = tc.ler_conjuntos()
    t = tc.normalizar(termo) if termo else ""
    itens = [{k: v for k, v in c.items()} for c in conjuntos.values()
             if not t or t in tc.normalizar(" ".join(c.values()))]
    return contrato_saida.montar_saida(
        execution_status="concluido", coverage_status="completa" if not t else "desconhecida",
        dados={"conjuntos": itens, "total": len(itens),
               "aviso": "último período e data da verificação envelhecem; use descobrir antes de baixar"})


def _anterior(periodicidade, periodo):
    if periodicidade == "diaria":
        d = date(int(periodo[:4]), int(periodo[4:6]), int(periodo[6:8])) - timedelta(days=1)
        return d.strftime("%Y%m%d")
    if periodicidade == "mensal":
        ano, mes = int(periodo[:4]), int(periodo[4:6]) - 1
        sufixo = periodo[6:]
        if mes == 0:
            ano, mes = ano - 1, 12
        return f"{ano}{mes:02d}{sufixo}"
    if periodicidade == "anual":
        return str(int(periodo) - 1)
    return None


def _inicial(registro, hoje):
    per = registro["periodicidade"]
    if per == "diaria":
        return hoje.strftime("%Y%m%d")
    if per == "mensal":
        formato = registro["formato_periodo"]
        sufixo = formato[6:] if formato.startswith("AAAAMM_") else ""
        return hoje.strftime("%Y%m") + sufixo
    if per == "anual":
        return str(hoje.year)
    return ""


def sondar(url, destino, abridor=None):
    """Pede 1 byte. Devolve 'existe', 'nao_publicado' (403 do repositório) ou o rótulo da falha."""
    meta = tc.baixar_url(url, destino, cabecalhos={"Range": "bytes=0-0"}, tentativas=2, timeout=40,
                         abridor=abridor)
    if meta.get("ok"):
        if tc.parece_desafio(destino):
            tc.marcar_rejeitado(destino)
            return "desafio_anti_robo", meta
        return "existe", meta
    if meta.get("http_status") in (403, 404):
        return "nao_publicado", meta
    if meta.get("http_status") == 405:
        return "desafio_anti_robo", meta
    return "falha_de_acesso", meta


def descobrir(conjunto, pasta, ate=None, tentativas=12, hoje=None, abridor=None):
    conjuntos = tc.ler_conjuntos()
    if conjunto not in conjuntos:
        raise tc.ErroTransparencia("conjunto_desconhecido", conjunto)
    registro = conjuntos[conjunto]
    hoje = hoje or date.today()
    temporaria = tempfile.TemporaryDirectory()
    raw = Path(temporaria.name)
    testados, achado = [], None
    if registro["periodicidade"] == "unica":
        url = tc.url_conjunto(registro, "")
        situacao, _ = sondar(url, raw / "unico.zip", abridor)
        testados.append({"periodo": "", "situacao": situacao})
        achado = "" if situacao == "existe" else None
    elif "{extracao}" in registro["caminho"]:
        ano = tc.validar_periodo(registro, ate or str(hoje.year))
        dia = hoje
        for _ in range(max(tentativas, 1) * 5):
            extracao = dia.strftime("%Y%m%d")
            situacao, _ = sondar(tc.url_conjunto(registro, ano, extracao), raw / f"{ano}_{extracao}.zip", abridor)
            testados.append({"periodo": ano, "extracao": extracao, "situacao": situacao})
            if situacao == "existe":
                achado = {"periodo": ano, "extracao": extracao}
                break
            if situacao != "nao_publicado":
                break
            dia -= timedelta(days=1)
    else:
        periodo = tc.validar_periodo(registro, ate) if ate else _inicial(registro, hoje)
        for _ in range(max(tentativas, 1)):
            situacao, _ = sondar(tc.url_conjunto(registro, periodo), raw / f"{tc.nome_seguro(periodo)}.zip", abridor)
            testados.append({"periodo": periodo, "situacao": situacao})
            if situacao == "existe":
                achado = periodo
                break
            if situacao != "nao_publicado":
                break
            periodo = _anterior(registro["periodicidade"], periodo)
    temporaria.cleanup()
    falhas = [t["situacao"] for t in testados if t["situacao"] not in ("existe", "nao_publicado")]
    pendencias = sorted(set(falhas)) or ([] if achado is not None else ["periodo_publicado_nao_encontrado"])
    proxima = ""
    if "desafio_anti_robo" in falhas:
        proxima = "Verificação humana no caminho: não contorne. Peça o arquivo ao servidor (download manual)."
    elif achado is None:
        proxima = (f"Nenhum período publicado nos {len(testados)} testados. Amplie --tentativas ou informe --ate; "
                   "403 do repositório quer dizer arquivo inexistente, não bloqueio.")
    registro_descoberta = Path(pasta) / "descoberta" / f"{tc.nome_seguro(tc.agora_utc())}-{tc.nome_seguro(conjunto)}.json"
    registro_descoberta.parent.mkdir(parents=True, exist_ok=True)
    registro_descoberta.write_text(json.dumps({"conjunto": conjunto, "data": hoje.isoformat(),
                                               "mais_recente_publicado": achado, "testados": testados},
                                              ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return contrato_saida.montar_saida(
        execution_status="concluido_com_pendencias" if pendencias else "concluido",
        validation_status="valido", verification_status="verificado" if achado is not None else "nao_encontrado",
        coverage_status="completa" if achado is not None and not falhas else "desconhecida",
        blocking_issues=pendencias, next_action=proxima,
        dados={"conjunto": conjunto, "mais_recente_publicado": achado, "testados": testados,
               "registro": {k: registro[k] for k in ("ultimo_periodo_encontrado", "data_verificacao", "nota")}})


def principal(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="comando", required=True)
    p = sub.add_parser("listar")
    p.add_argument("termo", nargs="?")
    p = sub.add_parser("url")
    p.add_argument("conjunto")
    p.add_argument("periodo", nargs="?", default="")
    p.add_argument("--extracao")
    p = sub.add_parser("descobrir")
    p.add_argument("conjunto")
    p.add_argument("--pasta", required=True)
    p.add_argument("--ate", help="período mais recente a testar")
    p.add_argument("--tentativas", type=int, default=12)
    parser.add_argument("--modo", choices=contrato_saida.MODOS, default="diagnostico")
    args = parser.parse_args(argv)
    try:
        if args.comando == "listar":
            resultado = listar(args.termo)
        elif args.comando == "url":
            conjuntos = tc.ler_conjuntos()
            if args.conjunto not in conjuntos:
                raise tc.ErroTransparencia("conjunto_desconhecido", args.conjunto)
            url = tc.url_conjunto(conjuntos[args.conjunto], args.periodo, args.extracao)
            resultado = contrato_saida.montar_saida(
                execution_status="concluido", dados={"url": url,
                                                     "aviso": "endereço montado, não testado: use descobrir"})
        else:
            resultado = descobrir(args.conjunto, args.pasta, args.ate, args.tentativas)
    except tc.ErroTransparencia as erro:
        resultado = contrato_saida.montar_saida(
            execution_status="falhou", validation_status="invalido", verification_status="nao_verificado",
            blocking_issues=[erro.rotulo], next_action="Confira o nome do conjunto (listar) e o formato do período.",
            dados={"detalhe": erro.detalhe})
    return contrato_saida.imprimir(resultado, modo=args.modo)


if __name__ == "__main__":
    sys.exit(principal())
