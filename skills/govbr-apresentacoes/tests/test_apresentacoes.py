"""Testes do montador e do verificador de apresentações. Sem rede.
Os testes de renderização rodam só onde o LibreOffice está instalado."""
import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import montar_apresentacao as m  # noqa: E402
import renderizar  # noqa: E402
import verificar_apresentacao as v  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]

BASE = {
    "contrato": {"titulo": "Teste", "perfil": "gestores", "duracao_min": 10},
    "identidade": {"modo": "neutro"},
    "slides": [
        {"layout": "capa", "titulo": "Execução do custeio em 2025", "subtitulo": "Subsídio para decisão", "orgao": "Unidade sintética"},
        {"layout": "lista", "titulo": "Três efeitos sobre o custeio", "itens": ["Contratos reajustados", "Energia mais cara", "Pressão no semestre"], "notas": "1 min."},
        {"layout": "numero", "titulo": "Variação no trimestre", "valor": "2,03%", "rotulo": "Soma das variações mensais", "fonte": "Dado sintético", "notas": "1 min."},
        {"layout": "grafico", "titulo": "A alta concentrou-se em fevereiro", "fonte": "Dado sintético", "notas": "1 min.",
         "grafico": {"tipo": "barras", "rotulos": ["jan", "fev", "mar"], "valores": [0.16, 1.31, 0.56], "unidade": "%", "casas": 2}},
        {"layout": "tabela", "titulo": "Execução por grupo", "fonte": "Dado sintético", "notas": "1 min.",
         "cabecalho": ["Grupo", "Pago"], "linhas": [["Pessoal", "R$ 10"], ["Custeio", "R$ 5"]]},
        {"layout": "comparacao", "titulo": "Duas opções de recomposição", "notas": "1 min.",
         "colunas": [{"titulo": "Opção A", "itens": ["Menor custo", "Prazo curto"]}, {"titulo": "Opção B", "itens": ["Maior cobertura", "Prazo longo"]}]},
        {"layout": "encaminhamentos", "titulo": "Decisões solicitadas", "itens": ["Autorizar estudo", "Priorizar contratos"], "notas": "1 min."},
    ],
}


