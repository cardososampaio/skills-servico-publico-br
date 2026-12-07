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
import contrato_saida  # noqa: E402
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
                                     recuperado_em="2026-12-02T12:00:00Z",
                                     classificacao="publico_agregado_nao_pessoal")
        return p, registro

    def dados(self, p, registro, completude="complete"):
        return {"run_id": "sintetico", "classification": "publico_agregado_nao_pessoal",
                "completeness": completude,
                "completeness_justification": "cobertura total da lista de arquivos",
                "files": [registro]}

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
            manifesto.principal(["criar", str(pasta), "--classificacao", "publico_agregado_nao_pessoal"])
        self.assertEqual(fim.exception.code, 0, saida.getvalue())
        self.assertNotIn("maria_silva", saida.getvalue())
        dados = json.loads((pasta / "manifesto.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(i["path"] for i in dados["files"]), ["maria_silva.csv", "sub/b.docx"])
        self.assertTrue(manifesto.verificar(pasta, dados)["ok"])
        repetido = manifesto.adicionar_pasta(pasta / "manifesto.json", pasta, pasta, "r",
                                             classificacao="publico_agregado_nao_pessoal")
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


class ManifestoComMetaDoDownload(CasoBase):
    """Defeitos achados na avaliação da govbr-ibge (7/12/2026): retrieved_at recebia a
    hora do registro, e a completude declarada não chegava ao coverage_status."""

    def baixado(self, corpo=b'{"a":1}'):
        destino = self.root / "raw" / "dados.json"
        abridor = lambda pedido, timeout: RespostaFake(200, corpo)  # noqa: E731
        meta = baixar.baixar("https://example.org/api/v1/dados?ano=2025&token=segredo", destino, abridor=abridor,
                             esperar=lambda s: None, hosts_permitidos={"example.org"})
        # Data de coleta antiga, para não coincidir com a hora do registro.
        meta["recuperado_em"] = "2026-12-07T20:13:42Z"
        (self.root / "raw" / "dados.json.meta.json").write_text(json.dumps(meta), encoding="utf-8")
        return destino

    def cli(self, *args):
        """Modo estrito: manifesto parcial válido sai com 0."""
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida), self.assertRaises(SystemExit) as fim:
            manifesto.principal(list(args))
        self.assertEqual(fim.exception.code, 0, saida.getvalue())
        return json.loads(saida.getvalue())

    def test_registro_usa_data_url_e_consulta_do_download(self):
        r = manifesto.entrada(self.baixado(), self.root, classificacao="publico_agregado_nao_pessoal")
        self.assertEqual(r["retrieved_at"], "2026-12-07T20:13:42Z")
        self.assertEqual(r["retrieved_at_basis"], "download")
        self.assertEqual((r["origin"], r["source_url"]), ("url", "https://example.org/api/v1/dados"))
        self.assertIn("ano=2025", r["query_redacted"])
        self.assertNotIn("segredo", r["query_redacted"])
        self.assertIn("baixado por baixar.py", r["origin_note"])

    def test_valor_informado_prevalece_sobre_o_meta(self):
        r = manifesto.entrada(self.baixado(), self.root, recuperado_em="2026-12-01T10:00:00Z",
                              descricao="nota do analista", consulta="ano=2024", origem="anexo")
        self.assertEqual((r["retrieved_at"], r["retrieved_at_basis"]), ("2026-12-01T10:00:00Z", "informada"))
        self.assertEqual((r["origin"], r["source_url"], r["origin_note"], r["query_redacted"]),
                         ("anexo", None, "nota do analista", "ano=2024"))

    def test_arquivo_alterado_depois_do_download_e_recusado(self):
        destino = self.baixado()
        destino.write_bytes(b'{"a":2}')
        with self.assertRaisesRegex(ValueError, "arquivo_alterado_desde_o_download"):
            manifesto.entrada(destino, self.root)

    def test_sem_meta_a_data_e_do_registro(self):
        r = manifesto.entrada(self.write("a.csv", "x"), self.root)
        self.assertEqual(r["retrieved_at_basis"], "registro")
        self.assertEqual(r["origin"], "arquivo_local")

    def test_criar_pela_linha_de_comando_usa_o_meta(self):
        destino = self.baixado()
        r = self.cli("criar", str(destino), "--raiz", str(self.root), "--classificacao", "publico_agregado_nao_pessoal")
        self.assertEqual(r["registro"]["retrieved_at"], "2026-12-07T20:13:42Z")
        self.assertEqual(r["coverage_status"], "desconhecida")

    def test_completude_declarada_chega_ao_coverage_status(self):
        p = self.write("a.csv", "x")
        r = self.cli("criar", str(p), "--classificacao", "interno", "--completude", "complete",
                     "--justificativa-completude", "todas as 27 UFs voltaram")
        self.assertEqual(r["coverage_status"], "completa")
        caminho = str(self.root / "manifesto.json")
        self.assertEqual(self.cli("completude", caminho, "--completude", "partial")["coverage_status"], "parcial")
        self.assertEqual(self.cli("verificar", str(self.root), caminho)["coverage_status"], "parcial")
        self.assertEqual(self.cli("completude", caminho, "--completude", "unknown")["coverage_status"], "desconhecida")
        self.assertEqual(self.cli("verificar", str(self.root), caminho)["coverage_status"], "desconhecida")

    def test_pasta_com_download_registra_o_meta_sem_meta_do_meta(self):
        self.baixado()
        r = self.cli("criar", str(self.root), "--classificacao", "publico_agregado_nao_pessoal")
        self.assertEqual(r["novos"], 2)
        dados = json.loads((self.root / "manifesto.json").read_text(encoding="utf-8"))
        por_nome = {Path(i["path"]).name: i for i in dados["files"]}
        self.assertEqual(por_nome["dados.json"]["retrieved_at_basis"], "download")
        self.assertEqual(por_nome["dados.json.meta.json"]["retrieved_at_basis"], "registro")
        self.assertTrue(manifesto.verificar(self.root, dados, conferir_pasta=True,
                                            manifesto_caminho=self.root / "manifesto.json")["ok"])

    def test_base_da_data_invalida_reprova(self):
        p, registro = self.registrar_simples()
        registro["retrieved_at_basis"] = "palpite"
        dados = {"run_id": "r", "classification": "interno", "completeness": "unknown", "files": [registro]}
        self.assertIn("arquivo_0:base_da_data_invalida", manifesto.verificar(self.root, dados)["problemas"])

    def registrar_simples(self):
        p = self.write("b.csv", "y")
        return p, manifesto.entrada(p, self.root, classificacao="interno")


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
                             esperar=lambda s: None, hosts_permitidos={"example.org"})
        self.assertEqual((self.root / "raw" / "dados.json").read_bytes(), b'{"a":1}')
        self.assertEqual(meta["sha256"], hashlib.sha256(b'{"a":1}').hexdigest())
        self.assertEqual(meta["content_type"], "application/json")
        self.assertTrue(meta["ok"])
        self.assertTrue((self.root / "raw" / "dados.json.meta.json").is_file())

    def test_204_e_vazio(self):
        abridor = self.abrir_com(RespostaFake(204, b""))
        meta = baixar.baixar("https://example.org/api", self.root / "d.json", abridor=abridor, esperar=lambda s: None,
                             hosts_permitidos={"example.org"})
        self.assertEqual(meta["resultado"], "vazio")
        self.assertTrue(meta["ok"])
        self.assertFalse((self.root / "d.json").exists())

    def test_404_nao_repete(self):
        abridor = self.abrir_com(HTTPError("u", 404, "nf", {}, None))
        meta = baixar.baixar("https://example.org/api", self.root / "d.json", abridor=abridor, esperar=lambda s: None,
                             hosts_permitidos={"example.org"})
        self.assertEqual(meta["resultado"], "erro_http")
        self.assertEqual(len(abridor.chamadas), 1)
        self.assertFalse(meta["ok"])

    def test_429_repete_e_respeita_retry_after(self):
        abridor = self.abrir_com(HTTPError("u", 429, "many", {"Retry-After": "1"}, None), RespostaFake(200, b"ok"))
        esperas = []
        meta = baixar.baixar("https://example.org/api", self.root / "d.json", abridor=abridor,
                             esperar=esperas.append, hosts_permitidos={"example.org"})
        self.assertEqual(meta["resultado"], "ok")
        self.assertEqual(meta["tentativas"], 2)
        self.assertTrue(all(e >= 1 for e in esperas))

    def test_403_nao_repete(self):
        abridor = self.abrir_com(HTTPError("u", 403, "forbidden", {}, None))
        meta = baixar.baixar("https://example.org/api", self.root / "d.json", abridor=abridor, esperar=lambda s: None,
                             hosts_permitidos={"example.org"})
        self.assertEqual((meta["resultado"], len(abridor.chamadas)), ("erro_http", 1))

    def test_limite_de_bytes(self):
        abridor = self.abrir_com(RespostaFake(200, b"0123456789"))
        meta = baixar.baixar("https://example.org/api", self.root / "d.json", max_bytes=5, abridor=abridor,
                             esperar=lambda s: None, hosts_permitidos={"example.org"})
        self.assertEqual(meta["resultado"], "limite_excedido")
        self.assertFalse((self.root / "d.json").exists())
        self.assertFalse((self.root / "d.json.parte").exists())

    def test_html_em_pedido_de_json(self):
        # HTTP 200 com página de erro não é sucesso válido.
        abridor = self.abrir_com(RespostaFake(200, b"<html>erro</html>", "text/html"))
        meta = baixar.baixar("https://example.org/api", self.root / "d.json", tipo_esperado="application/json",
                             abridor=abridor, esperar=lambda s: None, hosts_permitidos={"example.org"})
        self.assertEqual(meta["resultado"], "tipo_inesperado")
        self.assertFalse(meta["ok"])
        self.assertTrue((self.root / "d.json").exists())

    def test_falha_de_rede_esgota_tentativas(self):
        abridor = self.abrir_com(OSError("sem rede"), OSError("sem rede"), OSError("sem rede"))
        meta = baixar.baixar("https://example.org/api", self.root / "d.json", abridor=abridor, esperar=lambda s: None,
                             hosts_permitidos={"example.org"})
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

    def test_ano_diferente_em_um_e_parcialmente_verificado(self):
        # Impresso e online costumam diferir em um ano: parcial, nunca verificada.
        abridor = self.abrir_com(self.registro_crossref(self.TITULO, 2024))
        self.assertEqual(self.verificar(abridor)["situacao"], "parcialmente_verificada")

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

    def tol(self, valor, **extras):
        base = {"unidade": "BRL", "tolerancia_absoluta": valor,
                "justificativa": "arredondamento de centavos na fonte",
                "definida_em": "2026-12-01"}
        base.update(extras)
        return {"m": base}

    def test_diferenca_acima_da_tolerancia(self):
        self.assertFalse(conciliar.comparar(self.metricas("a.csv", "0.30"), self.metricas("b.csv", "0.32"), self.tol("0.01"))["ok"])

    def test_diferenca_dentro_da_tolerancia(self):
        self.assertTrue(conciliar.comparar(self.metricas("a.csv", "0.30"), self.metricas("b.csv", "0.32"), self.tol("0.03"))["ok"])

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

