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
  - título abaixo de 32 pt;
  - itens ou palavras acima do limite do perfil (células de tabela não contam;
    a tabela é limitada a 4 colunas e 5 linhas além do cabeçalho);
  - imagem sem texto alternativo; contraste de texto abaixo de 4,5:1;
  - texto fora da área do slide ou sobreposto a outro texto.
Avisos: slide sem notas, tamanho herdado do modelo (não declarado no trecho),
renderização indisponível.

Uso:
    python verificar_apresentacao.py apresentacao.pptx [--perfil gestores] [--saida pasta]
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cores  # noqa: E402

PERFIS = {"gestores": (3, 25), "tecnico": (4, 40), "palestra": (3, 20), "leitura": (5, 60)}
PISO_TITULO, PISO_CORPO, PISO_MINIMO = 32, 22, 14
TRECHO_LONGO = 25
MAX_COLUNAS, MAX_LINHAS = 4, 5
PADRAO_FONTE = re.compile(r"^\s*(fonte|elaboração|nota)\s*:", re.I)
PADRAO_ARQUIVO = re.compile(r"[\w\-. ]+\.(png|jpe?g|gif|bmp|svg|emf|wmf|tiff?|webp)", re.I)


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


def ler_arquivo(caminho, perfil):
    """Leitura estrutural do .pptx, slide a slide."""
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    prs = Presentation(caminho)
    max_itens, max_palavras = PERFIS[perfil]
    relatorio = []
    for n, slide in enumerate(prs.slides, 1):
        erros, avisos = [], []
        fundo, itens, total = cor_fundo(slide), 0, 0
        herdados, permitidos = 0, set()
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
                    if papel in ("rotulo", "celula") or PADRAO_FONTE.match(texto):
                        permitidos.add(normalizar(texto))
                    if papel == "corpo" and not PADRAO_FONTE.match(texto):
                        total += palavras(texto)
                        paragrafos += papel == "corpo"
                    for run in p.runs:
                        tamanho = run.font.size.pt if run.font.size else (p.font.size.pt if p.font.size else None)
                        if tamanho is None:
                            herdados += 1
                        elif papel in ("titulo", "capa") and tamanho < PISO_TITULO:
                            erros.append(f"título em {tamanho:g} pt; piso de {PISO_TITULO} pt")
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
                itens = max(itens, paragrafos)
        if itens > max_itens:
            erros.append(f"{itens} itens de corpo; o perfil {perfil} admite {max_itens}")
        if total > max_palavras:
            erros.append(f"{total} palavras visíveis; o perfil {perfil} admite {max_palavras}")
        if herdados:
            avisos.append(f"{herdados} trecho(s) com tamanho herdado do modelo; conferido só na renderização")
        notas = slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
        if not notas and n > 1:
            avisos.append("slide sem notas do apresentador")
        relatorio.append({"slide": n, "palavras": total, "itens": itens, "erros": sorted(set(erros)), "avisos": avisos,
                          "_permitidos": permitidos})
    return relatorio, prs.slide_width.pt if prs.slide_width else None


def ler_renderizacao(pdf, permitidos_por_pagina=None):
    """Tamanho real dos trechos, texto fora da página e sobreposição, por página.
    Linhas que pertencem a rótulos, células ou linhas de fonte do arquivo podem
    ficar entre 14 e 22 pt mesmo com 25 caracteres ou mais."""
    import pymupdf
    resultado = []
    with pymupdf.open(pdf) as doc:
        for indice, pagina in enumerate(doc):
            lista = permitidos_por_pagina or []
            permitidos = lista[indice] if indice < len(lista) else set()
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
                        if tam < PISO_MINIMO - 0.5:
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


def verificar(caminho, perfil="gestores", saida=None):
    slides, _ = ler_arquivo(caminho, perfil)
    renderizacao = "nao_verificado"
    folha = None
    if saida:
        import renderizar
        try:
            pdf = renderizar.converter(caminho, saida)
            for item, pagina in zip(slides, ler_renderizacao(pdf, [s["_permitidos"] for s in slides])):
                item["menor_fonte_pt"] = pagina["menor_fonte_pt"]
                item["erros"] = sorted(set(item["erros"] + pagina["erros"]))
            imagens = renderizar.paginas_png(pdf, Path(saida) / "slides")
            folha = str(renderizar.folha_de_contato(imagens, Path(saida) / "folha-de-contato.png"))
            renderizacao = "verificado"
        except (OSError, RuntimeError, ImportError) as erro:
            for item in slides:
                item["avisos"].append(f"renderização não verificada: {str(erro)[:120]}")
    for item in slides:
        item.pop("_permitidos", None)
    total_erros = sum(len(s["erros"]) for s in slides)
    return {"ok": total_erros == 0, "perfil": perfil, "slides": len(slides), "erros": total_erros,
            "renderizacao": renderizacao, "folha_de_contato": folha, "por_slide": slides,
            "nota": "Medição é condição necessária: olhe a folha de contato antes de entregar."}


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("apresentacao")
    parser.add_argument("--perfil", default="gestores", choices=sorted(PERFIS))
    parser.add_argument("--saida", help="pasta para PDF, imagens e folha de contato; sem ela, não renderiza")
    args = parser.parse_args()
    try:
        resultado = verificar(args.apresentacao, args.perfil, args.saida)
    except (OSError, ValueError, KeyError) as erro:
        resultado = {"ok": False, "mensagem": f"{type(erro).__name__}: {erro}"}
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(0 if resultado["ok"] else 1)


if __name__ == "__main__":
    principal()
