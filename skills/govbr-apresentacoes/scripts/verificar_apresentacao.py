"""Confere uma apresentação PowerPoint: fonte, densidade, acessibilidade e encaixe.

Serve para arquivos montados pela skill e para qualquer outro .pptx. Faz duas
leituras independentes:

1. No arquivo: palavras e itens por slide segundo o perfil, tamanho declarado
   de cada trecho, texto alternativo das imagens, contraste da cor declarada
   do texto com o fundo e presença de notas do apresentador.
2. Na renderização pelo LibreOffice (quando disponível): o tamanho real de cada
   trecho no PDF, texto fora da área do slide e texto sobreposto. Também gera a
   folha de contato para a revisão visual.

Erros (código de saída 1):
  - trecho abaixo de 14 pt, ou trecho de 25 caracteres ou mais abaixo de 22 pt
    fora de linha de fonte ou rodapé (parágrafo disfarçado de legenda);
  - título abaixo de 32 pt, título de capa abaixo de 40 pt, número em destaque
    abaixo de 60 pt (no arquivo e na renderização);
  - itens ou palavras acima do limite do perfil (itens de lista somados por
    coluna: formas de corpo sobrepostas no eixo x formam uma lista e seus
    itens somam; o limite do perfil vale por coluna. Título de coluna não é
    item; células de tabela não contam; a tabela é limitada a 4 colunas e 5
    linhas além do cabeçalho);
  - slide com número com unidade ou percentual sem linha de fonte visível no slide
    (fonte só nas notas não basta);
  - número sem métrica correspondente no registro (.numeros.json) ou registro
    divergente da tabela canônica (metricas-publicacao.csv): cada número do
    produto final — textos, títulos, tabelas, notas do apresentador, texto
    alternativo de imagens e valores de séries de gráficos nativos — é
    conferido por valor, unidade e localização, com vínculo à métrica
    correspondente. Um valor divergente (9,99% onde o registro diz 1,31%)
    reprova;
  - imagem sem texto alternativo; contraste de texto abaixo de 4,5:1;
  - texto fora da área do slide ou sobreposto a outro texto.
Avisos: slide sem notas, tamanho herdado do modelo (não declarado no trecho),
renderização indisponível, registro de números ausente (origem não conferida),
tabela canônica não localizada. Números embutidos nos pixels de uma imagem
não são inspecionáveis: cada imagem é registrada como limitação explícita no
relatório e exige conferência visual na folha de contato — nunca é tratada
como verificada.

Uso:
    python verificar_apresentacao.py apresentacao.pptx [--perfil gestores] [--saida pasta]
        [--metricas tabela.csv]
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
# cores é importado dentro de ler_arquivo(): se a dependência faltar, o
# ImportError chega a principal() e vira JSON com a mensagem de instalação,
# em vez de traceback na importação do módulo.

PERFIS = {"gestores": (3, 25), "tecnico": (4, 40), "palestra": (3, 20), "leitura": (5, 60)}
PISO_TITULO, PISO_CAPA, PISO_NUMERO, PISO_CORPO, PISO_MINIMO = 32, 40, 60, 22, 14
PISO_PAPEL = {"titulo": PISO_TITULO, "capa": PISO_CAPA, "numero": PISO_NUMERO}
TRECHO_LONGO = 25
MAX_COLUNAS, MAX_LINHAS = 4, 5
PADRAO_FONTE = re.compile(r"^\s*(fonte|elaboração|nota)\s*:", re.I)
PADRAO_ARQUIVO = re.compile(r"[\w\-. ]+\.(png|jpe?g|gif|bmp|svg|emf|wmf|tiff?|webp)", re.I)
# Número com unidade ou percentual: o tipo de número que exige linha de fonte no slide.
# Sem \b após a unidade: "%" no fim do texto não tem fronteira de palavra depois dele.
PADRAO_NUMERO_UNIDADE = re.compile(r"(?:R\$\s?)?\d[\d.,]*\s?(%|p\.p\.|mil|mi|bi)|R\$\s?\d[\d.,]*", re.I)


def _mensagem_import(erro):
    """Mensagem de instalação para um ImportError, sem depender do núcleo.

    Usada quando o próprio metricas.py está ausente: o principal tenta
    metricas.mensagem_dependencia primeiro e cai aqui se ele não existir.
    """
    nome = getattr(erro, "name", None) or ""
    pacotes = {"docx": "python-docx", "pptx": "python-pptx", "PIL": "Pillow",
               "matplotlib": "matplotlib", "pymupdf": "PyMuPDF", "fitz": "PyMuPDF"}
    if nome in ("metricas", "cores", "grafico", "auditar_texto", "renderizar"):
        return (f"módulo '{nome}' não encontrado: arquivo da skill ou do núcleo ausente. "
                "Rode python scripts/sincronizar_nucleo.py na raiz da biblioteca "
                "e rode o comando novamente.")
    if nome in pacotes:
        return (f"dependência ausente: módulo '{nome}' (pacote {pacotes[nome]}). "
                f"Instale com pip install {pacotes[nome]} e rode o comando novamente.")
    return f"dependência ausente: {erro}. Instale o pacote correspondente e rode novamente."


def palavras(texto):
    return len(re.findall(r"\w+(?:[-./,]\w+)*", texto))


def normalizar(texto):
    return " ".join(texto.lower().split())


def papel_da_forma(forma):
    nome = forma.name or ""
    if nome.startswith("govbr:"):
        return nome.split(":", 1)[1]
    if forma.is_placeholder and forma.placeholder_format.type is not None:
        if "TITLE" in str(forma.placeholder_format.type):
            return "titulo"
    return "celula" if forma.has_table else "corpo"


def cor_fundo(slide):
    try:
        fill = slide.background.fill
        if fill.type == 1:  # sólido
            return "#" + str(fill.fore_color.rgb)
    except (AttributeError, TypeError, ValueError):
        pass
    return "#FFFFFF"


def _eh_item(texto, placeholder):
    """Parágrafo de corpo que é um item de lista: com marcador (•), numerado
    (1.) ou parágrafo de um espaço reservado de conteúdo. Texto de apoio,
    rótulo e título de coluna não são itens."""
    if texto.startswith("•") or re.match(r"^\d+[.)]\s", texto):
        return True
    return bool(placeholder)


def _agrupar_colunas(grupos):
    """Funde formas de corpo sobrepostas no eixo x numa lista só.

    Cada grupo é (esquerda_pt, direita_pt, itens). Formas empilhadas na mesma
    coluna somam os itens; colunas lado a lado são listas independentes e o
    limite do perfil vale por coluna, como no montador (comparação com até 3
    itens por coluna). Tolerância de 0,1 pol. no alinhamento.
    """
    fundidos = []
    for esquerda, direita, itens in sorted(grupos):
        if fundidos and esquerda < fundidos[-1][1] - 7.2:
            fundidos[-1][1] = max(fundidos[-1][1], direita)
            fundidos[-1][2] += itens
        else:
            fundidos.append([esquerda, direita, itens])
    return fundidos


def ler_arquivo(caminho, perfil):
    """Leitura estrutural do .pptx, slide a slide."""
    import cores
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    prs = Presentation(caminho)
    max_itens, max_palavras = PERFIS[perfil]
    relatorio = []
    for n, slide in enumerate(prs.slides, 1):
        erros, avisos = [], []
        fundo, itens, total = cor_fundo(slide), 0, 0
        herdados, permitidos = 0, set()
        pisos_texto, textos_visiveis, grupos = [], [], []
        for forma in slide.shapes:
            papel = papel_da_forma(forma)
            if forma.shape_type == MSO_SHAPE_TYPE.PICTURE:
                alt = (forma._element.nvPicPr.cNvPr.get("descr") or "").strip()
                # Programas de escritório costumam gravar o nome do arquivo como texto alternativo.
                if not alt or PADRAO_ARQUIVO.fullmatch(alt):
                    erros.append(f"imagem '{forma.name}' sem texto alternativo (vazio ou igual ao nome do arquivo)")
                continue
            quadros = []
            if forma.has_text_frame:
                quadros.append((forma.text_frame, fundo))
            if forma.has_table:
                # Tabela é limitada pelo tamanho, não pelas palavras: até 4 colunas e 5 linhas além do cabeçalho.
                colunas, linhas = len(forma.table.columns), len(forma.table.rows)
                if colunas > MAX_COLUNAS or linhas > MAX_LINHAS + 1:
                    erros.append(f"tabela com {colunas} colunas e {linhas} linhas; o slide admite "
                                 f"{MAX_COLUNAS} colunas e {MAX_LINHAS} linhas além do cabeçalho")
                for linha in forma.table.rows:
                    for celula in linha.cells:
                        cor = fundo
                        try:
                            if celula.fill.type == 1:
                                cor = "#" + str(celula.fill.fore_color.rgb)
                        except (AttributeError, TypeError, ValueError):
                            pass
                        quadros.append((celula.text_frame, cor))
            for quadro, fundo_local in quadros:
                paragrafos = 0
                for p in quadro.paragraphs:
                    texto = "".join(r.text for r in p.runs).strip()
                    if not texto:
                        continue
                    textos_visiveis.append(texto)
                    if papel in PISO_PAPEL:
                        pisos_texto.append((normalizar(texto), PISO_PAPEL[papel]))
                    if papel in ("rotulo", "celula") or PADRAO_FONTE.match(texto):
                        permitidos.add(normalizar(texto))
                    if papel == "corpo" and not PADRAO_FONTE.match(texto):
                        total += palavras(texto)
                        if _eh_item(texto, forma.is_placeholder):
                            paragrafos += 1
                    for run in p.runs:
                        tamanho = run.font.size.pt if run.font.size else (p.font.size.pt if p.font.size else None)
                        if tamanho is None:
                            herdados += 1
                        elif papel in PISO_PAPEL and tamanho < PISO_PAPEL[papel]:
                            erros.append(f"{papel} em {tamanho:g} pt; piso de {PISO_PAPEL[papel]} pt")
                        elif tamanho < PISO_MINIMO:
                            erros.append(f"trecho em {tamanho:g} pt; piso de {PISO_MINIMO} pt: '{run.text[:40]}'")
                        elif (tamanho < PISO_CORPO and len(texto) >= TRECHO_LONGO
                              and papel not in ("rotulo", "celula") and not PADRAO_FONTE.match(texto)):
                            erros.append(f"texto corrido em {tamanho:g} pt; piso de {PISO_CORPO} pt: '{texto[:40]}'")
                        try:
                            cor = "#" + str(run.font.color.rgb) if run.font.color and run.font.color.type else None
                        except (AttributeError, TypeError):
                            cor = None
                        if cor and cores.contraste(cor, fundo_local) < cores.TEXTO_MINIMO:
                            erros.append(f"contraste {cores.contraste(cor, fundo_local)}:1 em '{run.text[:30]}'; mínimo 4,5:1")
                # Itens somados por coluna: duas caixas empilhadas na mesma
                # coluna são uma lista só; o máximo por forma escondia itens
                # distribuídos em várias caixas.
                if papel == "corpo" and paragrafos:
                    esquerda = forma.left.pt if forma.left is not None else 0
                    largura = forma.width.pt if forma.width is not None else 0
                    grupos.append((esquerda, esquerda + largura, paragrafos))
        itens = max((g[2] for g in _agrupar_colunas(grupos)), default=0)
        if itens > max_itens:
            erros.append(f"{itens} itens de corpo; o perfil {perfil} admite {max_itens}")
        if total > max_palavras:
            erros.append(f"{total} palavras visíveis; o perfil {perfil} admite {max_palavras}")
        notas = slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
        numeros = [t for t in textos_visiveis
                   if not PADRAO_FONTE.match(t) and PADRAO_NUMERO_UNIDADE.search(t)]
        tem_fonte = any(PADRAO_FONTE.match(t) for t in textos_visiveis)
        if numeros and not tem_fonte:
            if "fonte:" in notas.lower():
                erros.append(f"slide com número ({numeros[0][:40]}) com fonte só nas notas; "
                             "a linha de fonte aparece também no slide")
            else:
                erros.append(f"slide com número ({numeros[0][:40]}) sem linha de fonte")
        if herdados:
            avisos.append(f"{herdados} trecho(s) com tamanho herdado do modelo; conferido só na renderização")
        if not notas and n > 1:
            avisos.append("slide sem notas do apresentador")
        relatorio.append({"slide": n, "palavras": total, "itens": itens, "erros": sorted(set(erros)), "avisos": avisos,
                          "_permitidos": permitidos, "_pisos": pisos_texto})
    return relatorio, prs.slide_width.pt if prs.slide_width else None


def ler_renderizacao(pdf, permitidos_por_pagina=None, pisos_por_pagina=None):
    """Tamanho real dos trechos, texto fora da página e sobreposição, por página.
    Linhas que pertencem a rótulos, células ou linhas de fonte do arquivo podem
    ficar entre 14 e 22 pt mesmo com 25 caracteres ou mais. Trechos que são
    título, capa ou número em destaque no arquivo seguem o piso do seu papel
    (32, 40 e 60 pt), conferido pelo texto: cada linha renderizada é comparada
    com os textos registrados para esses papéis."""
    import pymupdf
    resultado = []
    with pymupdf.open(pdf) as doc:
        for indice, pagina in enumerate(doc):
            lista = permitidos_por_pagina or []
            permitidos = lista[indice] if indice < len(lista) else set()
            lista_pisos = pisos_por_pagina or []
            pisos = lista_pisos[indice] if indice < len(lista_pisos) else []
            erros, menor, caixas = [], None, []
            area = pagina.rect
            for bloco in pagina.get_text("dict")["blocks"]:
                for linha in bloco.get("lines", []):
                    texto = "".join(s["text"] for s in linha["spans"]).strip()
                    for s in linha["spans"]:
                        if not s["text"].strip():
                            continue
                        tam = round(s["size"], 1)
                        menor = tam if menor is None else min(menor, tam)
                        piso_texto = None
                        normalizado = normalizar(s["text"])
                        # O trecho renderizado é uma linha do texto registrado:
                        # exige igualdade ou ao menos duas palavras, para que
                        # uma palavra só ("Grupo", célula da tabela) não case
                        # dentro do título ("Execução por grupo").
                        if len(normalizado) >= 4:
                            for texto_registrado, piso in pisos:
                                if (normalizado == texto_registrado
                                        or (len(normalizado.split()) >= 2
                                            and (normalizado in texto_registrado
                                                 or texto_registrado in normalizado))):
                                    piso_texto = piso
                                    break
                        if piso_texto is not None and tam < piso_texto - 0.5:
                            erros.append(f"trecho renderizado em {tam:g} pt; piso de {piso_texto} pt: "
                                       f"'{s['text'][:40]}'")
                        elif tam < PISO_MINIMO - 0.5:
                            erros.append(f"trecho renderizado em {tam:g} pt: '{s['text'][:40]}'")
                        elif (tam < PISO_CORPO - 0.5 and len(texto) >= TRECHO_LONGO and not PADRAO_FONTE.match(texto)
                              and not any(normalizar(texto) in p for p in permitidos)):
                            erros.append(f"texto corrido renderizado em {tam:g} pt: '{texto[:40]}'")
                        r = pymupdf.Rect(s["bbox"])
                        if not area.contains(r):
                            erros.append(f"texto fora da área do slide: '{s['text'][:40]}'")
                    caixas.append((bloco["number"], pymupdf.Rect(linha["bbox"]), texto))
            for i, (bi, ra, ta) in enumerate(caixas):
                for bj, rb, tb in caixas[i + 1:]:
                    inter = ra & rb
                    if bi != bj and not inter.is_empty and inter.get_area() > 0.2 * min(ra.get_area(), rb.get_area()):
                        erros.append(f"texto sobreposto: '{ta[:25]}' e '{tb[:25]}'")
            resultado.append({"menor_fonte_pt": menor, "erros": sorted(set(erros))})
    return resultado


def _extrair_numeros_pptx(caminho):
    """Números do .pptx com localização, e limitações do que não é inspecionável.

    Devolve (achados, limitacoes): achados são (trecho, valor, unidade, onde),
    com onde em "slide N (título|corpo|tabela|gráfico|notas|texto alternativo)".
    Textos, títulos, tabelas, notas do apresentador, texto alternativo de
    imagens e gráficos nativos (título, rótulos e valores das séries) são
    extraídos. Os pixels das imagens não são inspecionáveis: cada imagem vira
    uma limitação explícita, nunca um número dado como verificado.
    """
    import metricas
    from decimal import Decimal
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    prs = Presentation(caminho)
    achados, limitacoes = [], []

    def _texto(texto, onde):
        for trecho, valor, unidade in metricas.extrair_numeros(texto):
            achados.append((trecho, valor, unidade, onde))

    def _grafico(grafico, n):
        if grafico.has_title:
            try:
                _texto(grafico.chart_title.text_frame.text, f"slide {n} (gráfico, título)")
            except (AttributeError, ValueError):
                pass
        for plot in grafico.plots:
            try:
                categorias = [str(c.label) for c in plot.categories]
            except (AttributeError, TypeError, ValueError):
                categorias = []
            for serie in plot.series:
                nome = str(serie.name or "")
                _texto(nome, f"slide {n} (gráfico, série)")
                try:
                    valores = list(serie.values)
                except (AttributeError, TypeError, ValueError):
                    valores = None
                if valores is None:
                    limitacoes.append(f"slide {n}: gráfico (série '{nome}') sem valores em cache — "
                                      "séries não conferidas mecanicamente; conferir visualmente na folha de contato")
                    continue
                for i, valor in enumerate(valores):
                    if valor is None:
                        continue
                    rotulo = categorias[i] if i < len(categorias) else f"ponto {i + 1}"
                    decimal = Decimal(str(valor))
                    texto = format(decimal.normalize(), "f").replace(".", ",")
                    achados.append((texto, decimal, "", f"slide {n} (gráfico, série '{nome}', {rotulo})"))
            for categoria in categorias:
                _texto(categoria, f"slide {n} (gráfico, rótulo)")

    def _percorrer(formas, n):
        for forma in formas:
            if forma.shape_type == MSO_SHAPE_TYPE.GROUP:
                _percorrer(forma.shapes, n)
                continue
            if forma.shape_type == MSO_SHAPE_TYPE.PICTURE:
                alt = (forma._element.nvPicPr.cNvPr.get("descr") or "").strip()
                if alt:
                    _texto(alt, f"slide {n} (imagem '{forma.name}', texto alternativo)")
                limitacoes.append(f"slide {n}: imagem '{forma.name}' — números embutidos nos pixels "
                                  "não conferidos mecanicamente; conferir visualmente na folha de contato")
                continue
            if forma.has_chart:
                _grafico(forma.chart, n)
                continue
            papel = papel_da_forma(forma)
            if forma.has_table:
                for ri, linha in enumerate(forma.table.rows, 1):
                    for ci, celula in enumerate(linha.cells, 1):
                        for p in celula.text_frame.paragraphs:
                            _texto("".join(r.text for r in p.runs),
                                   f"slide {n} (tabela, linha {ri}, coluna {ci})")
            elif forma.has_text_frame:
                for p in forma.text_frame.paragraphs:
                    _texto("".join(r.text for r in p.runs), f"slide {n} ({papel})")

    for n, slide in enumerate(prs.slides, 1):
        _percorrer(slide.shapes, n)
        if slide.has_notes_slide:
            _texto(slide.notes_slide.notes_text_frame.text, f"slide {n} (notas)")
    return achados, limitacoes


def _conferir_proveniencia(caminho, metricas_csv=None):
    """Confere os números do .pptx contra o registro e a tabela canônica.

    Devolve (erros_por_slide, erros_gerais, avisos, limitacoes, conferidos):
    erros_por_slide é {n_slide: [mensagens]}; erros_gerais traz divergências
    entre o registro e a tabela canônica, sem slide. Sem .numeros.json, os
    números não são reprovados: fica só o aviso de origem não conferida.
    """
    import metricas
    achados, limitacoes = _extrair_numeros_pptx(caminho)
    registros, tabela, avisos = metricas.carregar_registro_e_tabela(caminho, metricas_csv)
    conferidos, erros_por_slide, erros_gerais = [], {}, []
    if registros is None:
        if achados:
            avisos.append("sem registro de números (.numeros.json): origem dos números não conferida")
        return erros_por_slide, erros_gerais, avisos, limitacoes, conferidos
    indice = metricas.registros_por_numero(registros)
    if tabela is not None:
        for divergencia in metricas.conferir_registro_com_tabela(registros, tabela):
            erros_gerais.append(f"registro de números diverge da tabela canônica: {divergencia}")
    for trecho, valor, unidade, onde in achados:
        vinculados, unidade_efetiva = metricas.vincular_numero(trecho, valor, unidade, indice)
        if not vinculados:
            numero_slide = re.match(r"slide (\d+)", onde)
            n = int(numero_slide.group(1)) if numero_slide else 1
            erros_por_slide.setdefault(n, []).append(
                f"número {trecho} em {onde} sem métrica correspondente no registro de números")
        else:
            conferidos.append({"numero": trecho, "valor": format(valor, "f"),
                               "unidade": unidade_efetiva or "sem unidade", "onde": onde,
                               "metricas": sorted({r.get("metric_id", "") for r in vinculados})})
    return erros_por_slide, erros_gerais, avisos, limitacoes, conferidos


def verificar(caminho, perfil="gestores", saida=None, metricas_csv=None):
    slides, _ = ler_arquivo(caminho, perfil)
    renderizacao = "nao_verificado"
    folha = None
    if saida:
        import renderizar
        try:
            pdf = renderizar.converter(caminho, saida)
            for item, pagina in zip(slides, ler_renderizacao(pdf, [s["_permitidos"] for s in slides],
                                                             [s["_pisos"] for s in slides])):
                item["menor_fonte_pt"] = pagina["menor_fonte_pt"]
                item["erros"] = sorted(set(item["erros"] + pagina["erros"]))
            imagens = renderizar.paginas_png(pdf, Path(saida) / "slides")
            folha = str(renderizar.folha_de_contato(imagens, Path(saida) / "folha-de-contato.png"))
            renderizacao = "verificado"
        except (OSError, RuntimeError, ImportError) as erro:
            for item in slides:
                item["avisos"].append(f"renderização não verificada: {str(erro)[:120]}")
    erros_por_slide, erros_gerais, avisos_proveniencia, limitacoes, conferidos = _conferir_proveniencia(
        caminho, metricas_csv)
    for n, mensagens in erros_por_slide.items():
        if 1 <= n <= len(slides):
            slides[n - 1]["erros"] = sorted(set(slides[n - 1]["erros"] + mensagens))
    for lim in limitacoes:
        m = re.match(r"slide (\d+): ", lim)
        if m and 1 <= int(m.group(1)) <= len(slides):
            slides[int(m.group(1)) - 1]["avisos"].append(lim)
    for item in slides:
        item.pop("_permitidos", None)
        item.pop("_pisos", None)
    total_erros = sum(len(s["erros"]) for s in slides) + len(erros_gerais)
    return {"ok": total_erros == 0, "perfil": perfil, "slides": len(slides), "erros": total_erros,
            "erros_gerais": erros_gerais, "avisos": avisos_proveniencia,
            "numeros_conferidos": conferidos, "limitacoes": limitacoes,
            "renderizacao": renderizacao, "folha_de_contato": folha, "por_slide": slides,
            "nota": "Medição é condição necessária: olhe a folha de contato antes de entregar."}


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("apresentacao")
    parser.add_argument("--perfil", default="gestores", choices=sorted(PERFIS))
    parser.add_argument("--saida", help="pasta para PDF, imagens e folha de contato; sem ela, não renderiza")
    parser.add_argument("--metricas", help="tabela canônica de métricas (CSV); sem ela, procura metricas*.csv ao lado do arquivo")
    args = parser.parse_args()
    try:
        resultado = verificar(args.apresentacao, args.perfil, args.saida, args.metricas)
    except ImportError as erro:
        # Dependência ausente (python-pptx, PyMuPDF ou o núcleo):
        # JSON com a mensagem de instalação, sem traceback.
        try:
            import metricas
            mensagem = metricas.mensagem_dependencia(erro)
        except ImportError:
            mensagem = _mensagem_import(erro)
        resultado = {"ok": False, "mensagem": mensagem}
    except (OSError, ValueError, KeyError) as erro:
        resultado = {"ok": False, "mensagem": f"{type(erro).__name__}: {erro}"}
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(0 if resultado["ok"] else 1)


if __name__ == "__main__":
    principal()
