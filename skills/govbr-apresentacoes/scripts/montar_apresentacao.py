"""Monta uma apresentação PowerPoint editável a partir de um roteiro em JSON.

O roteiro (deck.json) descreve contrato, identidade e slides. Antes de gravar
o arquivo, o script confere cada slide e RECUSA o roteiro quando:
  - há itens ou palavras demais para o perfil (densidade);
  - o texto só caberia com fonte abaixo do piso (encaixe medido com a fonte real);
  - um número, gráfico ou tabela não tem fonte;
  - uma imagem não tem texto alternativo;
  - uma cor de texto não alcança contraste de 4,5:1 com o fundo.
A saída é dividir o slide ou cortar texto. A fonte nunca desce abaixo do piso.

Números entram por vínculo com a tabela de métricas (o mesmo módulo
metricas.py do núcleo usado por govbr-relatorios): no deck,
`"metricas": "metricas-publicacao.csv"` e, no texto, `{{m:metric_id}}`; no
slide de número, `"metrica": "metric_id"` no lugar de `"valor"`; no gráfico,
`"metricas": ["id1", "id2"]` no lugar de `"valores"`. O montador resolve os
valores contra o CSV e grava `<saida>.numeros.json` com os valores inseridos.
Métrica ausente recusa o roteiro. Sem a tabela, `{{m:...}}` e `metrica` são
erro; valor literal continua aceito, mas sem registro de origem.

Pisos, na lâmina de 13,33 x 7,5 polegadas: título 32 pt, capa 40 pt, corpo
22 pt, número em destaque 60 pt, célula de tabela 18 pt, rótulo e fonte
14 pt. Gráficos são desenhados no tamanho de uso, com rótulos de 16 pt.

Modos de identidade: `neutro` (sem marca; o produto registra "identidade
visual a confirmar"), `governo_federal` (paleta e tipografia do manual da
Secom) e `orgao` (cores do manual do órgão em `identidade.cores`, exigidas).
Modo desconhecido é erro, não queda silenciosa em neutro.

Uso:
    python montar_apresentacao.py deck.json --saida apresentacao.pptx
Saída: JSON com erros, avisos e medidas por slide. Código 0 só se gravou o arquivo.
"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
# cores, grafico e metricas são importados dentro das funções que os usam: se a
# dependência faltar, o ImportError chega a principal() e vira JSON com a
# mensagem de instalação, em vez de traceback na importação do módulo.

LARGURA, ALTURA = 13.333, 7.5
MARGEM = 0.6
PISO = {"titulo": 32, "capa": 40, "corpo": 22, "celula": 18, "rotulo": 14, "numero": 60}
# Tamanho de partida: o texto cresce até aqui quando sobra espaço e desce até o piso quando falta.
INICIO = {"titulo": 44, "capa": 56, "corpo": 40, "celula": 28, "rotulo": 16, "numero": 120}
PERFIS = {
    # itens por slide, palavras visíveis por slide (fora título e fonte), palavras por item
    "gestores": {"itens": 3, "palavras": 25, "por_item": 15},
    "tecnico": {"itens": 4, "palavras": 40, "por_item": 18},
    "palestra": {"itens": 3, "palavras": 20, "por_item": 12},
    "leitura": {"itens": 5, "palavras": 60, "por_item": 20},
}
LIMITE_TITULO = {"capa": 12, "secao": 8, "afirmacao": 18}
LAYOUTS = ("capa", "secao", "afirmacao", "lista", "numero", "grafico", "comparacao", "tabela", "imagem", "encaminhamentos")
MODOS = ("neutro", "governo_federal", "orgao")
EXIGE_FONTE = ("numero", "grafico", "tabela", "imagem")
TEMAS = {
    "neutro": {"fundo": "#FFFFFF", "texto": "#1F2328", "secundario": "#4A5560", "destaque": "#1B4F9C",
               "fundo_secao": "#1B4F9C", "texto_secao": "#FFFFFF", "fundo_cabecalho": "#E8EDF3", "paleta": "neutro"},
    # Cores do Manual de Uso da Marca do Governo Federal (Secom, v1.3). Texto em Preto-Ébano e
    # Cinza-Hárpia; Azul-Atlântico para destaque. Verde e amarelo não têm contraste para texto.
    "governo_federal": {"fundo": "#FFFFFF", "texto": "#000000", "secundario": "#3C3C3C", "destaque": "#183EFF",
                        "fundo_secao": "#183EFF", "texto_secao": "#FFFFFF", "fundo_cabecalho": "#E9ECFF",
                        "paleta": "governo_federal"},
}
FONTES_ARQUIVO = {
    "Calibri": ["calibri.ttf", "Carlito-Regular.ttf"], "Carlito": ["Carlito-Regular.ttf", "calibri.ttf"],
    "Rawline": ["rawline-regular.ttf", "Rawline-Regular.ttf"], "Arial": ["arial.ttf", "LiberationSans-Regular.ttf"],
}
FONTES_NEGRITO = {
    "Calibri": ["calibrib.ttf", "Carlito-Bold.ttf"], "Carlito": ["Carlito-Bold.ttf", "calibrib.ttf"],
    "Rawline": ["rawline-bold.ttf", "Rawline-Bold.ttf"], "Arial": ["arialbd.ttf", "LiberationSans-Bold.ttf"],
}
PASTAS_FONTES = [Path(r"C:\Windows\Fonts"), Path.home() / "AppData/Local/Microsoft/Windows/Fonts",
                 Path("/usr/share/fonts"), Path("/usr/local/share/fonts"), Path.home() / ".fonts",
                 Path("/Library/Fonts"), Path.home() / "Library/Fonts",
                 Path(r"C:\Program Files\LibreOffice\share\fonts")]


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


class Medidor:
    """Mede a largura do texto com o arquivo da fonte, quando encontrado.
    O negrito é medido com o arquivo do negrito, que é mais largo: medir título em
    negrito com a fonte regular subestima a largura e deixa palavra sozinha na linha.
    Sem o arquivo, usa 0,55 em por caractere (0,6 no negrito), estimativa conservadora."""

    def __init__(self, nome, negrito=False):
        self.nome, self.arquivo, self._cache = nome, None, {}
        self.fator = 0.6 if negrito else 0.55
        tabela = FONTES_NEGRITO if negrito else FONTES_ARQUIVO
        for alvo in tabela.get(nome, [f"{nome}{'bd' if negrito else ''}.ttf"]):
            for pasta in PASTAS_FONTES:
                if pasta.is_dir():
                    achado = next((p for p in pasta.rglob("*") if p.name.lower() == alvo.lower()), None)
                    if achado:
                        self.arquivo = achado
                        return

    def largura(self, texto, pt):
        """Largura em polegadas."""
        if not self.arquivo:
            return len(texto) * self.fator * pt / 72
        if pt not in self._cache:
            from PIL import ImageFont
            self._cache[pt] = ImageFont.truetype(str(self.arquivo), pt * 10)
        return self._cache[pt].getlength(texto) / 10 / 72

    def quebrar(self, texto, pt, largura):
        """Linhas em que o texto é quebrado numa caixa da largura indicada."""
        resultado = []
        for paragrafo in str(texto).split("\n"):
            atual = ""
            for palavra in paragrafo.split():
                tentativa = f"{atual} {palavra}".strip()
                if self.largura(tentativa, pt) <= largura or not atual:
                    atual = tentativa
                else:
                    resultado.append(atual)
                    atual = palavra
            resultado.append(atual)
        return resultado

    def linhas(self, texto, pt, largura):
        return len(self.quebrar(texto, pt, largura))

    def orfa(self, texto, pt, largura):
        """Verdadeiro se a última linha de um texto com várias linhas tem uma palavra só."""
        partes = self.quebrar(texto, pt, largura)
        return len(partes) > 1 and len(partes[-1].split()) == 1


# Mesmo critério de verificar_apresentacao.py para "número com unidade" (pede fonte visível).
NUMERO_COM_UNIDADE = re.compile(r"(?:R\$\s?)?\d[\d.,]*\s?(%|p\.p\.|mil|mi|bi)|R\$\s?\d[\d.,]*", re.I)
PADRAO_NUMERO = re.compile(r"[-+−]?(R\$\s?)?[\d.]+(,\d+)?\s?(%|p\.p\.|mil|mi|bi)?|—|-")


def palavras(texto):
    return len(re.findall(r"\w+(?:[-./,]\w+)*", str(texto)))


def altura_texto(medidor, blocos, pt, largura, entrelinha=1.2, espaco=0.5):
    """Altura em polegadas de uma lista de parágrafos com o mesmo tamanho de fonte."""
    linhas = sum(medidor.linhas(b, pt, largura) for b in blocos)
    return linhas * pt * entrelinha / 72 + max(0, len(blocos) - 1) * pt * espaco / 72, linhas


def encaixar(medidor, blocos, papel, largura, altura, max_linhas=None):
    """Maior tamanho, do inicial até o piso, em que os blocos cabem. None se não cabem no piso.
    Em títulos, evita a palavra sozinha na última linha enquanto houver tamanho acima do piso."""
    cabe = None
    for pt in range(INICIO[papel], PISO[papel] - 1, -2):
        h, linhas = altura_texto(medidor, blocos, pt, largura - 0.2)
        if h <= altura - 0.1 and (max_linhas is None or linhas <= max_linhas):
            cabe = cabe or pt
            if papel not in ("titulo", "capa") or not any(medidor.orfa(b, pt, largura - 0.2) for b in blocos):
                return pt
    return cabe


class Montador:
    def __init__(self, deck, base):
        self.deck, self.base = deck, Path(base)
        self.erros, self.avisos, self.medidas = [], [], []
        contrato = deck.get("contrato", {})
        self.perfil = contrato.get("perfil", "gestores")
        if self.perfil not in PERFIS:
            self.erros.append({"slide": None, "erro": f"perfil desconhecido: {self.perfil}; use {sorted(PERFIS)}"})
            self.perfil = "gestores"
        ident = deck.get("identidade", {})
        self.modo = ident.get("modo", "neutro")
        if self.modo not in MODOS:
            # Modo desconhecido é erro, não queda silenciosa em neutro.
            self.erros.append({"slide": None, "erro": f"modo desconhecido: {self.modo}; use {sorted(MODOS)}"})
            self.modo = "neutro"
        if self.modo == "orgao" and not (ident.get("cores") or {}):
            self.erros.append({"slide": None, "erro": "modo orgao exige cores do manual do órgão "
                               "no campo identidade.cores"})
        if self.modo == "orgao":
            self.avisos.append({"slide": None, "aviso": "modo orgao: confira cores e tipografia "
                                "no manual do órgão antes de entregar"})
        if self.modo == "neutro":
            self.avisos.append({"slide": None, "aviso": "modo neutro: identidade visual a confirmar; "
                                "nenhuma marca aplicada"})
        tema = dict(TEMAS["governo_federal" if self.modo == "governo_federal" else "neutro"])
        tema.update({k: v for k, v in (ident.get("cores") or {}).items() if k in tema})
        self.tema = tema
        self.fonte = ident.get("fonte", "Rawline" if self.modo == "governo_federal" else "Calibri")
        self.medidor = Medidor(self.fonte)
        if not self.medidor.arquivo and self.fonte == "Rawline":
            # Sem o arquivo da Rawline, o encaixe não pode ser medido e quem abrir o arquivo veria outra fonte.
            self.fonte, self.medidor = "Calibri", Medidor("Calibri")
            self.avisos.append({"slide": None, "aviso": "Rawline indisponível: usada Calibri. Instale a família "
                                "Rawline (arquivos da Secom) para seguir o manual da marca"})
        self.medidor_negrito = Medidor(self.fonte, negrito=True)
        if not self.medidor.arquivo:
            self.avisos.append({"slide": None, "aviso": f"fonte {self.fonte} não encontrada nesta máquina; "
                                "encaixe estimado e o PowerPoint de quem abrir pode substituir a fonte"})
        self.logo = ident.get("logo")
        if self.modo != "neutro" and not self.logo:
            self.avisos.append({"slide": None, "aviso": "identidade sem arquivo de marca: nenhuma marca aplicada; "
                                "registre a pendência de identidade visual"})
        self._resolver_metricas()
        self._conferir_contraste()

    def _resolver_metricas(self):
        """Resolve o vínculo de métricas do deck com o módulo compartilhado.

        Carrega a tabela indicada em ``metricas`` e substitui ``{{m:...}}``
        nos textos, ``metrica`` no slide de número e ``metricas`` no gráfico.
        Métrica ausente é erro e o roteiro é recusado. As inserções vão para
        ``self.inseridos`` e depois para <saida>.numeros.json.
        """
        import metricas
        self.metricas, self.inseridos = {}, []
        caminho = self.deck.get("metricas")
        self.usou_metricas = bool(caminho)
        if caminho:
            try:
                self.metricas, pendencias = metricas.carregar_csv(self.base / caminho)
                self.avisos += [{"slide": None, "aviso": f"tabela de métricas: {p}"} for p in pendencias]
            except (OSError, ValueError) as erro:
                self.erros.append({"slide": None, "erro": f"tabela de métricas: {erro}"})
        for i, s in enumerate(self.deck.get("slides") or [], 1):
            for campo in ("titulo", "subtitulo", "apoio", "rotulo", "mensagem"):
                if isinstance(s.get(campo), str) and "{{m:" in s[campo]:
                    resolvido, inseridos, erros = metricas.resolver_texto(
                        s[campo], self.metricas, onde=f"slide {i} ({campo})")
                    s[campo] = resolvido
                    self.inseridos += inseridos
                    self.erros += [{"slide": i, "erro": e} for e in erros]
            for nome_lista, onde in (("itens", "item"),):
                for j, item in enumerate(s.get(nome_lista) or [], 1):
                    if isinstance(item, str) and "{{m:" in item:
                        resolvido, inseridos, erros = metricas.resolver_texto(
                            item, self.metricas, onde=f"slide {i} ({onde} {j})")
                        s[nome_lista][j - 1] = resolvido
                        self.inseridos += inseridos
                        self.erros += [{"slide": i, "erro": e} for e in erros]
            for col in s.get("colunas") or []:
                if isinstance(col.get("titulo"), str) and "{{m:" in col["titulo"]:
                    resolvido, inseridos, erros = metricas.resolver_texto(
                        col["titulo"], self.metricas, onde=f"slide {i} (comparação)")
                    col["titulo"] = resolvido
                    self.inseridos += inseridos
                    self.erros += [{"slide": i, "erro": e} for e in erros]
                for j, item in enumerate(col.get("itens") or [], 1):
                    if isinstance(item, str) and "{{m:" in item:
                        resolvido, inseridos, erros = metricas.resolver_texto(
                            item, self.metricas, onde=f"slide {i} (comparação, item {j})")
                        col["itens"][j - 1] = resolvido
                        self.inseridos += inseridos
                        self.erros += [{"slide": i, "erro": e} for e in erros]
            for r, linha in enumerate(s.get("linhas") or [], 1):
                for c, valor in enumerate(linha):
                    if isinstance(valor, str) and "{{m:" in valor:
                        resolvido, inseridos, erros = metricas.resolver_texto(
                            valor, self.metricas, onde=f"slide {i} (tabela, linha {r})")
                        linha[c] = resolvido
                        self.inseridos += inseridos
                        self.erros += [{"slide": i, "erro": e} for e in erros]
            if "metrica" in s:
                if s.get("layout") != "numero":
                    self.erros.append({"slide": i, "erro": "o campo metrica só vale no layout numero"})
                elif s.get("valor"):
                    self.erros.append({"slide": i, "erro": "informe metrica ou valor, não os dois"})
                else:
                    linha = self.metricas.get(s["metrica"])
                    if linha is None:
                        self.erros.append({"slide": i, "erro": f"métrica não encontrada na tabela: {s['metrica']}"})
                    else:
                        texto, exibido = metricas.formatar_metrica(linha)
                        s["valor"] = texto
                        self.inseridos.append({"metric_id": s["metrica"], "texto": texto,
                                               "valor": (linha.get("value") or "").strip(),
                                               "valor_exibido": format(exibido.normalize(), "f"),
                                               "unidade": (linha.get("unit") or "").strip(),
                                               "reference_period": (linha.get("reference_period") or "").strip(),
                                               "scope": (linha.get("scope") or "").strip(),
                                               "source_id": (linha.get("source_id") or "").strip(),
                                               "validation_status": (linha.get("validation_status") or "").strip(),
                                               "onde": f"slide {i} (valor)"})
            grafico = s.get("grafico")
            if isinstance(grafico, dict) and "metricas" in grafico:
                ids = grafico.pop("metricas")
                faltando = [m for m in ids if m not in self.metricas]
                if faltando:
                    self.erros.append({"slide": i, "erro": f"métricas não encontradas na tabela: {faltando}"})
                else:
                    grafico["valores"] = [float(self.metricas[m]["value"])
                                          if (self.metricas[m].get("value") or "").strip() else None for m in ids]
                    for m in ids:
                        linha = self.metricas[m]
                        texto, exibido = metricas.formatar_metrica(linha)
                        self.inseridos.append({"metric_id": m, "texto": texto,
                                               "valor": (linha.get("value") or "").strip(),
                                               "valor_exibido": format(exibido.normalize(), "f"),
                                               "unidade": (linha.get("unit") or "").strip(),
                                               "reference_period": (linha.get("reference_period") or "").strip(),
                                               "scope": (linha.get("scope") or "").strip(),
                                               "source_id": (linha.get("source_id") or "").strip(),
                                               "validation_status": (linha.get("validation_status") or "").strip(),
                                               "onde": f"slide {i} (gráfico)"})

    def _conferir_contraste(self):
        import cores
        for texto, fundo in (("texto", "fundo"), ("secundario", "fundo"), ("destaque", "fundo"),
                             ("texto_secao", "fundo_secao"), ("texto", "fundo_cabecalho")):
            razao = cores.contraste(self.tema[texto], self.tema[fundo])
            if razao < cores.TEXTO_MINIMO:
                self.erros.append({"slide": None, "erro": f"contraste {razao}:1 entre {texto} e {fundo}; mínimo 4,5:1"})

    # ---------- conferência ----------
    def conferir(self):
        slides = self.deck.get("slides") or []
        if not slides:
            self.erros.append({"slide": None, "erro": "roteiro sem slides"})
        limites = PERFIS[self.perfil]
        anteriores = []
        for i, s in enumerate(slides, 1):
            layout = s.get("layout")
            if layout not in LAYOUTS:
                self.erros.append({"slide": i, "erro": f"layout desconhecido: {layout}; use {LAYOUTS}"})
                continue
            titulo = s.get("titulo", "")
            if not titulo:
                self.erros.append({"slide": i, "erro": "slide sem título"})
            if palavras(titulo) > LIMITE_TITULO.get(layout, 14):
                self.erros.append({"slide": i, "erro": f"título com {palavras(titulo)} palavras; limite "
                                   f"{LIMITE_TITULO.get(layout, 14)}. Encurte a afirmação"})
            itens = s.get("itens") or []
            if layout in ("lista", "encaminhamentos"):
                if not itens:
                    self.erros.append({"slide": i, "erro": "lista sem itens"})
                if len(itens) > limites["itens"]:
                    self.erros.append({"slide": i, "erro": f"{len(itens)} itens; o perfil {self.perfil} admite "
                                       f"{limites['itens']}. Divida o slide ou corte itens"})
                for j, item in enumerate(itens, 1):
                    if palavras(item) > limites["por_item"]:
                        self.erros.append({"slide": i, "erro": f"item {j} com {palavras(item)} palavras; limite "
                                           f"{limites['por_item']}. Leve o detalhe para as notas"})
            visiveis = sum(palavras(x) for x in self._textos_corpo(s))
            if visiveis > limites["palavras"]:
                self.erros.append({"slide": i, "erro": f"{visiveis} palavras visíveis; o perfil {self.perfil} "
                                   f"admite {limites['palavras']}. Leve o detalhe para as notas ou divida o slide"})
            if layout == "capa" and any(NUMERO_COM_UNIDADE.search(str(s.get(c) or "")) for c in ("titulo", "subtitulo")):
                # O rodapé da capa é de órgão e data; número com unidade pede fonte visível.
                self.erros.append({"slide": i, "erro": "capa com número e unidade; leve o número para um slide "
                                   "de conteúdo com fonte (numero, afirmacao ou grafico)"})
            if layout in EXIGE_FONTE and not s.get("fonte"):
                self.erros.append({"slide": i, "erro": f"layout {layout} exige o campo fonte (origem e data do dado)"})
            if layout == "imagem":
                if not s.get("alt"):
                    self.erros.append({"slide": i, "erro": "imagem sem texto alternativo (campo alt)"})
                if not s.get("imagem") or not (self.base / s["imagem"]).is_file():
                    self.erros.append({"slide": i, "erro": f"arquivo de imagem não encontrado: {s.get('imagem')}"})
            if layout == "grafico":
                try:
                    import grafico
                    grafico.validar(s.get("grafico") or {})
                except ValueError as erro:
                    self.erros.append({"slide": i, "erro": f"gráfico: {erro}"})
            if layout == "tabela":
                cab, linhas = s.get("cabecalho") or [], s.get("linhas") or []
                if not cab or len(cab) > 4 or len(linhas) > 5 or any(len(l) != len(cab) for l in linhas):
                    self.erros.append({"slide": i, "erro": "tabela com até 4 colunas e 5 linhas, todas do tamanho "
                                       "do cabeçalho. Tabela maior vai para o anexo ou para o relatório"})
            if layout == "comparacao":
                cols = s.get("colunas") or []
                if len(cols) != 2 or any(len(c.get("itens") or []) > 3 for c in cols):
                    self.erros.append({"slide": i, "erro": "comparação com 2 colunas e até 3 itens em cada"})
            if layout == "numero" and not s.get("valor"):
                self.erros.append({"slide": i, "erro": "layout numero exige o campo valor"})
            if not s.get("notas") and layout not in ("capa", "secao"):
                self.avisos.append({"slide": i, "aviso": "sem notas do apresentador; o detalhe que saiu do slide vai nas notas"})
            if anteriores[-2:] == [layout, layout] and layout not in ("secao",):
                self.avisos.append({"slide": i, "aviso": f"terceiro slide seguido com layout {layout}; varie a forma"})
            anteriores.append(layout)
        duracao = self.deck.get("contrato", {}).get("duracao_min")
        minutos = sum(s.get("minutos", 0) for s in slides)
        if duracao and minutos > duracao * 0.9:
            self.avisos.append({"slide": None, "aviso": f"tempo previsto ({minutos} min) passa de 90% da duração ({duracao} min)"})
        return not self.erros

    @staticmethod
    def _textos_corpo(s):
        textos = list(s.get("itens") or [])
        for campo in ("subtitulo", "apoio", "rotulo", "mensagem"):
            if s.get(campo):
                textos.append(s[campo])
        for c in s.get("colunas") or []:
            textos += [c.get("titulo", "")] + list(c.get("itens") or [])
        for linha in (s.get("linhas") or []):
            textos += [str(x) for x in linha]
        return textos

    # ---------- montagem ----------
    def montar(self, destino):
        from pptx import Presentation
        from pptx.util import Inches
        prs = Presentation()
        prs.slide_width, prs.slide_height = Inches(LARGURA), Inches(ALTURA)
        self.prs, self.vazio = prs, prs.slide_layouts[6]
        prs.core_properties.title = self.deck.get("contrato", {}).get("titulo", "")
        prs.core_properties.language = "pt-BR"
        comentarios = "Minuta gerada com apoio de inteligência artificial; requer revisão humana."
        if self.modo == "neutro":
            comentarios += " Identidade visual a confirmar."
        prs.core_properties.comments = comentarios
        with tempfile.TemporaryDirectory() as tmp:
            self.tmp = Path(tmp)
            for i, s in enumerate(self.deck["slides"], 1):
                self.indice = i
                slide = prs.slides.add_slide(self.vazio)
                getattr(self, f"_l_{s['layout'].replace('-', '_')}")(slide, s)
                notas = s.get("notas", "")
                if self.modo == "neutro" and s.get("layout") == "capa":
                    notas = f"{notas}\n\nIdentidade visual a confirmar: modo neutro, sem marca.".strip()
                if s.get("fonte"):
                    notas = f"{notas}\n\nFonte: {s['fonte']}".strip()
                if notas:
                    slide.notes_slide.notes_text_frame.text = notas
            if self.erros:
                return False
            prs.save(destino)
        if self.usou_metricas:
            Path(str(destino) + ".numeros.json").write_text(
                json.dumps(self.inseridos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return True

    # caixas e texto
    def _fundo(self, slide, cor):
        from pptx.dml.color import RGBColor
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = RGBColor.from_string(cor.lstrip("#"))

    def _caixa(self, slide, papel, blocos, x, y, w, h, cor=None, negrito=False, alinhar="esquerda",
               max_linhas=None, marcador=False, tamanho=None, vertical="topo"):
        from pptx.dml.color import RGBColor
        from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
        from pptx.util import Inches, Pt
        blocos = [str(b) for b in blocos if str(b).strip()]
        medidor = self.medidor_negrito if negrito else self.medidor
        pt = tamanho or encaixar(medidor, [("•  " + b) if marcador else b for b in blocos], papel, w, h, max_linhas)
        if pt is None:
            self.erros.append({"slide": self.indice, "erro": f"o texto ({papel}) não cabe com fonte de {PISO[papel]} pt; "
                               "corte texto ou divida o slide"})
            pt = PISO[papel]
        caixa = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        caixa.name = f"govbr:{papel}"
        tf = caixa.text_frame
        tf.word_wrap, tf.auto_size = True, MSO_AUTO_SIZE.NONE
        tf.vertical_anchor = {"topo": MSO_ANCHOR.TOP, "meio": MSO_ANCHOR.MIDDLE, "base": MSO_ANCHOR.BOTTOM}[vertical]
        for m in ("margin_left", "margin_right"):
            setattr(tf, m, Inches(0.1))
        for j, texto in enumerate(blocos):
            p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
            p.alignment = {"esquerda": PP_ALIGN.LEFT, "centro": PP_ALIGN.CENTER}[alinhar]
            p.space_after = Pt(pt * 0.5)
            p.line_spacing = 1.1
            run = p.add_run()
            run.text = ("•  " + texto) if marcador else texto
            run.font.size, run.font.name, run.font.bold = Pt(pt), self.fonte, negrito
            run.font.color.rgb = RGBColor.from_string((cor or self.tema["texto"]).lstrip("#"))
        self.medidas.append({"slide": self.indice, "papel": papel, "pt": pt})
        return caixa

    def _titulo(self, slide, s, y=0.4, h=1.5):
        return self._caixa(slide, "titulo", [s["titulo"]], MARGEM, y, LARGURA - 2 * MARGEM, h,
                           negrito=True, max_linhas=2, vertical="base")

    def _rodape_fonte(self, slide, s, reservar_marca=False, cor=None):
        """Linha de fonte visível no slide. Vale para qualquer layout que receba o campo fonte.
        Até duas linhas de 14 pt entre 6,8 e 7,42 polegadas, abaixo do corpo (que termina em 6,7)."""
        if s.get("fonte"):
            largura = LARGURA - 2 * MARGEM - (3.0 if reservar_marca and self.logo else 0)
            self._caixa(slide, "rotulo", [f"Fonte: {s['fonte']}"], MARGEM, 6.8, largura, 0.62,
                        cor=cor or self.tema["secundario"], max_linhas=2)

    def _imagem(self, slide, arquivo, x, y, w, h, alt):
        from PIL import Image
        from pptx.util import Inches
        with Image.open(arquivo) as im:
            proporcao = im.width / im.height
        lw, lh = (w, w / proporcao) if w / proporcao <= h else (h * proporcao, h)
        foto = slide.shapes.add_picture(str(arquivo), Inches(x + (w - lw) / 2), Inches(y + (h - lh) / 2), Inches(lw), Inches(lh))
        foto._element.nvPicPr.cNvPr.set("descr", alt)
        foto.name = "govbr:imagem"
        return foto

    def _marca(self, slide):
        if not self.logo:
            return
        arquivo = self.base / self.logo
        if not arquivo.is_file():
            self.erros.append({"slide": self.indice, "erro": f"arquivo da marca não encontrado: {self.logo}"})
            return
        # 1,39 polegada = 200 px numa lâmina de 1920 px: mínimo digital do manual da marca da Secom.
        self._imagem(slide, arquivo, LARGURA - MARGEM - 2.6, ALTURA - 1.45, 2.6, 1.0,
                     self.deck.get("identidade", {}).get("alt_marca", "Marca institucional"))

    # layouts
    def _l_capa(self, slide, s):
        from pptx.dml.color import RGBColor
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.util import Inches
        self._caixa(slide, "capa", [s["titulo"]], MARGEM, 0.9, LARGURA - 2 * MARGEM, 3.0, negrito=True,
                    max_linhas=3, vertical="base")
        fio = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(MARGEM + 0.1), Inches(4.1), Inches(2.0), Inches(0.08))
        fio.name = "govbr:fio"
        fio.fill.solid()
        fio.fill.fore_color.rgb = RGBColor.from_string(self.tema["destaque"].lstrip("#"))
        fio.line.fill.background()
        if s.get("subtitulo"):
            self._caixa(slide, "corpo", [s["subtitulo"]], MARGEM, 4.35, LARGURA - 2 * MARGEM - 3.0, 1.2,
                        cor=self.tema["secundario"], max_linhas=2)
        rodape = " · ".join(filter(None, (s.get("orgao"), s.get("data"))))
        if rodape:
            self._caixa(slide, "rotulo", [rodape], MARGEM, 6.3, LARGURA - 2 * MARGEM - 3.0, 0.6,
                        cor=self.tema["secundario"], tamanho=18, max_linhas=1)
        self._marca(slide)

    def _l_secao(self, slide, s):
        self._fundo(slide, self.tema["fundo_secao"])
        self._caixa(slide, "titulo", [s["titulo"]], MARGEM, 2.4, LARGURA - 2 * MARGEM, 2.7, negrito=True,
                    cor=self.tema["texto_secao"], max_linhas=2, vertical="meio")
        self._rodape_fonte(slide, s, cor=self.tema["texto_secao"])

    def _l_afirmacao(self, slide, s):
        self._caixa(slide, "titulo", [s["titulo"]], MARGEM + 0.4, 1.2, LARGURA - 2 * MARGEM - 0.8, 3.4, negrito=True,
                    max_linhas=4, vertical="base")
        if s.get("apoio"):
            self._caixa(slide, "corpo", [s["apoio"]], MARGEM + 0.4, 4.8, LARGURA - 2 * MARGEM - 0.8, 1.8,
                        cor=self.tema["secundario"])
        self._rodape_fonte(slide, s)

    def _l_lista(self, slide, s):
        self._titulo(slide, s)
        self._caixa(slide, "corpo", s["itens"], MARGEM, 2.0, LARGURA - 2 * MARGEM, 4.7, marcador=True)
        self._rodape_fonte(slide, s)

    def _l_encaminhamentos(self, slide, s):
        self._titulo(slide, s)
        itens = [f"{k}. {t}" for k, t in enumerate(s["itens"], 1)]
        self._caixa(slide, "corpo", itens, MARGEM, 2.0, LARGURA - 2 * MARGEM, 4.7)
        self._rodape_fonte(slide, s, reservar_marca=True)
        self._marca(slide)

    def _l_numero(self, slide, s):
        self._titulo(slide, s)
        self._caixa(slide, "numero", [s["valor"]], MARGEM, 2.1, LARGURA - 2 * MARGEM, 2.4, negrito=True,
                    cor=self.tema["destaque"], max_linhas=1, vertical="meio")
        if s.get("rotulo"):
            self._caixa(slide, "corpo", [s["rotulo"]], MARGEM, 4.6, LARGURA - 2 * MARGEM, 1.9)
        self._rodape_fonte(slide, s)

    def _l_grafico(self, slide, s):
        self._titulo(slide, s)
        w = 8.4 if s.get("mensagem") else LARGURA - 2 * MARGEM
        png = self.tmp / f"grafico-{self.indice}.png"
        try:
            import grafico
            alt = grafico.desenhar(s["grafico"], png, w, 4.7, self.tema["paleta"], tamanho=18)
            self._imagem(slide, png, MARGEM, 2.0, w, 4.7, s.get("alt") or alt)
        except ValueError as erro:
            self.erros.append({"slide": self.indice, "erro": f"gráfico: {erro}"})
        if s.get("mensagem"):
            self._caixa(slide, "corpo", [s["mensagem"]], MARGEM + w + 0.3, 2.2, LARGURA - 2 * MARGEM - w - 0.3, 4.3,
                        vertical="meio")
        self._rodape_fonte(slide, s)

    def _l_comparacao(self, slide, s):
        self._titulo(slide, s)
        w = (LARGURA - 2 * MARGEM - 0.4) / 2
        for k, col in enumerate(s["colunas"]):
            x = MARGEM + k * (w + 0.4)
            self._caixa(slide, "corpo", [col.get("titulo", "")], x, 2.0, w, 0.9, negrito=True, cor=self.tema["destaque"],
                        max_linhas=1)
            self._caixa(slide, "corpo", col.get("itens") or [], x, 2.95, w, 3.75, marcador=True)
        self._rodape_fonte(slide, s)

    def _l_tabela(self, slide, s):
        from pptx.dml.color import RGBColor
        from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
        from pptx.util import Inches, Pt
        self._titulo(slide, s)
        cab, linhas = s["cabecalho"], s["linhas"]
        w, h = LARGURA - 2 * MARGEM, 4.6
        col_w = w / len(cab)
        textos = [str(c) for c in cab] + [str(c) for l in linhas for c in l]
        pt, alturas, larguras = None, [], [col_w] * len(cab)
        for tam in range(INICIO["celula"], PISO["celula"] - 1, -2):
            # Largura de cada coluna pelo texto mais longo; a sobra é repartida por igual.
            # Se o texto não cabe em uma linha por célula, as colunas ficam iguais e o texto quebra.
            naturais = [max(self.medidor_negrito.largura(str(row[c]), tam) for row in [cab] + linhas) + 0.3
                        for c in range(len(cab))]
            larguras = ([n + (w - sum(naturais)) / len(cab) for n in naturais] if sum(naturais) <= w
                        else [col_w] * len(cab))
            alturas = [max(self.medidor_negrito.linhas(str(v), tam, larguras[c] - 0.25) for c, v in enumerate(row))
                       * tam * 1.25 / 72 + 0.2 for row in [cab] + linhas]
            if sum(alturas) <= h:
                pt = tam
                break
        # Altura de linha pelo conteúdo, com mínimo de 0,75 pol.: a tabela respira sem ser esticada até o rodapé.
        alturas = [max(a, 0.75) for a in alturas]
        h = min(h, sum(alturas))
        numericas = [all(PADRAO_NUMERO.fullmatch(str(l[c]).strip()) for l in linhas) for c in range(len(cab))]
        if pt is None:
            self.erros.append({"slide": self.indice, "erro": "tabela não cabe com fonte de 18 pt; reduza o texto das células"})
            pt = PISO["celula"]
        forma = slide.shapes.add_table(len(linhas) + 1, len(cab), Inches(MARGEM), Inches(2.2), Inches(w), Inches(h))
        forma.name = "govbr:celula"
        tabela = forma.table
        for r, altura in enumerate(alturas):
            tabela.rows[r].height = Inches(altura)
        for c, largura in enumerate(larguras):
            tabela.columns[c].width = Inches(largura)
        for r, row in enumerate([cab] + linhas):
            for c, valor in enumerate(row):
                celula = tabela.cell(r, c)
                celula.text = str(valor)
                celula.fill.solid()
                celula.fill.fore_color.rgb = RGBColor.from_string((self.tema["fundo_cabecalho"] if r == 0 else self.tema["fundo"]).lstrip("#"))
                celula.vertical_anchor = MSO_ANCHOR.MIDDLE
                for p in celula.text_frame.paragraphs:
                    # Coluna numérica à direita, cabeçalho incluído, para alinhar as casas decimais.
                    p.alignment = PP_ALIGN.RIGHT if numericas[c] else PP_ALIGN.LEFT
                    for run in p.runs:
                        run.font.size, run.font.name, run.font.bold = Pt(pt), self.fonte, r == 0
                        run.font.color.rgb = RGBColor.from_string(self.tema["texto"].lstrip("#"))
        self.medidas.append({"slide": self.indice, "papel": "celula", "pt": pt})
        self._rodape_fonte(slide, s)

    def _l_imagem(self, slide, s):
        self._titulo(slide, s)
        if s.get("imagem") and (self.base / s["imagem"]).is_file():
            self._imagem(slide, self.base / s["imagem"], MARGEM, 2.0, LARGURA - 2 * MARGEM, 4.7, s.get("alt", ""))
        self._rodape_fonte(slide, s)


def montar(deck, base, destino):
    m = Montador(deck, base)
    gravado = m.conferir() and m.montar(destino)
    return {"ok": bool(gravado), "arquivo": str(destino) if gravado else None, "perfil": m.perfil,
            "slides": len(deck.get("slides") or []), "erros": m.erros, "avisos": m.avisos,
            "menor_fonte_pt": min((x["pt"] for x in m.medidas), default=None), "medidas": m.medidas,
            "numeros_json": str(destino) + ".numeros.json" if gravado and m.usou_metricas else None,
            "metricas_inseridas": len(m.inseridos),
            "nota": "Encaixe medido com a fonte; confira o resultado renderizado com verificar_apresentacao.py."}


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("deck")
    parser.add_argument("--saida", required=True)
    args = parser.parse_args()
    try:
        deck = json.loads(Path(args.deck).read_text(encoding="utf-8"))
        resultado = montar(deck, Path(args.deck).resolve().parent, args.saida)
    except ImportError as erro:
        # Dependência ausente (python-pptx, matplotlib, Pillow ou o núcleo):
        # JSON com a mensagem de instalação, sem traceback.
        try:
            import metricas
            mensagem = metricas.mensagem_dependencia(erro)
        except ImportError:
            mensagem = _mensagem_import(erro)
        resultado = {"ok": False, "erros": [{"slide": None, "erro": mensagem}]}
    except (OSError, ValueError, KeyError) as erro:
        resultado = {"ok": False, "erros": [{"slide": None, "erro": f"{type(erro).__name__}: {erro}"}]}
    resultado.pop("medidas", None) if resultado.get("ok") else None
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(0 if resultado["ok"] else 1)


if __name__ == "__main__":
    principal()
