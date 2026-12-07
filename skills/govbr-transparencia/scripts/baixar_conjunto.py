"""Baixa um conjunto do download oficial do Portal da Transparência e confere os CSV.

O arquivo vem do repositório de downloads da CGU, para onde o próprio portal redireciona
(references/downloads.md). Nenhuma página do portal é usada: elas respondem com
verificação humana a pedidos por script, e essa verificação não é contornada.

Passos: monta o endereço pelo registro (references/conjuntos.csv), baixa para
raw/<data e hora UTC>/ com baixar.py, reconhece arquivo inexistente (HTTP 403 com
AccessDenied), página de verificação humana e resposta que não é ZIP, confere cada CSV
com conferir_csv.py, extrai os CSV para extraidos/<data e hora UTC>/ (salvo
--sem-extrair ou CSV acima de --max-extrair-mb) e grava o manifesto.

Com --arquivo, confere um ZIP ou CSV baixado à mão pelo servidor: o arquivo é copiado
para raw/<data e hora UTC>/fornecidos/ e registrado como anexo.

Uso:
    python baixar_conjunto.py --conjunto ceis --periodo 20261207 --pasta PROJETO
    python baixar_conjunto.py --conjunto viagens --periodo 2026 --extracao 20261204 --pasta PROJETO
    python baixar_conjunto.py --conjunto cpgf --periodo 202610 --arquivo ~/Downloads/202610_CPGF.zip --pasta PROJETO
"""
import argparse
import re
import shutil
import sys
import zipfile
from datetime import date
from pathlib import Path

import conferir_csv
import contrato_saida
import transparencia_comum as tc

MB = 1_000_000


# Conjuntos com o mesmo nome de arquivo: o CSV de dentro do ZIP é que os distingue (observado em 7/12/2026).
MEMBRO_ESPERADO = {
    "despesas-execucao": re.compile(r"^\d{6}_Despesas\.csv$", re.I),
    "despesas-favorecidos": re.compile(r"RecebimentosRecursosPorFavorecido", re.I),
}
# Cadastros publicados como retrato do dia: o arquivo de hoje é completo para a data.
RETRATOS = {"ceis", "cnep", "cepim", "ceaf", "acordos-leniencia", "pep"}


def nome_esperado(registro, periodo, extracao=None):
    """Expressão do nome do arquivo do conjunto no período (sem a pasta)."""
    base = registro["caminho"].rsplit("/", 1)[-1]
    padrao = re.escape(base).replace(re.escape("{periodo}"), re.escape(periodo or ""))
    padrao = padrao.replace(re.escape("{extracao}"), re.escape(extracao) if extracao else r"\d{8}")
    return re.compile("^" + padrao + "$", re.I)


def corresponde(registro, periodo, nome_arquivo, membros=(), extracao=None):
    """O arquivo fornecido tem o nome exato do conjunto e período (ZIP ou o CSV com o mesmo nome-base)
    e, quando dois conjuntos dividem o nome, o CSV esperado dentro do ZIP."""
    alvo = nome_esperado(registro, periodo, extracao)
    nome = Path(nome_arquivo).name
    if not (alvo.match(nome) or alvo.match(Path(nome).stem + ".zip")):
        return False
    membro = MEMBRO_ESPERADO.get(registro["conjunto"])
    if membro is None:
        return True
    candidatos = list(membros) or [nome]
    return any(membro.search(Path(m).name) for m in candidatos)


def periodo_em_curso(registro, periodo, hoje):
    """Período que ainda não terminou: o arquivo pode crescer (notas fiscais do mês, viagens do ano)."""
    if registro["conjunto"] in RETRATOS or not periodo:
        return False
    per = periodo.split("_")[0]
    atual = {"diaria": hoje.strftime("%Y%m%d"), "mensal": hoje.strftime("%Y%m"), "anual": hoje.strftime("%Y")}
    referencia = atual.get(registro["periodicidade"])
    return bool(referencia) and per >= referencia


def _classificacao(registro):
    return "pessoal" if registro.get("dados_pessoais") == "sim" else "publico_agregado_nao_pessoal"


