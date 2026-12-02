"""Testes do gerador e do verificador de relatórios. Sem rede.
Os testes de renderização rodam só onde o LibreOffice está instalado."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import gerar_relatorio as g  # noqa: E402
import renderizar  # noqa: E402
import verificar_relatorio as v  # noqa: E402

CABECALHO = """---
tipo: nota_tecnica
titulo: Teste
orgao: Órgão sintético
data: 2 de dezembro de 2026
metricas: m.csv
---
"""
METRICAS = "metric_id,value,unit,rounding\ntaxa,1.305,%,2\nvalor,1234567.5,BRL,2\nvazia,,%,1\n"


class Gerador(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / "m.csv").write_text(METRICAS, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def gerar(self, corpo, cabecalho=CABECALHO):
        (self.dir / "doc.md").write_text(cabecalho + corpo, encoding="utf-8")
        return g.gerar(self.dir / "doc.md", self.dir / "doc.docx")

    def texto(self):
        from docx import Document
        return "\n".join(p.text for p in Document(self.dir / "doc.docx").paragraphs)

    def test_formata_metricas_em_pt_br(self):
        self.assertEqual(g.formatar_metrica({"value": "1.305", "unit": "%", "rounding": "2"}), "1,31%")
        self.assertEqual(g.formatar_metrica({"value": "1234567.5", "unit": "BRL"}, 2), "R$ 1.234.567,50")
        self.assertEqual(g.formatar_metrica({"value": "-0.5", "unit": "pp"}, 1), "-0,5 p.p.")

    def test_metrica_vazia_ou_ausente_recusa(self):
        r = self.gerar("# A\n\nValor {{m:vazia}} e {{m:nao_existe}}.\n")
        self.assertFalse(r["ok"])
        erros = " | ".join(r["erros"])
        self.assertIn("ausência não vira zero", erros)
        self.assertIn("não encontrada", erros)
        self.assertFalse((self.dir / "doc.docx").exists())

    def test_insere_numero_e_registra_origem(self):
        r = self.gerar("# A\n\nA taxa foi {{m:taxa}}.\n\nO valor foi {{m:valor}}.\n\nFim.\n")
        self.assertTrue(r["ok"], r["erros"])
        texto = self.texto()
        self.assertIn("1. A taxa foi 1,31%.", texto)
        self.assertIn("R$ 1.234.567,50", texto)
        self.assertTrue((self.dir / "doc.docx.numeros.json").is_file())

    def test_nao_numera_com_menos_de_tres_paragrafos(self):
        self.assertTrue(self.gerar("# A\n\nUm.\n\nDois.\n")["ok"])
        self.assertNotIn("1. Um", self.texto())

    def test_tabela_e_figura_exigem_legenda_e_fonte(self):
        r = self.gerar("# A\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n![](x.png)\n")
        erros = " | ".join(r["erros"])
        for trecho in ("tabela 1 sem linha 'Tabela", "tabela 1 sem linha 'Fonte", "figura 1 sem texto alternativo",
                       "arquivo não encontrado"):
            self.assertIn(trecho, erros)

    def test_formatacao_do_manual_de_redacao(self):
        from docx import Document
        from docx.oxml.ns import qn
        corpo = "# A\n\nTabela: T\n| a | b |\n|---|---|\n| x | {{m:taxa}} |\nFonte: F.\n\nTexto.\n"
        self.assertTrue(self.gerar(corpo)["ok"])
        doc = Document(self.dir / "doc.docx")
        secao = doc.sections[0]
        self.assertAlmostEqual(secao.left_margin.cm, 3, places=1)
        self.assertAlmostEqual(secao.right_margin.cm, 1.5, places=1)
        self.assertEqual(doc.styles["Normal"].font.size.pt, 12)
        self.assertEqual(doc.styles["Normal"].font.name, "Calibri")
        self.assertIsNotNone(doc.tables[0].rows[0]._tr.trPr.find(qn("w:tblHeader")))
        self.assertTrue(secao.different_first_page_header_footer)

    def test_gera_o_exemplo_da_skill(self):
        destino = self.dir / "exemplo"
        shutil.copytree(RAIZ / "assets", destino)
        r = g.gerar(destino / "exemplo-nota-tecnica.md", destino / "nota.docx")
        self.assertTrue(r["ok"], r["erros"])
        self.assertEqual(r["figuras"], 1)
        self.assertTrue(v.verificar(destino / "nota.docx")["ok"])

    def test_modelos_sao_recusados_pelo_verificador_ate_serem_preenchidos(self):
        destino = self.dir / "modelo"
        shutil.copytree(RAIZ / "assets", destino)
        texto = (destino / "modelo-nota-tecnica.md").read_text(encoding="utf-8").replace("{{m:metric_id}}", "x")
        (destino / "modelo-nota-tecnica.md").write_text(texto, encoding="utf-8")
        (destino / "metricas-publicacao.csv").write_text("metric_id,value,unit\n", encoding="utf-8")
        r = g.gerar(destino / "modelo-nota-tecnica.md", destino / "m.docx")
        self.assertTrue(r["ok"], r["erros"])
        self.assertTrue(any("PREENCHER" in e for e in v.verificar(destino / "m.docx")["erros"]))


class Verificador(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def documento_ruim(self):
        """Documento típico recebido: título em negrito sem estilo, prosa genérica, imagem sem descrição."""
        from docx import Document
        from docx.shared import Pt
        from PIL import Image
        doc = Document()
        doc.add_paragraph().add_run("RELATÓRIO").bold = True
        doc.add_paragraph("Neste contexto, é importante destacar que o programa desempenha um papel crucial. "
                          "A execução chegou a 87,5% em 2025.")
        nota = doc.add_paragraph().add_run("Texto miúdo de rodapé")
        nota.font.size = Pt(8)
        Image.new("RGB", (40, 30), "white").save(self.dir / "grafico.png")
        doc.add_picture(str(self.dir / "grafico.png"))
        doc.add_table(rows=2, cols=2)
        doc.save(self.dir / "ruim.docx")
        return self.dir / "ruim.docx"

    def test_reprova_documento_recebido(self):
        r = v.verificar(self.documento_ruim())
        self.assertFalse(r["ok"])
        erros = " | ".join(r["erros"])
        for trecho in ("nenhum título com estilo", "sem texto alternativo", "sem linha de cabeçalho",
                       "abaixo de 10 pt", "vocabulário vazio: 'neste contexto'", "inteligência artificial"):
            self.assertIn(trecho, erros)
        self.assertTrue(any("sem registro de números" in a for a in r["avisos"]))

    def test_aponta_numero_digitado_a_mao(self):
        (self.dir / "m.csv").write_text(METRICAS, encoding="utf-8")
        (self.dir / "d.md").write_text(CABECALHO + "# A\n\nA taxa foi {{m:taxa}}, e a meta era 2,5%.\n", encoding="utf-8")
        self.assertTrue(g.gerar(self.dir / "d.md", self.dir / "d.docx")["ok"])
        avisos = " | ".join(v.verificar(self.dir / "d.docx")["avisos"])
        self.assertIn("2,5%", avisos)
        self.assertNotIn("1,31%", avisos)

    def test_hierarquia_saltada(self):
        from docx import Document
        doc = Document()
        doc.add_heading("Um", 1)
        doc.add_heading("Três", 3)
        doc.add_paragraph("Uso de inteligência artificial declarado. MINUTA.")
        doc.save(self.dir / "h.docx")
        self.assertTrue(any("hierarquia saltada" in e for e in v.verificar(self.dir / "h.docx")["erros"]))

    @unittest.skipUnless(renderizar.achar_soffice(), "LibreOffice não instalado")
    def test_renderiza_e_gera_folha_de_contato(self):
        destino = self.dir / "exemplo"
        shutil.copytree(RAIZ / "assets", destino)
        g.gerar(destino / "exemplo-nota-tecnica.md", destino / "nota.docx")
        r = v.verificar(destino / "nota.docx", destino / "render")
        self.assertEqual(r["renderizacao"], "verificado")
        self.assertEqual(r["paginas"], 2)
        self.assertTrue(Path(r["folha_de_contato"]).is_file())


if __name__ == "__main__":
    unittest.main()