class ContratoSaida(unittest.TestCase):
    def test_montar_rejeita_status_invalido(self):
        with self.assertRaises(ValueError):
            contrato_saida.montar_saida(verification_status="aprovado")

    def test_diagnostico_sai_zero_com_pendencia_declarada(self):
        r = contrato_saida.montar_saida(verification_status="nao_verificado",
                                        coverage_status="inexistente",
                                        blocking_issues=["verificacao_offline_pendente"],
                                        next_action="Conferir manualmente.")
        self.assertFalse(r["ok"])
        self.assertEqual(contrato_saida.decidir_exit(r, "diagnostico"), 0)
        self.assertEqual(contrato_saida.decidir_exit(r, "estrito"), 1)

    def test_diagnostico_sem_next_action_nao_sai_zero(self):
        r = contrato_saida.montar_saida(verification_status="nao_verificado",
                                        coverage_status="inexistente",
                                        blocking_issues=["pendencia"])
        # montar_saida preenche next_action padrão; sem ele, decidir_exit barra.
        r["next_action"] = ""
        self.assertEqual(contrato_saida.decidir_exit(r, "diagnostico"), 1)

    def test_estrito_exige_verificacao_e_cobertura(self):
        r = contrato_saida.montar_saida(verification_status="verificado", coverage_status="completa")
        self.assertEqual(contrato_saida.decidir_exit(r, "estrito"), 0)

    def test_estrito_bloqueia_verificacao_parcial_sem_pendencia(self):
        # P1: verificação parcial é verificação não concluída; o portão
        # estrito bloqueia mesmo sem blocking_issues declarado.
        r = contrato_saida.montar_saida(verification_status="parcialmente_verificado",
                                        coverage_status="completa")
        self.assertFalse(r["ok"])
        self.assertEqual(contrato_saida.decidir_exit(r, "estrito"), 1)
        self.assertEqual(contrato_saida.decidir_exit(r, "diagnostico"), 0)

    def test_estrito_bloqueia_verificacao_parcial_com_pendencia_declarada(self):
        r = contrato_saida.montar_saida(verification_status="parcialmente_verificado",
                                        coverage_status="parcial",
                                        blocking_issues=["referencias_parcialmente_verificadas"],
                                        next_action="Conferir a edição antes de citar.")
        self.assertFalse(r["ok"])
        self.assertEqual(contrato_saida.decidir_exit(r, "estrito"), 1)
        self.assertEqual(contrato_saida.decidir_exit(r, "diagnostico"), 0)

    def test_estrito_bloqueia_cobertura_parcial_sem_pendencia(self):
        r = contrato_saida.montar_saida(verification_status="verificado",
                                        coverage_status="parcial")
        self.assertEqual(contrato_saida.decidir_exit(r, "estrito"), 1)
        self.assertEqual(contrato_saida.decidir_exit(r, "diagnostico"), 0)

    def test_estrito_bloqueia_cobertura_inexistente_sem_pendencia(self):
        r = contrato_saida.montar_saida(verification_status="verificado",
                                        coverage_status="inexistente")
        self.assertFalse(r["ok"])
        self.assertEqual(contrato_saida.decidir_exit(r, "estrito"), 1)
        self.assertEqual(contrato_saida.decidir_exit(r, "diagnostico"), 0)

    def test_estrito_permite_parcial_quando_verificacao_nao_exigida(self):
        # Opt-out explícito (baixar.py, paginacao.py, validar_csv.py):
        # quem não verifica fato pode declarar a parcial sem bloquear.
        r = contrato_saida.montar_saida(verification_status="parcialmente_verificado",
                                        coverage_status="completa")
        self.assertEqual(contrato_saida.decidir_exit(r, "estrito", exigir_verificacao=False), 0)

    def test_montar_rejeita_coverage_integral(self):
        # P1: "integral" não existe no contrato; o canônico é "completa".
        with self.assertRaises(ValueError):
            contrato_saida.montar_saida(coverage_status="integral")

    def test_montar_rejeita_valores_trocados_de_campo(self):
        # P1: "erro" é verification_status, não execution_status; "bloqueado"
        # é execution_status, não verification_status.
        with self.assertRaises(ValueError):
            contrato_saida.montar_saida(execution_status="erro")
        with self.assertRaises(ValueError):
            contrato_saida.montar_saida(verification_status="bloqueado")


