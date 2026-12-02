"""Confere um relatório ou nota técnica em Word antes da revisão humana.

Serve para documentos gerados pela skill e para qualquer outro .docx.

Erros (código de saída 1):
  - marcador pendente: {{m:...}}, [PREENCHER], [inserir ...], TODO, XXX;
  - título que salta nível (Título 1 seguido de Título 3) ou documento sem títulos
    com estilo de título (leitor de tela não navega);
  - imagem sem texto alternativo, ou com o nome do arquivo no lugar;
  - tabela sem linha de cabeçalho repetida;
  - trecho abaixo de 10 pt;
  - vocabulário vazio (lista de auditar_texto.py);
  - documento sem a declaração de uso de inteligência artificial.
Avisos: idioma diferente de pt-BR, título ausente nas propriedades, ausência de
"MINUTA" (pode já ser a versão final), números digitados fora da tabela de métricas
(quando há <arquivo>.numeros.json), parágrafo ou frase longos, revisão humana pendente.

Com --saida, renderiza pelo LibreOffice e gera uma imagem por página e a folha de
contato para a revisão visual.

Uso:
    python verificar_relatorio.py relatorio.docx [--saida pasta]
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import auditar_texto  # noqa: E402

PENDENTES = re.compile(r"\{\{[^}]*\}\}|\[(?:PREENCHER|inserir|completar|a definir)[^\]]*\]|\bTODO\b|\bXXX\b", re.I)
PADRAO_ARQUIVO = re.compile(r"[\w\-. ]+\.(png|jpe?g|gif|bmp|svg|emf|wmf|tiff?|webp)", re.I)
# Número com vírgula decimal, percentual, valor em reais ou milhar com ponto: o tipo de número que deve vir da tabela.
PADRAO_NUMERO = re.compile(r"(?:R\$\s?)?\d{1,3}(?:\.\d{3})+(?:,\d+)?|(?:R\$\s?)?\d+,\d+\s?%?|\d+\s?%")
PISO_PT = 10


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


def verificar(caminho, saida=None):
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

    menores = set()
    for run in doc.element.body.iter(qn("w:r")):
        tamanho = run.find(f"{qn('w:rPr')}/{qn('w:sz')}")
        texto = "".join(t.text or "" for t in run.iter(qn("w:t"))).strip()
        if tamanho is not None and texto and int(tamanho.get(qn("w:val"))) / 2 < PISO_PT:
            menores.add(f"{int(tamanho.get(qn('w:val'))) / 2:g} pt: '{texto[:30]}'")
    erros += [f"trecho abaixo de {PISO_PT} pt, {m}" for m in sorted(menores)]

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

    origem = Path(str(caminho) + ".numeros.json")
    soltos = []
    if origem.is_file():
        rastreados = {item["texto"] for item in json.loads(origem.read_text(encoding="utf-8"))}
        for texto in corpo:
            for m in PADRAO_NUMERO.finditer(texto):
                if not any(m.group(0) in r or r in m.group(0) for r in rastreados):
                    soltos.append(m.group(0))
        if soltos:
            avisos.append(f"números sem origem na tabela de métricas: {sorted(set(soltos))[:10]}")
    else:
        avisos.append("sem registro de números (.numeros.json): origem dos números não conferida")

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
            "contagens": triagem["contagens"],
            "nota": "Conferência mecânica: não avalia argumento, precisão jurídica nem adequação ao pedido."}


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("documento")
    parser.add_argument("--saida", help="pasta para PDF, imagens e folha de contato; sem ela, não renderiza")
    args = parser.parse_args()
    try:
        resultado = verificar(args.documento, args.saida)
    except (OSError, ValueError, KeyError) as erro:
        resultado = {"ok": False, "erros": [f"{type(erro).__name__}: {erro}"]}
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(0 if resultado["ok"] else 1)


if __name__ == "__main__":
    principal()
