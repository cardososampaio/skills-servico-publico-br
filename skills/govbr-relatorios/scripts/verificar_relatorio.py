"""Confere um relatório ou nota técnica em Word antes da revisão humana.

Serve para documentos gerados pela skill e para qualquer outro .docx.

Erros (código de saída 1):
  - marcador pendente: {{m:...}}, [PREENCHER], [inserir ...], TODO, XXX;
  - título que salta nível (Título 1 seguido de Título 3) ou documento sem títulos
    com estilo de título (leitor de tela não navega);
  - imagem sem texto alternativo, ou com o nome do arquivo no lugar;
  - tabela sem linha de cabeçalho repetida;
  - trecho abaixo do piso do seu estilo: corpo 12 pt, citação 11 pt, tabela 11 pt,
    fonte e nota 10 pt;
  - vocabulário vazio (lista de auditar_texto.py);
  - documento sem a declaração de uso de inteligência artificial;
  - número sem métrica correspondente no registro <arquivo>.numeros.json ou
    registro divergente da tabela canônica (metricas-publicacao.csv): cada
    número do documento — títulos, corpo, legendas, tabelas, cabeçalhos,
    rodapés e texto alternativo de imagens — é conferido por valor normalizado
    ("2,5%" não casa dentro de "12,5%"), unidade e localização, com vínculo
    à métrica correspondente. Números que não são métricas (Lei 14.133/2021,
    processo/SEI, datas) não entram na conferência;
  - documento com números e sem o registro <arquivo>.numeros.json
    ("origem dos números não conferida").
Avisos: idioma diferente de pt-BR, título ausente nas propriedades, ausência de
"MINUTA" (pode já ser a versão final), parágrafo ou frase longos, revisão humana pendente,
adjetivos avaliativos sem critério e aberturas de parágrafo repetidas, tabela
canônica não localizada. Números embutidos nos pixels de uma imagem não são
inspecionáveis: cada imagem é registrada como limitação explícita no relatório
e exige conferência visual na folha de contato — nunca é tratada como verificada.

Com --saida, renderiza pelo LibreOffice e gera uma imagem por página e a folha de
contato para a revisão visual.

Uso:
    python verificar_relatorio.py relatorio.docx [--saida pasta] [--metricas tabela.csv]
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
# auditar_texto e metricas são importados dentro de verificar(): se a
# dependência faltar, o ImportError chega a principal() e vira JSON com a
# mensagem de instalação, em vez de traceback na importação do módulo.

PENDENTES = re.compile(r"\{\{[^}]*\}\}|\[(?:PREENCHER|inserir|completar|a definir)[^\]]*\]|\bTODO\b|\bXXX\b", re.I)
PADRAO_ARQUIVO = re.compile(r"[\w\-. ]+\.(png|jpe?g|gif|bmp|svg|emf|wmf|tiff?|webp)", re.I)
# Pisos de fonte do Manual de Redação, por estilo: corpo 12, citação 11, tabela 11, fonte e nota 10.
PISO_CORPO, PISO_CITACAO, PISO_TABELA, PISO_FONTE = 12, 11, 11, 10
PADRAO_FONTE_LINHA = re.compile(r"^(Fonte|Elaboração|Nota)\s*:", re.I)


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


def _texto_corrido(doc):
    """Parágrafos do corpo, sem tabelas, legendas, linhas de fonte e identificação."""
    saida = []
    for p in doc.paragraphs:
        estilo = (p.style.name or "").lower()
        texto = p.text.strip()
        if not texto or estilo.startswith(("heading", "título", "title", "caption", "legenda")):
            continue
        if re.match(r"^(Fonte|Elaboração|Nota|Processo|Data|Versão|Interessado)\s*:", texto):
            continue
        saida.append(re.sub(r"^\d+\.\s", "", texto))
    return saida


def _nivel(estilo):
    m = re.match(r"(?:heading|título)\s*(\d)", (estilo or "").lower())
    return int(m.group(1)) if m else None


def _piso_paragrafo(p):
    """Piso de fonte do parágrafo pelo estilo. None para títulos (têm piso próprio)."""
    estilo = (p.style.name or "").lower()
    if estilo.startswith(("heading", "título", "title")):
        return None
    if estilo.startswith(("caption", "legenda", "quote", "citação", "citacao")):
        return PISO_CITACAO
    if PADRAO_FONTE_LINHA.match(p.text.strip()):
        return PISO_FONTE
    recuo = p.paragraph_format.left_indent
    if recuo is not None and recuo.cm >= 4:
        return PISO_CITACAO
    return PISO_CORPO


def _tamanhos_abaixo(doc):
    """Trechos com tamanho declarado abaixo do piso do seu estilo.

    Títulos e trechos com tamanho herdado do estilo não entram: o tamanho
    herdado é o do estilo, conferido pela formatação do documento.
    """
    menores = set()
    for p in doc.paragraphs:
        piso = _piso_paragrafo(p)
        if piso is None:
            continue
        for run in p.runs:
            if run.font.size is not None and run.text.strip() and run.font.size.pt < piso:
                menores.add(f"trecho abaixo de {piso} pt, {run.font.size.pt:g} pt: '{run.text.strip()[:30]}'")
    for tabela in doc.tables:
        for linha in tabela.rows:
            for celula in linha.cells:
                for p in celula.paragraphs:
                    for run in p.runs:
                        if run.font.size is not None and run.text.strip() and run.font.size.pt < PISO_TABELA:
                            menores.add(f"trecho abaixo de {PISO_TABELA} pt, {run.font.size.pt:g} pt: "
                                        f"'{run.text.strip()[:30]}'")
    return sorted(menores)


def _extrair_numeros_docx(doc):
    """Números do .docx com localização, e limitações do que não é inspecionável.

    Devolve (achados, limitacoes): achados são (trecho, valor, unidade, onde).
    Títulos, corpo, legendas, tabelas, cabeçalhos, rodapés e texto alternativo
    de imagens são extraídos. Os pixels das imagens não são inspecionáveis:
    cada imagem vira uma limitação explícita, nunca um número dado como verificado.
    """
    import metricas
    from docx.oxml.ns import qn
    achados, limitacoes = [], []

    def _texto(texto, onde):
        for trecho, valor, unidade in metricas.extrair_numeros(texto):
            achados.append((trecho, valor, unidade, onde))

    def _rotulo_paragrafo(p, i):
        estilo = (p.style.name or "").lower()
        if estilo == "title":
            return f"título (parágrafo {i})"
        nivel = _nivel(p.style.name)
        if nivel:
            return f"título {nivel} (parágrafo {i})"
        if estilo.startswith(("caption", "legenda")):
            return f"legenda (parágrafo {i})"
        return f"parágrafo {i}"

    for i, p in enumerate(doc.paragraphs, 1):
        _texto(p.text, _rotulo_paragrafo(p, i))
    for ti, tabela in enumerate(doc.tables, 1):
        for ri, linha in enumerate(tabela.rows, 1):
            for ci, celula in enumerate(linha.cells, 1):
                for p in celula.paragraphs:
                    _texto(p.text, f"tabela {ti} (linha {ri}, coluna {ci})")
    for si, secao in enumerate(doc.sections, 1):
        partes = [("cabeçalho", secao.header), ("rodapé", secao.footer)]
        if secao.different_first_page_header_footer:
            partes += [("cabeçalho da primeira página", secao.first_page_header),
                       ("rodapé da primeira página", secao.first_page_footer)]
        for nome, parte in partes:
            if parte.is_linked_to_previous:
                continue
            for p in parte.paragraphs:
                _texto(p.text, f"{nome} (seção {si})")
    for desenho in doc.element.body.iter(qn("wp:docPr")):
        nome = desenho.get("name") or "imagem"
        alt = (desenho.get("descr") or "").strip()
        if alt:
            _texto(alt, f"imagem '{nome}' (texto alternativo)")
        limitacoes.append(f"imagem '{nome}' — números embutidos nos pixels não conferidos "
                          "mecanicamente; conferir visualmente na folha de contato")
    return achados, limitacoes


def verificar(caminho, saida=None, metricas_csv=None):
    import auditar_texto
    import metricas
    from docx import Document
    from docx.oxml.ns import qn
    doc = Document(caminho)
    erros, avisos = [], []

    tudo = [p.text for p in doc.paragraphs]
    for tabela in doc.tables:
        for linha in tabela.rows:
            tudo += [c.text for c in linha.cells]
    for trecho in sorted({m.group(0) for t in tudo for m in PENDENTES.finditer(t)}):
        erros.append(f"marcador pendente: {trecho}")

    niveis = [n for n in (_nivel(p.style.name) for p in doc.paragraphs) if n]
    if not niveis:
        erros.append("nenhum título com estilo de título: o leitor de tela não consegue navegar")
    anterior = 0
    for n in niveis:
        if n > anterior + 1:
            erros.append(f"título de nível {n} logo depois de nível {anterior}: hierarquia saltada")
        anterior = n

    for desenho in doc.element.body.iter(qn("wp:docPr")):
        alt = (desenho.get("descr") or "").strip()
        if not alt or PADRAO_ARQUIVO.fullmatch(alt):
            erros.append(f"imagem '{desenho.get('name')}' sem texto alternativo (vazio ou nome do arquivo)")

    for i, tabela in enumerate(doc.tables, 1):
        primeira = tabela.rows[0]._tr.trPr if len(tabela.rows) else None
        if primeira is None or primeira.find(qn("w:tblHeader")) is None:
            erros.append(f"tabela {i} sem linha de cabeçalho marcada para repetir")

    erros += _tamanhos_abaixo(doc)

    corpo = _texto_corrido(doc)
    triagem = auditar_texto.analisar("\n\n".join(corpo))
    for item in triagem["vocabulario_vazio"]:
        erros.append(f"vocabulário vazio: '{item['termo']}' ({item['ocorrencias']}x)")
    for item in triagem["avisos"]["frases_longas"]:
        avisos.append(f"frase com {item['palavras']} palavras: '{item['trecho'][:50]}'")
    for item in triagem["avisos"]["paragrafos_longos"]:
        avisos.append(f"parágrafo com {item['frases']} frases: '{item['trecho'][:50]}'")
    for trecho in triagem["avisos"]["paralelismos"]:
        avisos.append(f"paralelismo 'não apenas... mas também': '{trecho[:50]}'")
    for termo, n in sorted(triagem["avisos"]["adjetivos_avaliativos"].items()):
        avisos.append(f"adjetivo avaliativo sem critério: '{termo}' ({n}x)")
    for item in triagem["avisos"]["aberturas_repetidas"]:
        paragrafos = ", ".join(str(p) for p in item["paragrafos"])
        avisos.append(f"aberturas de parágrafo repetidas: '{item['abertura']}' (parágrafos {paragrafos})")

    texto_baixo = " ".join(tudo).lower()
    if "inteligência artificial" not in texto_baixo:
        erros.append("sem declaração de uso de inteligência artificial")
    if "revisão humana: pendente" in texto_baixo:
        avisos.append("revisão humana pendente: registre quem revisou antes da versão final")
    if "minuta" not in texto_baixo:
        avisos.append("sem a palavra MINUTA: confirme que é a versão aprovada")

    props = doc.core_properties
    if not (props.title or "").strip():
        avisos.append("título ausente nas propriedades do arquivo")
    lang = doc.styles.element.find(f"{qn('w:docDefaults')}/{qn('w:rPrDefault')}/{qn('w:rPr')}/{qn('w:lang')}")
    if lang is None or lang.get(qn("w:val")) != "pt-BR":
        avisos.append("idioma padrão do documento não é pt-BR")

    # O confronto inclui títulos, corpo, legendas, tabelas, cabeçalhos, rodapés
    # e texto alternativo de imagens, e compara por valor normalizado ("2,5%"
    # não casa dentro de "12,5%"), unidade e localização, com vínculo à
    # métrica correspondente. Identificadores administrativos (Lei 14.133/2021,
    # processo/SEI, datas) não entram na conferência.
    achados, limitacoes = _extrair_numeros_docx(doc)
    registros, tabela, avisos_tabela = metricas.carregar_registro_e_tabela(caminho, metricas_csv)
    avisos += avisos_tabela
    numeros_conferidos = []
    if registros is None:
        if achados:
            erros.append("origem dos números não conferida: o documento contém números "
                         f"({sorted({r for r, _, _, _ in achados})[:10]}) e não há registro "
                         "de números (.numeros.json)")
        else:
            avisos.append("sem registro de números (.numeros.json): origem dos números não conferida")
    else:
        indice = metricas.registros_por_numero(registros)
        if tabela is not None:
            for divergencia in metricas.conferir_registro_com_tabela(registros, tabela):
                erros.append(f"registro de números diverge da tabela canônica: {divergencia}")
        for trecho, valor, unidade, onde in achados:
            vinculados, unidade_efetiva = metricas.vincular_numero(trecho, valor, unidade, indice)
            if not vinculados:
                erros.append(f"número {trecho} em {onde} sem métrica correspondente no registro de números")
            else:
                numeros_conferidos.append({"numero": trecho, "valor": format(valor, "f"),
                                           "unidade": unidade_efetiva or "sem unidade", "onde": onde,
                                           "metricas": sorted({r.get("metric_id", "") for r in vinculados})})

    renderizacao, folha, paginas = "nao_verificado", None, None
    if saida:
        try:
            import renderizar
            pdf = renderizar.converter(caminho, saida)
            imagens = renderizar.paginas_png(pdf, Path(saida) / "paginas")
            paginas = len(imagens)
            folha = str(renderizar.folha_de_contato(imagens, Path(saida) / "folha-de-contato.png"))
            renderizacao = "verificado"
        except (OSError, RuntimeError, ImportError) as erro:
            avisos.append(f"renderização não verificada: {str(erro)[:120]}")

    return {"ok": not erros, "erros": erros, "avisos": avisos, "paginas": paginas,
            "renderizacao": renderizacao, "folha_de_contato": folha,
            "numeros_conferidos": numeros_conferidos, "limitacoes": limitacoes,
            "contagens": triagem["contagens"],
            "nota": "Conferência mecânica: não avalia argumento, precisão jurídica nem adequação ao pedido."}


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("documento")
    parser.add_argument("--saida", help="pasta para PDF, imagens e folha de contato; sem ela, não renderiza")
    parser.add_argument("--metricas", help="tabela canônica de métricas (CSV); sem ela, procura metricas*.csv ao lado do arquivo")
    args = parser.parse_args()
    try:
        resultado = verificar(args.documento, args.saida, args.metricas)
    except ImportError as erro:
        # Dependência ausente (python-docx, PyMuPDF ou o núcleo):
        # JSON com a mensagem de instalação, sem traceback.
        try:
            import metricas
            mensagem = metricas.mensagem_dependencia(erro)
        except ImportError:
            mensagem = _mensagem_import(erro)
        resultado = {"ok": False, "erros": [mensagem]}
    except (OSError, ValueError, KeyError) as erro:
        resultado = {"ok": False, "erros": [f"{type(erro).__name__}: {erro}"]}
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(0 if resultado["ok"] else 1)


if __name__ == "__main__":
    principal()