class VerificarReferenciasContrato(unittest.TestCase):
    DOI = "10.1038/s41598-023-41032-5"
    TITULO = "Fabrication and errors in the bibliographic citations generated by ChatGPT"

    @staticmethod
    def registro(titulo, ano):
        corpo = json.dumps({"message": {"title": [titulo], "issued": {"date-parts": [[ano]]}}}).encode()
        return RespostaFake(200, corpo)

    def abrir_com(self, *respostas):
        fila = list(respostas)

        def abridor(pedido, timeout):
            item = fila.pop(0)
            if isinstance(item, Exception):
                raise item
            return item
        return abridor

    def verificar(self, abridor, **campos):
        ref = {"doi": self.DOI, "titulo": self.TITULO, "ano": "2023", **campos}
        return verificar_referencias.verificar_lista([ref], abridor=abridor, esperar=lambda s: None)[0]

    def test_offline_nunca_ok_e_cobertura_inexistente(self):
        resultados = verificar_referencias.verificar_lista([{"doi": self.DOI}], offline=True)
        resumo = verificar_referencias.resumir(resultados, offline=True)
        self.assertEqual(resultados[0]["situacao"], "nao_verificado")
        self.assertFalse(resumo["ok"])
        self.assertEqual(resumo["verification_status"], "nao_verificado")
        self.assertEqual(resumo["coverage_status"], "inexistente")
        self.assertIn("verificacao_offline_pendente", resumo["blocking_issues"])
        self.assertEqual(contrato_saida.decidir_exit(resumo, "estrito"), 1)
        self.assertEqual(contrato_saida.decidir_exit(resumo, "diagnostico"), 0)

    def test_offline_cli_estrito_sai_1_e_diagnostico_sai_0(self):
        import subprocess
        raiz = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            refs = Path(tmp) / "refs.csv"
            refs.write_text("doi,titulo,ano\n10.1000/xyz,Titulo,2023\n", encoding="utf-8")
            for modo, esperado in (("estrito", 1), ("diagnostico", 0)):
                proc = subprocess.run(
                    [sys.executable, str(raiz / "nucleo" / "scripts" / "verificar_referencias.py"),
                     str(refs), "--saida", str(Path(tmp) / modo), "--offline", "--modo", modo],
                    capture_output=True, text=True)
                self.assertEqual(proc.returncode, esperado, proc.stdout + proc.stderr)
                self.assertIn("nao_verificado", proc.stdout)

    def test_titulo_vazio_nunca_verificado(self):
        abridor = self.abrir_com(self.registro(self.TITULO, 2023))
        self.assertEqual(self.verificar(abridor, titulo="")["situacao"], "nao_verificado")

    def test_ano_vazio_ou_nao_numerico_nunca_verificado(self):
        for ano in ("", "s.d.", "2023?"):
            abridor = self.abrir_com(self.registro(self.TITULO, 2023))
            self.assertEqual(self.verificar(abridor, ano=ano)["situacao"], "nao_verificado", ano)

    def test_um_ano_de_diferenca_e_parcial_e_bloqueia_no_estrito(self):
        abridor = self.abrir_com(self.registro(self.TITULO, 2024))
        resultado = self.verificar(abridor)
        self.assertEqual(resultado["situacao"], "parcialmente_verificada")
        resumo = verificar_referencias.resumir([resultado])
        self.assertFalse(resumo["ok"])
        self.assertEqual(contrato_saida.decidir_exit(resumo, "estrito"), 1)