class Montador(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def montar(self, deck):
        return m.montar(deck, self.dir, self.dir / "saida.pptx")

    def erros(self, deck):
        return " | ".join(e["erro"] for e in self.montar(deck)["erros"])

    def deck(self, **slide):
        d = copy.deepcopy(BASE)
        d["slides"] = [dict(d["slides"][1], **slide)]
        return d

    def test_roteiro_valido_gera_arquivo_sem_fonte_abaixo_do_piso(self):
        r = self.montar(copy.deepcopy(BASE))
        self.assertTrue(r["ok"], r["erros"])
        self.assertTrue((self.dir / "saida.pptx").is_file())
        self.assertGreaterEqual(r["menor_fonte_pt"], m.PISO["rotulo"])
        corpo = [x["pt"] for x in r["medidas"] if x["papel"] == "corpo"]
        self.assertGreaterEqual(min(corpo), m.PISO["corpo"])

    def test_itens_demais_para_o_perfil(self):
        self.assertIn("4 itens", self.erros(self.deck(itens=["Um", "Dois", "Três", "Quatro"])))

    def test_item_longo(self):
        self.assertIn("item 1 com", self.erros(self.deck(itens=[" ".join(["palavra"] * 16)])))

    def test_palavras_demais_no_slide(self):
        itens = [" ".join(["palavra"] * 10)] * 3
        self.assertIn("palavras visíveis", self.erros(self.deck(itens=itens)))

    def test_perfil_leitura_admite_mais_texto(self):
        d = self.deck(itens=["Um", "Dois", "Três", "Quatro"])
        d["contrato"]["perfil"] = "leitura"
        self.assertTrue(self.montar(d)["ok"])

    def test_layouts_de_texto_mostram_a_fonte_no_slide(self):
        """Regressão (avaliação de 7/12/2026): lista, afirmação, comparação e
        encaminhamentos gravavam a fonte só nas notas."""
        from pptx import Presentation
        d = copy.deepcopy(BASE)
        lista = dict(d["slides"][1], itens=["Inflação de 1,31% em fevereiro", "Energia mais cara", "Pressão no semestre"])
        afirmacao = {"layout": "afirmacao", "titulo": "Fevereiro concentrou a alta", "apoio": "Foram 1,31% no mês.",
                     "notas": "1 min."}
        comparacao = copy.deepcopy(d["slides"][5])
        comparacao["colunas"][0]["itens"] = ["Custo de 2% ao ano", "Prazo curto"]
        encaminhamentos = dict(d["slides"][6], itens=["Recompor 2% do custeio", "Priorizar contratos"])
        d["slides"] = [d["slides"][0]] + [dict(s, fonte="IBGE, tabela 1737") for s in
                                          (lista, afirmacao, comparacao, encaminhamentos)]
        r = self.montar(d)
        self.assertTrue(r["ok"], r["erros"])
        prs = Presentation(self.dir / "saida.pptx")
        for numero, slide in enumerate(list(prs.slides)[1:], start=2):
            visiveis = [s.text_frame.text for s in slide.shapes if s.has_text_frame]
            self.assertIn("Fonte: IBGE, tabela 1737", visiveis, f"slide {numero}")
        verificado = v.verificar(self.dir / "saida.pptx", "gestores")
        self.assertTrue(verificado["ok"], verificado["por_slide"])

    def test_secao_com_numero_mostra_a_fonte(self):
        """Regressão (revisão de 7/12/2026): seção com número e fonte reprovava no verificador."""
        d = copy.deepcopy(BASE)
        d["slides"] = [d["slides"][0], {"layout": "secao", "titulo": "Inflação de 1,31% em fevereiro",
                                        "fonte": "IBGE, tabela 1737"}]
        r = self.montar(d)
        self.assertTrue(r["ok"], r["erros"])
        verificado = v.verificar(self.dir / "saida.pptx", "gestores")
        self.assertTrue(verificado["ok"], verificado["por_slide"])

    def test_capa_com_numero_e_recusada_na_montagem(self):
        d = copy.deepcopy(BASE)
        d["slides"] = [dict(d["slides"][0], subtitulo="Alta de 2,03% no trimestre")]
        self.assertIn("capa com número e unidade", self.erros(d))

    def test_encaminhamentos_com_marca_e_fonte_longa(self):
        from PIL import Image
        from pptx import Presentation
        Image.new("RGB", (600, 200), "white").save(self.dir / "marca.png")
        d = copy.deepcopy(BASE)
        d["identidade"] = {"modo": "governo_federal", "logo": "marca.png", "alt_marca": "Marca"}
        fonte = ("IBGE, Sistema IBGE de Recuperação Automática (SIDRA), tabela 1737, IPCA, variação mensal, "
                 "consulta em 7 de dezembro de 2026")
        d["slides"] = [d["slides"][0], dict(d["slides"][6], itens=["Recompor 2% do custeio", "Priorizar contratos"],
                                            fonte=fonte)]
        r = self.montar(d)
        self.assertTrue(r["ok"], r["erros"])
        slide = Presentation(self.dir / "saida.pptx").slides[1]
        rodape = next(s for s in slide.shapes if s.has_text_frame and s.text_frame.text.startswith("Fonte:"))
        marca = next(s for s in slide.shapes if s.name == "govbr:imagem")
        self.assertLessEqual(rodape.left + rodape.width, marca.left)
        self.assertLessEqual(rodape.top + rodape.height, 7.5 * 914400)

    def test_numero_sem_fonte_e_recusado(self):
        d = copy.deepcopy(BASE)
        d["slides"] = [dict(d["slides"][2], fonte="")]
        self.assertIn("exige o campo fonte", self.erros(d))

    def test_imagem_sem_texto_alternativo(self):
        d = copy.deepcopy(BASE)
        d["slides"] = [{"layout": "imagem", "titulo": "Obra concluída", "imagem": "nao-existe.png", "fonte": "Acervo"}]
        texto = self.erros(d)
        self.assertIn("texto alternativo", texto)
        self.assertIn("não encontrado", texto)

    def test_contraste_insuficiente(self):
        d = copy.deepcopy(BASE)
        d["identidade"]["cores"] = {"texto": "#AAAAAA"}
        self.assertIn("contraste", self.erros(d))

    def test_grafico_sem_dado_e_categorias_demais(self):
        d = copy.deepcopy(BASE)
        d["slides"] = [dict(d["slides"][3], grafico={"tipo": "barras", "rotulos": [str(i) for i in range(10)], "valores": list(range(10))})]
        self.assertIn("limite para barras", self.erros(d))

    def test_texto_que_nao_cabe_no_piso_e_recusado(self):
        medidor = m.Medidor("Calibri")
        self.assertIsNone(m.encaixar(medidor, [" ".join(["palavra"] * 200)], "corpo", 5, 2))
        self.assertGreaterEqual(m.encaixar(medidor, ["Pouco texto"], "corpo", 10, 4), 36)

    def test_negrito_e_medido_mais_largo_que_o_regular(self):
        regular, negrito = m.Medidor("Calibri"), m.Medidor("Calibri", negrito=True)
        texto = "Unidade de Brasília concentra o consumo de energia"
        self.assertGreater(negrito.largura(texto, 40), regular.largura(texto, 40))

    def test_tabela_alinha_coluna_numerica_a_direita(self):
        from pptx import Presentation
        from pptx.enum.text import PP_ALIGN
        d = copy.deepcopy(BASE)
        d["slides"] = [d["slides"][4]]
        self.assertTrue(self.montar(d)["ok"])
        tabela = next(f for f in Presentation(self.dir / "saida.pptx").slides[0].shapes if f.has_table).table
        self.assertEqual(tabela.cell(1, 1).text_frame.paragraphs[0].alignment, PP_ALIGN.RIGHT)
        self.assertEqual(tabela.cell(0, 1).text_frame.paragraphs[0].alignment, PP_ALIGN.RIGHT)
        self.assertEqual(tabela.cell(1, 0).text_frame.paragraphs[0].alignment, PP_ALIGN.LEFT)

    def test_titulo_evita_palavra_orfa(self):
        medidor = m.Medidor("Calibri", negrito=True)
        titulo = "O IPCA de fevereiro de 2025 foi oito vezes o de janeiro"
        pt = m.encaixar(medidor, [titulo], "titulo", 12.1, 1.5, max_linhas=2)
        self.assertFalse(medidor.orfa(titulo, pt, 11.9))

    def test_modo_desconhecido_e_erro_e_nao_cai_em_neutro(self):
        d = copy.deepcopy(BASE)
        d["identidade"]["modo"] = "futuro"
        r = self.montar(d)
        self.assertFalse(r["ok"])
        self.assertIn("modo desconhecido", " | ".join(e["erro"] for e in r["erros"]))

    def test_modo_orgao_exige_cores(self):
        d = copy.deepcopy(BASE)
        d["identidade"]["modo"] = "orgao"
        self.assertIn("modo orgao exige cores", self.erros(d))
        d["identidade"]["cores"] = {"destaque": "#1B4F9C"}
        self.assertTrue(self.montar(d)["ok"])

    def test_modo_neutro_registra_identidade_visual_a_confirmar(self):
        r = self.montar(copy.deepcopy(BASE))
        self.assertTrue(r["ok"], r["erros"])
        from pptx import Presentation
        prs = Presentation(self.dir / "saida.pptx")
        self.assertIn("Identidade visual a confirmar", prs.core_properties.comments)
        self.assertIn("Identidade visual a confirmar",
                      prs.slides[0].notes_slide.notes_text_frame.text)

    def test_vinculo_de_metrica_resolve_e_registra(self):
        shutil.copy(RAIZ / "assets" / "metricas-publicacao.csv", self.dir / "metricas-publicacao.csv")
        numero = {k: valor for k, valor in BASE["slides"][2].items() if k != "valor"}
        numero["metrica"] = "ipca_soma_tri"
        d = copy.deepcopy(BASE)
        d["metricas"] = "metricas-publicacao.csv"
        d["slides"] = [numero]
        r = self.montar(d)
        self.assertTrue(r["ok"], r["erros"])
        registros = json.loads((self.dir / "saida.pptx.numeros.json").read_text(encoding="utf-8"))
        self.assertEqual(registros[0]["metric_id"], "ipca_soma_tri")
        self.assertEqual(registros[0]["texto"], "2,03%")
        self.assertEqual(registros[0]["onde"], "slide 1 (valor)")
        from pptx import Presentation
        prs = Presentation(self.dir / "saida.pptx")
        textos = [f.text_frame.text for f in prs.slides[0].shapes if f.has_text_frame]
        self.assertIn("2,03%", textos)

    def test_metrica_ausente_recusa(self):
        shutil.copy(RAIZ / "assets" / "metricas-publicacao.csv", self.dir / "metricas-publicacao.csv")
        d = copy.deepcopy(BASE)
        d["metricas"] = "metricas-publicacao.csv"
        d["slides"] = [{"layout": "afirmacao", "titulo": "A taxa foi {{m:nao_existe}}",
                        "apoio": "Texto.", "fonte": "IBGE", "notas": "1 min."}]
        r = self.montar(d)
        self.assertFalse(r["ok"])
        self.assertIn("não encontrada", " | ".join(e["erro"] for e in r["erros"]))
        self.assertFalse((self.dir / "saida.pptx").exists())

    def test_metrica_e_valor_juntos_recusa(self):
        shutil.copy(RAIZ / "assets" / "metricas-publicacao.csv", self.dir / "metricas-publicacao.csv")
        d = copy.deepcopy(BASE)
        d["metricas"] = "metricas-publicacao.csv"
        d["slides"] = [dict(BASE["slides"][2], metrica="ipca_soma_tri")]
        self.assertIn("não os dois", self.erros(d))

    def test_proporcao_resolve_como_percentual(self):
        (self.dir / "m.csv").write_text(
            "metric_id,value,unit,reference_period,source_id,rounding,validation_status,presentation\n"
            "prop,0.125,proporção,2025,IBGE,1,verificado,percent\n", encoding="utf-8")
        d = copy.deepcopy(BASE)
        d["metricas"] = "m.csv"
        d["slides"] = [{"layout": "afirmacao", "titulo": "A taxa subiu",
                        "apoio": "A proporção foi {{m:prop}}.", "fonte": "IBGE", "notas": "1 min."}]
        r = self.montar(d)
        self.assertTrue(r["ok"], r["erros"])
        from pptx import Presentation
        prs = Presentation(self.dir / "saida.pptx")
        textos = [f.text_frame.text for f in prs.slides[0].shapes if f.has_text_frame]
        self.assertIn("A proporção foi 12,5%.", textos)

    def test_modelo_deck_e_recusado_ate_ser_preenchido(self):
        """O modelo traz metric_id como espaço reservado: sem métrica real, recusa."""
        deck = json.loads((RAIZ / "assets" / "modelo-deck.json").read_text(encoding="utf-8"))
        shutil.copy(RAIZ / "assets" / "metricas-publicacao.csv", self.dir / "metricas-publicacao.csv")
        r = m.montar(deck, self.dir, self.dir / "modelo.pptx")
        self.assertFalse(r["ok"])
        self.assertIn("não encontrada", " | ".join(e["erro"] for e in r["erros"]))

    def test_exemplo_oficial_nao_chama_soma_de_acumulada(self):
        """A soma simples das variações mensais não é inflação acumulada."""
        deck = json.loads((RAIZ / "assets" / "exemplo-deck.json").read_text(encoding="utf-8"))
        titulos = [s.get("titulo", "") for s in deck["slides"]]
        self.assertFalse(any("acumulad" in t.lower() for t in titulos))
        r = m.montar(deck, RAIZ / "assets", self.dir / "exemplo.pptx")
        self.assertTrue(r["ok"], r["erros"])
        self.assertTrue((self.dir / "exemplo.pptx.numeros.json").is_file())
        from pptx import Presentation
        prs = Presentation(self.dir / "exemplo.pptx")
        textos = [s.text_frame.text for s in prs.slides[3].shapes if s.has_text_frame]
        self.assertIn("2,03%", textos)


class Verificador(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def apresentacao_ruim(self):
        """Slide típico de arquivo recebido: oito tópicos em 12 pt e imagem sem texto alternativo."""
        from PIL import Image
        from pptx import Presentation
        from pptx.util import Inches, Pt
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = "Situação"
        corpo = slide.placeholders[1].text_frame
        for i in range(8):
            p = corpo.paragraphs[0] if i == 0 else corpo.add_paragraph()
            run = p.add_run()
            run.text = f"Tópico {i} com bastante detalhe que deveria estar nas notas do apresentador"
            run.font.size = Pt(12)
        Image.new("RGB", (40, 30), "white").save(self.dir / "foto.png")
        slide.shapes.add_picture(str(self.dir / "foto.png"), Inches(6), Inches(5), Inches(2), Inches(1.5))
        prs.save(self.dir / "ruim.pptx")
        return self.dir / "ruim.pptx"

    def slide_texto(self, titulo, corpo, fonte=None, titulo_pt=32, corpo_pt=22, papel_titulo="titulo"):
        """Slide montado à mão: título, uma caixa de corpo e, opcional, fonte."""
        from pptx import Presentation
        from pptx.util import Inches, Pt
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        caixa = slide.shapes.add_textbox(Inches(0.6), Inches(0.4), Inches(12), Inches(1))
        caixa.name = f"govbr:{papel_titulo}"
        run = caixa.text_frame.paragraphs[0].add_run()
        run.text = titulo
        run.font.size = Pt(titulo_pt)
        caixa = slide.shapes.add_textbox(Inches(0.6), Inches(2.0), Inches(12), Inches(2))
        caixa.name = "govbr:corpo"
        run = caixa.text_frame.paragraphs[0].add_run()
        run.text = corpo
        run.font.size = Pt(corpo_pt)
        if fonte:
            caixa = slide.shapes.add_textbox(Inches(0.6), Inches(6.85), Inches(12), Inches(0.5))
            caixa.name = "govbr:rotulo"
            run = caixa.text_frame.paragraphs[0].add_run()
            run.text = fonte
            run.font.size = Pt(14)
        caminho = self.dir / "t.pptx"
        prs.save(caminho)
        return caminho

    def test_reprova_apresentacao_densa_e_com_fonte_pequena(self):
        r = v.verificar(self.apresentacao_ruim(), "gestores")
        self.assertFalse(r["ok"])
        erros = " | ".join(r["por_slide"][0]["erros"])
        for trecho in ("12 pt", "8 itens", "palavras visíveis", "sem texto alternativo"):
            self.assertIn(trecho, erros)

    def test_aprova_apresentacao_montada_pela_skill(self):
        m.montar(copy.deepcopy(BASE), self.dir, self.dir / "boa.pptx")
        r = v.verificar(self.dir / "boa.pptx", "gestores")
        self.assertTrue(r["ok"], r["por_slide"])
        self.assertEqual(r["renderizacao"], "nao_verificado")

    def test_itens_somam_por_coluna_e_nao_pelo_maximo_por_forma(self):
        """Duas caixas empilhadas com 2 itens cada são 4 itens, não o máximo 2."""
        from pptx import Presentation
        from pptx.util import Inches, Pt
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        titulo = slide.shapes.add_textbox(Inches(0.6), Inches(0.4), Inches(12), Inches(1))
        titulo.name = "govbr:titulo"
        run = titulo.text_frame.paragraphs[0].add_run()
        run.text = "Título do slide"
        run.font.size = Pt(32)
        for y in (2.0, 4.0):
            caixa = slide.shapes.add_textbox(Inches(0.6), Inches(y), Inches(12), Inches(1.5))
            caixa.name = "govbr:corpo"
            for j, texto in enumerate(("Primeiro item", "Segundo item")):
                p = caixa.text_frame.paragraphs[0] if j == 0 else caixa.text_frame.add_paragraph()
                run = p.add_run()
                run.text = "•  " + texto
                run.font.size = Pt(22)
        caminho = self.dir / "duas-caixas.pptx"
        prs.save(caminho)
        slide_relatorio = v.verificar(caminho, "gestores")["por_slide"][0]
        self.assertEqual(slide_relatorio["itens"], 4)
        self.assertTrue(any("4 itens de corpo" in e for e in slide_relatorio["erros"]))

    def test_comparacao_conta_itens_por_coluna(self):
        """Comparação com 2 itens por coluna: o limite vale por coluna."""
        m.montar(copy.deepcopy(BASE), self.dir, self.dir / "boa.pptx")
        r = v.verificar(self.dir / "boa.pptx", "gestores")
        self.assertTrue(r["ok"], r["por_slide"])
        self.assertEqual(r["por_slide"][5]["itens"], 2)

    def test_numero_com_unidade_sem_fonte_e_reprovado(self):
        caminho = self.slide_texto("A taxa subiu", "A taxa foi 1,31% em fevereiro.")
        erros = v.verificar(caminho, "gestores")["por_slide"][0]["erros"]
        self.assertTrue(any("sem linha de fonte" in e for e in erros))

    def test_fonte_so_nas_notas_e_reprovada(self):
        from pptx import Presentation
        caminho = self.slide_texto("A taxa subiu", "A taxa foi 1,31% em fevereiro.")
        prs = Presentation(caminho)
        prs.slides[0].notes_slide.notes_text_frame.text = "Fonte: IBGE, tabela 1737."
        prs.save(caminho)
        erros = v.verificar(caminho, "gestores")["por_slide"][0]["erros"]
        self.assertTrue(any("fonte só nas notas" in e for e in erros), erros)

    def test_numero_com_unidade_com_fonte_passa(self):
        caminho = self.slide_texto("A taxa subiu", "A taxa foi 1,31% em fevereiro.",
                                   fonte="Fonte: IBGE, tabela 1737, 2026.")
        r = v.verificar(caminho, "gestores")
        self.assertTrue(r["ok"], r["por_slide"])

    def test_piso_capa_40_e_numero_60(self):
        """Capa 40 pt (não 32) e número em destaque 60 pt."""
        from pptx import Presentation
        from pptx.util import Inches, Pt
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        capa = slide.shapes.add_textbox(Inches(0.6), Inches(0.9), Inches(12), Inches(3))
        capa.name = "govbr:capa"
        run = capa.text_frame.paragraphs[0].add_run()
        run.text = "Título da capa"
        run.font.size = Pt(32)
        numero = slide.shapes.add_textbox(Inches(0.6), Inches(2.1), Inches(12), Inches(2.4))
        numero.name = "govbr:numero"
        run = numero.text_frame.paragraphs[0].add_run()
        run.text = "2,03%"
        run.font.size = Pt(44)
        fonte = slide.shapes.add_textbox(Inches(0.6), Inches(6.85), Inches(12), Inches(0.5))
        fonte.name = "govbr:rotulo"
        run = fonte.text_frame.paragraphs[0].add_run()
        run.text = "Fonte: IBGE, tabela 1737."
        run.font.size = Pt(14)
        caminho = self.dir / "pisos.pptx"
        prs.save(caminho)
        erros = " | ".join(v.verificar(caminho, "gestores")["por_slide"][0]["erros"])
        self.assertIn("capa em 32 pt; piso de 40 pt", erros)
        self.assertIn("numero em 44 pt; piso de 60 pt", erros)

    @unittest.skipUnless(renderizar.achar_soffice(), "LibreOffice não instalado")
    def test_renderizacao_reprova_capa_e_numero_abaixo_do_piso(self):
        from pptx import Presentation
        from pptx.util import Inches, Pt
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        capa = slide.shapes.add_textbox(Inches(0.6), Inches(0.9), Inches(12), Inches(3))
        capa.name = "govbr:capa"
        run = capa.text_frame.paragraphs[0].add_run()
        run.text = "Título da capa"
        run.font.size = Pt(32)
        numero = slide.shapes.add_textbox(Inches(0.6), Inches(2.1), Inches(12), Inches(2.4))
        numero.name = "govbr:numero"
        run = numero.text_frame.paragraphs[0].add_run()
        run.text = "2,03%"
        run.font.size = Pt(44)
        fonte = slide.shapes.add_textbox(Inches(0.6), Inches(6.85), Inches(12), Inches(0.5))
        fonte.name = "govbr:rotulo"
        run = fonte.text_frame.paragraphs[0].add_run()
        run.text = "Fonte: IBGE, tabela 1737."
        run.font.size = Pt(14)
        caminho = self.dir / "pisos.pptx"
        prs.save(caminho)
        r = v.verificar(caminho, "gestores", self.dir / "render")
        erros = " | ".join(r["por_slide"][0]["erros"])
        self.assertIn("piso de 40 pt", erros)
        self.assertIn("piso de 60 pt", erros)

    @unittest.skipUnless(renderizar.achar_soffice(), "LibreOffice não instalado")
    def test_renderizacao_mede_fonte_real(self):
        m.montar(copy.deepcopy(BASE), self.dir, self.dir / "boa.pptx")
        r = v.verificar(self.dir / "boa.pptx", "gestores", self.dir / "render")
        self.assertTrue(r["ok"], r["por_slide"])
        self.assertEqual(r["renderizacao"], "verificado")
        self.assertGreaterEqual(min(s["menor_fonte_pt"] for s in r["por_slide"] if s["menor_fonte_pt"]), 14)
        self.assertTrue(Path(r["folha_de_contato"]).is_file())

    @unittest.skipUnless(renderizar.achar_soffice(), "LibreOffice não instalado")
    def test_renderizacao_reprova_apresentacao_ruim(self):
        r = v.verificar(self.apresentacao_ruim(), "gestores", self.dir / "render")
        self.assertTrue(any("renderizado em 12" in e for e in r["por_slide"][0]["erros"]))


class Proveniencia(unittest.TestCase):
    """Regressão dos defeitos de proveniência: número adulterado no produto
    final, com o registro .numeros.json original intacto, tem de reprovar."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def deck_ipca(self, nome="deck.pptx"):
        """Cópia do deck real com registro e tabela canônica ao lado."""
        origem = RAIZ.parents[1] / "testes-reais" / "apresentacoes"
        destino = self.dir / nome
        shutil.copy(origem / "deck-ipca.pptx", destino)
        shutil.copy(str(origem / "deck-ipca.pptx") + ".numeros.json", str(destino) + ".numeros.json")
        shutil.copy(origem / "metricas-ipca.csv", self.dir / "metricas-ipca.csv")
        return destino

    def adulterar_texto(self, caminho, antigo, novo):
        from pptx import Presentation
        prs = Presentation(caminho)
        for slide in prs.slides:
            for forma in slide.shapes:
                if forma.has_text_frame:
                    for p in forma.text_frame.paragraphs:
                        for run in p.runs:
                            if antigo in run.text:
                                run.text = run.text.replace(antigo, novo)
        prs.save(caminho)

    def erros(self, resultado):
        return " | ".join(e for s in resultado["por_slide"] for e in s["erros"])

    def test_valor_adulterado_no_slide_e_reprovado(self):
        """Defeito 1: 1,31% trocado por 9,99% no slide 2, registro intacto."""
        caminho = self.deck_ipca()
        self.adulterar_texto(caminho, "1,31%", "9,99%")
        r = v.verificar(caminho, "gestores")
        self.assertFalse(r["ok"])
        self.assertIn("9,99%", self.erros(r))
        self.assertIn("slide 2", self.erros(r))

    def test_deck_ipca_original_passa_na_proveniencia(self):
        """O deck correto continua aprovado, com os números conferidos."""
        caminho = self.deck_ipca()
        r = v.verificar(caminho, "gestores")
        self.assertTrue(r["ok"], r["por_slide"])
        conferidos = [c["numero"] for c in r.get("numeros_conferidos", [])]
        for numero in ("1,31%", "0,16%", "65%", "2,03%"):
            self.assertIn(numero, conferidos)

    def test_valor_adulterado_no_texto_alternativo_do_grafico_e_reprovado(self):
        """Os valores do gráfico vivem no texto alternativo da imagem."""
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE
        caminho = self.deck_ipca()
        prs = Presentation(caminho)
        for forma in prs.slides[2].shapes:
            if forma.shape_type == MSO_SHAPE_TYPE.PICTURE:
                forma._element.nvPicPr.cNvPr.set(
                    "descr", "Gráfico de barras. jan/2025: 0,16%; fev/2025: 9,99%; mar/2025: 0,56%.")
        prs.save(caminho)
        r = v.verificar(caminho, "gestores")
        self.assertFalse(r["ok"])
        self.assertIn("9,99%", self.erros(r))

    def test_imagem_registra_limitacao_explicita(self):
        """Os pixels da imagem não são inspecionáveis: a limitação é explícita."""
        r = v.verificar(self.deck_ipca(), "gestores")
        self.assertTrue(any("imagem" in lim and "não conferid" in lim
                            for lim in r.get("limitacoes", [])))

    def grafico_nativo(self, valores=(0.16, 1.31, 0.56)):
        """Slide com gráfico nativo do PowerPoint e registro correspondente."""
        from pptx import Presentation
        from pptx.chart.data import ChartData
        from pptx.enum.chart import XL_CHART_TYPE
        from pptx.util import Inches, Pt
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        titulo = slide.shapes.add_textbox(Inches(0.6), Inches(0.4), Inches(12), Inches(1))
        titulo.name = "govbr:titulo"
        run = titulo.text_frame.paragraphs[0].add_run()
        run.text = "A alta concentrou-se em fevereiro"
        run.font.size = Pt(32)
        dados = ChartData()
        dados.categories = ["jan", "fev", "mar"]
        dados.add_series("IPCA", valores)
        slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.6),
                               Inches(12), Inches(4.5), dados)
        fonte = slide.shapes.add_textbox(Inches(0.6), Inches(6.85), Inches(12), Inches(0.5))
        fonte.name = "govbr:rotulo"
        run = fonte.text_frame.paragraphs[0].add_run()
        run.text = "Fonte: IBGE, tabela 1737."
        run.font.size = Pt(14)
        caminho = self.dir / "grafico.pptx"
        prs.save(caminho)
        registros = [
            {"metric_id": f"ipca_{mes}", "texto": texto, "valor": valor,
             "valor_exibido": valor, "unidade": "%", "onde": "slide 1 (gráfico)"}
            for mes, texto, valor in (("jan", "0,16%", "0.16"), ("fev", "1,31%", "1.31"),
                                      ("mar", "0,56%", "0.56"))]
        (self.dir / "grafico.pptx.numeros.json").write_text(
            json.dumps(registros, ensure_ascii=False, indent=2), encoding="utf-8")
        return caminho

    def test_grafico_nativo_tem_series_conferidas(self):
        """Valores das séries do gráfico nativo são conferidos; 9,99 reprova."""
        caminho = self.grafico_nativo()
        r = v.verificar(caminho, "gestores")
        self.assertTrue(r["ok"], r["por_slide"])
        from pptx import Presentation
        from pptx.chart.data import ChartData
        prs = Presentation(caminho)
        grafico = next(f.chart for f in prs.slides[0].shapes if f.has_chart)
        dados = ChartData()
        dados.categories = ["jan", "fev", "mar"]
        dados.add_series("IPCA", (0.16, 9.99, 0.56))
        grafico.replace_data(dados)
        prs.save(caminho)
        r = v.verificar(caminho, "gestores")
        self.assertFalse(r["ok"])
        self.assertIn("9,99", self.erros(r))


if __name__ == "__main__":
    unittest.main()
