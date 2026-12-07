"""Consulta uma tabela do SIDRA com validação prévia, divisão em lotes e conferência de cobertura.

Antes de pedir valores, o script confere nos metadados oficiais (API Agregados v3) se
a tabela tem as variáveis, o nível territorial, os períodos e as localidades pedidas.
Depois consulta a API de valores do SIDRA em lotes de até 100 mil valores, grava as
respostas brutas e monta:

  dados.csv       uma linha por valor, com código e nome de cada dimensão, valor
                  numérico (ponto decimal) e situação do valor
  dados_largo.csv uma linha por localidade e uma coluna por período (só com uma
                  variável e sem classificação); célula sem número mostra o sinal
  dados.xlsx      as mesmas tabelas, quando openpyxl estiver instalado
  dicionario.md   tabela, variáveis, unidades, períodos com rótulo oficial e sinais
  validacao.md    o que foi pedido, o que voltou e o que faltou
  manifesto.json  arquivos com hash, origem, período e consulta (manifesto.py)

Situação do valor: valor; zero_absoluto (sinal "-", gravado como 0);
nao_disponivel ("..."), omitido_sigilo ("X") e nao_se_aplica (".."), gravados
sem número. Nenhum sinal vira zero, exceto "-".

Cobertura: a consulta é completa só quando toda combinação pedida voltou com
valor ou zero absoluto. Localidade sem dado na tabela (por exemplo, município
numa tabela da PNAD Contínua, que só cobre capitais), período ausente,
combinação que não voltou e valor "..." ou "X" deixam a cobertura parcial e
entram em blocking_issues.

Cada consulta usa uma pasta nova: pasta com dados.csv ou manifesto.json é recusada,
para que resultado anterior não seja sobrescrito. As respostas brutas ficam em
raw/<data e hora UTC>/; a descoberta feita antes na mesma pasta é preservada.

Lotes: até 50 mil valores e até 400 códigos de localidade por URL (o SIDRA recusa
URL longa). "all" e aninhamentos nunca viram lista de códigos do país; "all" em
município é dividido por UF quando não cabe.

Quando a API Agregados não lista as localidades do nível (acontece em N7 e N14), a
cobertura é conferida pelo que o SIDRA devolver; com "all", o universo fica
desconhecido e isso entra em blocking_issues.

Uso:
    python consultar.py --tabela 6579 --variaveis 9324 --periodos last --nivel N6
        --localidades "in N3 26" --pasta projeto-pe
    python consultar.py --tabela 4099 --variaveis 4099 --periodos 202603 --nivel N6
        --localidades 2611606,2604106 --pasta projeto-pnad
    python consultar.py --tabela 9514 --variaveis 93 --periodos 2022 --nivel N6
        --localidades 2611606 --classificacao c2/all --pasta projeto-sexo

Localidades: "all", "in N3 26" (contidas na UF 26; para N6 o universo esperado
é a lista oficial de municípios da UF) ou códigos separados por vírgula.
Períodos: "last", "last 12", "first", "all", lista com vírgula ou faixa com hífen,
nos códigos da tabela (AAAA, AAAAMM ou AAAATT conforme a periodicidade).
Classificação: cCODIGO/categorias, repetível; sem ela vale o total.
"""
import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import contrato_saida
import ibge_comum as ib
import manifesto

LOTE_MAXIMO = 50_000
CLASSIFICACAO_MANIFESTO = "publico_agregado_nao_pessoal"