class ManifestoContrato(CasoBase):
    def test_sem_classificacao_nunca_presume_publico(self):
        p = self.write("a.txt", "a")
        registro = manifesto.entrada(p, self.root, "https://example.org/d")
        self.assertEqual(registro["classification"], "nao_informada")

    def test_verificar_reprova_classificacao_nao_informada(self):
        p = self.write("a.txt", "a")
        registro = manifesto.entrada(p, self.root, "https://example.org/d")
        dados = {"run_id": "r", "classification": "nao_informada", "completeness": "unknown",
                 "files": [registro]}
        resultado = manifesto.verificar(self.root, dados)
        self.assertFalse(resultado["ok"])
        self.assertIn("arquivo_0:classificacao_nao_informada", resultado["problemas"])

    def test_completude_complete_exige_justificativa(self):
        caminho = self.root / "manifesto.json"
        with self.assertRaises(ValueError):
            manifesto.definir_completude(caminho, "complete")
        p = self.write("a.txt", "a")
        registro = manifesto.entrada(p, self.root, classificacao="interno")
        manifesto.adicionar(caminho, registro, "r")
        with self.assertRaises(ValueError):
            manifesto.definir_completude(caminho, "complete")
        dados = manifesto.definir_completude(caminho, "complete", "cobertura total da lista de arquivos")
        self.assertEqual(dados["completeness_justification"], "cobertura total da lista de arquivos")
        self.assertTrue(manifesto.verificar(self.root, dados)["ok"])

    def test_criar_com_completude_complete_sem_justificativa_falha(self):
        p = self.write("a.txt", "a")
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida), self.assertRaises(SystemExit) as fim:
            manifesto.principal(["criar", str(p), "--classificacao", "interno",
                                 "--completude", "complete"])
        self.assertEqual(fim.exception.code, 1)

    def test_subcomando_completude(self):
        caminho = self.root / "manifesto.json"
        p = self.write("a.txt", "a")
        registro = manifesto.entrada(p, self.root, classificacao="interno")
        manifesto.adicionar(caminho, registro, "r")
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida), self.assertRaises(SystemExit) as fim:
            manifesto.principal(["completude", str(caminho), "--completude", "partial"])
        self.assertEqual(fim.exception.code, 0, saida.getvalue())
        self.assertEqual(json.loads(caminho.read_text(encoding="utf-8"))["completeness"], "partial")

    def test_conferir_pasta_conta_arquivo_ausente_do_manifesto(self):
        p = self.write("a.txt", "a")
        registro = manifesto.entrada(p, self.root, classificacao="interno")
        dados = {"run_id": "r", "classification": "interno", "completeness": "unknown", "files": [registro]}
        self.write("b.txt", "b")
        resultado = manifesto.verificar(self.root, dados, conferir_pasta=True)
        self.assertFalse(resultado["ok"])
        self.assertEqual(resultado["nao_registrados"], 1)
        self.assertIn("arquivos_nao_registrados:1", resultado["problemas"])
        self.assertNotIn("b.txt", json.dumps(resultado))