def baixar_conjunto(args, abridor=None):
    conjuntos = tc.ler_conjuntos()
    if args.conjunto not in conjuntos:
        raise tc.ErroTransparencia("conjunto_desconhecido", args.conjunto)
    registro = conjuntos[args.conjunto]
    periodo = tc.validar_periodo(registro, args.periodo)
    pasta = Path(args.pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    raw = tc.pasta_da_execucao(pasta)
    carimbo = raw.name
    pendencias, avisos = [], []
    url = None
    if args.arquivo:
        origem = Path(args.arquivo)
        if not origem.is_file():
            raise tc.ErroTransparencia("arquivo_inexistente", origem.name)
        destino = raw / "fornecidos" / origem.name
        destino.parent.mkdir(parents=True)
        shutil.copy2(origem, destino)
        avisos.append("arquivo_fornecido_pelo_servidor: procedência declarada por quem baixou")
    else:
        url = tc.url_conjunto(registro, periodo, args.extracao)
        destino = raw / url.rsplit("/", 1)[1]
        meta = tc.baixar_url(url, destino, max_bytes=int(args.max_mb * MB), abridor=abridor, timeout=300)
        if not meta.get("ok"):
            status = meta.get("http_status")
            if destino.exists():
                rotulo = "desafio_anti_robo" if tc.parece_desafio(destino) else "resposta_nao_zip"
                tc.marcar_rejeitado(destino)
            elif status == 403:
                rotulo = "arquivo_nao_publicado"
            elif status == 405:
                rotulo = "desafio_anti_robo"
            elif meta.get("resultado") == "limite_excedido":
                rotulo = "arquivo_maior_que_o_limite"
            else:
                rotulo = "falha_de_acesso"
            return _falha(pasta, registro, periodo, url, rotulo, status, carimbo)
        if not zipfile.is_zipfile(destino):
            rotulo = "desafio_anti_robo" if tc.parece_desafio(destino) else "resposta_nao_zip"
            tc.marcar_rejeitado(destino)
            return _falha(pasta, registro, periodo, url, rotulo, meta.get("http_status"), carimbo)
    if args.arquivo:
        membros = []
        if zipfile.is_zipfile(destino):
            with zipfile.ZipFile(destino) as z:
                membros = z.namelist()
        if not corresponde(registro, periodo, destino.name, membros, args.extracao):
            pendencias.append("arquivo_nao_corresponde_ao_pedido")
            avisos.append(f"o nome do arquivo ou o CSV de dentro dele não é o do conjunto {args.conjunto!r} no "
                          f"período {periodo!r} ({registro['caminho']}): confirme com o servidor de que conjunto e "
                          "período é o arquivo")
    conferencia = pasta / "conferencia" / carimbo
    resumos = conferir_csv.conferir_caminho(destino, conferencia)
    extraidos = []
    if zipfile.is_zipfile(destino) and not args.sem_extrair:
        with zipfile.ZipFile(destino) as z:
            for info in z.infolist():
                if info.is_dir() or not info.filename.lower().endswith((".csv", ".txt")):
                    continue
                if info.file_size > args.max_extrair_mb * MB:
                    avisos.append(f"extracao_pulada: {info.filename} tem {info.file_size // MB} MB; "
                                  "a conferência leu o CSV dentro do ZIP")
                    continue
                alvo = pasta / "extraidos" / carimbo / Path(info.filename).name
                alvo.parent.mkdir(parents=True, exist_ok=True)
                with z.open(info) as entrada, open(alvo, "wb") as saida:
                    shutil.copyfileobj(entrada, saida, 1024 * 1024)
                extraidos.append(str(alvo.relative_to(pasta)))
    for r in resumos:
        pendencias += r["pendencias"]
    if periodo_em_curso(registro, periodo, getattr(args, "hoje", None) or date.today()):
        pendencias.append("periodo_em_curso")
        avisos.append(f"o período {periodo} ainda não terminou: o arquivo pode ser republicado com mais registros")
    gerados = [(f"conferencia/{carimbo}/{n}", "documentation", "conferência dos CSV por conferir_csv.py")
               for n in ("validacao.md", "conferencia.json")]
    gerados += [(str(p.relative_to(pasta)), "documentation", "registros fora do padrão")
                for p in sorted(conferencia.glob("rejeitadas*.csv"))]
    gerados += [(e, "processed", "CSV extraído do ZIP sem alteração") for e in extraidos]
    completa = not pendencias
    tc.registrar_manifesto(pasta, f"transparencia-{args.conjunto}-{periodo or 'unico'}", periodo=periodo or "unico",
                           classificacao=_classificacao(registro), completa=completa,
                           justificativa=(f"arquivo publicado do período {periodo or 'único'}, lido por inteiro, sem "
                                          "registros fora do padrão") if completa else
                           f"pendências na conferência: {', '.join(sorted(set(pendencias)))}",
                           gerados=gerados)
    saida = conferir_csv.saida_de(
        resumos, coverage="completa" if completa else "parcial", pendencias_extra=pendencias,
        dados_extra={"conjunto": args.conjunto, "periodo": periodo, "url": url,
                     "arquivo_bruto": str(destino.relative_to(pasta)), "extraidos": extraidos,
                     "conferencia": str(conferencia.relative_to(pasta)), "avisos_da_coleta": avisos,
                     "dados_pessoais": registro.get("dados_pessoais"),
                     "nota_do_conjunto": registro.get("nota")})
    return saida


def _falha(pasta, registro, periodo, url, rotulo, status, carimbo):
    tc.registrar_manifesto(pasta, f"transparencia-{registro['conjunto']}-{periodo or 'unico'}",
                           periodo=periodo or "unico", classificacao=_classificacao(registro), completa=False,
                           justificativa=f"download não obtido: {rotulo}")
    proximas = {
        "arquivo_nao_publicado": ("O repositório respondeu 403 (AccessDenied): o arquivo do período não existe ou "
                                  "ainda não foi publicado. Rode conjuntos.py descobrir e diga qual período foi usado."),
        "desafio_anti_robo": ("Verificação humana em lugar do arquivo. Não contorne. Peça ao servidor que baixe "
                              "pelo navegador e rode de novo com --arquivo."),
        "arquivo_maior_que_o_limite": "Arquivo acima de --max-mb. Confirme o espaço em disco e aumente o limite.",
        "resposta_nao_zip": "A resposta não é ZIP; ficou como .rejeitada.txt. Não use como dado.",
    }
    return contrato_saida.montar_saida(
        execution_status="falhou", validation_status="nao_verificado", verification_status="nao_encontrado",
        coverage_status="inexistente", blocking_issues=[rotulo],
        next_action=proximas.get(rotulo, "Falha de rede ou do repositório; registre e tente mais tarde."),
        dados={"conjunto": registro["conjunto"], "periodo": periodo, "url": url, "http_status": status,
               "pasta_da_execucao": f"raw/{carimbo}"})


def principal(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--conjunto", required=True)
    parser.add_argument("--periodo", default="")
    parser.add_argument("--extracao", help="data de extração AAAAMMDD (viagens)")
    parser.add_argument("--pasta", required=True)
    parser.add_argument("--arquivo", help="ZIP ou CSV baixado à mão pelo servidor")
    parser.add_argument("--max-mb", type=float, default=500)
    parser.add_argument("--sem-extrair", action="store_true")
    parser.add_argument("--max-extrair-mb", type=float, default=1000)
    parser.add_argument("--modo", choices=contrato_saida.MODOS, default="diagnostico")
    args = parser.parse_args(argv)
    try:
        resultado = baixar_conjunto(args)
    except tc.ErroTransparencia as erro:
        resultado = contrato_saida.montar_saida(
            execution_status="falhou", validation_status="invalido", verification_status="nao_verificado",
            coverage_status="inexistente", blocking_issues=[erro.rotulo],
            next_action="Confira o conjunto (conjuntos.py listar) e o formato do período.",
            dados={"detalhe": erro.detalhe})
    return contrato_saida.imprimir(resultado, modo=args.modo)


if __name__ == "__main__":
    sys.exit(principal())