def _categorias(meta_tabela, classificacoes):
    """Confere cada classificação e categoria nos metadados e conta as categorias, para
    estimar o tamanho da consulta. Devolve (total, erros)."""
    total, erros, vistas = 1, [], set()
    por_id = {f"c{c['id']}": c for c in meta_tabela.get("classificacoes", [])}
    for c in classificacoes:
        if "/" not in c or not c.split("/", 1)[1].strip():
            erros.append(f"classificacao_mal_formada:{c}")
            continue
        cid, cats = c.split("/", 1)
        cid, cats = cid.lower().strip(), cats.strip().lower()
        info = por_id.get(cid)
        if info is None:
            erros.append(f"classificacao_inexistente:{cid}")
            continue
        if cid in vistas:
            erros.append(f"classificacao_repetida:{cid}")
            continue
        vistas.add(cid)
        ids = {str(cat["id"]) for cat in info.get("categorias", [])}
        if cats in ("all", "allxt"):
            n = len(ids) or 1
            total *= max(1, n - (1 if cats == "allxt" else 0))
            continue
        pedidas = list(dict.fromkeys(x.strip() for x in cats.split(",") if x.strip()))
        faltam = [x for x in pedidas if ids and x not in ids]
        if faltam:
            erros.append(f"categoria_inexistente:{cid}/{','.join(faltam)}")
        total *= len(pedidas)
    return total, erros


def _uniq(itens):
    return list(dict.fromkeys(itens))


def _normalizar_aninhamento(pedido):
    """'in N3 PE,26' vira 'in N3 26,26'; devolve (texto, siglas_invalidas)."""
    partes = pedido.split()
    if len(partes) != 3:
        return pedido, []
    codigos, invalidas = [], []
    for item in partes[2].split(","):
        item = item.strip()
        if item.isdigit():
            codigos.append(item)
        elif item.upper() in ib.UFS and partes[1].upper() == "N3":
            codigos.append(ib.UFS[item.upper()])
        else:
            invalidas.append(item)
    return f"{partes[0]} {partes[1].upper()} {','.join(_uniq(codigos))}", invalidas


def _lotes(itens, tamanho):
    return [itens[i:i + tamanho] for i in range(0, len(itens), tamanho)]


def _ler_sidra(dados):
    """Converte a resposta do SIDRA (cabeçalho + registros) em linhas com nomes de coluna legíveis."""
    if not isinstance(dados, list) or not dados:
        return [], []
    cabecalho, registros = dados[0], dados[1:]
    dims = sorted({k[:-1] for k in cabecalho if k.startswith("D") and k[-1] in "CN"}, key=lambda d: int(d[1:]))
    nomes = [(d, cabecalho.get(f"{d}N", d)) for d in dims]
    linhas = []
    for r in registros:
        valor, situacao = ib.classificar_valor(r.get("V"))
        linha = {"nivel": r.get("NN", ""), "unidade": r.get("MN", ""), "valor": valor,
                 "situacao": situacao, "valor_original": r.get("V", "")}
        for d, rotulo in nomes:
            linha[f"{rotulo} (código)"] = r.get(f"{d}C", "")
            linha[rotulo] = r.get(f"{d}N", "")
        linhas.append(linha)
    return linhas, [rotulo for _, rotulo in nomes]


def _chave(linha, dims):
    return tuple(linha.get(f"{d} (código)", "") for d in dims)