class BaixarSeguranca(CasoBase):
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

    def test_host_fora_da_allowlist_recusado_sem_pedido(self):
        abridor = self.abrir_com()
        with self.assertRaises(ValueError):
            baixar.baixar("https://evil.example/x", self.root / "d.json", abridor=abridor,
                          esperar=lambda s: None, hosts_permitidos={"example.org"})
        self.assertEqual(abridor.chamadas, [])

    def test_destino_privado_e_metadados_bloqueados(self):
        # A allowlist inclui os proprios literais, para que o bloqueio
        # testado aqui seja o de destino privado, nao o de allowlist.
        for url in ("https://127.0.0.1/x", "https://10.0.0.5/x", "https://169.254.169.254/x",
                    "https://[::1]/x", "https://metadata.google.internal/x",
                    "https://[::ffff:127.0.0.1]/x", "https://[::ffff:10.0.0.1]/x"):
            host = url.split("://")[1].split("/")[0].strip("[]")
            with self.assertRaises(ValueError, msg=url):
                baixar.baixar(url, self.root / "d.json", abridor=self.abrir_com(),
                              esperar=lambda s: None, hosts_permitidos={host})

    def test_dns_privado_bloqueado(self):
        from unittest import mock
        with mock.patch.object(baixar, "_resolver_ips", return_value=["10.1.2.3"]):
            with self.assertRaises(ValueError):
                baixar.validar_destino("https://example.org/x", hosts_permitidos={"example.org"})

    def test_redirecionamento_externo_bloqueado_e_host_final_registrado(self):
        resposta = RespostaFake(200, b"conteudo secreto do corpo")
        resposta.geturl = lambda: "https://evil.example/roubado"
        abridor = self.abrir_com(resposta)
        meta = baixar.baixar("https://example.org/x", self.root / "d.json", abridor=abridor,
                             esperar=lambda s: None, hosts_permitidos={"example.org"})
        self.assertEqual(meta["resultado"], "bloqueado")
        self.assertFalse(meta["ok"])
        self.assertEqual(meta["host_final"], "evil.example")
        self.assertFalse((self.root / "d.json").exists())
        gravado = json.loads((self.root / "d.json.meta.json").read_text(encoding="utf-8"))
        self.assertEqual(gravado["host_final"], "evil.example")
        self.assertNotIn("conteudo secreto", json.dumps(meta))

    def test_redirecionamento_dentro_da_allowlist_passa(self):
        resposta = RespostaFake(200, b"ok")
        resposta.geturl = lambda: "https://example.org/final"
        abridor = self.abrir_com(resposta)
        meta = baixar.baixar("https://example.org/x", self.root / "d.json", abridor=abridor,
                             esperar=lambda s: None, hosts_permitidos={"example.org"})
        self.assertTrue(meta["ok"])
        self.assertEqual(meta["host_final"], "example.org")

    def test_hosts_de_fontes_oficiais(self):
        raiz = Path(__file__).resolve().parents[1]
        hosts = baixar.hosts_de_fontes_oficiais(raiz / "nucleo" / "fontes-oficiais.csv")
        self.assertIn("api.crossref.org", hosts)
        self.assertIn("dados.gov.br", hosts)

    def test_erro_http_nao_traz_corpo(self):
        abridor = self.abrir_com(HTTPError("u", 404, "nf", {}, None))
        meta = baixar.baixar("https://example.org/x", self.root / "d.json", abridor=abridor,
                             esperar=lambda s: None, hosts_permitidos={"example.org"})
        self.assertEqual(meta["mensagem"], "HTTP 404")


