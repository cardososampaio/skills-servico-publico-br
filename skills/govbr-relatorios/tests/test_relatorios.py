"""Testes do gerador e do verificador de relatórios. Sem rede.
Os testes de renderização rodam só onde o LibreOffice está instalado."""
import json
import shutil
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

sys.dont_write_bytecode = True
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import gerar_relatorio as g  # noqa: E402
import metricas  # noqa: E402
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
        # A formatação vive no módulo compartilhado metricas.py.
        self.assertEqual(metricas.formatar_metrica({"value": "1.305", "unit": "%", "rounding": "2"})[0], "1,31%")
        self.assertEqual(metricas.formatar_metrica({"value": "1234567.5", "unit": "BRL"}, 2)[0], "R$ 1.234.567,50")
        self.assertEqual(metricas.formatar_metrica({"value": "-0.5", "unit": "pp"}, 1)[0], "-0,5 p.p.")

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

    def test_metrica_no_titulo_ausente_recusa(self):
        """Métrica em título: resolvida ou recusada, nunca ok:true com {{m:...}} literal."""
        cabecalho = CABECALHO.replace("titulo: Teste", "titulo: Efeito de {{m:nao_existe}}")
        r = self.gerar("# A\n\nTexto.\n", cabecalho=cabecalho)
        self.assertFalse(r["ok"])
        self.assertIn("não encontrada", " | ".join(r["erros"]))
        self.assertFalse((self.dir / "doc.docx").exists())

    def test_metrica_no_titulo_e_resolvida(self):
        cabecalho = CABECALHO.replace("titulo: Teste", "titulo: Efeito de {{m:taxa}} no custeio")
        r = self.gerar("# A\n\nTexto.\n", cabecalho=cabecalho)
        self.assertTrue(r["ok"], r["erros"])
        from docx import Document
        self.assertEqual(Document(self.dir / "doc.docx").core_properties.title,
                         "Efeito de 1,31% no custeio")
        registros = json.loads((self.dir / "doc.docx.numeros.json").read_text(encoding="utf-8"))
        self.assertEqual(registros[0]["onde"], "título")
        self.assertEqual(registros[0]["valor"], "1.305")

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
                       "abaixo de 12 pt", "vocabulário vazio: 'neste contexto'", "inteligência artificial",
                       "origem dos números não conferida"):
            self.assertIn(trecho, erros)

    def test_aponta_numero_digitado_a_mao(self):
        (self.dir / "m.csv").write_text(METRICAS, encoding="utf-8")
        (self.dir / "d.md").write_text(CABECALHO + "# A\n\nA taxa foi {{m:taxa}}, e a meta era 2,5%.\n", encoding="utf-8")
        self.assertTrue(g.gerar(self.dir / "d.md", self.dir / "d.docx")["ok"])
        # Número sem origem é erro, não aviso.
        erros = " | ".join(v.verificar(self.dir / "d.docx")["erros"])
        self.assertIn("2,5%", erros)
        self.assertNotIn("1,31%", erros)

    def test_substring_nao_casa_dentro_de_outro_numero(self):
        """2,5% não pode casar dentro de 12,5%: a comparação é por valor normalizado."""
        (self.dir / "m.csv").write_text(
            "metric_id,value,unit,reference_period,source_id,rounding,validation_status\n"
            "taxa,12.5,%,2025-01,IBGE,1,verificado\n", encoding="utf-8")
        (self.dir / "d.md").write_text(CABECALHO + "# A\n\nA taxa foi {{m:taxa}}.\n", encoding="utf-8")
        self.assertTrue(g.gerar(self.dir / "d.md", self.dir / "d.docx")["ok"])
        self.assertFalse(any("números sem origem" in e for e in v.verificar(self.dir / "d.docx")["erros"]))
        (self.dir / "e.md").write_text(CABECALHO + "# A\n\nA taxa foi {{m:taxa}} e a meta era 2,5%.\n", encoding="utf-8")
        self.assertTrue(g.gerar(self.dir / "e.md", self.dir / "e.docx")["ok"])
        erros = " | ".join(v.verificar(self.dir / "e.docx")["erros"])
        self.assertIn("2,5%", erros)
        self.assertNotIn("12,5%", erros)

    def test_numero_digitado_em_tabela_e_reprovado(self):
        (self.dir / "m.csv").write_text(METRICAS, encoding="utf-8")
        corpo = "# A\n\nTabela: T\n| a | b |\n|---|---|\n| x | 2,5% |\nFonte: F.\n\nTexto.\n"
        (self.dir / "d.md").write_text(CABECALHO + corpo, encoding="utf-8")
        self.assertTrue(g.gerar(self.dir / "d.md", self.dir / "d.docx")["ok"])
        erros = " | ".join(v.verificar(self.dir / "d.docx")["erros"])
        self.assertIn("2,5%", erros)

    def test_numero_da_tabela_registrado_nao_e_apontado(self):
        (self.dir / "m.csv").write_text(METRICAS, encoding="utf-8")
        corpo = "# A\n\nTabela: T\n| a | b |\n|---|---|\n| x | {{m:taxa}} |\nFonte: F.\n\nTexto.\n"
        (self.dir / "d.md").write_text(CABECALHO + corpo, encoding="utf-8")
        self.assertTrue(g.gerar(self.dir / "d.md", self.dir / "d.docx")["ok"])
        self.assertFalse(any("números sem origem" in e for e in v.verificar(self.dir / "d.docx")["erros"]))

    def test_sem_numeros_json_com_numeros_e_erro(self):
        from docx import Document
        doc = Document()
        doc.add_heading("Um", 1)
        doc.add_paragraph("A execução chegou a 87,5% em 2025. Uso de inteligência artificial declarado. MINUTA.")
        doc.save(self.dir / "s.docx")
        erros = " | ".join(v.verificar(self.dir / "s.docx")["erros"])
        self.assertIn("origem dos números não conferida", erros)

    def test_sem_numeros_json_sem_numeros_e_so_aviso(self):
        from docx import Document
        doc = Document()
        doc.add_heading("Um", 1)
        doc.add_paragraph("Texto sem números. Uso de inteligência artificial declarado. MINUTA.")
        doc.save(self.dir / "s.docx")
        r = v.verificar(self.dir / "s.docx")
        self.assertTrue(r["ok"], r["erros"])
        self.assertTrue(any("sem registro de números" in a for a in r["avisos"]))

    def test_pisos_de_fonte_por_estilo(self):
        """Corpo 12, citação 11, tabela 11, fonte e nota 10: cada estilo com seu piso."""
        from docx import Document
        from docx.shared import Cm, Pt

        def documento(paragrafos):
            doc = Document()
            doc.add_heading("Um", 1)
            doc.add_paragraph("Uso de inteligência artificial declarado. MINUTA.")
            for texto, tamanho, recuo in paragrafos:
                p = doc.add_paragraph()
                if recuo:
                    p.paragraph_format.left_indent = Cm(4)
                run = p.add_run(texto)
                run.font.size = Pt(tamanho)
            doc.save(self.dir / "p.docx")
            return " | ".join(v.verificar(self.dir / "p.docx")["erros"])

        self.assertIn("trecho abaixo de 12 pt, 11 pt", documento([("Corpo pequeno", 11, False)]))
        self.assertIn("trecho abaixo de 11 pt, 10 pt", documento([("Citação pequena", 10, True)]))
        self.assertNotIn("abaixo de 12 pt", documento([("Citação em 11 pt", 11, True)]))
        doc = Document()
        doc.add_heading("Um", 1)
        doc.add_paragraph("Uso de inteligência artificial declarado. MINUTA.")
        tabela = doc.add_table(rows=1, cols=1)
        run = tabela.cell(0, 0).paragraphs[0].add_run("Célula pequena")
        run.font.size = Pt(10)
        doc.save(self.dir / "p.docx")
        self.assertIn("trecho abaixo de 11 pt, 10 pt", " | ".join(v.verificar(self.dir / "p.docx")["erros"]))
        self.assertIn("trecho abaixo de 10 pt, 9 pt", documento([("Fonte: X", 9, False)]))
        self.assertNotIn("abaixo de 10 pt", documento([("Fonte: X", 10, False)]))

    def test_adjetivos_avaliativos_e_aberturas_repetidas_sao_avisos(self):
        from docx import Document
        doc = Document()
        doc.add_heading("Um", 1)
        doc.add_paragraph("O programa atendeu a meta e o resultado foi importante para o setor.")
        doc.add_paragraph("O programa ampliou o atendimento no trimestre.")
        doc.add_paragraph("O programa reduziu o tempo de espera.")
        doc.add_paragraph("Uso de inteligência artificial declarado. MINUTA.")
        doc.save(self.dir / "a.docx")
        avisos = " | ".join(v.verificar(self.dir / "a.docx")["avisos"])
        self.assertIn("adjetivo avaliativo sem critério: 'importante'", avisos)
        self.assertIn("aberturas de parágrafo repetidas: 'o programa'", avisos)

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


