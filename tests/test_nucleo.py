"""Testes dos scripts do núcleo. Rodar na raiz da biblioteca:

    py -m unittest discover -s tests -v
"""
import hashlib
import io
import contextlib
import json
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nucleo" / "scripts"))

import auditar_texto  # noqa: E402
import baixar  # noqa: E402
import conciliar  # noqa: E402
import cores  # noqa: E402
import grafico  # noqa: E402
import indicadores  # noqa: E402
import manifesto  # noqa: E402
import paginacao  # noqa: E402
import renderizar  # noqa: E402
import validar_csv  # noqa: E402
import verificar_referencias  # noqa: E402


class CasoBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, nome, texto, encoding="utf-8"):
        p = self.root / nome
        p.write_text(texto, encoding=encoding)
        return p


class Indicadores(unittest.TestCase):
    def test_zero_e_ausente(self):
        self.assertIsNone(indicadores.razao(1, 0))
        self.assertIsNone(indicadores.razao(None, 2))
        self.assertEqual(indicadores.razao(0, 2), 0)

    def test_proporcao(self):
        self.assertEqual(indicadores.razao(2, 8, 100, True), 25)
        with self.assertRaises(ValueError):
            indicadores.razao(9, 8, 100, True)

    def test_deflacao(self):
        self.assertEqual(indicadores.deflacionar("100", "80", "100"), Decimal("125"))
        with self.assertRaises(ValueError):
            indicadores.deflacionar("100", "0", "100")

    def test_variacao(self):
        self.assertEqual(indicadores.variacao_relativa(100, 125), 25)
        self.assertIsNone(indicadores.variacao_relativa(0, 5))
        with self.assertRaises(ValueError):
            indicadores.variacao_relativa(-1, 2)

    def test_recusa_float(self):
        with self.assertRaises(TypeError):
            indicadores.razao(0.1, 2)

    def test_valor_monetario_exato(self):
        # 0,30 reais não pode sofrer arredondamento de ponto flutuante.
        self.assertEqual(indicadores.razao(indicadores.numero("0.30"), 1), Decimal("0.30"))

    def test_perfil_juncao(self):
        p = indicadores.perfil_juncao(["a", "a", "b", None], ["a", "a", "c"])
        self.assertEqual(p["chaves_muitos_para_muitos"], 1)
        self.assertEqual(p["linhas_juncao_interna"], 4)
        self.assertEqual(p["linhas_sem_par_esquerda"], 2)
        self.assertEqual(p["chaves_nulas_esquerda"], 1)


class ValidarCsv(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.contrato = {
            "classification": "publico_agregado_nao_pessoal",
            "columns": {"id": {"type": "string", "pattern": "[A-Z0-9]{14}"}, "valor": {"type": "decimal"}},
            "primary_key": ["id"], "min_rows": 1, "expected_rows": 2,
        }

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, nome, texto):
        p = self.root / nome
        p.write_text(texto, encoding="utf-8")
        return p

    def test_cnpj_alfanumerico_e_zero_a_esquerda(self):
        p = self.write("x.csv", "id,valor\n00000000E08G12,0\n00000000000100,12.34\n")
        self.assertTrue(validar_csv.validar(p, self.contrato)["ok"])

    def test_chave_duplicada(self):
        p = self.write("x.csv", "id,valor\n00000000E08G12,0\n00000000E08G12,5\n")
        self.assertIn("chave_duplicada", validar_csv.validar(p, self.contrato)["contagens"])

    def test_ausencia_nao_e_zero(self):
        p = self.write("x.csv", "id,valor\n00000000E08G12,\n00000000000100,0\n")
        self.assertIn("nulo", validar_csv.validar(p, self.contrato)["contagens"])

    def test_decimal_invalido(self):
        p = self.write("x.csv", "id,valor\n00000000E08G12,NaN\n00000000000100,1e4\n")
        self.assertEqual(validar_csv.validar(p, self.contrato)["contagens"]["tipo"], 2)

    def test_arquivo_truncado(self):
        p = self.write("x.csv", "id,valor\n00000000E08G12,0\n")
        self.assertIn("contagem_de_linhas", validar_csv.validar(p, self.contrato)["contagens"])

    def test_schema(self):
        p = self.write("x.csv", "id,valor,valor\n00000000E08G12,0,1\n")
        self.assertFalse(validar_csv.validar(p, self.contrato)["ok"])

    def test_arquivo_com_dado_pessoal_ou_restrito_e_validado_sem_exibir_valores(self):
        p = self.write("x.csv", "id,valor\n00000000E08G12,segredo\n00000000000100,1\n")
        for classe in ("restrito", "pessoal", "interno"):
            r = validar_csv.validar(p, {**self.contrato, "classification": classe})
            self.assertEqual(r["contagens"], {"tipo": 1})
            self.assertNotIn("segredo", str(r))

    def test_classificacao_ausente_ou_desconhecida_e_recusada(self):
        for classe in (None, "qualquer"):
            with self.assertRaises(ValueError):
                validar_csv.validar("x.csv", {**self.contrato, "classification": classe})