def consultar(args, abridor=None):
    pasta = Path(args.pasta)
    if (pasta / "dados.csv").exists() or (pasta / "manifesto.json").exists():
        # Dado bruto e resultado de consulta anterior não são sobrescritos.
        return contrato_saida.montar_saida(
            execution_status="bloqueado", validation_status="nao_verificado", verification_status="nao_verificado",
            coverage_status="inexistente", blocking_issues=["pasta_ja_contem_consulta"],
            next_action="Use uma pasta nova para cada consulta; a anterior fica preservada como evidência.",
            dados={"pasta": pasta.name})
    # Cada execução grava em raw/<data e hora UTC>/: descoberta feita antes na mesma
    # pasta (tabelas.py, localidades.py) fica preservada e não entra nesta consulta.
    raw = ib.pasta_da_execucao(pasta)
    pendencias, avisos = [], []
    variaveis = _uniq(v.strip() for v in args.variaveis.split(",") if v.strip())
    nivel = args.nivel.upper()
    classificacoes = [c.strip() for c in (args.classificacao or []) if c.strip()]

    meta_tab, _ = ib.metadados(args.tabela, raw, abridor)
    var_meta = {str(v["id"]): v for v in meta_tab["variaveis"]}
    inexistentes = [v for v in variaveis if v not in var_meta]
    niveis = ib.niveis_da_tabela(meta_tab)
    if inexistentes:
        pendencias.append("variavel_inexistente_na_tabela")
    if nivel not in niveis:
        pendencias.append("nivel_indisponivel_na_tabela")
    n_categorias, erros_class = _categorias(meta_tab, classificacoes)
    pendencias += erros_class
    if pendencias:
        return contrato_saida.montar_saida(
            execution_status="bloqueado", validation_status="invalido", verification_status="nao_verificado",
            coverage_status="inexistente", blocking_issues=pendencias,
            next_action="Ajuste o pedido aos metadados: variáveis, níveis e classificações disponíveis estão em dados.",
            dados={"tabela": meta_tab.get("id"), "nome": meta_tab.get("nome"),
                   "variaveis_disponiveis": {k: v["nome"] for k, v in var_meta.items()},
                   "variaveis_inexistentes": inexistentes, "niveis_disponiveis": niveis,
                   "classificacoes_disponiveis": {f"c{c['id']}": c["nome"] for c in meta_tab.get("classificacoes", [])}})

    disponiveis, meta_per = ib.periodos(args.tabela, raw, abridor)
    rotulos_periodo = {}
    try:
        for p in json.loads(Path(meta_per["arquivo"]).read_text(encoding="utf-8")):
            rotulos_periodo[str(p["id"])] = (p.get("literals") or [str(p["id"])])[0]
    except (OSError, ValueError, KeyError):
        pass
    sel_periodos, per_ausentes = ib.expandir_periodos(args.periodos, disponiveis)
    if per_ausentes:
        pendencias.append("periodo_indisponivel")
    buracos = ib.buracos_nas_faixas(args.periodos, disponiveis)
    if buracos:
        avisos.append(f"períodos dentro da faixa pedida que a tabela não tem: {', '.join(buracos)}")
    if not sel_periodos:
        return contrato_saida.montar_saida(
            execution_status="bloqueado", validation_status="invalido", verification_status="nao_verificado",
            coverage_status="inexistente", blocking_issues=pendencias or ["nenhum_periodo_selecionado"],
            next_action="Escolha períodos entre os disponíveis.",
            dados={"periodos_pedidos_ausentes": per_ausentes, "primeiro": disponiveis[:1], "ultimo": disponiveis[-1:]})

    com_dado, _ = ib.localidades_da_tabela(args.tabela, nivel, raw, abridor)
    # Lista vazia na API Agregados não quer dizer "sem dado": nos níveis especiais (N7,
    # N14) ela volta vazia e o SIDRA tem os valores. Nesse caso a cobertura é conferida
    # pelo que o SIDRA devolver.
    lista_conhecida = bool(com_dado)
    if not lista_conhecida:
        avisos.append("a API Agregados não lista localidades deste nível para a tabela; "
                      "cobertura conferida pelo que o SIDRA devolveu")
    pedido_loc = args.localidades.strip()
    universo, sem_dado = None, []
    if pedido_loc.lower() == "all":
        localidades = "all"
        if lista_conhecida:
            esperadas = sorted(com_dado)
            if nivel == "N6":
                todos, _ = ib.municipios(raw, abridor=abridor)
                universo = len(todos)
                if len(com_dado) < universo:
                    # "all" num nível que a tabela cobre só em parte não é cobertura completa.
                    pendencias.append("nivel_com_cobertura_parcial")
                    avisos.append(f"a tabela tem dado para {len(com_dado)} de {universo} municípios")
        else:
            esperadas = None
            pendencias.append("universo_de_localidades_desconhecido")
    elif pedido_loc.lower().startswith("in "):
        pedido_loc, invalidas = _normalizar_aninhamento(pedido_loc)
        if invalidas:
            return contrato_saida.montar_saida(
                execution_status="bloqueado", validation_status="invalido", verification_status="nao_verificado",
                coverage_status="inexistente", blocking_issues=["localidade_mae_invalida"],
                next_action="Use o código da localidade mãe (ex.: in N3 26) ou a sigla da UF.",
                dados={"invalidas": invalidas, "ufs": ib.UFS})
        partes = pedido_loc.split()
        localidades = pedido_loc
        if nivel == "N6" and len(partes) == 3 and partes[1].upper() == "N3":
            alvo = []
            for uf in partes[2].split(","):
                lista, _ = ib.municipios(raw, uf=uf, abridor=abridor)
                alvo += [m["codigo"] for m in lista]
            universo = len(alvo)
            if lista_conhecida:
                sem_dado = [c for c in alvo if c not in com_dado]
                esperadas = [c for c in alvo if c in com_dado]
                if sem_dado:
                    # Pede só o que a tabela cobre; o resto já está declarado como lacuna.
                    localidades = esperadas
            else:
                esperadas = alvo
        else:
            esperadas = None
            pendencias.append("universo_de_localidades_desconhecido")
            avisos.append("universo de localidades não calculado para este aninhamento; cobertura conferida só pelo que voltou")
    else:
        pedidas = _uniq(c.strip() for c in pedido_loc.split(",") if c.strip())
        universo = len(pedidas)
        if lista_conhecida:
            sem_dado = [c for c in pedidas if c not in com_dado]
            esperadas = [c for c in pedidas if c in com_dado]
        else:
            esperadas = pedidas
        localidades = esperadas
    if sem_dado:
        pendencias.append("localidades_sem_dado_na_tabela")
    if esperadas == []:
        return contrato_saida.montar_saida(
            execution_status="bloqueado", validation_status="valido", verification_status="verificado",
            coverage_status="inexistente", blocking_issues=pendencias or ["nenhuma_localidade_com_dado"],
            next_action="A tabela não tem dado para nenhuma localidade pedida neste nível. Procure outra tabela, outro nível ou declare a lacuna.",
            dados={"tabela": meta_tab.get("id"), "nivel": nivel, "localidades_com_dado_na_tabela": len(com_dado),
                   "localidades_pedidas_sem_dado": sem_dado[:50], "total_sem_dado": len(sem_dado)})

    lotes_loc, per_por_lote, motivo = _plano_de_lotes(localidades, esperadas, com_dado, nivel,
                                                      len(variaveis) * n_categorias)
    if motivo == "grande_demais":
        return contrato_saida.montar_saida(
            execution_status="bloqueado", validation_status="valido", verification_status="nao_verificado",
            coverage_status="inexistente", blocking_issues=["consulta_grande_demais_por_periodo"],
            next_action="Mesmo com um período por lote a consulta passa de 100 mil valores. Peça menos variáveis ou categorias.",
            dados={"variaveis": len(variaveis), "categorias": n_categorias, "localidades": len(esperadas or [])})
    if motivo:
        avisos.append(motivo)
    lotes_per = _lotes(sel_periodos, per_por_lote)

    linhas, dims, consultas = [], [], []
    recuperado = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    for i, locs in enumerate(lotes_loc, 1):
        for j, pers in enumerate(lotes_per, 1):
            url = ib.url_sidra(args.tabela, nivel, locs, variaveis, pers, classificacoes, args.decimais)
            try:
                dados, meta = ib.obter_json(url, raw, f"valores_{args.tabela}_{i:03d}_{j:03d}", abridor)
            except ib.ErroIBGE as erro:
                pendencias.append(f"lote_falhou:{i}.{j}")
                consultas.append({"url": url, "resultado": erro.rotulo, "detalhe": erro.detalhe})
                continue
            novas, dims_lote = _ler_sidra(dados)
            dims = dims or dims_lote
            linhas += novas
            consultas.append({"url": url, "resultado": "ok", "valores": len(novas), "arquivo": meta["arquivo"].name})

    # Conferência de cobertura.
    contagem = {}
    for linha in linhas:
        contagem[linha["situacao"]] = contagem.get(linha["situacao"], 0) + 1
    chaves = [_chave(l, dims) for l in linhas]
    duplicadas = len(chaves) - len(set(chaves))
    esperado_total = len(variaveis) * len(sel_periodos) * n_categorias * (len(esperadas) if esperadas is not None else 0)
    if duplicadas:
        pendencias.append("linhas_duplicadas")
    fora = 0
    if esperadas is not None and dims:
        alvo = set(esperadas)
        col = f"{dims[0]} (código)"
        dentro = {k for k, l in zip(chaves, linhas) if l.get(col, "") in alvo}
        fora = sum(1 for l in linhas if l.get(col, "") not in alvo)
        if fora:
            pendencias.append("linhas_fora_do_recorte")
        if len(dentro) < esperado_total:
            pendencias.append("combinacoes_ausentes")
    elif esperadas is not None and esperado_total:
        pendencias.append("combinacoes_ausentes")
    if contagem.get("nao_disponivel"):
        pendencias.append("valores_nao_disponiveis")
    if contagem.get("omitido_sigilo"):
        pendencias.append("valores_omitidos_por_sigilo")
    if contagem.get("nao_numerico"):
        pendencias.append("valores_nao_numericos")
    if contagem.get("nao_se_aplica"):
        avisos.append(f"{contagem['nao_se_aplica']} valor(es) com '..' (não se aplica)")
    # Localidade que só voltou com lacuna equivale, na prática, a localidade sem dado.
    col_loc = f"{dims[0]} (código)" if dims else None
    situacoes_por_loc = {}
    for linha in linhas:
        if col_loc:
            situacoes_por_loc.setdefault(linha.get(col_loc, ""), set()).add(linha["situacao"])
    so_lacuna = sorted(c for c, s in situacoes_por_loc.items() if not s & {"valor", "zero_absoluto"})

    colunas = (["nivel"] + [c for d in dims for c in (f"{d} (código)", d)]
               + ["unidade", "valor", "situacao", "valor_original"])
    with (pasta / "dados.csv").open("w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=colunas, extrasaction="ignore")
        escritor.writeheader()
        escritor.writerows(linhas)
    largo = _largo(pasta / "dados_largo.csv", linhas, dims) if len(variaveis) == 1 and not classificacoes and len(dims) >= 3 else None
    xlsx = _xlsx(pasta / "dados.xlsx", colunas, linhas, largo)

    completa = not pendencias
    _dicionario(pasta / "dicionario.md", meta_tab, variaveis, var_meta, sel_periodos, rotulos_periodo, classificacoes)
    resumo = {
        "tabela": meta_tab.get("id"), "nome": meta_tab.get("nome"), "pesquisa": meta_tab.get("pesquisa"),
        "nivel": nivel, "localidades_pedidas": pedido_loc, "universo_de_localidades": universo,
        "localidades_com_dado": len(esperadas) if esperadas is not None else None,
        "localidades_sem_dado_na_tabela": sem_dado[:50], "total_sem_dado": len(sem_dado),
        "periodos": sel_periodos, "periodos_ausentes": per_ausentes,
        "rotulos_periodos": {p: rotulos_periodo.get(p, p) for p in sel_periodos},
        "variaveis": {v: f"{var_meta[v]['nome']} ({var_meta[v]['unidade']})" for v in variaveis},
        "classificacoes": classificacoes, "valores_esperados": esperado_total or None,
        "valores_recebidos": len(linhas), "situacoes": contagem, "linhas_duplicadas": duplicadas,
        "linhas_fora_do_recorte": fora,
        "lotes": len(consultas), "consultas": [{k: v for k, v in c.items() if k != "url"} | {"url": c["url"]} for c in consultas],
        "localidades_so_com_lacuna": so_lacuna[:50], "total_localidades_so_com_lacuna": len(so_lacuna),
        "formato_largo": "dados_largo.csv" if largo else None,
        "avisos": avisos, "decimais": args.decimais, "xlsx": xlsx,
    }
    _validacao(pasta / "validacao.md", resumo, pendencias)
    _manifesto(pasta, raw, consultas, sel_periodos, recuperado, completa, resumo)
    return contrato_saida.montar_saida(
        execution_status="concluido" if completa else "concluido_com_pendencias",
        validation_status="valido", verification_status="verificado" if completa else "parcialmente_verificado",
        coverage_status="completa" if completa else "parcial", blocking_issues=sorted(set(pendencias)),
        next_action="" if completa else "Leia validacao.md e declare cada lacuna na entrega; não trate lacuna como zero.",
        dados=resumo)


def _registrar_meta(caminho, arquivo, info, pasta, periodo, recuperado, run_id):
    """Registra o .meta.json de baixar.py como documentação, com a data da coleta."""
    meta_baixar = arquivo.with_name(arquivo.name + ".meta.json")
    if meta_baixar.is_file():
        manifesto.adicionar(caminho, manifesto.entrada(
            meta_baixar, pasta, periodo=periodo, papel="documentation",
            descricao="metadados da coleta gravados por baixar.py",
            recuperado_em=(info or {}).get("recuperado_em") or recuperado,
            classificacao=CLASSIFICACAO_MANIFESTO), run_id)


def _plano_de_lotes(localidades, esperadas, com_dado, nivel, celulas):
    """Divide a consulta sem sair do recorte pedido. celulas = variáveis x categorias.

    Lista de códigos: lotes de até MAX_CODIGOS_POR_URL códigos (limite de URL do SIDRA)
    e até LOTE_MAXIMO valores por período. Aninhamento ou "all" nunca viram lista do país:
    se não cabem, "all" em município vira um lote por UF ("in n3 XX") e o resto é
    dividido por período. Sem universo conhecido, um período por lote.
    Devolve (lotes_de_localidades, periodos_por_lote, aviso_ou_motivo)."""
    if isinstance(localidades, list):
        tam = max(1, min(ib.MAX_CODIGOS_POR_URL, LOTE_MAXIMO // max(1, celulas)))
        lotes = _lotes(localidades, tam)
        maior = max(len(l) for l in lotes)
        if maior * celulas > ib.LIMITE_SIDRA:
            return lotes, 1, "grande_demais"
        return lotes, max(1, LOTE_MAXIMO // (maior * celulas)), ""
    if esperadas is not None:
        n_loc, exato = len(esperadas), True
    elif com_dado:
        n_loc, exato = len(com_dado), False  # teto: o país todo no nível
    else:
        return [localidades], 1, "universo desconhecido: um período por lote"
    lotes = [localidades]
    if n_loc * celulas > LOTE_MAXIMO and nivel == "N6" and localidades == "all":
        lotes = [f"in n3 {c}" for c in ib.UFS.values()]
        n_loc = 853  # Minas Gerais, a UF com mais municípios
    if n_loc * celulas > ib.LIMITE_SIDRA:
        if exato:
            return lotes, 1, "grande_demais"
        return lotes, 1, "a consulta pode passar do limite do SIDRA; se um lote falhar, peça menos categorias"
    return lotes, max(1, LOTE_MAXIMO // (n_loc * celulas)), ""


def _numero(v):
    return float(v) if "." in v else int(v)


def _largo(destino, linhas, dims):
    """Uma linha por localidade e uma coluna por período, para quem pede planilha.
    Só para uma variável e sem classificação. Célula sem número mostra o sinal original."""
    loc, per = dims[0], dims[2]
    periodos, tabela_larga = [], {}
    for linha in linhas:
        p = linha.get(f"{per} (código)", "")
        if p not in periodos:
            periodos.append(p)
        chave = (linha.get(f"{loc} (código)", ""), linha.get(loc, ""))
        celula = linha["valor"] if linha["situacao"] in ("valor", "zero_absoluto") else linha["valor_original"]
        tabela_larga.setdefault(chave, {})[p] = celula
    periodos.sort()
    cabecalho = [f"{loc} (código)", loc] + periodos
    with destino.open("w", encoding="utf-8", newline="") as f:
        escritor = csv.writer(f)
        escritor.writerow(cabecalho)
        for (codigo, nome), celulas in tabela_larga.items():
            escritor.writerow([codigo, nome] + [celulas.get(p, "") for p in periodos])
    return {"cabecalho": cabecalho, "linhas": [[c, n] + [cel.get(p, "") for p in periodos]
                                               for (c, n), cel in tabela_larga.items()]}


def _xlsx(destino, colunas, linhas, largo=None):
    try:
        from openpyxl import Workbook
    except ImportError:
        return "nao_gerado_openpyxl_ausente"
    wb = Workbook()
    ws = wb.active
    ws.title = "dados"
    ws.append(colunas)
    for linha in linhas:
        valores = []
        for c in colunas:
            v = linha.get(c, "")
            if c == "valor" and v != "":
                v = _numero(v)
            valores.append(v)
        ws.append(valores)
    ws.freeze_panes = "A2"
    if largo:
        wl = wb.create_sheet("largo")
        wl.append(largo["cabecalho"])
        for linha in largo["linhas"]:
            wl.append(linha[:2] + [_numero(c) if c and c.lstrip("-").replace(".", "", 1).isdigit() else c
                                   for c in linha[2:]])
        wl.freeze_panes = "C2"
    wb.save(destino)
    return destino.name


def _dicionario(destino, meta_tab, variaveis, var_meta, periodos_sel, rotulos, classificacoes):
    linhas = [f"# Dicionário: tabela {meta_tab.get('id')}", "",
              f"- Nome: {meta_tab.get('nome')}", f"- Pesquisa: {meta_tab.get('pesquisa')}",
              f"- Assunto: {meta_tab.get('assunto')}",
              f"- Periodicidade: {(meta_tab.get('periodicidade') or {}).get('frequencia')}",
              f"- Página oficial: {meta_tab.get('URL')}", "", "## Variáveis", ""]
    linhas += [f"- {v}: {var_meta[v]['nome']} (unidade: {var_meta[v]['unidade']})" for v in variaveis]
    linhas += ["", "## Períodos", ""] + [f"- {p}: {rotulos.get(p, p)}" for p in periodos_sel]
    if classificacoes:
        linhas += ["", "## Classificações", ""] + [f"- {c}" for c in classificacoes]
    linhas += ["", "## Colunas de dados.csv", "",
               "- valor: número com ponto decimal; vazio quando a situação não é valor nem zero absoluto.",
               "- situacao: valor, zero_absoluto (sinal -), nao_disponivel (...), omitido_sigilo (X),"
               " nao_se_aplica (..) ou nao_numerico.",
               "- valor_original: o que a API devolveu, sem alteração.", ""]
    destino.write_text("\n".join(linhas), encoding="utf-8")


def _validacao(destino, resumo, pendencias):
    linhas = [f"# Validação da consulta à tabela {resumo['tabela']}", "",
              f"- Nível: {resumo['nivel']}; localidades pedidas: {resumo['localidades_pedidas']}",
              f"- Universo de localidades: {resumo['universo_de_localidades'] if resumo['universo_de_localidades'] is not None else 'não calculado'}",
              f"- Localidades com dado na tabela: {resumo['localidades_com_dado'] if resumo['localidades_com_dado'] is not None else 'não calculado'}",
              f"- Localidades pedidas sem dado na tabela: {resumo['total_sem_dado']}",
              f"- Períodos: {', '.join(resumo['rotulos_periodos'].values())}",
              f"- Períodos pedidos e ausentes: {', '.join(resumo['periodos_ausentes']) or 'nenhum'}",
              f"- Valores esperados: {resumo['valores_esperados'] or 'não calculado'}; recebidos: {resumo['valores_recebidos']}",
              f"- Situações: {json.dumps(resumo['situacoes'], ensure_ascii=False)}",
              f"- Linhas duplicadas: {resumo['linhas_duplicadas']}",
              f"- Localidades que só voltaram com lacuna: {resumo['total_localidades_so_com_lacuna']}",
              "", "## Pendências", ""]
    linhas += [f"- {p}" for p in sorted(set(pendencias))] or ["- nenhuma"]
    if resumo["avisos"]:
        linhas += ["", "## Avisos", ""] + [f"- {a}" for a in resumo["avisos"]]
    linhas += ["", "Cobertura completa só quando toda combinação pedida voltou com valor ou zero absoluto.", ""]
    destino.write_text("\n".join(linhas), encoding="utf-8")


def _manifesto(pasta, raw, consultas, periodos_sel, recuperado, completa, resumo):
    caminho = pasta / "manifesto.json"
    caminho.unlink(missing_ok=True)
    run_id = f"ibge-{resumo['tabela']}-{recuperado}"
    periodo = f"{periodos_sel[0]}-{periodos_sel[-1]}" if periodos_sel else "nao_informado"
    # Registra todo o raw/ do projeto, inclusive a descoberta feita antes na mesma pasta
    # (tabelas.py, localidades.py), para que manifesto.py verificar --conferir-pasta feche.
    for arquivo in sorted((pasta / "raw").rglob("*.json")):
        if arquivo.name.endswith(".meta.json"):
            continue
        # O núcleo lê o .meta.json de baixar.py: data da coleta, URL e consulta.
        info = manifesto.ler_meta(arquivo)
        manifesto.adicionar(caminho, manifesto.entrada(
            arquivo, pasta, periodo=periodo, recuperado_em=None if info else recuperado,
            classificacao=CLASSIFICACAO_MANIFESTO), run_id)
        _registrar_meta(caminho, arquivo, info, pasta, periodo, recuperado, run_id)
    for arquivo in sorted((pasta / "raw").rglob("*.rejeitada.txt")):
        info = manifesto.ler_meta(arquivo)
        manifesto.adicionar(caminho, manifesto.entrada(
            arquivo, pasta, periodo=periodo, papel="documentation", origem="arquivo_local",
            descricao="resposta rejeitada pela API (não é dado)", recuperado_em=None if info else recuperado,
            classificacao=CLASSIFICACAO_MANIFESTO), run_id)
        _registrar_meta(caminho, arquivo, info, pasta, periodo, recuperado, run_id)
    for nome, papel in (("dados.csv", "processed"), ("dados_largo.csv", "processed"), ("dados.xlsx", "processed"),
                        ("dicionario.md", "documentation"), ("validacao.md", "documentation")):
        arquivo = pasta / nome
        if arquivo.is_file():
            manifesto.adicionar(caminho, manifesto.entrada(arquivo, pasta, periodo=periodo, papel=papel,
                                                           descricao="gerado por consultar.py a partir de raw/",
                                                           classificacao=CLASSIFICACAO_MANIFESTO), run_id)
    if completa:
        manifesto.definir_completude(caminho, "complete",
                                     f"todas as {resumo['valores_recebidos']} combinações pedidas voltaram com valor")
    else:
        manifesto.definir_completude(caminho, "partial")


def principal(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tabela", required=True, type=int)
    parser.add_argument("--variaveis", required=True, help="códigos separados por vírgula")
    parser.add_argument("--periodos", default="last")
    parser.add_argument("--nivel", required=True, help="N1, N2, N3, N6, N7...")
    parser.add_argument("--localidades", default="all")
    parser.add_argument("--classificacao", action="append", help="cCODIGO/categorias; repetível")
    parser.add_argument("--decimais", default="s", help="s (padrão da tabela), m (máximo) ou 0 a 9")
    parser.add_argument("--pasta", required=True)
    parser.add_argument("--modo", choices=contrato_saida.MODOS, default="estrito")
    args = parser.parse_args(argv)
    try:
        resultado = consultar(args)
    except ib.ErroIBGE as erro:
        resultado = contrato_saida.montar_saida(
            execution_status="falhou", validation_status="nao_verificado", verification_status="erro",
            coverage_status="desconhecida", blocking_issues=[erro.rotulo],
            next_action="Confira a conexão e o pedido; erro 500 da API Agregados costuma indicar tabela, "
                        "variável ou nível inexistente. Registre a falha; não preencha com outro dado.",
            dados={"detalhe": erro.detalhe})
    return contrato_saida.imprimir(resultado, modo=args.modo)


if __name__ == "__main__":
    sys.exit(principal())