class Proveniencia(unittest.TestCase):
    """Regressão dos defeitos de proveniência: número adulterado no produto
    final, com o registro .numeros.json original intacto, tem de reprovar."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def nota_ipca(self, nome="nota.docx"):
        """Cópia da nota técnica real com registro e tabela canônica ao lado."""
        origem = RAIZ.parents[1] / "testes-reais" / "relatorios"
        destino = self.dir / nome
        shutil.copy(origem / "nota-tecnica-ipca.docx", destino)
        shutil.copy(str(origem / "nota-tecnica-ipca.docx") + ".numeros.json", str(destino) + ".numeros.json")
        shutil.copy(origem / "metricas-ipca.csv", self.dir / "metricas-ipca.csv")
        return destino

    def gerar_com_taxa(self, nome="d.docx"):
        (self.dir / "m.csv").write_text(METRICAS, encoding="utf-8")
        (self.dir / "d.md").write_text(CABECALHO + "# A\n\nA taxa foi {{m:taxa}}.\n", encoding="utf-8")
        self.assertTrue(g.gerar(self.dir / "d.md", self.dir / nome)["ok"])
        return self.dir / nome

    def test_valor_adulterado_no_titulo_e_reprovado(self):
        """Defeito 2: 99,99% inserido num título, registro intacto."""
        caminho = self.nota_ipca()
        from docx import Document
        doc = Document(caminho)
        titulo = next(p for p in doc.paragraphs if (p.style.name or "").startswith("Heading"))
        titulo.text = titulo.text + " — 99,99%"
        doc.save(caminho)
        r = v.verificar(caminho)
        self.assertFalse(r["ok"])
        self.assertIn("99,99%", " | ".join(r["erros"]))

    def test_nota_tecnica_ipca_original_passa_na_proveniencia(self):
        """A nota correta continua aprovada, com os números conferidos."""
        caminho = self.nota_ipca()
        r = v.verificar(caminho)
        self.assertTrue(r["ok"], r["erros"])
        conferidos = [c["numero"] for c in r.get("numeros_conferidos", [])]
        for numero in ("2,03%", "65%", "1,31%", "0,16%", "0,56%"):
            self.assertIn(numero, conferidos)

    def test_registro_divergente_da_tabela_canonica_e_reprovado(self):
        """O registro diz 1,31% e a tabela canônica ao lado diz 1,32%."""
        caminho = self.nota_ipca()
        csv = (self.dir / "metricas-ipca.csv").read_text(encoding="utf-8")
        (self.dir / "metricas-ipca.csv").write_text(csv.replace("ipca_fev,1.31,", "ipca_fev,1.32,"),
                                                    encoding="utf-8")
        r = v.verificar(caminho)
        self.assertFalse(r["ok"])
        self.assertIn("ipca_fev", " | ".join(r["erros"]))

    def test_identificadores_administrativos_nao_geram_falso_erro(self):
        """Lei 14.133/2021, processo/SEI e datas não são métricas."""
        caminho = self.gerar_com_taxa()
        from docx import Document
        doc = Document(caminho)
        for texto in ("Conforme a Lei 14.133/2021, o procedimento segue o rito ordinário.",
                      "Processo SEI 12345.678901/2024-12 e processo 00000.000000/2026-00.",
                      "A consulta foi feita em 4 de dezembro de 2026 e em 02/12/2026.",
                      "A Lei 8.666, de 1993, foi revogada pelo Decreto 10.000/2020."):
            doc.add_paragraph(texto)
        doc.save(caminho)
        erros = " | ".join(v.verificar(caminho)["erros"])
        self.assertNotIn("números sem origem", erros)
        for trecho in ("14.133", "12345", "8.666", "10.000"):
            self.assertNotIn(trecho, erros)

    def test_numero_no_cabecalho_e_reprovado(self):
        """Números no cabeçalho também são conferidos contra o registro."""
        caminho = self.gerar_com_taxa()
        from docx import Document
        doc = Document(caminho)
        doc.sections[0].header.paragraphs[0].text = "Relatório parcial — 99,99% das metas"
        doc.save(caminho)
        r = v.verificar(caminho)
        self.assertFalse(r["ok"])
        self.assertIn("99,99%", " | ".join(r["erros"]))

    def test_numero_com_unidade_divergente_e_reprovado(self):
        """1,31% registrado; 'R$ 1,31' tem o valor, mas não a unidade."""
        caminho = self.gerar_com_taxa()
        from docx import Document
        doc = Document(caminho)
        doc.add_paragraph("O valor foi R$ 1,31.")
        doc.save(caminho)
        r = v.verificar(caminho)
        self.assertFalse(r["ok"])
        self.assertIn("R$ 1,31", " | ".join(r["erros"]))


class Metricas(unittest.TestCase):
    """Testes do módulo compartilhado nucleo/scripts/metricas.py."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def csv(self, texto, nome="m.csv"):
        caminho = self.dir / nome
        caminho.write_text(texto, encoding="utf-8")
        return caminho

    def test_carregar_exige_colunas_e_recusa_id_repetido(self):
        with self.assertRaises(ValueError):
            metricas.carregar_csv(self.csv("metric_id,value\ntaxa,1.5\n"))
        with self.assertRaises(ValueError):
            metricas.carregar_csv(self.csv("metric_id,value,unit\ntaxa,1.5,%\ntaxa,2.5,%\n"))

    def test_valor_vazio_recusa_so_no_uso(self):
        m, _ = metricas.carregar_csv(self.csv("metric_id,value,unit\nvazia,,%\n"))
        self.assertIn("vazia", m)
        with self.assertRaises(ValueError):
            metricas.formatar_metrica(m["vazia"])
        _, _, erros = metricas.resolver_texto("Valor {{m:vazia}}.", m)
        self.assertIn("sem valor", " | ".join(erros))

    def test_periodo_e_fonte_ausentes_sao_pendencia(self):
        _, pendencias = metricas.carregar_csv(
            self.csv("metric_id,value,unit\ntaxa,1.5,%\n"))
        texto = " | ".join(pendencias)
        self.assertIn("sem reference_period", texto)
        self.assertIn("sem source_id", texto)
        self.assertIn("sem estado de verificação", texto)

    def test_formatar_proporcao_e_aproximacao_derivam_do_original(self):
        """0,125 / 12,5% / aprox. 13% derivam do mesmo valor original."""
        linha = {"value": "0.125", "unit": "proporção", "presentation": "percent"}
        self.assertEqual(metricas.formatar_metrica(linha), ("12,5%", Decimal("12.5")))
        self.assertEqual(metricas.formatar_metrica(linha, aproximar=True), ("aprox. 13%", Decimal("13")))
        self.assertEqual(metricas.formatar_metrica({"value": "1.305", "unit": "%", "rounding": "2"}),
                         ("1,31%", Decimal("1.31")))

    def test_normalizar_numero(self):
        self.assertEqual(metricas.normalizar_numero("R$ 1.234.567,50"), Decimal("1234567.50"))
        self.assertEqual(metricas.normalizar_numero("12,5%"), Decimal("12.5"))
        self.assertIsNone(metricas.normalizar_numero("texto"))

    def test_mensagem_dependencia_sem_traceback(self):
        self.assertIn("python-docx", metricas.mensagem_dependencia(ImportError("x", name="docx")))
        self.assertIn("sincronizar_nucleo", metricas.mensagem_dependencia(ImportError("x", name="metricas")))
        self.assertIn("sincronizar_nucleo", metricas.mensagem_dependencia(ImportError("x", name="cores")))

    def test_normalizar_unidade(self):
        self.assertEqual(metricas.normalizar_unidade("R$"), "BRL")
        self.assertEqual(metricas.normalizar_unidade("BRL"), "BRL")
        self.assertEqual(metricas.normalizar_unidade("p.p."), "pp")
        self.assertEqual(metricas.normalizar_unidade("pp"), "pp")
        self.assertEqual(metricas.normalizar_unidade("%"), "%")
        self.assertEqual(metricas.normalizar_unidade(""), "")
        self.assertEqual(metricas.normalizar_unidade("mil"), "mil")

    def test_registros_por_numero_indexa_exibido_e_original(self):
        registros = [{"metric_id": "a", "valor": "1.305", "valor_exibido": "1.31", "unidade": "%"},
                     {"metric_id": "b", "valor": "2", "valor_exibido": "2", "unidade": "BRL"}]
        indice = metricas.registros_por_numero(registros)
        self.assertEqual([r["metric_id"] for r in indice[(Decimal("1.31"), "%")]], ["a"])
        self.assertEqual([r["metric_id"] for r in indice[(Decimal("1.305"), "%")]], ["a"])
        self.assertEqual([r["metric_id"] for r in indice[(Decimal("2"), "BRL")]], ["b"])
        self.assertNotIn((Decimal("1.31"), "BRL"), indice)

    def test_extrair_numeros_mascara_identificadores(self):
        texto = ("Conforme a Lei 14.133/2021, processo 12345.678901/2024-12, "
                 "em 4 de dezembro de 2026, a taxa foi 1,31%.")
        self.assertEqual([(t, n, u) for t, n, u in metricas.extrair_numeros(texto)],
                         [("1,31%", Decimal("1.31"), "%")])
        self.assertEqual([(t, n, u) for t, n, u in metricas.extrair_numeros(
            "R$ 1.234.567,50 e 65% e 0,5 p.p. e 2 mil")],
            [("R$ 1.234.567,50", Decimal("1234567.50"), "BRL"),
             ("65%", Decimal("65"), "%"),
             ("0,5 p.p.", Decimal("0.5"), "pp"),
             ("2 mil", Decimal("2"), "mil")])
        self.assertEqual(metricas.extrair_numeros("Tabela 1, figura 2, ano 2025, versão 0.1"), [])

    def test_conferir_registro_com_tabela(self):
        tabela, _ = metricas.carregar_csv(self.csv("metric_id,value,unit,rounding\ntaxa,1.305,%,2\n"))
        registros = [{"metric_id": "taxa", "valor": "1.305", "valor_exibido": "1.31", "unidade": "%"}]
        self.assertEqual(metricas.conferir_registro_com_tabela(registros, tabela), [])
        divergente = [{"metric_id": "taxa", "valor": "1.32", "valor_exibido": "1.32", "unidade": "%"}]
        self.assertTrue(any("taxa" in d for d in metricas.conferir_registro_com_tabela(divergente, tabela)))
        ausente = [{"metric_id": "outra", "valor": "1", "valor_exibido": "1", "unidade": "%"}]
        self.assertTrue(any("outra" in d for d in metricas.conferir_registro_com_tabela(ausente, tabela)))


if __name__ == "__main__":
    unittest.main()