class Manifesto(CasoBase):
    def registrar(self, nome="raw.txt", conteudo="fixture", url="https://example.org/data"):
        p = self.write(nome, conteudo)
        registro = manifesto.entrada(p, self.root, url, "sintetico", "nenhuma", "raw",
                                     recuperado_em="2026-12-02T12:00:00Z")
        return p, registro

    def dados(self, p, registro, completude="complete"):
        return {"run_id": "sintetico", "classification": "publico_agregado_nao_pessoal",
                "completeness": completude, "files": [registro]}

    def test_criar_registro(self):
        p, registro = self.registrar()
        self.assertEqual(registro["sha256"], hashlib.sha256(b"fixture").hexdigest())
        self.assertEqual(registro["bytes"], 7)
        self.assertEqual(registro["path"], "raw.txt")

    def test_verificar_e_detectar_alteracao(self):
        p, registro = self.registrar()
        self.assertTrue(manifesto.verificar(self.root, self.dados(p, registro), True)["ok"])
        p.write_text("alterado", encoding="utf-8")
        self.assertFalse(manifesto.verificar(self.root, self.dados(p, registro), True)["ok"])

    def test_caminho_fora_da_raiz(self):
        p, registro = self.registrar()
        dados = self.dados(p, registro)
        dados["files"][0]["path"] = "../fora.txt"
        self.assertIn("arquivo_0:caminho_inseguro", manifesto.verificar(self.root, dados)["problemas"])

    def test_completude_parcial_nao_passa_com_exigencia(self):
        p, registro = self.registrar()
        self.assertFalse(manifesto.verificar(self.root, self.dados(p, registro, "partial"), True)["ok"])
        self.assertTrue(manifesto.verificar(self.root, self.dados(p, registro, "partial"))["ok"])

    def test_consulta_com_segredo_rejeitada(self):
        with self.assertRaises(ValueError):
            manifesto.entrada(self.write("a.txt", "a"), self.root, "https://example.org/d?token=x", "p", "q", "raw")

    def test_arquivo_local_dispensa_endereco_na_web(self):
        p = self.write("formulario.xlsx", "bytes quaisquer")
        registro = manifesto.entrada(p, self.root, classificacao="pessoal", descricao="exportação do setor")
        self.assertEqual((registro["origin"], registro["source_url"]), ("arquivo_local", None))
        caminho = self.root / "manifesto.json"
        dados = manifesto.adicionar(caminho, registro, "r1")
        self.assertEqual(dados["classification"], "pessoal")
        self.assertTrue(manifesto.verificar(self.root, dados)["ok"], manifesto.verificar(self.root, dados))
        p.write_text("alterado", encoding="utf-8")
        self.assertFalse(manifesto.verificar(self.root, dados)["ok"])

    def test_anexo_sem_classificacao_declarada_e_nao_informada(self):
        registro = manifesto.entrada(self.write("a.pdf", "x"), self.root, origem="anexo")
        self.assertEqual((registro["origin"], registro["classification"]), ("anexo", "nao_informada"))

    def test_origem_local_nao_aceita_url_e_url_continua_exigindo_https(self):
        p = self.write("a.txt", "a")
        for campos in ({"url": "https://example.org/d", "origem": "arquivo_local"},
                       {"url": "http://example.org/d"}, {"origem": "url"}):
            with self.assertRaises(ValueError):
                manifesto.entrada(p, self.root, **campos)

    def test_manifesto_antigo_sem_campo_de_origem_continua_valido(self):
        p, registro = self.registrar()
        antigo = {k: v for k, v in registro.items() if k not in ("origin", "origin_note", "classification")}
        self.assertTrue(manifesto.verificar(self.root, self.dados(p, antigo))["ok"])

    def test_classificacoes_diferentes_viram_mista(self):
        caminho = self.root / "manifesto.json"
        _, publico = self.registrar()
        manifesto.adicionar(caminho, publico, "r")
        local = manifesto.entrada(self.write("b.csv", "b"), self.root, classificacao="interno")
        dados = manifesto.adicionar(caminho, local, "r")
        self.assertEqual(dados["classification"], "mista")
        self.assertTrue(manifesto.verificar(self.root, dados)["ok"])

    def test_pasta_registra_todos_os_arquivos_sem_listar_nomes(self):
        pasta = self.root / "dados"
        (pasta / "sub").mkdir(parents=True)
        (pasta / "maria_silva.csv").write_text("a", encoding="utf-8")
        (pasta / "sub" / "b.docx").write_bytes(b"\x00\x01")
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida), self.assertRaises(SystemExit) as fim:
            manifesto.principal(["criar", str(pasta)])
        self.assertEqual(fim.exception.code, 0, saida.getvalue())
        self.assertNotIn("maria_silva", saida.getvalue())
        dados = json.loads((pasta / "manifesto.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(i["path"] for i in dados["files"]), ["maria_silva.csv", "sub/b.docx"])
        self.assertTrue(manifesto.verificar(pasta, dados)["ok"])
        repetido = manifesto.adicionar_pasta(pasta / "manifesto.json", pasta, pasta, "r")
        self.assertEqual((repetido["novos"], repetido["ja_registrados"]), (0, 2))
        (pasta / "maria_silva.csv").write_text("mudou", encoding="utf-8")
        with self.assertRaises(ValueError):
            manifesto.adicionar_pasta(pasta / "manifesto.json", pasta, pasta, "r")

    def test_adicionar_em_manifesto_novo_e_repetido(self):
        p, registro = self.registrar()
        caminho = self.root / "manifesto.json"
        dados = manifesto.adicionar(caminho, registro, "id1")
        self.assertEqual(len(dados["files"]), 1)
        self.assertEqual(dados["completeness"], "unknown")
        with self.assertRaises(ValueError):
            manifesto.adicionar(caminho, registro, "id1")


class RespostaFake:
    def __init__(self, status, corpo, content_type="application/json", headers=None):
        self.status = status
        self.corpo = corpo
        self.headers = headers if headers is not None else {"Content-Type": content_type}

    def read(self, n=-1):
        if n is None or n < 0:
            n = len(self.corpo)
        dados, self.corpo = self.corpo[:n], self.corpo[n:]
        return dados

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class Baixar(CasoBase):
    def abrir_com(self, *resultados):
        fila = list(resultados)
        chamadas = []

        def abridor(pedido, timeout):
            chamadas.append(pedido.full_url)
            item = fila.pop(0)
            if isinstance(item, Exception):
                raise item
            return item

        abridor.chamadas = chamadas
        return abridor

    def test_ok_grava_bytes_e_hash(self):
        abridor = self.abrir_com(RespostaFake(200, b'{"a":1}', "application/json; charset=utf-8"))
        meta = baixar.baixar("https://example.org/api?x=1", self.root / "raw" / "dados.json", abridor=abridor,
                             esperar=lambda s: None)
        self.assertEqual((self.root / "raw" / "dados.json").read_bytes(), b'{"a":1}')
        self.assertEqual(meta["sha256"], hashlib.sha256(b'{"a":1}').hexdigest())
        self.assertEqual(meta["content_type"], "application/json")
        self.assertTrue(meta["ok"])
        self.assertTrue((self.root / "raw" / "dados.json.meta.json").is_file())

    def test_204_e_vazio(self):
        abridor = self.abrir_com(RespostaFake(204, b""))
        meta = baixar.baixar("https://example.org/api", self.root / "d.json", abridor=abridor, esperar=lambda s: None)
        self.assertEqual(meta["resultado"], "vazio")
        self.assertTrue(meta["ok"])
        self.assertFalse((self.root / "d.json").exists())

    def test_404_nao_repete(self):
        abridor = self.abrir_com(HTTPError("u", 404, "nf", {}, None))
        meta = baixar.baixar("https://example.org/api", self.root / "d.json", abridor=abridor, esperar=lambda s: None)
        self.assertEqual(meta["resultado"], "erro_http")
        self.assertEqual(len(abridor.chamadas), 1)
        self.assertFalse(meta["ok"])

    def test_429_repete_e_respeita_retry_after(self):
        abridor = self.abrir_com(HTTPError("u", 429, "many", {"Retry-After": "1"}, None), RespostaFake(200, b"ok"))
        esperas = []
        meta = baixar.baixar("https://example.org/api", self.root / "d.json", abridor=abridor,
                             esperar=esperas.append)
        self.assertEqual(meta["resultado"], "ok")
        self.assertEqual(meta["tentativas"], 2)
        self.assertTrue(all(e >= 1 for e in esperas))

    def test_403_nao_repete(self):
        abridor = self.abrir_com(HTTPError("u", 403, "forbidden", {}, None))
        meta = baixar.baixar("https://example.org/api", self.root / "d.json", abridor=abridor, esperar=lambda s: None)
        self.assertEqual((meta["resultado"], len(abridor.chamadas)), ("erro_http", 1))

    def test_limite_de_bytes(self):
        abridor = self.abrir_com(RespostaFake(200, b"0123456789"))
        meta = baixar.baixar("https://example.org/api", self.root / "d.json", max_bytes=5, abridor=abridor,
                             esperar=lambda s: None)
        self.assertEqual(meta["resultado"], "limite_excedido")
        self.assertFalse((self.root / "d.json").exists())
        self.assertFalse((self.root / "d.json.parte").exists())

    def test_html_em_pedido_de_json(self):
        # HTTP 200 com página de erro não é sucesso válido.
        abridor = self.abrir_com(RespostaFake(200, b"<html>erro</html>", "text/html"))
        meta = baixar.baixar("https://example.org/api", self.root / "d.json", tipo_esperado="application/json",
                             abridor=abridor, esperar=lambda s: None)
        self.assertEqual(meta["resultado"], "tipo_inesperado")
        self.assertFalse(meta["ok"])
        self.assertTrue((self.root / "d.json").exists())

    def test_falha_de_rede_esgota_tentativas(self):
        abridor = self.abrir_com(OSError("sem rede"), OSError("sem rede"), OSError("sem rede"))
        meta = baixar.baixar("https://example.org/api", self.root / "d.json", abridor=abridor, esperar=lambda s: None)
        self.assertEqual((meta["resultado"], len(abridor.chamadas)), ("falha", 3))
        self.assertFalse((self.root / "d.json.parte").exists())

    def test_segredo_na_consulta_e_ocultado(self):
        self.assertEqual(baixar.redigir_consulta("https://x.org/a?api_key=SEGREDO&q=1"), "api_key=%5Boculto%5D&q=1")
        self.assertEqual(baixar.url_sem_consulta("https://x.org/a?api_key=SEGREDO"), "https://x.org/a")

    def test_somente_https(self):
        with self.assertRaises(ValueError):
            baixar.baixar("http://example.org/api", self.root / "d.json", abridor=self.abrir_com(), esperar=lambda s: None)


class VerificarReferencias(unittest.TestCase):
    DOI = "10.1038/s41598-023-41032-5"
    TITULO = "Fabrication and errors in the bibliographic citations generated by ChatGPT"

    @staticmethod
    def registro_crossref(titulo, ano, tipo="application/json"):
        corpo = json.dumps({"message": {"title": [titulo], "issued": {"date-parts": [[ano]]}}}).encode()
        return RespostaFake(200, corpo, tipo)

    def abrir_com(self, *respostas):
        fila = list(respostas)
        urls = []

        def abridor(pedido, timeout):
            urls.append(pedido.full_url)
            item = fila.pop(0)
            if isinstance(item, Exception):
                raise item
            return item

        abridor.urls = urls
        return abridor

    def verificar(self, abridor, **campos):
        ref = {"doi": self.DOI, "titulo": self.TITULO, "ano": "2023", **campos}
        return verificar_referencias.verificar_lista([ref], abridor=abridor, esperar=lambda s: None)[0]

    def test_verificada(self):
        abridor = self.abrir_com(self.registro_crossref(self.TITULO, 2023))
        self.assertEqual(self.verificar(abridor)["situacao"], "verificada")
        self.assertIn("api.crossref.org/works/", abridor.urls[0])

    def test_divergente_por_titulo(self):
        abridor = self.abrir_com(self.registro_crossref("Outro artigo sobre outro assunto", 2023))
        self.assertEqual(self.verificar(abridor)["situacao"], "divergente")

    def test_divergente_por_ano(self):
        abridor = self.abrir_com(self.registro_crossref(self.TITULO, 2019))
        self.assertEqual(self.verificar(abridor)["situacao"], "divergente")

    def test_ano_diferente_em_um_e_aceito(self):
        # Impresso e online costumam diferir em um ano.
        abridor = self.abrir_com(self.registro_crossref(self.TITULO, 2024))
        self.assertEqual(self.verificar(abridor)["situacao"], "verificada")

    def test_crossref_404_tenta_openalex(self):
        openalex = RespostaFake(200, json.dumps({"title": self.TITULO, "publication_year": 2023}).encode())
        abridor = self.abrir_com(HTTPError("u", 404, "nf", {}, None), openalex)
        resultado = self.verificar(abridor)
        self.assertEqual((resultado["situacao"], resultado["base"]), ("verificada", "openalex"))

    def test_nao_encontrada(self):
        abridor = self.abrir_com(HTTPError("u", 404, "nf", {}, None), HTTPError("u", 404, "nf", {}, None))
        self.assertEqual(self.verificar(abridor)["situacao"], "nao_encontrada")

    def test_doi_invalido(self):
        resultado = verificar_referencias.verificar_lista([{"doi": "não é doi"}], offline=True)[0]
        self.assertEqual(resultado["situacao"], "doi_invalido")

    def test_erro_de_rede(self):
        abridor = self.abrir_com(HTTPError("u", 503, "down", {}, None))
        self.assertEqual(self.verificar(abridor)["situacao"], "erro")

    def test_offline_nao_afirma_verificacao(self):
        resultado = verificar_referencias.verificar_lista([{"doi": self.DOI}], offline=True)[0]
        self.assertEqual(resultado["situacao"], "nao_verificado")

    def test_doi_com_prefixo_e_normalizado(self):
        self.assertEqual(verificar_referencias.normalizar_doi("https://doi.org/10.1000/ABC."), "10.1000/ABC")


class AuditarTexto(unittest.TestCase):
    def test_vocabulario_vazio_reprova(self):
        r = auditar_texto.analisar("É importante destacar que o resultado melhorou. Diante desse cenário, cabe destacar mais um ponto.")
        self.assertFalse(r["ok"])
        self.assertEqual({v["termo"] for v in r["vocabulario_vazio"]}, {"é importante destacar", "diante desse cenário", "cabe destacar"})

    def test_texto_direto_passa(self):
        r = auditar_texto.analisar("A despesa paga cresceu 4% em 2025. A dotação autorizada ficou estável.")
        self.assertTrue(r["ok"])
        self.assertEqual(r["contagens"]["frases"], 2)

    def test_avisos_de_frase_longa_e_abertura_repetida(self):
        longa = " ".join(["palavra"] * 40) + "."
        texto = ("A despesa ficou estável.\n\nAlém disso, a receita subiu.\n\n"
                 "Além disso, a dívida caiu.\n\nAlém disso, o resultado melhorou.")
        r = auditar_texto.analisar(longa + "\n\n" + texto)
        self.assertEqual(len(r["avisos"]["frases_longas"]), 1)
        self.assertEqual(r["avisos"]["aberturas_repetidas"][0]["paragrafos"], [3, 4, 5])
        self.assertEqual(r["avisos"]["aberturas_repetidas"][0]["abertura"], "alem disso")

    def test_paralelismo_contado_como_aviso(self):
        r = auditar_texto.analisar("A reforma não apenas reduziu custos, mas também acelerou o atendimento.")
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["avisos"]["paralelismos"]), 1)


