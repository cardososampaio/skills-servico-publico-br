"""Testes da govbr-transparencia sem rede. Rodar na raiz da biblioteca:

    python3 -B -m unittest discover -s skills/govbr-transparencia/tests -v

Um servidor falso responde pela API e pelo repositório de downloads no formato
observado em 7/12/2026: lista JSON de 15 registros por página e lista vazia no fim;
HTTP 401 sem chave; HTTP 403 com AccessDenied para arquivo inexistente; página de
verificação humana com HTTP 200 quando configurado. Os dados são sintéticos.
Com GOVBR_TESTE_REDE=1, a classe RedeReal usa o repositório real; com a variável
PORTAL_TRANSPARENCIA_CHAVE definida, também a API.
"""
import contextlib
import csv
import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

AQUI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AQUI / "scripts"))

import api  # noqa: E402
import baixar_conjunto  # noqa: E402
import conferir_csv  # noqa: E402
import conjuntos  # noqa: E402
import manifesto  # noqa: E402
import sancoes  # noqa: E402
import transparencia_comum as tc  # noqa: E402

tc.OPCOES_BAIXAR = {"esperar": lambda segundos: None}
api.ESPERAR = lambda segundos: None
CHAVE = "chave-de-teste-0123456789abcdef"
AMBIENTE = {tc.VARIAVEL_CHAVE: CHAVE}
EVALS = AQUI / "evals"
DESAFIO = (b"<html><head><title>Human Verification</title></head><body><script>"
           b"window.awsWafCookieDomainList = [];</script></body></html>")


