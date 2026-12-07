"""Encontra tabelas do IBGE e descreve o que cada uma oferece, antes de qualquer consulta de valores.

Comandos:
    python tabelas.py buscar "população estimada" [--max 20] --pasta PROJETO
        Procura nos nomes das tabelas e das pesquisas da API Agregados v3. A
        lista completa (cerca de 2 MB) fica em PROJETO/raw/. A busca ignora
        acentos e exige todas as palavras.
    python tabelas.py metadados TABELA --pasta PROJETO
        Nome, pesquisa, periodicidade, primeiro e último período, níveis
        territoriais, variáveis com unidade e classificações com categorias.
    python tabelas.py localidades TABELA NIVEL --pasta PROJETO [--codigos 2611606,2604106]
        Quantas localidades do nível têm dado na tabela e, com --codigos, quais
        das informadas têm e quais não têm.

Nível territorial declarado nos metadados não garante dado para toda localidade
do nível: a tabela 4099 (PNAD Contínua) declara N6, mas só tem as 27 capitais.
Confira sempre com o comando localidades antes de prometer recorte municipal. Nos
níveis especiais (N7, N14), a lista da API volta vazia mesmo com dado no SIDRA:
lista vazia fica como cobertura desconhecida, nunca como ausência.

Cada execução grava as respostas brutas em PROJETO/raw/<data e hora UTC>/.
"""
import argparse
import sys

import contrato_saida
import ibge_comum as ib


def buscar(termo, pasta, maximo=20, abridor=None):
    dados, _ = ib.obter_json(ib.AGREGADOS, ib.pasta_da_execucao(pasta), "catalogo_agregados", abridor)
    palavras = ib.normalizar(termo).split()
    achados = []
    for pesquisa in dados:
        for ag in pesquisa.get("agregados", []):
            alvo = ib.normalizar(f"{ag.get('nome', '')} {pesquisa.get('nome', '')}")
            if all(p in alvo for p in palavras):
                achados.append({"tabela": int(ag["id"]), "nome": ag.get("nome"), "pesquisa": pesquisa.get("nome")})
    achados.sort(key=lambda a: a["tabela"])
    total = sum(len(p.get("agregados", [])) for p in dados)
    return contrato_saida.montar_saida(
        execution_status="concluido", validation_status="valido", verification_status="verificado",
        coverage_status="parcial" if len(achados) > maximo else "completa",
        blocking_issues=[] if achados else ["nenhuma_tabela_encontrada"],
        next_action=("Refine o termo ou aumente --max: a lista foi cortada." if len(achados) > maximo else
                     "" if achados else "Tente sinônimos, o nome da pesquisa ou a busca no portal SIDRA; ausência na busca não prova que o dado não existe."),
        dados={"termo": termo, "tabelas_no_catalogo": total, "encontradas": len(achados),
               "tabelas": achados[:maximo], "truncado": len(achados) > maximo})


def descrever(tabela, pasta, abridor=None):
    raw = ib.pasta_da_execucao(pasta)
    meta, _ = ib.metadados(tabela, raw, abridor)
    periodos, _ = ib.periodos(tabela, raw, abridor)
    classes = []
    for c in meta.get("classificacoes", []):
        cats = c.get("categorias", [])
        classes.append({"codigo": f"c{c['id']}", "nome": c["nome"], "categorias": len(cats),
                        "exemplos": [{"codigo": k["id"], "nome": k["nome"]} for k in cats[:8]]})
    return contrato_saida.montar_saida(
        execution_status="concluido", validation_status="valido", verification_status="verificado",
        coverage_status="completa",
        dados={"tabela": meta.get("id"), "nome": meta.get("nome"), "pesquisa": meta.get("pesquisa"),
               "assunto": meta.get("assunto"), "pagina": meta.get("URL"),
               "periodicidade": (meta.get("periodicidade") or {}).get("frequencia"),
               "periodos": len(periodos), "primeiro_periodo": periodos[:1], "ultimo_periodo": periodos[-1:],
               "niveis_territoriais": ib.niveis_da_tabela(meta),
               "variaveis": [{"codigo": v["id"], "nome": v["nome"], "unidade": v["unidade"]}
                             for v in meta.get("variaveis", [])],
               "classificacoes": classes})