class Conciliar(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def metricas(self, nome, valor, unidade="BRL"):
        p = self.root / nome
        p.write_text(f"metric_id,value,unit,reference_period,scope\nm,{valor},{unidade},2025,sintetico\n", encoding="utf-8")
        return p

    def test_valores_monetarios_exatos(self):
        self.assertTrue(conciliar.comparar(self.metricas("a.csv", "0.30"), self.metricas("b.csv", "0.3"), {})["ok"])

    def test_diferenca_acima_da_tolerancia(self):
        self.assertFalse(conciliar.comparar(self.metricas("a.csv", "0.30"), self.metricas("b.csv", "0.32"), {"m": "0.01"})["ok"])

    def test_diferenca_dentro_da_tolerancia(self):
        self.assertTrue(conciliar.comparar(self.metricas("a.csv", "0.30"), self.metricas("b.csv", "0.32"), {"m": "0.03"})["ok"])

    def test_metadados_diferentes(self):
        self.assertFalse(conciliar.comparar(self.metricas("a.csv", "2"), self.metricas("b.csv", "2", "USD"), {})["ok"])


class Paginacao(unittest.TestCase):
    def paginas(self):
        return [
            {"page": 1, "status": 200, "total_pages": 2, "total_records": 2, "record_ids": ["a"]},
            {"page": 2, "status": 200, "total_pages": 2, "total_records": 2, "record_ids": ["b"]},
        ]

    def test_completa(self):
        self.assertTrue(paginacao.validar(self.paginas())["ok"])

    def test_truncada(self):
        self.assertFalse(paginacao.validar(self.paginas()[:1])["ok"])

    def test_registro_repetido(self):
        p = self.paginas()
        p[1]["record_ids"] = ["a"]
        self.assertFalse(paginacao.validar(p)["ok"])

    def test_204_inesperado(self):
        self.assertFalse(paginacao.validar([{"page": 1, "status": 204}])["ok"])

    def test_total_alterado(self):
        p = self.paginas()
        p[1]["total_records"] = 3
        self.assertFalse(paginacao.validar(p)["ok"])


class Cores(unittest.TestCase):
    def test_contraste_de_referencia_da_wcag(self):
        self.assertEqual(cores.contraste("#000000", "#FFFFFF"), 21.0)
        self.assertEqual(cores.contraste("#FFFFFF", "#FFFFFF"), 1.0)
        self.assertEqual(cores.contraste("777777", "#FFFFFF"), 4.48)

    def test_cores_da_marca_do_governo_federal(self):
        # Valores registrados em identidade-institucional.md: verde e amarelo não servem para texto.
        self.assertLess(cores.contraste("#00D000", "#FFFFFF"), cores.GRAFICO_MINIMO)
        self.assertLess(cores.contraste("#FFD000", "#FFFFFF"), cores.GRAFICO_MINIMO)
        self.assertGreaterEqual(cores.contraste("#183EFF", "#FFFFFF"), cores.TEXTO_MINIMO)

    def test_cor_invalida(self):
        with self.assertRaises(ValueError):
            cores.contraste("azul", "#FFFFFF")


class Grafico(unittest.TestCase):
    def test_formato_brasileiro_e_arredondamento_comercial(self):
        self.assertEqual(grafico.formatar(1234567.891, 2, "R$ "), "R$ 1.234.567,89")
        self.assertEqual(grafico.formatar(1.305, 2, unidade="%"), "1,31%")
        self.assertEqual(grafico.formatar(-2.5, 1, unidade="mi"), "-2,5 mi")
        self.assertEqual(grafico.formatar(None), "sem dado")

    def test_paletas_passam_no_contraste_de_grafico(self):
        for nome, paleta in grafico.PALETAS.items():
            for papel in ("destaque", "base", "segunda"):
                self.assertGreaterEqual(cores.contraste(paleta[papel], "#FFFFFF"), cores.GRAFICO_MINIMO, (nome, papel))
            self.assertGreaterEqual(cores.contraste(paleta["texto"], "#FFFFFF"), cores.TEXTO_MINIMO, nome)

    def test_validacao_recusa_o_que_nao_se_le(self):
        casos = [
            ({"tipo": "pizza", "rotulos": ["a"], "valores": [1]}, "tipo deve ser"),
            ({"tipo": "barras", "rotulos": list("abcdefghi"), "valores": list(range(9))}, "limite para barras"),
            ({"tipo": "barras", "rotulos": ["a", "b"], "valores": [1]}, "um valor por rótulo"),
            ({"tipo": "linha", "rotulos": ["a"], "valores": [None]}, "nenhum valor"),
            ({"tipo": "barras", "rotulos": ["a"], "series": [{"nome": "x", "valores": [1]}, {"nome": "y", "valores": [2]}]},
             "uma série"),
        ]
        for spec, trecho in casos:
            with self.assertRaises(ValueError) as erro:
                grafico.validar(spec)
            self.assertIn(trecho, str(erro.exception))

    def test_texto_alternativo_sai_dos_dados_e_preserva_ausencia(self):
        alt = grafico.texto_alternativo({"tipo": "barras", "rotulos": ["2024", "2025"], "valores": [10.5, None],
                                         "unidade": "%", "casas": 1})
        self.assertEqual(alt, "Gráfico de barras. 2024: 10,5%; 2025: sem dado.")

    def test_desenha_barras_com_valor_negativo(self):
        with tempfile.TemporaryDirectory() as tmp:
            for tipo in ("barras", "barras-h"):
                destino = Path(tmp) / f"{tipo}.png"
                alt = grafico.desenhar({"tipo": tipo, "rotulos": ["a", "b", "c"], "valores": [7.8, None, -7.1],
                                        "unidade": "%", "casas": 1}, destino)
                self.assertTrue(destino.is_file())
                self.assertIn("c: -7,1%", alt)

    def test_desenha_png_e_devolve_o_texto_alternativo(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "g.png"
            alt = grafico.desenhar({"tipo": "linha", "rotulos": ["a", "b", "c"], "valores": [1, None, 3]}, destino)
            self.assertTrue(destino.is_file() and destino.stat().st_size > 1000)
            self.assertIn("b: sem dado", alt)


class Renderizar(unittest.TestCase):
    def test_folha_de_contato_junta_as_paginas(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            imagens = []
            for i in range(4):
                caminho = Path(tmp) / f"p{i}.png"
                Image.new("RGB", (200, 120), "white").save(caminho)
                imagens.append(caminho)
            folha = renderizar.folha_de_contato(imagens, Path(tmp) / "folha.png", colunas=3)
            with Image.open(folha) as img:
                self.assertGreater(img.width, 3 * 200)
                self.assertGreater(img.height, 2 * 120)

    def test_paginas_png_a_partir_de_pdf(self):
        import pymupdf
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "a.pdf"
            with pymupdf.open() as doc:
                for _ in range(2):
                    doc.new_page().insert_text((72, 72), "Teste")
                doc.save(pdf)
            imagens = renderizar.paginas_png(pdf, Path(tmp) / "png")
            self.assertEqual(len(imagens), 2)
            self.assertTrue(all(Path(i).is_file() for i in imagens))

    def test_conversao_sem_libreoffice_informa_o_motivo(self):
        if renderizar.achar_soffice():
            self.skipTest("LibreOffice instalado: a conversão real é testada nas skills")
        with self.assertRaises((OSError, RuntimeError)):
            renderizar.converter("x.docx", ".")

if __name__ == "__main__":
    unittest.main()
