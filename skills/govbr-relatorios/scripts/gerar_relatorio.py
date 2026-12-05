"""Gera um documento Word a partir de um texto em Markdown simples.

A formatação segue o Manual de Redação da Presidência da República (3ª edição):
folha A4; margens de 3 cm à esquerda, 1,5 cm à direita e 2 cm em cima e embaixo;
Calibri 12 pt no corpo, 11 pt em citações e 10 pt em notas e fontes; texto
justificado, espaçamento simples, 6 pt após o parágrafo e recuo de 2,5 cm;
numeração de páginas a partir da segunda; destaque só em negrito.

Recursos de acessibilidade: títulos com os estilos de título do Word, texto
alternativo em toda imagem, linha de cabeçalho repetida nas tabelas e idioma
português do Brasil.

Números do texto entram por referência à tabela de métricas, nunca digitados:
    {{m:metric_id}}      valor com a unidade da tabela
    {{m:metric_id|2}}    o mesmo, com 2 casas decimais
    {{m:metric_id|aprox}} forma aproximada (aprox. 13%)
Os valores inseridos são gravados em <saida>.numeros.json, que o verificador
usa para apontar números digitados à mão. A carga, a formatação e a
resolução das métricas vivem no módulo compartilhado metricas.py (núcleo):
este script não duplica essa lógica. Métrica no título é resolvida ou o
documento é recusado; nunca sai ok:true com {{m:...}} literal no título.

Sintaxe aceita: cabeçalho entre linhas ---; títulos #, ## e ###; parágrafos;
listas com "- " e "1. "; citação com "> "; negrito **x** e itálico *x*;
tabela com | e linha separadora; figura com ![texto alternativo](arquivo);
gráfico em bloco ```grafico com a especificação JSON de grafico.py. Antes de
tabela, figura ou gráfico, uma linha "Tabela: legenda" ou "Figura: legenda";
depois, uma linha "Fonte: ...". Sem a linha de fonte, o documento é recusado.

Uso:
    python gerar_relatorio.py relatorio.md --saida relatorio.docx [--pdf]
Saída: JSON com erros e avisos. Código 0 só se gravou o arquivo.
"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
# grafico e metricas são importados dentro das funções que os usam: se a
# dependência faltar, o ImportError chega a principal() e vira JSON com a
# mensagem de instalação, em vez de traceback na importação do módulo.

TIPOS = {"nota_tecnica": "NOTA TÉCNICA", "relatorio_tecnico": "RELATÓRIO TÉCNICO",
         "diagnostico": "DIAGNÓSTICO", "estudo": "ESTUDO TÉCNICO"}
PADRAO_INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*)")
FONTE = "Calibri"
DECLARACAO_IA = ("Minuta elaborada com apoio de ferramenta de inteligência artificial generativa. "
                 "A responsabilidade pelo conteúdo é de quem produz, revisa e aprova o documento.")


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


def ler_cabecalho(texto):
    """Separa o cabeçalho (chave: valor entre linhas ---) do corpo."""
    linhas = texto.splitlines()
    if not linhas or linhas[0].strip() != "---":
        raise ValueError("o arquivo deve começar com o cabeçalho entre linhas ---")
    fim = next((i for i in range(1, len(linhas)) if linhas[i].strip() == "---"), None)
    if fim is None:
        raise ValueError("cabeçalho sem a linha --- de fechamento")
    campos = {}
    for linha in linhas[1:fim]:
        if linha.strip() and not linha.lstrip().startswith("#"):
            chave, _, valor = linha.partition(":")
            campos[chave.strip()] = valor.strip().strip('"')
    return campos, linhas[fim + 1:]


ESPECIAL = re.compile(r"^(#{1,3}\s|\||>|!\[|```|- |\* |\d+\.\s|(Tabela|Figura|Fonte):)")


def contar_paragrafos(corpo):
    """Parágrafos de texto corrido (fora de títulos, listas, tabelas, figuras e blocos)."""
    total, dentro, em_bloco = 0, False, False
    for linha in corpo:
        bruto = linha.strip()
        if bruto.startswith("```"):
            em_bloco, dentro = not em_bloco, False
            continue
        if em_bloco or not bruto or ESPECIAL.match(bruto):
            dentro = False
            continue
        total += not dentro
        dentro = True
    return total


class Gerador:
    def __init__(self, campos, corpo, base):
        self.campos, self.corpo, self.base = campos, corpo, Path(base)
        self.erros, self.avisos, self.inseridos = [], [], []
        self.tabelas = self.figuras = self.paragrafo = 0
        self.numerar = campos.get("numerar_paragrafos", "sim" if campos.get("tipo") == "nota_tecnica" else "nao") == "sim"
        # Manual de Redação, 5.1.6: numeram-se os parágrafos só quando há três ou mais.
        if self.numerar and contar_paragrafos(corpo) < 3:
            self.numerar = False
        self.metricas = {}
        if campos.get("tipo") not in TIPOS:
            self.erros.append(f"tipo deve ser um de {sorted(TIPOS)}")
        for chave in ("titulo", "orgao", "data"):
            if not campos.get(chave):
                self.erros.append(f"cabeçalho sem {chave}")
        if campos.get("metricas"):
            try:
                import metricas
                self.metricas, pendencias = metricas.carregar_csv(self.base / campos["metricas"])
                self.avisos += [f"tabela de métricas: {p}" for p in pendencias]
            except (OSError, ValueError) as erro:
                self.erros.append(f"tabela de métricas: {erro}")
        # Métrica no título é resolvida ou o documento é recusado: nunca sai
        # ok:true com {{m:...}} literal no título.
        if campos.get("titulo") and "{{m:" in campos["titulo"]:
            import metricas
            titulo, inseridos, erros = metricas.resolver_texto(campos["titulo"], self.metricas, onde="título")
            self.campos["titulo"] = titulo
            self.inseridos += inseridos
            self.erros += erros

    # ---------- documento e estilos ----------
    def _documento(self):
        from docx import Document
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.oxml.ns import qn
        from docx.shared import Cm, Pt, RGBColor
        doc = Document()
        secao = doc.sections[0]
        secao.page_height, secao.page_width = Cm(29.7), Cm(21)
        secao.left_margin, secao.right_margin = Cm(3), Cm(1.5)
        secao.top_margin, secao.bottom_margin = Cm(2), Cm(2)
        secao.different_first_page_header_footer = True
        normal = doc.styles["Normal"]
        normal.font.name, normal.font.size = FONTE, Pt(12)
        normal.font.color.rgb = RGBColor(0, 0, 0)
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONTE)
        formato = normal.paragraph_format
        formato.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        formato.space_after, formato.space_before, formato.line_spacing = Pt(6), Pt(0), 1.0
        for nome, tamanho in (("Heading 1", 14), ("Heading 2", 12), ("Heading 3", 12), ("Title", 16)):
            estilo = doc.styles[nome]
            estilo.font.name, estilo.font.size, estilo.font.bold = FONTE, Pt(tamanho), True
            estilo.font.italic = False
            estilo.font.color.rgb = RGBColor(0, 0, 0)
            estilo.paragraph_format.space_before = Pt(12)
            estilo.paragraph_format.space_after = Pt(6)
            estilo.paragraph_format.keep_with_next = True
            estilo.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        # Idioma do documento: português do Brasil, para corretor e leitor de tela.
        padrao = doc.styles.element.find(qn("w:docDefaults"))
        rpr = padrao.find(qn("w:rPrDefault")).find(qn("w:rPr"))
        lang = rpr.find(qn("w:lang"))
        if lang is None:
            from docx.oxml import OxmlElement
            lang = OxmlElement("w:lang")
            rpr.append(lang)
        for atributo in ("w:val", "w:eastAsia", "w:bidi"):
            lang.set(qn(atributo), "pt-BR")
        props = doc.core_properties
        props.title, props.language = self.campos.get("titulo", ""), "pt-BR"
        props.subject = TIPOS.get(self.campos.get("tipo"), "")
        props.comments = DECLARACAO_IA
        self._rodape(secao)
        return doc

    def _rodape(self, secao):
        """Número da página centralizado, a partir da segunda (primeira página sem número)."""
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from docx.shared import Pt
        p = secao.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.font.size, run.font.name = Pt(10), FONTE
        for tipo, texto in (("begin", None), (None, "PAGE"), ("end", None)):
            if tipo:
                elemento = OxmlElement("w:fldChar")
                elemento.set(qn("w:fldCharType"), tipo)
            else:
                elemento = OxmlElement("w:instrText")
                elemento.set(qn("xml:space"), "preserve")
                elemento.text = texto
            run._r.append(elemento)

    # ---------- texto ----------
    def _metricas_no_texto(self, texto, onde=None):
        """Resolve {{m:...}} pelo módulo compartilhado e registra a inserção."""
        import metricas
        resolvido, inseridos, erros = metricas.resolver_texto(texto, self.metricas, onde=onde)
        self.inseridos += inseridos
        self.erros += erros
        return resolvido

    def _inline(self, paragrafo, texto, tamanho=None, onde=None):
        from docx.shared import Pt
        for parte in PADRAO_INLINE.split(self._metricas_no_texto(texto, onde=onde)):
            if not parte:
                continue
            if parte.startswith("**") and parte.endswith("**"):
                run = paragrafo.add_run(parte[2:-2])
                run.bold = True
            elif parte.startswith("*") and parte.endswith("*"):
                run = paragrafo.add_run(parte[1:-1])
                run.italic = True
            else:
                run = paragrafo.add_run(parte)
            if tamanho:
                run.font.size = Pt(tamanho)
        return paragrafo

    def _paragrafo(self, doc, texto, estilo=None, recuo=True, tamanho=None, numerar=True):
        from docx.shared import Cm
        p = doc.add_paragraph(style=estilo)
        if recuo:
            p.paragraph_format.first_line_indent = Cm(2.5)
        if numerar and self.numerar:
            self.paragrafo += 1
            texto = f"{self.paragrafo}. {texto}"
        return self._inline(p, texto, tamanho, onde="corpo")

    def _legenda(self, doc, rotulo, n, texto):
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Pt
        p = doc.add_paragraph(style="Caption")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.keep_with_next = True
        run = p.add_run(f"{rotulo} {n} – {texto}")
        run.bold, run.italic, run.font.size, run.font.name = True, False, Pt(11), FONTE
        from docx.shared import RGBColor
        run.font.color.rgb = RGBColor(0, 0, 0)

    def _fonte(self, doc, linha):
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        p = self._inline(doc.add_paragraph(), linha, tamanho=10)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT

    # ---------- blocos ----------
    def _tabela(self, doc, linhas):
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from docx.shared import Pt
        celulas = [[c.strip() for c in l.strip().strip("|").split("|")] for l in linhas]
        celulas = [c for c in celulas if not all(re.fullmatch(r":?-{3,}:?", x) for x in c)]
        if len({len(c) for c in celulas}) != 1:
            self.erros.append("tabela com linhas de tamanhos diferentes")
            return
        tabela = doc.add_table(rows=len(celulas), cols=len(celulas[0]))
        tabela.style = "Table Grid"
        for r, linha in enumerate(celulas):
            linha_xml = tabela.rows[r]._tr.get_or_add_trPr()
            nao_quebrar = OxmlElement("w:cantSplit")
            linha_xml.append(nao_quebrar)
            if r == 0:
                cabecalho = OxmlElement("w:tblHeader")
                linha_xml.append(cabecalho)
            for c, valor in enumerate(linha):
                p = tabela.cell(r, c).paragraphs[0]
                p.paragraph_format.first_line_indent = None
                self._inline(p, valor, tamanho=11, onde=f"tabela {self.tabelas}")
                if r == 0:
                    for run in p.runs:
                        run.bold = True
        # Coluna numérica (todas as células abaixo do cabeçalho são números) fica alinhada à direita,
        # inclusive o cabeçalho, para que as casas decimais se alinhem e o rótulo fique sobre os valores.
        padrao = re.compile(r"[-+]?(R\$\s?)?[\d.]+(,\d+)?\s?(%|p\.p\.)?|—|-")
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        for c in range(len(celulas[0])):
            textos = [tabela.cell(r, c).text.strip() for r in range(1, len(celulas))]
            numerica = bool(textos) and all(padrao.fullmatch(x) for x in textos)
            for r in range(len(celulas)):
                tabela.cell(r, c).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT if numerica else WD_ALIGN_PARAGRAPH.LEFT

    def _figura(self, doc, arquivo, alt, largura_cm=15):
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Cm
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = None
        p.paragraph_format.keep_with_next = True
        forma = p.add_run().add_picture(str(arquivo), width=Cm(largura_cm))
        forma._inline.docPr.set("descr", alt)
        forma._inline.docPr.set("title", alt[:120])

    def _identificacao(self, doc):
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Cm, Pt
        c = self.campos
        if c.get("cabecalho_imagem"):
            arquivo = self.base / c["cabecalho_imagem"]
            if not arquivo.is_file() or not c.get("cabecalho_alt"):
                self.erros.append("cabecalho_imagem exige arquivo existente e cabecalho_alt")
            else:
                self._figura(doc, arquivo, c["cabecalho_alt"], largura_cm=2.0)
        for linha in [c.get("orgao"), c.get("unidade")]:
            if linha:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_after = Pt(0)
                p.add_run(linha).bold = True
        doc.add_paragraph()
        cabeca = TIPOS.get(c.get("tipo"), "DOCUMENTO") + (f" Nº {c['numero']}" if c.get("numero") else "")
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.add_run(cabeca).bold = True
        titulo = doc.add_paragraph(c.get("titulo", ""), style="Title")
        titulo.paragraph_format.space_before = Pt(6)
        # O estilo Title do modelo padrão traz um fio colorido embaixo; documento oficial não usa ornamento.
        from docx.oxml.ns import qn
        borda = doc.styles["Title"].element.find(qn("w:pPr"))
        if borda is not None and borda.find(qn("w:pBdr")) is not None:
            borda.remove(borda.find(qn("w:pBdr")))
        for rotulo, chave in (("Processo", "processo"), ("Interessado", "interessado"), ("Data", "data"),
                              ("Versão", "versao")):
            if c.get(chave):
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_after = Pt(0)
                p.add_run(f"{rotulo}: ").bold = True
                p.add_run(c[chave])
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.add_run(c.get("status", "MINUTA – documento sujeito a revisão humana")).bold = True

    def gerar(self, destino, pdf=False):
        doc = self._documento()
        self._identificacao(doc)
        linhas, i = self.corpo, 0
        legenda = None
        with tempfile.TemporaryDirectory() as tmp:
            while i < len(linhas):
                linha = linhas[i].rstrip()
                bruto = linha.strip()
                if not bruto:
                    i += 1
                    continue
                if m := re.match(r"^(#{1,3})\s+(.+)$", bruto):
                    doc.add_heading(m.group(2).strip(), level=len(m.group(1)))
                    i += 1
                elif m := re.match(r"^(Tabela|Figura):\s*(.+)$", bruto):
                    legenda = (m.group(1), m.group(2))
                    i += 1
                elif bruto.startswith("|"):
                    bloco = []
                    while i < len(linhas) and linhas[i].strip().startswith("|"):
                        bloco.append(linhas[i])
                        i += 1
                    self.tabelas += 1
                    if not legenda or legenda[0] != "Tabela":
                        self.erros.append(f"tabela {self.tabelas} sem linha 'Tabela: legenda' antes")
                    self._legenda(doc, "Tabela", self.tabelas, legenda[1] if legenda else "")
                    self._tabela(doc, bloco)
                    i = self._exigir_fonte(doc, linhas, i, f"tabela {self.tabelas}")
                    legenda = None
                elif m := re.match(r"^!\[(.*?)\]\((.+?)\)$", bruto):
                    self.figuras += 1
                    alt, arquivo = m.group(1).strip(), self.base / m.group(2).strip()
                    if not alt:
                        self.erros.append(f"figura {self.figuras} sem texto alternativo")
                    if not arquivo.is_file():
                        self.erros.append(f"figura {self.figuras}: arquivo não encontrado: {m.group(2)}")
                    self._cabecalho_figura(doc, legenda)
                    if alt and arquivo.is_file():
                        self._figura(doc, arquivo, alt)
                    i = self._exigir_fonte(doc, linhas, i + 1, f"figura {self.figuras}")
                    legenda = None
                elif bruto.startswith("```grafico"):
                    fim = next((j for j in range(i + 1, len(linhas)) if linhas[j].strip() == "```"), None)
                    if fim is None:
                        self.erros.append("bloco ```grafico sem fechamento")
                        break
                    self.figuras += 1
                    self._cabecalho_figura(doc, legenda)
                    try:
                        import grafico
                        spec = json.loads("\n".join(linhas[i + 1:fim]))
                        if "metricas" in spec:
                            # Valores lidos da tabela de métricas, como no texto: nada digitado à mão.
                            import metricas
                            faltando = [m for m in spec["metricas"] if m not in self.metricas]
                            if faltando:
                                raise ValueError(f"métricas não encontradas na tabela: {faltando}")
                            ids = spec.pop("metricas")
                            spec["valores"] = [float(self.metricas[m]["value"]) if (self.metricas[m].get("value") or "").strip()
                                               else None for m in ids]
                            for m in ids:
                                linha = self.metricas[m]
                                texto_formatado, exibido = metricas.formatar_metrica(linha)
                                self.inseridos.append({"metric_id": m, "texto": texto_formatado,
                                                       "valor": (linha.get("value") or "").strip(),
                                                       "valor_exibido": format(exibido.normalize(), "f"),
                                                       "unidade": (linha.get("unit") or "").strip(),
                                                       "reference_period": (linha.get("reference_period") or "").strip(),
                                                       "scope": (linha.get("scope") or "").strip(),
                                                       "source_id": (linha.get("source_id") or "").strip(),
                                                       "validation_status": (linha.get("validation_status") or "").strip(),
                                                       "onde": f"figura {self.figuras} (gráfico)"})
                        png = Path(tmp) / f"grafico-{self.figuras}.png"
                        alt = grafico.desenhar(spec, png, 15 / 2.54, 8 / 2.54, self.campos.get("paleta", "neutro"), FONTE, 11)
                        self._figura(doc, png, alt)
                    except (ValueError, KeyError) as erro:
                        self.erros.append(f"gráfico da figura {self.figuras}: {erro}")
                    i = self._exigir_fonte(doc, linhas, fim + 1, f"figura {self.figuras}")
                    legenda = None
                elif bruto.startswith(("- ", "* ")) or re.match(r"^\d+\.\s", bruto):
                    numerada = bool(re.match(r"^\d+\.\s", bruto))
                    while i < len(linhas) and (linhas[i].strip().startswith(("- ", "* ")) or re.match(r"^\d+\.\s", linhas[i].strip())):
                        item = re.sub(r"^(-|\*|\d+\.)\s+", "", linhas[i].strip())
                        p = doc.add_paragraph(style="List Number" if numerada else "List Bullet")
                        self._inline(p, item)
                        i += 1
                elif bruto.startswith(">"):
                    bloco = []
                    while i < len(linhas) and linhas[i].strip().startswith(">"):
                        bloco.append(linhas[i].strip().lstrip(">").strip())
                        i += 1
                    from docx.shared import Cm
                    p = doc.add_paragraph()
                    p.paragraph_format.left_indent = Cm(4)
                    self._inline(p, " ".join(bloco), tamanho=11)
                else:
                    bloco = []
                    while i < len(linhas) and linhas[i].strip() and not ESPECIAL.match(linhas[i].strip()):
                        bloco.append(linhas[i].strip())
                        i += 1
                    if not bloco:
                        self.erros.append(f"linha fora de lugar: {bruto[:60]}")
                        i += 1
                        continue
                    self._paragrafo(doc, " ".join(bloco))
            self._declaracao(doc)
            if self.erros:
                return False
            doc.save(destino)
        if pdf:
            try:
                import renderizar
                self.pdf = str(renderizar.converter(destino, Path(destino).parent))
            except (OSError, RuntimeError, ImportError) as erro:
                self.avisos.append(f"PDF não gerado: {str(erro)[:150]}")
        Path(str(destino) + ".numeros.json").write_text(
            json.dumps(self.inseridos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return True

    def _cabecalho_figura(self, doc, legenda):
        if not legenda or legenda[0] != "Figura":
            self.erros.append(f"figura {self.figuras} sem linha 'Figura: legenda' antes")
        self._legenda(doc, "Figura", self.figuras, legenda[1] if legenda else "")

    def _exigir_fonte(self, doc, linhas, i, nome):
        while i < len(linhas) and not linhas[i].strip():
            i += 1
        if i < len(linhas) and re.match(r"^Fonte:", linhas[i].strip()):
            self._fonte(doc, linhas[i].strip())
            return i + 1
        self.erros.append(f"{nome} sem linha 'Fonte: ...' logo depois")
        return i

    def _declaracao(self, doc):
        """Declaração de uso de IA ao final, conforme o guia de IA generativa do MGI."""
        if any("inteligência artificial" in l.lower() for l in self.corpo if l.strip().startswith("#")):
            return
        doc.add_heading("Uso de inteligência artificial", level=1)
        texto = self.campos.get("declaracao_ia") or DECLARACAO_IA
        self._paragrafo(doc, texto, numerar=False)
        revisao = self.campos.get("revisao_humana", "pendente")
        self._paragrafo(doc, f"Revisão humana: {revisao}.", numerar=False)
        if revisao == "pendente":
            self.avisos.append("revisão humana pendente: registre quem revisou antes da versão final")


def gerar(origem, destino, pdf=False):
    texto = Path(origem).read_text(encoding="utf-8")
    campos, corpo = ler_cabecalho(texto)
    g = Gerador(campos, corpo, Path(origem).resolve().parent)
    gravado = not g.erros and g.gerar(destino, pdf)
    return {"ok": bool(gravado), "arquivo": str(destino) if gravado else None, "pdf": getattr(g, "pdf", None),
            "tabelas": g.tabelas, "figuras": g.figuras, "metricas_inseridas": len(g.inseridos),
            "erros": g.erros, "avisos": g.avisos}


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("origem")
    parser.add_argument("--saida", required=True)
    parser.add_argument("--pdf", action="store_true", help="também gera PDF pelo LibreOffice")
    args = parser.parse_args()
    try:
        resultado = gerar(args.origem, args.saida, args.pdf)
    except ImportError as erro:
        # Dependência ausente (python-docx, matplotlib, Pillow ou o núcleo):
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