def localidades(tabela, nivel, pasta, codigos=None, abridor=None):
    raw = ib.pasta_da_execucao(pasta)
    meta, _ = ib.metadados(tabela, raw, abridor)
    nivel = nivel.upper()
    niveis = ib.niveis_da_tabela(meta)
    if nivel not in niveis:
        return contrato_saida.montar_saida(
            execution_status="bloqueado", validation_status="invalido", verification_status="verificado",
            coverage_status="inexistente", blocking_issues=["nivel_indisponivel_na_tabela"],
            next_action="Escolha um dos níveis disponíveis ou outra tabela.",
            dados={"tabela": int(tabela), "nivel": nivel, "niveis_disponiveis": niveis})
    com_dado, _ = ib.localidades_da_tabela(tabela, nivel, raw, abridor)
    if not com_dado:
        # Nos níveis especiais (N7, N14) a lista volta vazia e o SIDRA tem os valores.
        return contrato_saida.montar_saida(
            execution_status="concluido_com_pendencias", validation_status="valido",
            verification_status="nao_verificado", coverage_status="desconhecida",
            blocking_issues=["lista_de_localidades_vazia_na_api"],
            next_action="Lista vazia não quer dizer sem dado. Consulte os valores com consultar.py e "
                        "confira o que voltou.",
            dados={"tabela": int(tabela), "nivel": nivel, "localidades_com_dado": None})
    dados = {"tabela": int(tabela), "nivel": nivel, "localidades_com_dado": len(com_dado),
             "exemplos": [{"codigo": k, "nome": v} for k, v in list(com_dado.items())[:30]]}
    pendencias = []
    if nivel == "N6":
        todos, _ = ib.municipios(raw, abridor=abridor)
        dados["registros_na_api_de_localidades"] = len(todos)  # inclui Brasília (DF) e Fernando de Noronha
        if len(com_dado) < len(todos):
            pendencias.append("nivel_com_cobertura_parcial")
    if codigos:
        pedidos = [c.strip() for c in codigos.split(",") if c.strip()]
        dados["com_dado"] = [c for c in pedidos if c in com_dado]
        dados["sem_dado"] = [c for c in pedidos if c not in com_dado]
        if dados["sem_dado"]:
            pendencias.append("localidades_sem_dado_na_tabela")
    return contrato_saida.montar_saida(
        execution_status="concluido", validation_status="valido", verification_status="verificado",
        coverage_status="parcial" if pendencias else "completa", blocking_issues=pendencias,
        next_action="Declare o recorte coberto; não estime localidade sem dado a partir de outra." if pendencias else "",
        dados=dados)


def principal(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="comando", required=True)
    p = sub.add_parser("buscar")
    p.add_argument("termo")
    p.add_argument("--max", type=int, default=20)
    p = sub.add_parser("metadados")
    p.add_argument("tabela", type=int)
    p = sub.add_parser("localidades")
    p.add_argument("tabela", type=int)
    p.add_argument("nivel")
    p.add_argument("--codigos")
    for nome in ("buscar", "metadados", "localidades"):
        sub.choices[nome].add_argument("--pasta", required=True)
        sub.choices[nome].add_argument("--modo", choices=contrato_saida.MODOS, default="estrito")
    args = parser.parse_args(argv)
    try:
        if args.comando == "buscar":
            resultado = buscar(args.termo, args.pasta, args.max)
        elif args.comando == "metadados":
            resultado = descrever(args.tabela, args.pasta)
        else:
            resultado = localidades(args.tabela, args.nivel, args.pasta, args.codigos)
    except ib.ErroIBGE as erro:
        resultado = contrato_saida.montar_saida(
            execution_status="falhou", validation_status="nao_verificado", verification_status="erro",
            coverage_status="desconhecida", blocking_issues=[erro.rotulo],
            next_action="HTTP 500 na API Agregados costuma indicar tabela inexistente; confira o número.",
            dados={"detalhe": erro.detalhe})
    return contrato_saida.imprimir(resultado, modo=args.modo)


if __name__ == "__main__":
    sys.exit(principal())
