import json
import ssl
import subprocess
import sys
import unittest
from datetime import date
from email.message import Message
from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock, Mock
from urllib.error import HTTPError, URLError
from urllib.request import Request

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import registro_afirmacoes
import verificar_links


class VerificacaoDeLinks(unittest.TestCase):
    def test_offline_elimina_duplicata_sem_abrir_a_url(self):
        abridor = Mock()
        url = "https://exemplo.gov.br/"
        resultados = verificar_links.verificar_lista([url, url], offline=True, abridor=abridor)
        self.assertEqual(resultados, [{"url": url, "estado": "nao_verificado"}])
        abridor.assert_not_called()

    def test_url_invalida_nao_expõe_credencial_nem_interrompe_lista(self):
        abridor = Mock()
        urls = [
            "https://usuario:valor-ficticio@exemplo.gov.br/",
            "https://exemplo.gov.br/?%74oken=valor-ficticio",
            "https://[invalido",
            "https://exemplo.gov.br:abc/",
            "https://exemplo.gov.br/",
        ]
        resultados = verificar_links.verificar_lista(urls, offline=True, abridor=abridor)
        self.assertEqual([item["estado"] for item in resultados], ["invalida"] * 4 + ["nao_verificado"])
        self.assertNotIn("valor-ficticio", json.dumps(resultados))
        abridor.assert_not_called()

    def test_redirecionamento_improprio_nao_abre_destino_nem_repete(self):
        origem = "https://exemplo.gov.br/"
        for destino in ("http://exemplo.gov.br/", "https://exemplo.gov.br/?token=valor-ficticio"):
            with self.subTest(destino=destino):
                cabecalhos = Message()
                cabecalhos["Location"] = destino
                navegador = Mock()
                redirecionador = verificar_links.RedirecionamentoHTTPS()
                redirecionador.parent = navegador
                abridor = Mock(side_effect=lambda pedido, timeout: redirecionador.http_error_302(
                    Request(origem), BytesIO(), 302, "Found", cabecalhos))

                resultado = verificar_links.verificar(origem, abridor, 1, esperar=Mock())

                self.assertEqual(resultado["estado"], "invalida")
                self.assertNotIn(destino, json.dumps(resultado))
                navegador.open.assert_not_called()
                abridor.assert_called_once()

    def test_keyword_e_signal_nao_sao_parametro_de_credencial(self):
        # Parâmetros reais de busca em órgãos públicos: ?keyword= e ?signal=
        # contêm "key" e "sig" como substring e não indicam credencial.
        urls = [
            "https://exemplo.gov.br/busca?keyword=licitacao",
            "https://exemplo.gov.br/pesquisa?signal=alerta&keyword=contrato",
            "https://exemplo.gov.br/busca?q=licitacao",
        ]
        resultados = verificar_links.verificar_lista(urls, offline=True, abridor=Mock())
        self.assertEqual([item["estado"] for item in resultados], ["nao_verificado"] * 3)
        for nome in ("token", "api_key", "apiKey", "access-token", "client_secret", "senha"):
            with self.subTest(nome=nome):
                resultado = verificar_links.verificar_lista(
                    [f"https://exemplo.gov.br/busca?{nome}=valor-ficticio"],
                    offline=True, abridor=Mock())
                self.assertEqual(resultado[0]["estado"], "invalida")
                self.assertEqual(resultado[0]["mensagem"], "parametro_de_credencial")

    def test_401_registra_www_authenticate_sem_ler_corpo(self):
        class CorpoProibido(BytesIO):
            def read(self, *args, **kwargs):
                raise AssertionError("o corpo da resposta de erro não deve ser lido")

        url = "https://exemplo.gov.br/restrito"
        erro = HTTPError(url, 401, "Unauthorized",
                         {"WWW-Authenticate": 'Basic realm="Area restrita"'},
                         CorpoProibido(b"conteudo sensivel que nao deve ser registrado"))
        resultado = verificar_links.verificar(url, Mock(side_effect=erro), 1, esperar=Mock())
        self.assertEqual((resultado["estado"], resultado["http_status"]), ("erro_http", 401))
        self.assertEqual(resultado["www_authenticate"], 'Basic realm="Area restrita"')
        self.assertNotIn("conteudo sensivel", json.dumps(resultado))
        sem_cabecalho = HTTPError(url, 403, "Forbidden", {}, BytesIO(b""))
        resultado = verificar_links.verificar(url, Mock(side_effect=sem_cabecalho), 1, esperar=Mock())
        self.assertEqual((resultado["estado"], resultado["http_status"]), ("erro_http", 403))
        self.assertNotIn("www_authenticate", resultado)

    def test_403_nao_e_repetido(self):
        url = "https://exemplo.gov.br/restrito"
        abridor = Mock(side_effect=HTTPError(url, 403, "Forbidden", {}, None))
        esperar = Mock()
        resultado = verificar_links.verificar(url, abridor, 1, esperar=esperar)
        self.assertEqual((resultado["estado"], resultado["http_status"]), ("erro_http", 403))
        abridor.assert_called_once()
        esperar.assert_not_called()

    def test_503_repetido_uma_vez_e_destino_final_registrado(self):
        url = "https://exemplo.gov.br/"
        resposta = MagicMock()
        resposta.__enter__.return_value.status = 200
        resposta.__enter__.return_value.url = url + "documento"
        abridor = Mock(side_effect=[HTTPError(url, 503, "Service Unavailable", {}, None), resposta])
        resultado = verificar_links.verificar(url, abridor, 1, esperar=Mock())
        self.assertEqual((resultado["estado"], resultado["tentativas"], resultado["para"]),
                         ("redirecionado", 2, url + "documento"))
        self.assertEqual(abridor.call_count, 2)

    def test_certificado_invalido_nao_e_repetido(self):
        abridor = Mock(side_effect=URLError(ssl.SSLCertVerificationError("certificado inválido")))
        resultado = verificar_links.verificar("https://exemplo.gov.br/", abridor, 1, esperar=Mock())
        self.assertEqual(resultado["estado"], "falha_de_certificado")
        abridor.assert_called_once()