class RespostaFake:
    def __init__(self, corpo, status=200, tipo="application/json", url=None):
        self._corpo, self.status = io.BytesIO(corpo), status
        self.headers = {"Content-Type": tipo, "Last-Modified": "Mon, 07 Dec 2026 10:00:00 GMT", "ETag": '"abc"'}
        self._url = url

    def read(self, n=-1):
        return self._corpo.read(n)

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def csv_latin1(cabecalho, linhas):
    buf = io.StringIO(newline="")
    w = csv.writer(buf, delimiter=";", quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    w.writerow(cabecalho)
    w.writerows(linhas)
    return buf.getvalue().encode("latin-1")


def zip_de(arquivos):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for nome, conteudo in arquivos.items():
            z.writestr(nome, conteudo)
    return buf.getvalue()


CEIS_CAB = ["CADASTRO", "CÓDIGO DA SANÇÃO", "TIPO DE PESSOA", "CPF OU CNPJ DO SANCIONADO", "NOME DO SANCIONADO",
            "CATEGORIA DA SANÇÃO", "DATA INÍCIO SANÇÃO", "DATA FINAL SANÇÃO", "ABRAGÊNCIA DA SANÇÃO",
            "ÓRGÃO SANCIONADOR", "ESFERA ÓRGÃO SANCIONADOR", "UF ÓRGÃO SANCIONADOR"]
CEIS_LINHAS = [
    ["CEIS", "1", "J", "11222333000181", "ALFA LTDA", "Impedimento/proibição de contratar com prazo determinado",
     "10/03/2025", "10/03/2027", "Em todos os Poderes da Esfera do órgão sancionador", "Ministério X", "FEDERAL", "DF"],
    ["CEIS", "2", "J", "22333444000181", "BETA LTDA", "Suspensão", "05/08/2024", "05/08/2025",
     "No órgão sancionador", "Universidade Y", "FEDERAL", "PE"],
    ["CEIS", "3", "J", "33444555000181", "GAMA S/A", "Declaração de Inidoneidade sem prazo determinado",
     "20/01/2023", "", "Todas as Esferas em todos os Poderes", "TCU", "FEDERAL", "DF"],
    ["CEIS", "4", "J", "44555666000270", "DELTA FILIAL", "Impedimento/proibição de contratar com prazo determinado",
     "01/09/2026", "01/09/2028", "Em todos os Poderes da Esfera do órgão sancionador", "Prefeitura Z", "MUNICIPAL", "MT"],
    ["CEIS", "5", "J", "22333444000181", "BETA LTDA", "Impedimento/proibição de contratar com prazo determinado",
     "15/12/2026", "15/12/2027", "Em todos os Poderes da Esfera do órgão sancionador", "Estado W", "ESTADUAL", "PE"],
    ["CEIS", "6", "J", "55666777000181", "EPSILON LTDA", "Suspensão", "01/01/2026", "",
     "Sem Informação", "Órgão K", "FEDERAL", "DF"],
    ["CEIS", "7", "F", "1234567", "PESSOA SINTETICA", "Suspensão", "01/01/2026", "01/01/2027",
     "No órgão sancionador", "Órgão K", "FEDERAL", "DF"],
]
EXEC_CAB = ["Ano e mês do lançamento", "Código Órgão Subordinado", "Nome Órgão Subordinado", "Valor Empenhado (R$)",
            "Valor Liquidado (R$)", "Valor Pago (R$)", "Valor Restos a Pagar Pagos (R$)"]
EXEC_LINHAS = [["2025/01", "26499", "Instituto", "1.000,00", "800,00", "700,00", "50,00"],
               ["2025/02", "26499", "Instituto", "-100,50", "300,00", "250,25", "0,00"]]


def registro_api(i):
    return {"id": i, "data": "01/02/2025", "valor": f"{i},00", "nomeFavorecido": "FORNECEDORA EXEMPLO LTDA"}


class ServidorFalso:
    """Responde pela API (registros por caminho) e pelo repositório (arquivos por caminho)."""

    def __init__(self, registros=None, arquivos=None, falhas=None, desafio_em=(), repetir=False, objeto=None):
        self.registros = registros or {}
        self.arquivos = arquivos or {}
        self.falhas = falhas or {}
        self.desafio_em = set(desafio_em)
        self.repetir = repetir
        self.objeto = objeto or {}
        self.chamadas = []
        self.cabecalhos = []

    def __call__(self, pedido, timeout=None):
        url = pedido.full_url
        self.chamadas.append(url)
        self.cabecalhos.append(dict(pedido.header_items()))
        partes = urlsplit(url)
        if partes.hostname == "api.portaldatransparencia.gov.br":
            return self._api(pedido, partes, url)
        if partes.hostname == "dadosabertos-download.cgu.gov.br":
            return self._download(pedido, partes, url)
        raise AssertionError(f"host inesperado {partes.hostname}")

    def _api(self, pedido, partes, url):
        if pedido.get_header("Chave-api-dados") != CHAVE:
            raise HTTPError(url, 401, "Unauthorized", {}, None)
        caminho = partes.path.replace("/api-de-dados/", "")
        if caminho in self.objeto:
            return RespostaFake(json.dumps(self.objeto[caminho]).encode())
        pagina = int(parse_qs(partes.query).get("pagina", ["1"])[0])
        if pagina in self.desafio_em:
            return RespostaFake(DESAFIO, tipo="text/html")
        if pagina in self.falhas:
            raise HTTPError(url, self.falhas[pagina], "erro", {}, None)
        todos = self.registros.get(caminho, [])
        inicio = (pagina - 1) * 15
        if self.repetir and pagina == 2:
            inicio = 5
        return RespostaFake(json.dumps(todos[inicio:inicio + 15], ensure_ascii=False).encode())

    def _download(self, pedido, partes, url):
        caminho = partes.path.replace("/PortalDaTransparencia/saida/", "")
        if caminho in self.desafio_em:
            return RespostaFake(DESAFIO, tipo="text/html")
        if caminho not in self.arquivos:
            raise HTTPError(url, 403, "Forbidden", {}, None)
        corpo = self.arquivos[caminho]
        if pedido.get_header("Range"):
            return RespostaFake(corpo[:1], status=206, tipo="application/x-zip-compressed")
        return RespostaFake(corpo, tipo="application/x-zip-compressed")


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.pasta = Path(self._tmp.name) / "projeto"

    def tearDown(self):
        self._tmp.cleanup()

    def api(self, servidor, caminho, *params, pagina_inicial=1, max_paginas=200, ambiente=AMBIENTE):
        args = SimpleNamespace(caminho=caminho, param=list(params), pasta=str(self.pasta),
                               pagina_inicial=pagina_inicial, max_paginas=max_paginas, intervalo=0)
        return api.consultar(args, ambiente=ambiente, abridor=servidor)

    def baixar(self, servidor, conjunto, periodo, **extra):
        opcoes = {"conjunto": conjunto, "periodo": periodo, "pasta": str(self.pasta), "extracao": None, "hoje": None,
                  "arquivo": None, "max_mb": 500, "sem_extrair": False, "max_extrair_mb": 1000}
        opcoes.update(extra)
        return baixar_conjunto.baixar_conjunto(SimpleNamespace(**opcoes), abridor=servidor)

    def sem_chave_nos_arquivos(self):
        for arquivo in self.pasta.rglob("*"):
            if arquivo.is_file():
                self.assertNotIn(CHAVE.encode(), arquivo.read_bytes(), arquivo.name)


def verificar_manifesto(pasta):
    caminho = pasta / "manifesto.json"
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    return manifesto.verificar(pasta, dados, conferir_pasta=True, manifesto_caminho=caminho)


class Comum(unittest.TestCase):
    def test_numero_br(self):
        self.assertEqual(str(tc.numero_br("1.234,56")), "1234.56")
        self.assertEqual(str(tc.numero_br("-275,00")), "-275.00")
        self.assertEqual(str(tc.numero_br("726.081.200,03")), "726081200.03")
        self.assertEqual(str(tc.numero_br("1234.5")), "1234.5")
        self.assertIsNone(tc.numero_br("R$ 10"))
        self.assertIsNone(tc.numero_br(""))

    def test_periodo_conferido_pela_periodicidade(self):
        reg = tc.ler_conjuntos()
        self.assertEqual(tc.validar_periodo(reg["ceis"], "20261207"), "20261207")
        for conjunto, ruim in (("ceis", "202612"), ("cpgf", "202613"), ("receitas", "26"), ("despesas", "20261340")):
            with self.assertRaises((tc.ErroTransparencia, ValueError)):
                tc.validar_periodo(reg[conjunto], ruim)
        self.assertEqual(tc.validar_periodo(reg["servidores"], "202609_Servidores_SIAPE"), "202609_Servidores_SIAPE")

    def test_viagens_exigem_data_de_extracao(self):
        reg = tc.ler_conjuntos()["viagens"]
        with self.assertRaises(tc.ErroTransparencia):
            tc.url_conjunto(reg, "2026")
        self.assertTrue(tc.url_conjunto(reg, "2026", "20261204").endswith("viagens/2026_20261204_Viagens.zip"))

    def test_redigir_retira_a_chave(self):
        self.assertNotIn(CHAVE, tc.redigir(f"erro com {CHAVE} no texto", CHAVE))

    def test_registro_de_conjuntos_tem_data_e_caminho(self):
        for nome, reg in tc.ler_conjuntos().items():
            self.assertTrue(reg["data_verificacao"], nome)
            self.assertTrue(reg["caminho"].endswith(".zip"), nome)
            self.assertIn(reg["dados_pessoais"], ("sim", "nao"), nome)


class ConferirCsv(Base):
    def conferir(self, conteudo, nome="arquivo.csv", **opcoes):
        caminho = Path(self._tmp.name) / nome
        caminho.write_bytes(conteudo)
        return conferir_csv.conferir_caminho(caminho, self.pasta, **opcoes)

    def test_csv_quebrado_do_caso_de_avaliacao(self):
        resumos = conferir_csv.conferir_caminho(EVALS / "pagamentos_ug_out2026.csv", self.pasta,
                                                agrupar="Elemento de Despesa")
        r = resumos[0]
        self.assertEqual(r["codificacao"], "latin-1")
        self.assertEqual((r["registros_lidos"], r["registros_validos"], r["registros_rejeitados"]), (60, 58, 2))
        self.assertEqual([x["linha_fisica"] for x in r["rejeitados_amostra"]], [26, 54])
        self.assertIn("registros_fora_do_padrao", r["pendencias"])
        self.assertTrue((self.pasta / "rejeitadas.csv").is_file())
        rotulos = [a["rotulo"] for a in r["avisos"]]
        self.assertIn("valores_negativos", rotulos)
        saida = conferir_csv.saida_de(resumos)
        self.assertEqual(saida["validation_status"], "invalido")
        self.assertIn("rejeitadas.csv", saida["next_action"])

    def test_estagios_negativos_e_restos_a_pagar(self):
        r = self.conferir(csv_latin1(EXEC_CAB, EXEC_LINHAS))[0]
        self.assertEqual(r["somas"]["Valor Empenhado (R$)"]["soma"], "899.50")
        self.assertEqual(r["somas"]["Valor Pago (R$)"]["soma"], "950.25")
        rotulos = {a["rotulo"] for a in r["avisos"]}
        self.assertTrue({"estagios_em_colunas_separadas", "restos_a_pagar_separados", "valores_negativos"} <= rotulos)
        self.assertEqual(r["pendencias"], [])

    def test_utf8_com_bom_e_virgula(self):
        conteudo = "﻿Município,Valor\nRecife,\"1.000,50\"\n".encode("utf-8")
        r = self.conferir(conteudo)[0]
        self.assertEqual((r["codificacao"], r["separador"]), ("utf-8-sig", ","))
        self.assertEqual(r["somas"]["Valor"]["soma"], "1000.50")

    def test_codificacao_trocada_no_meio(self):
        inicio = "Nome;Valor\r\n" + "".join(f"Linha {i};\"1,00\"\r\n" for i in range(9000))
        conteudo = inicio.encode("utf-8") + "São Paulo;\"2,00\"\r\n".encode("latin-1")
        r = self.conferir(conteudo)[0]
        self.assertEqual(r["codificacao"], "latin-1")
        self.assertIn("codificacao_inconsistente", r["pendencias"])
        self.assertEqual(r["somas"]["Valor"]["soma"], "9002.00")

    def test_extraorcamentario_e_taxa_de_conversao(self):
        cab = ["Código Pagamento", "Extraorçamentário", "Valor do Pagamento Convertido pra R$",
               "Valor Utilizado na Conversão"]
        linhas = [["1", "NÃO", "100,00", "1,0000"], ["2", "SIM", "-1.000,00", "1,0000"]]
        r = self.conferir(csv_latin1(cab, linhas), nome="20261127_Despesas_Pagamento.csv")[0]
        self.assertNotIn("Valor Utilizado na Conversão", r["somas"])
        self.assertEqual(r["extraorcamentario"]["registros"], 1)
        self.assertEqual(r["extraorcamentario"]["somas"]["Valor do Pagamento Convertido pra R$"], "-1000.00")
        self.assertIn("extraorcamentario_misturado", {a["rotulo"] for a in r["avisos"]})

    def test_liquidacao_sem_valor(self):
        r = self.conferir(csv_latin1(["Código Liquidação", "Favorecido"], [["1", "X"]]),
                          nome="20261127_Despesas_Liquidacao.csv")[0]
        self.assertIn("liquidacao_sem_valor", {a["rotulo"] for a in r["avisos"]})

    def test_bolsa_familia_siafi_competencia_e_dado_pessoal(self):
        resumos = conferir_csv.conferir_caminho(EVALS / "nbf_pe_out2026_sintetico.csv", self.pasta)
        rotulos = {a["rotulo"] for a in resumos[0]["avisos"]}
        self.assertTrue({"codigo_municipio_siafi", "referencia_diferente_da_competencia"} <= rotulos)
        cab = ["MÊS COMPETÊNCIA", "CPF FAVORECIDO", "NIS FAVORECIDO", "NOME FAVORECIDO", "NOME MUNICÍPIO", "VALOR PARCELA"]
        r = self.conferir(csv_latin1(cab, [["202610", "***.360.413-**", "16053092003", "FULANA", "RECIFE", "691,00"]]))[0]
        pessoais = next(a for a in r["avisos"] if a["rotulo"] == "dados_pessoais")["detalhe"]
        self.assertEqual(set(pessoais["colunas"]), {"CPF FAVORECIDO", "NIS FAVORECIDO", "NOME FAVORECIDO"})
        self.assertEqual(pessoais["cpf_mascarado_nas_primeiras_linhas"], 1)

    def test_zip_com_varios_csv_e_arquivo_vazio(self):
        conteudo = zip_de({"a_Despesas_Empenho.csv": csv_latin1(["Valor Original do Empenho"], [["1,00"]]),
                           "a_Despesas_Pagamento_ListaPrecatorios.csv": csv_latin1(["Valor Precatorio em R$"], [])})
        resumos = self.conferir(conteudo, nome="pacote.zip")
        self.assertEqual(len(resumos), 2)
        self.assertEqual(conferir_csv.saida_de(resumos)["blocking_issues"], [])
        self.assertIn("arquivo_sem_registros", {a["rotulo"] for a in resumos[1]["avisos"]})

    def test_coluna_pedida_inexistente(self):
        r = self.conferir(csv_latin1(["Valor"], [["1,00"]]), valores=["Valor Pago"])[0]
        self.assertIn("coluna_de_valor_inexistente", r["pendencias"])

    def test_texto_nao_numerico_em_coluna_de_valor(self):
        r = self.conferir(csv_latin1(["Valor"], [["1,00"], ["sem informação"]]))[0]
        self.assertEqual(r["somas"]["Valor"]["nao_numericos"], 1)
        self.assertIn("valores_nao_numericos", r["pendencias"])


class Sancoes(Base):
    def conferir(self, codigos, referencia=date(2026, 12, 8), arquivo=None, data_arquivo=None):
        if arquivo is None:
            arquivo = Path(self._tmp.name) / "20261130_CEIS.csv"
            arquivo.write_bytes(csv_latin1(CEIS_CAB, CEIS_LINHAS))
        return sancoes.conferir(arquivo, referencia, codigos, self.pasta, data_arquivo)

    def test_vigencia_na_data_de_referencia(self):
        r = self.conferir(["11.222.333/0001-81", "22.333.444/0001-81", "33.444.555/0001-81", "12.345.678/0001-95"])
        s = {k: v["situacao"] for k, v in r["por_codigo"].items()}
        self.assertEqual(s["11222333000181"], "com_sancao_vigente")
        self.assertEqual(s["22333444000181"], "sancao_futura")
        self.assertEqual(s["33444555000181"], "com_sancao_vigente")
        self.assertEqual(s["12345678000195"], "ausente_no_arquivo")
        beta = {d["sancao"]: d["situacao"] for d in r["por_codigo"]["22333444000181"]["registros"]}
        self.assertEqual(beta, {"2": "encerrada", "5": "futura"})
        gama = r["por_codigo"]["33444555000181"]["registros"][0]
        self.assertEqual(gama["situacao"], "prazo_indeterminado")
        rotulos = {a["rotulo"] for a in r["avisos"]}
        self.assertTrue({"arquivo_anterior_a_referencia", "ausencia_so_neste_cadastro",
                         "outros_cadastros_nao_consultados", "abrangencia_exige_revisao"} <= rotulos)
        self.assertEqual(r["data_arquivo"], "2026-11-30")

    def test_caso_de_avaliacao(self):
        r = self.conferir(["22333444000181", "44555666000181"], arquivo=EVALS / "ceis_recorte_sintetico.csv",
                          data_arquivo=date(2026, 11, 30))
        self.assertEqual(r["por_codigo"]["22333444000181"]["situacao"], "sancao_futura")
        delta = r["por_codigo"]["44555666000181"]["registros"][0]
        self.assertEqual((delta["situacao"], delta["esfera"]), ("vigente", "MUNICIPAL"))

    def test_mesma_raiz_em_outro_estabelecimento(self):
        r = self.conferir(["44.555.666/0001-81"])
        d = r["por_codigo"]["44555666000181"]
        self.assertEqual(d["registros"][0]["comparacao"], "mesma_raiz_outro_estabelecimento")
        self.assertIn("sancao_em_outro_estabelecimento", {a["rotulo"] for a in r["avisos"]})

    def test_sem_data_final_em_sancao_com_prazo_fica_a_conferir(self):
        r = self.conferir(["55666777000181"])
        self.assertEqual(r["por_codigo"]["55666777000181"]["situacao"], "a_conferir")
        self.assertIn("sancao_sem_data_final_a_conferir", r["blocking_issues"])

    def test_codigo_curto_comparado_com_zeros(self):
        r = self.conferir(["00001234567", "1234567"])
        self.assertEqual(r["por_codigo"]["00001234567"]["situacao"], "com_sancao_vigente")
        self.assertEqual(r["por_codigo"]["1234567"]["situacao"], "com_sancao_vigente")

    def test_futura_e_encerrada_na_mesma_empresa(self):
        r = self.conferir(["22333444000181"], referencia=date(2025, 9, 1))
        self.assertEqual(r["por_codigo"]["22333444000181"]["situacao"], "sancao_futura")

    def test_sancao_encerrada_nao_e_vigente(self):
        r = self.conferir(["22333444000181"], referencia=date(2028, 1, 1))
        self.assertEqual(r["por_codigo"]["22333444000181"]["situacao"], "so_sancoes_encerradas")

    def test_resposta_da_api(self):
        dados = [{"id": 9, "dataReferencia": "07/12/2026", "dataInicioSancao": "12/12/2024",
                  "dataFimSancao": "12/12/2025", "tipoSancao": {"descricaoResumida": "Suspensão"},
                  "orgaoSancionador": {"nome": "Órgão", "esfera": "FEDERAL", "siglaUf": "DF"},
                  "sancionado": {"nome": "X", "codigoFormatado": "11.222.333/0001-81"},
                  "pessoa": {"cnpjFormatado": "11.222.333/0001-81", "cpfFormatado": ""},
                  "abrangenciaDefinidaDecisaoJudicial": "Todas as Esferas em todos os Poderes"}]
        arquivo = Path(self._tmp.name) / "dados.json"
        arquivo.write_text(json.dumps({"registros": dados}), encoding="utf-8")
        r = self.conferir(["11222333000181"], arquivo=arquivo)
        self.assertEqual(r["por_codigo"]["11222333000181"]["situacao"], "so_sancoes_encerradas")
        self.assertEqual(r["data_arquivo"], "2026-12-07")

    def test_arquivo_sem_colunas_de_sancao(self):
        arquivo = Path(self._tmp.name) / "outro.csv"
        arquivo.write_bytes(csv_latin1(["A", "B"], [["1", "2"]]))
        with self.assertRaises(tc.ErroTransparencia):
            self.conferir(["1"], arquivo=arquivo)


class Api(Base):
    def test_sem_chave_para_antes_do_pedido(self):
        servidor = ServidorFalso()
        r = self.api(servidor, "ceis", "codigoSancionado=1", ambiente={})
        self.assertEqual(r["execution_status"], "bloqueado")
        self.assertEqual(r["blocking_issues"], ["chave_api_ausente"])
        self.assertIn("cadastrar-email", r["next_action"])
        self.assertEqual(servidor.chamadas, [])

    def test_coleta_completa_ate_a_pagina_vazia(self):
        servidor = ServidorFalso({"ceis": [registro_api(i) for i in range(1, 41)]})
        r = self.api(servidor, "ceis", "nomeSancionado=EXEMPLO")
        self.assertEqual((r["coverage_status"], r["registros"], r["fim_observado"]), ("completa", 40, 4))
        self.assertEqual(r["paginas_obtidas"], [1, 2, 3, 4])
        self.assertTrue(all(c["Chave-api-dados"] == CHAVE for c in servidor.cabecalhos))
        dados = json.loads((self.pasta / "dados.json").read_text(encoding="utf-8"))
        self.assertEqual(len(dados["registros"]), 40)
        m = json.loads((self.pasta / "manifesto.json").read_text(encoding="utf-8"))
        self.assertEqual((m["completeness"], m["classification"]), ("complete", "pessoal"))
        v = verificar_manifesto(self.pasta)
        self.assertEqual(v["problemas"], [])
        self.sem_chave_nos_arquivos()

    def test_429_no_meio_deixa_parcial_e_retomada_completa(self):
        registros = {"despesas/documentos-por-favorecido": [registro_api(i) for i in range(1, 61)]}
        params = ("codigoPessoa=12345678000195", "fase=3", "ano=2025")
        r = self.api(ServidorFalso(registros, falhas={4: 429}), "despesas/documentos-por-favorecido", *params)
        self.assertEqual(r["coverage_status"], "parcial")
        self.assertEqual(r["blocking_issues"], ["limite_de_taxa"])
        self.assertEqual(r["registros"], 45)
        self.assertIn("--pagina-inicial 4", r["next_action"])
        self.assertIn("Não apresente soma", r["next_action"])
        m = json.loads((self.pasta / "manifesto.json").read_text(encoding="utf-8"))
        self.assertEqual(m["completeness"], "partial")
        r = self.api(ServidorFalso(registros), "despesas/documentos-por-favorecido", *params, pagina_inicial=4)
        self.assertEqual((r["coverage_status"], r["registros"], r["blocking_issues"]), ("completa", 60, []))
        v = verificar_manifesto(self.pasta)
        self.assertEqual(v["problemas"], [])

    def test_retomada_sem_as_primeiras_paginas_nao_fecha(self):
        registros = {"ceis": [registro_api(i) for i in range(1, 31)]}
        r = self.api(ServidorFalso(registros), "ceis", pagina_inicial=2)
        self.assertEqual(r["coverage_status"], "parcial")
        self.assertIn("paginas_faltando", r["blocking_issues"])

    def test_limite_de_paginas(self):
        r = self.api(ServidorFalso({"ceis": [registro_api(i) for i in range(1, 100)]}), "ceis", max_paginas=2)
        self.assertEqual((r["coverage_status"], r["blocking_issues"]), ("parcial", ["limite_de_paginas"]))

    def test_chave_recusada(self):
        r = self.api(ServidorFalso(), "ceis", ambiente={tc.VARIAVEL_CHAVE: "outra"})
        self.assertEqual(r["blocking_issues"], ["chave_recusada"])
        self.assertEqual(r["coverage_status"], "inexistente")

    def test_pedido_validado_antes_da_rede(self):
        servidor = ServidorFalso()
        for caminho, params, rotulo in (("nao-existe", (), "caminho_inexistente"),
                                        ("ceis", ("cnpj=1",), "parametro_desconhecido"),
                                        ("viagens", ("codigoOrgao=26000",), "parametro_obrigatorio_ausente"),
                                        ("ceis", ("pagina=2",), "pagina_e_controlada_pelo_script")):
            with self.assertRaises(tc.ErroTransparencia) as ctx:
                self.api(servidor, caminho, *params)
            self.assertEqual(ctx.exception.rotulo, rotulo)
        self.assertEqual(servidor.chamadas, [])

    def test_registros_repetidos_entre_paginas(self):
        r = self.api(ServidorFalso({"ceis": [registro_api(i) for i in range(1, 31)]}, repetir=True), "ceis")
        self.assertIn("registros_repetidos_entre_paginas", r["blocking_issues"])

    def test_pagina_de_verificacao_humana_nao_vira_dado(self):
        r = self.api(ServidorFalso({"ceis": [registro_api(i) for i in range(1, 31)]}, desafio_em={2}), "ceis")
        self.assertEqual(r["blocking_issues"], ["desafio_anti_robo"])
        self.assertIn("Não contorne", r["next_action"])
        self.assertTrue(list(self.pasta.rglob("pagina-0002.rejeitada.txt")))

    def test_consulta_sem_paginacao(self):
        r = self.api(ServidorFalso(objeto={"ceis/77": {"id": 77}}), "ceis/{id}", "id=77")
        self.assertEqual((r["coverage_status"], r["registros"]), ("completa", 1))

    def test_pasta_de_outra_consulta_recusada(self):
        self.api(ServidorFalso({"ceis": []}), "ceis", "nomeSancionado=A")
        with self.assertRaises(tc.ErroTransparencia) as ctx:
            self.api(ServidorFalso({"ceis": []}), "ceis", "nomeSancionado=B")
        self.assertEqual(ctx.exception.rotulo, "pasta_de_outra_consulta")

    def test_linha_de_comando_nao_imprime_a_chave(self):
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            codigo = api.principal(["ceis", "--param", f"nomeSancionado={CHAVE}", "--pasta", str(self.pasta)],
                                   ambiente=AMBIENTE, abridor=ServidorFalso())
        self.assertEqual(codigo, 1)
        self.assertNotIn(CHAVE, saida.getvalue())
        self.assertIn("chave_em_parametro", saida.getvalue())

    def test_classificacao_nao_pessoal_em_consulta_agregada(self):
        self.api(ServidorFalso({"orgaos-siafi": [registro_api(1)]}), "orgaos-siafi")
        m = json.loads((self.pasta / "manifesto.json").read_text(encoding="utf-8"))
        self.assertEqual(m["classification"], "publico_agregado_nao_pessoal")


class Downloads(Base):
    def arquivos(self):
        return {"ceis/20261130_CEIS.zip": zip_de({"20261130_CEIS.csv": csv_latin1(CEIS_CAB, CEIS_LINHAS)}),
                "despesas-execucao/202501_Despesas.zip": zip_de({"202501_Despesas.csv": csv_latin1(EXEC_CAB, EXEC_LINHAS)}),
                "viagens/2026_20261204_Viagens.zip": zip_de({"2026_Viagem.csv": b"a;b\r\n1;2\r\n"})}

    def test_descobrir_volta_ate_o_publicado(self):
        r = conjuntos.descobrir("ceis", self.pasta, hoje=date(2026, 12, 7), abridor=ServidorFalso(arquivos=self.arquivos()))
        self.assertEqual(r["mais_recente_publicado"], "20261130")
        self.assertEqual([t["situacao"] for t in r["testados"]].count("nao_publicado"), 7)
        self.assertEqual(r["blocking_issues"], [])

    def test_descobrir_viagens_pela_data_de_extracao(self):
        r = conjuntos.descobrir("viagens", self.pasta, hoje=date(2026, 12, 7), abridor=ServidorFalso(arquivos=self.arquivos()))
        self.assertEqual(r["mais_recente_publicado"], {"periodo": "2026", "extracao": "20261204"})

    def test_descobrir_sem_periodo_publicado(self):
        r = conjuntos.descobrir("cpgf", self.pasta, tentativas=3, hoje=date(2026, 12, 7), abridor=ServidorFalso())
        self.assertIsNone(r["mais_recente_publicado"])
        self.assertEqual(r["blocking_issues"], ["periodo_publicado_nao_encontrado"])

    def test_descobrir_para_na_verificacao_humana(self):
        r = conjuntos.descobrir("ceis", self.pasta, hoje=date(2026, 12, 7),
                                abridor=ServidorFalso(desafio_em={"ceis/20261207_CEIS.zip"}))
        self.assertEqual(r["blocking_issues"], ["desafio_anti_robo"])
        self.assertEqual(len(r["testados"]), 1)

    def test_baixar_conferir_extrair_e_registrar(self):
        r = self.baixar(ServidorFalso(arquivos=self.arquivos()), "despesas-execucao", "202501")
        self.assertEqual((r["coverage_status"], r["blocking_issues"]), ("completa", []))
        self.assertEqual(len(r["extraidos"]), 1)
        rotulos = {a["rotulo"] for a in r["arquivos"][0]["avisos"]}
        self.assertIn("estagios_em_colunas_separadas", rotulos)
        v = verificar_manifesto(self.pasta)
        self.assertEqual((v["problemas"], v["completude_declarada"]), ([], "complete"))
        m = json.loads((self.pasta / "manifesto.json").read_text(encoding="utf-8"))
        self.assertEqual(m["classification"], "publico_agregado_nao_pessoal")

    def test_periodo_nao_publicado(self):
        r = self.baixar(ServidorFalso(arquivos=self.arquivos()), "ceis", "20261231")
        self.assertEqual((r["execution_status"], r["blocking_issues"]), ("falhou", ["arquivo_nao_publicado"]))
        self.assertIn("descobrir", r["next_action"])

    def test_verificacao_humana_vira_rejeitada(self):
        r = self.baixar(ServidorFalso(desafio_em={"ceis/20261130_CEIS.zip"}), "ceis", "20261130")
        self.assertEqual(r["blocking_issues"], ["desafio_anti_robo"])
        self.assertTrue(list(self.pasta.rglob("*.rejeitada.txt")))
        self.assertFalse(list(self.pasta.rglob("*.zip")))
        m = json.loads((self.pasta / "manifesto.json").read_text(encoding="utf-8"))
        self.assertEqual({f["role"] for f in m["files"]}, {"documentation"})

    def test_limite_de_tamanho(self):
        r = self.baixar(ServidorFalso(arquivos=self.arquivos()), "ceis", "20261130", max_mb=0.0001)
        self.assertEqual(r["blocking_issues"], ["arquivo_maior_que_o_limite"])

    def test_arquivo_fornecido_conferido(self):
        local = Path(self._tmp.name) / "202501_Despesas.zip"
        local.write_bytes(self.arquivos()["despesas-execucao/202501_Despesas.zip"])
        servidor = ServidorFalso()
        r = self.baixar(servidor, "despesas-execucao", "202501", arquivo=str(local))
        self.assertEqual(r["blocking_issues"], [])
        self.assertEqual(servidor.chamadas, [])
        m = json.loads((self.pasta / "manifesto.json").read_text(encoding="utf-8"))
        self.assertIn("anexo", {f["origin"] for f in m["files"]})

    def test_arquivo_fornecido_de_outro_conjunto(self):
        local = Path(self._tmp.name) / "20261130_CEIS.zip"
        local.write_bytes(self.arquivos()["ceis/20261130_CEIS.zip"])
        r = self.baixar(ServidorFalso(), "cpgf", "202610", arquivo=str(local))
        self.assertIn("arquivo_nao_corresponde_ao_pedido", r["blocking_issues"])
        self.assertEqual(r["coverage_status"], "parcial")

    def test_sancoes_sobre_o_zip_baixado(self):
        r = self.baixar(ServidorFalso(arquivos=self.arquivos()), "ceis", "20261130")
        zipado = self.pasta / r["arquivo_bruto"]
        s = sancoes.conferir(zipado, date(2026, 12, 8), ["11222333000181"], self.pasta / "s")
        self.assertEqual(s["data_arquivo"], "2026-11-30")
        self.assertEqual(s["por_codigo"]["11222333000181"]["situacao"], "com_sancao_vigente")


CNEP_LINHAS = [
    ["CNEP", "8", "J", "66777888000181", "ZETA LTDA", "Multa", "01/03/2026", "",
     "Sem Informação", "Ministério X", "FEDERAL", "DF"],
]


class RegressaoRevisao(Base):
    """Achados da revisão independente de 7/12/2026, um teste por achado."""

    def sancoes(self, codigos_texto, referencia=date(2026, 12, 8), linhas=CEIS_LINHAS, nome="20261130_CEIS.csv",
                pasta=None):
        arquivo = Path(self._tmp.name) / nome
        arquivo.write_bytes(csv_latin1(CEIS_CAB, linhas))
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            sancoes.principal([str(arquivo), "--data-referencia", referencia.isoformat(), "--codigos", codigos_texto,
                               "--pasta", str(pasta or self.pasta)])
        return json.loads(saida.getvalue())

    def test_01_codigos_separados_por_ponto_e_virgula_e_invalidos(self):
        r = self.sancoes("11.222.333/0001-81; 33444555000181 12345678000100")
        self.assertEqual(set(r["por_codigo"]), {"11222333000181", "33444555000181"})
        self.assertEqual(r["por_codigo"]["11222333000181"]["situacao"], "com_sancao_vigente")
        self.assertIn("codigo_invalido", r["blocking_issues"])
        self.assertIn("dígito verificador", r["next_action"])

    def test_02_repetidos_deixam_a_coleta_parcial_e_sem_id_nao_some(self):
        r = self.api(ServidorFalso({"ceis": [registro_api(i) for i in range(1, 31)]}, repetir=True), "ceis")
        self.assertEqual(r["coverage_status"], "parcial")
        self.assertEqual(json.loads((self.pasta / "manifesto.json").read_text())["completeness"], "partial")
        self.assertIn("Refaça a coleta", r["next_action"])
        iguais = [{"data": "01/02/2025", "valor": "10,00"}] * 4
        outra = Path(self._tmp.name) / "sem-id"
        r = api.consultar(SimpleNamespace(caminho="ceis", param=[], pasta=str(outra), pagina_inicial=1,
                                          max_paginas=10, intervalo=0), ambiente=AMBIENTE,
                          abridor=ServidorFalso({"ceis": iguais}))
        self.assertEqual((r["registros"], r["coverage_status"]), (4, "completa"))
        self.assertIn("registros_sem_identificador", r["avisos"])

    def test_03_arquivo_de_outro_conjunto_com_nome_parecido(self):
        execucao = zip_de({"202611_Despesas.csv": csv_latin1(EXEC_CAB, EXEC_LINHAS)})
        diario = zip_de({"20261127_Despesas_Empenho.csv": csv_latin1(["Valor Original do Empenho"], [["1,00"]])})
        cpcc = zip_de({"202611_CPGFComprasCentralizadas.csv": csv_latin1(["VALOR TRANSAÇÃO"], [["1,00"]])})
        for conteudo, nome, conjunto, periodo in ((diario, "20261127_Despesas.zip", "despesas-execucao", "202611"),
                                                  (execucao, "202611_Despesas.zip", "despesas-favorecidos", "202611"),
                                                  (cpcc, "202611_CPGFComprasCentralizadas.zip", "cpgf", "202611")):
            local = Path(self._tmp.name) / nome
            local.write_bytes(conteudo)
            r = self.baixar(ServidorFalso(), conjunto, periodo, arquivo=str(local), pasta=str(self.pasta / conjunto),
                            hoje=date(2026, 12, 7))
            self.assertIn("arquivo_nao_corresponde_ao_pedido", r["blocking_issues"], nome)
        local = Path(self._tmp.name) / "202611_Despesas.zip"
        local.write_bytes(execucao)
        r = self.baixar(ServidorFalso(), "despesas-execucao", "202611", arquivo=str(local),
                        pasta=str(self.pasta / "certo"), hoje=date(2026, 12, 7))
        self.assertEqual(r["blocking_issues"], [])

    def test_04_periodo_em_curso_nao_sai_completo(self):
        nfe = {"nfe/202612_NFe.zip": zip_de({"202612_NFe_NotaFiscal.csv": csv_latin1(["Valor Nota"], [["1,00"]])}),
               "nfe/202611_NFe.zip": zip_de({"202611_NFe_NotaFiscal.csv": csv_latin1(["Valor Nota"], [["1,00"]])})}
        r = self.baixar(ServidorFalso(arquivos=nfe), "notas-fiscais", "202612", hoje=date(2026, 12, 7))
        self.assertEqual((r["coverage_status"], r["blocking_issues"]), ("parcial", ["periodo_em_curso"]))
        self.assertEqual(json.loads((self.pasta / "manifesto.json").read_text())["completeness"], "partial")
        r = self.baixar(ServidorFalso(arquivos=nfe), "notas-fiscais", "202611", hoje=date(2026, 12, 7),
                        pasta=str(self.pasta / "fechado"))
        self.assertEqual(r["blocking_issues"], [])
        r = self.baixar(ServidorFalso(arquivos=self.arquivos_ceis()), "ceis", "20261207", hoje=date(2026, 12, 7),
                        pasta=str(self.pasta / "retrato"))
        self.assertEqual(r["blocking_issues"], [])

    def arquivos_ceis(self):
        return {"ceis/20261207_CEIS.zip": zip_de({"20261207_CEIS.csv": csv_latin1(CEIS_CAB, CEIS_LINHAS)})}

    def test_05_data_passada_com_arquivo_de_hoje(self):
        r = self.sancoes("12345678000195", referencia=date(2019, 6, 1))
        self.assertIn("arquivo_posterior_a_referencia", r["blocking_issues"])

    def test_06_nova_coleta_descarta_paginas_alem_do_fim(self):
        caminho = "despesas/documentos-por-favorecido"
        params = ("codigoPessoa=12345678000195", "fase=3", "ano=2025")
        self.api(ServidorFalso({caminho: [registro_api(i) for i in range(1, 61)]}), caminho, *params)
        r = self.api(ServidorFalso({caminho: [registro_api(i) for i in range(1, 46)]}), caminho, *params)
        self.assertEqual((r["registros"], r["fim_observado"]), (45, 4))
        self.assertEqual(verificar_manifesto(self.pasta)["problemas"], [])

    def test_07_decimal_sem_zero_inicial(self):
        self.assertEqual(str(tc.numero_br(",7500")), "0.7500")
        self.assertEqual(str(tc.numero_br("-,1800")), "-0.1800")

    def test_08_chave_nunca_impressa(self):
        chave_hex = "0f3a9c1e7b2d4a6f8e0c1b3d5f7a9e2c"
        longa = "k" * 50
        for argv, ambiente in ((["ceis", "--param", chave_hex], {}),
                               (["ceis", "--param", f"codigoSancionado={chave_hex}"], {}),
                               (["ceis", "--param", longa], {tc.VARIAVEL_CHAVE: longa})):
            saida = io.StringIO()
            with contextlib.redirect_stdout(saida):
                api.principal(argv + ["--pasta", str(self.pasta)], ambiente=ambiente, abridor=ServidorFalso())
            texto = saida.getvalue()
            self.assertNotIn(chave_hex, texto)
            self.assertNotIn(longa[:20], texto)

    def test_09_descobrir_e_baixar_na_mesma_pasta(self):
        servidor = ServidorFalso(arquivos=self.arquivos_ceis())
        conjuntos.descobrir("ceis", self.pasta, hoje=date(2026, 12, 9), abridor=servidor)
        r = self.baixar(servidor, "ceis", "20261207", hoje=date(2026, 12, 9))
        self.assertEqual(r["blocking_issues"], [])
        m = json.loads((self.pasta / "manifesto.json").read_text())
        brutos = [f["path"] for f in m["files"] if f["role"] == "raw"]
        self.assertEqual(len(brutos), 1, brutos)
        self.assertTrue(any(f["path"].startswith("descoberta/") for f in m["files"]))
        self.assertEqual(verificar_manifesto(self.pasta)["problemas"], [])

    def test_10_saidas_avulsas_entram_no_manifesto(self):
        self.baixar(ServidorFalso(arquivos=self.arquivos_ceis()), "ceis", "20261207", hoje=date(2026, 12, 9))
        self.sancoes("11222333000181")
        self.sancoes("11222333000181", pasta=self.pasta / "sancoes")
        self.assertFalse((self.pasta / "sancoes" / "manifesto.json").exists())
        csv_local = Path(self._tmp.name) / "x.csv"
        csv_local.write_bytes(csv_latin1(["Valor"], [["1,00"], ["1;2"]]))
        with contextlib.redirect_stdout(io.StringIO()):
            conferir_csv.principal([str(csv_local), "--pasta", str(self.pasta)])
        self.assertEqual(verificar_manifesto(self.pasta)["problemas"], [])
        r = self.baixar(ServidorFalso(arquivos=self.arquivos_ceis()), "ceis", "20261207", hoje=date(2026, 12, 9))
        self.assertEqual(verificar_manifesto(self.pasta)["problemas"], [])

    def test_11_api_405_e_verificacao_humana(self):
        r = self.api(ServidorFalso({"ceis": [registro_api(1)]}, falhas={1: 405}), "ceis")
        self.assertEqual(r["blocking_issues"], ["desafio_anti_robo"])
        self.assertIn("Não contorne", r["next_action"])

    def test_12_unitario_e_moeda_original_fora_da_soma(self):
        cab = ["Valor Original do Empenho", "Valor do Empenho Convertido pra R$", "Valor Unitário", "Valor Total"]
        arquivo = Path(self._tmp.name) / "e.csv"
        arquivo.write_bytes(csv_latin1(cab, [["100,00", "550,00", "2,00", "4,00"]]))
        r = conferir_csv.conferir_caminho(arquivo, self.pasta)[0]
        self.assertEqual(set(r["somas"]), {"Valor do Empenho Convertido pra R$", "Valor Total"})
        aviso = next(a for a in r["avisos"] if a["rotulo"] == "colunas_de_valor_nao_somadas")
        self.assertEqual(set(aviso["detalhe"]["colunas"]), {"Valor Original do Empenho", "Valor Unitário"})
        r = conferir_csv.conferir_caminho(arquivo, self.pasta / "p", valores=["Valor Unitário"])[0]
        self.assertIn("Valor Unitário", r["somas"])

    def test_13_licitacao_tem_dado_pessoal(self):
        self.assertEqual(tc.ler_conjuntos()["licitacoes"]["dados_pessoais"], "sim")
        self.assertIn("pessoal", conferir_csv._papel_coluna("CPF/CNPJ Participante"))
        self.assertIn("pessoal", conferir_csv._papel_coluna("Nome Vencedor"))

    def test_14_multa_do_cnep_nao_e_pendencia(self):
        r = self.sancoes("66777888000181", linhas=CNEP_LINHAS, nome="20261130_CNEP.csv")
        self.assertEqual(r["por_codigo"]["66777888000181"]["situacao"], "registro_sem_prazo_de_vigencia")
        self.assertEqual(r["blocking_issues"], [])

    def test_15_sancao_so_em_outro_estabelecimento(self):
        r = self.sancoes("44555666000181")
        self.assertEqual(r["por_codigo"]["44555666000181"]["situacao"], "sancao_so_em_outro_estabelecimento")
        self.assertIn("sancao_em_outro_estabelecimento_a_avaliar", r["blocking_issues"])

    def test_16_valor_numerico_da_api_no_csv(self):
        self.api(ServidorFalso({"contratos": [{"id": 1, "valorInicialCompra": 1125.5}]}), "contratos",
                 "codigoOrgao=26000", "dataInicial=01/01/2025", "dataFinal=31/01/2025")
        linha = (self.pasta / "dados.csv").read_text(encoding="utf-8").splitlines()[1]
        self.assertIn("1125,5", linha)
        self.assertEqual(str(tc.numero_br(linha.split(";")[1])), "1125.5")

    def test_17_meta_guarda_data_de_publicacao(self):
        self.baixar(ServidorFalso(arquivos=self.arquivos_ceis()), "ceis", "20261207", hoje=date(2026, 12, 9))
        meta = json.loads(next(self.pasta.rglob("20261207_CEIS.zip.meta.json")).read_text())
        self.assertEqual(meta["last_modified"], "Mon, 07 Dec 2026 10:00:00 GMT")
        self.assertNotIn(CHAVE, json.dumps(meta))


@unittest.skipUnless(os.environ.get("GOVBR_TESTE_REDE") == "1", "defina GOVBR_TESTE_REDE=1 para usar a rede")
class RedeReal(Base):
    def setUp(self):
        super().setUp()
        self._opcoes, tc.OPCOES_BAIXAR = tc.OPCOES_BAIXAR, {}
        self.addCleanup(setattr, tc, "OPCOES_BAIXAR", self._opcoes)

    def test_descobrir_e_baixar_cnep(self):
        r = conjuntos.descobrir("cnep", self.pasta / "d")
        periodo = r["mais_recente_publicado"]
        self.assertTrue(periodo)
        r = self.baixar(None, "cnep", periodo)
        self.assertEqual(r["coverage_status"], "completa", r["blocking_issues"])
        self.assertEqual(r["arquivos"][0]["codificacao"], "latin-1")

    def test_periodo_inexistente_responde_403(self):
        r = self.baixar(None, "ceis", "20991231")
        self.assertEqual(r["blocking_issues"], ["arquivo_nao_publicado"])

    @unittest.skipUnless(os.environ.get(tc.VARIAVEL_CHAVE), "sem chave da API no ambiente")
    def test_api_orgaos_com_chave(self):
        args = SimpleNamespace(caminho="orgaos-siafi", param=["descricao=EDUCACAO"], pasta=str(self.pasta),
                               pagina_inicial=1, max_paginas=20, intervalo=1.0)
        r = api.consultar(args)
        self.assertEqual(r["coverage_status"], "completa")
        chave = os.environ[tc.VARIAVEL_CHAVE]
        for arquivo in self.pasta.rglob("*"):
            if arquivo.is_file():
                self.assertNotIn(chave.encode(), arquivo.read_bytes())


if __name__ == "__main__":
    unittest.main()
