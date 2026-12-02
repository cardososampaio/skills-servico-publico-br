"""Testes do montador e do verificador de apresentações. Sem rede.
Os testes de renderização rodam só onde o LibreOffice está instalado."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import montar_apresentacao as m  # noqa: E402
import renderizar  # noqa: E402
import verificar_apresentacao as v  # noqa: E402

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


if __name__ == "__main__":
    unittest.main()