class RegistroDeAfirmacoes(unittest.TestCase):
    def setUp(self):
        self.hoje = date(2026, 12, 2)
        self.afirmacao = {
            "afirmacao": "O documento usa trimestre civil.",
            "fonte": "Órgão fictício",
            "url": "https://exemplo.gov.br/documento",
            "citacao": "trimestre civil",
            "localizacao": "página 3",
            "data_acesso": self.hoje.isoformat(),
            "status": "verificado",
            "tipo": "fato",
            "central": True,
        }

    def test_central_verificada_tem_citacao_localizavel(self):
        resultado = registro_afirmacoes.validar_registro([self.afirmacao], self.hoje)
        self.assertTrue(resultado["ok"])
        self.assertEqual(resultado["centrais"], {"total": 1, "verificadas": 1})
        sem_trecho = dict(self.afirmacao, citacao="", localizacao="")
        erros = registro_afirmacoes.conferir_afirmacao(sem_trecho, self.hoje)
        self.assertEqual(set(erros), {"citacao:vazio_em_verificado", "localizacao:vazio_em_verificado"})

    def test_indicio_nao_sustenta_afirmacao_central(self):
        indicio = dict(self.afirmacao, status="indicio", citacao="", localizacao="")
        self.assertEqual(registro_afirmacoes.conferir_afirmacao(indicio, self.hoje), ["central:nao_verificada"])
        self.assertEqual(registro_afirmacoes.conferir_afirmacao(dict(indicio, central=False), self.hoje), [])

    def test_arquivo_local_sem_url_exige_hash_no_manifesto(self):
        local = dict(self.afirmacao, url="", origem="arquivo_local",
                     manifesto_hash="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")
        self.assertEqual(registro_afirmacoes.conferir_afirmacao(local, self.hoje), [])
        sem_hash = dict(local, manifesto_hash="")
        self.assertIn("manifesto_hash:vazio_em_arquivo_local",
                      registro_afirmacoes.conferir_afirmacao(sem_hash, self.hoje))
        hash_invalido = dict(local, manifesto_hash="abc123")
        self.assertIn("manifesto_hash:fora_do_formato",
                      registro_afirmacoes.conferir_afirmacao(hash_invalido, self.hoje))
        sem_origem = dict(self.afirmacao, url="")
        self.assertIn("url:vazio",
                      registro_afirmacoes.conferir_afirmacao(sem_origem, self.hoje))

    def test_item_malformado_nao_interrompe_registro(self):
        registro = [None, dict(self.afirmacao, url="https://[invalido"), self.afirmacao]
        resultado = registro_afirmacoes.validar_registro(registro, self.hoje)
        self.assertFalse(resultado["ok"])
        self.assertEqual([item["indice"] for item in resultado["problemas"]], [0, 1])
        self.assertEqual(resultado["centrais"]["verificadas"], 2)

    def test_contagem_usa_mesmo_status_validado(self):
        resultado = registro_afirmacoes.validar_registro([dict(self.afirmacao, status=" verificado ")], self.hoje)
        self.assertTrue(resultado["ok"])
        self.assertEqual(resultado["centrais"]["verificadas"], 1)
        self.assertEqual(resultado["resumo"]["verificado"], 1)

    def test_cli_devolve_json_e_codigo_um_quando_arquivo_nao_existe(self):
        for script in ("registro_afirmacoes.py", "verificar_links.py"):
            with self.subTest(script=script):
                resultado = subprocess.run(
                    [sys.executable, "-B", str(SCRIPTS / script), str(SCRIPTS / "inexistente.json")],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
                )
                self.assertEqual(resultado.returncode, 1)
                self.assertFalse(json.loads(resultado.stdout)["ok"])