class ConciliarTolerancia(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def metricas(self, nome, valor, unidade="BRL"):
        p = self.root / nome
        p.write_text(f"metric_id,value,unit,reference_period,scope\nm,{valor},{unidade},2025,sintetico\n", encoding="utf-8")
        return p

    def tol(self, **campos):
        base = {"unidade": "BRL", "tolerancia_absoluta": "0.03",
                "justificativa": "arredondamento de centavos", "definida_em": "2026-12-01"}
        base.update(campos)
        return {"m": base}

    def test_tolerancia_sem_justificativa_rejeitada(self):
        for tol in ({"m": {"unidade": "BRL", "tolerancia_absoluta": "0.03"}},
                    {"m": {"unidade": "BRL", "tolerancia_absoluta": "0.03", "justificativa": "  "}},
                    {"m": "0.03"}):
            with self.assertRaises(ValueError, msg=str(tol)):
                conciliar.comparar(self.metricas("a.csv", "0.30"), self.metricas("b.csv", "0.32"), tol)

    def test_tolerancia_acima_da_precisao_declarada_rejeitada(self):
        with self.assertRaises(ValueError):
            conciliar.comparar(self.metricas("a.csv", "0.30"), self.metricas("b.csv", "0.32"),
                               self.tol(tolerancia_absoluta="0.05", precisao_declarada="0.01"))

    def test_sem_pre_registro_avisa_e_registra(self):
        tol = self.tol()
        del tol["m"]["definida_em"]
        resultado = conciliar.comparar(self.metricas("a.csv", "0.30"), self.metricas("b.csv", "0.32"), tol)
        self.assertTrue(resultado["ok"])
        self.assertFalse(resultado["tolerancias"]["m"]["pre_registrada"])
        self.assertTrue(any("sem_pre_registro" in a for a in resultado["avisos"]))

    def test_com_pre_registro_registra_definicao_antes(self):
        resultado = conciliar.comparar(self.metricas("a.csv", "0.30"), self.metricas("b.csv", "0.32"), self.tol())
        self.assertTrue(resultado["tolerancias"]["m"]["pre_registrada"])

    def test_tolerancia_relativa(self):
        tol = {"m": {"unidade": "BRL", "tolerancia_relativa": "0.10",
                     "justificativa": "variacao amostral", "definida_em": "2026-12-01"}}
        self.assertTrue(conciliar.comparar(self.metricas("a.csv", "100"), self.metricas("b.csv", "109"), tol)["ok"])
        self.assertFalse(conciliar.comparar(self.metricas("a.csv", "100"), self.metricas("b.csv", "111"), tol)["ok"])

    def test_unidade_da_tolerancia_precisa_ser_a_da_metrica(self):
        with self.assertRaises(ValueError):
            conciliar.comparar(self.metricas("a.csv", "0.30"), self.metricas("b.csv", "0.32"),
                               self.tol(unidade="USD"))


class ValidarCsvColunas(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.contrato = {
            "classification": "publico_agregado_nao_pessoal",
            "columns": {"id": {"type": "string"}, "valor": {"type": "decimal"}},
            "primary_key": ["id"], "min_rows": 1,
        }

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, nome, texto, encoding="utf-8"):
        p = self.root / nome
        p.write_bytes(texto.encode(encoding))
        return p

    def test_colunas_faltantes_extras_e_duplicadas(self):
        p = self.write("x.csv", "id,valor,valor\n1,2,3\n")
        r = validar_csv.validar(p, self.contrato)
        self.assertFalse(r["ok"])
        self.assertEqual(r["colunas_duplicadas"], ["valor"])
        p = self.write("x.csv", "id\n1\n")
        r = validar_csv.validar(p, self.contrato)
        self.assertEqual(r["colunas_faltantes"], ["valor"])
        p = self.write("x.csv", "id,valor,extra\n1,2,3\n")
        r = validar_csv.validar(p, self.contrato)
        self.assertEqual(r["colunas_extras"], ["extra"])

    def test_bom_utf8_sig_e_aceito(self):
        p = self.write("x.csv", "id,valor\n1,2\n", encoding="utf-8-sig")
        self.assertTrue(validar_csv.validar(p, self.contrato)["ok"])


class PaginacaoContagens(unittest.TestCase):
    def test_contagens_por_tipo_sem_colapsar(self):
        paginas = [
            {"page": 1, "status": 200, "total_pages": 2, "total_records": 3, "record_ids": ["a", "b"]},
            {"page": 2, "status": 200, "total_pages": 2, "total_records": 3, "record_ids": ["a", "a"]},
        ]
        r = paginacao.validar(paginas)
        self.assertFalse(r["ok"])
        self.assertEqual(r["contagens"]["registro_repetido"], 2)

    def test_totais_validados_mesmo_em_pagina_nao_200(self):
        paginas = [
            {"page": 1, "status": 200, "total_pages": 2, "total_records": 2, "record_ids": ["a"]},
            {"page": 2, "status": 500, "total_pages": 2, "total_records": 3, "record_ids": ["b"]},
        ]
        r = paginacao.validar(paginas)
        self.assertFalse(r["ok"])
        self.assertIn("total_alterado_durante_a_coleta", r["problemas"])
        self.assertEqual(r["contagens"]["total_alterado_durante_a_coleta"], 1)


if __name__ == "__main__":
    unittest.main()
