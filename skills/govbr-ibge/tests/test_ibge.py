"""Testes da govbr-ibge sem rede. Rodar na raiz da biblioteca:

    py -B -m unittest discover -s skills/govbr-ibge/tests -v

Uma API falsa responde pelas três APIs do IBGE com dados no formato real
(observado em 7/12/2026) e gera os registros do SIDRA a partir dos parâmetros
da URL. Os números são sintéticos, salvo onde o comentário indica o valor oficial.
Com GOVBR_TESTE_REDE=1, a classe RedeReal consulta as APIs de verdade.
"""
import csv
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import consultar  # noqa: E402
import ibge_comum as ib  # noqa: E402
import localidades  # noqa: E402
import manifesto  # noqa: E402
import tabelas  # noqa: E402

ib.OPCOES_BAIXAR = {"esperar": lambda segundos: None}

MUNICIPIOS = [
    {"id": 2611606, "nome": "Recife", "uf": "PE"},
    {"id": 2604106, "nome": "Caruaru", "uf": "PE"},
    {"id": 2605459, "nome": "Fernando de Noronha", "uf": "PE"},
    {"id": 2201606, "nome": "Bom Jesus", "uf": "PI"},
    {"id": 4302352, "nome": "Bom Jesus", "uf": "RS"},
    {"id": 2903904, "nome": "Bom Jesus da Lapa", "uf": "BA"},
    {"id": 5300108, "nome": "Brasília", "uf": "DF"},
]
UF_CODIGO = {"PE": "26", "PI": "22", "RS": "43", "DF": "53", "BA": "29"}

TABELAS = {
    # Como a 4099 real: declara N6, mas só tem dado para a capital.
    4099: {"meta": {"id": 4099, "nome": "Taxa de desocupação", "pesquisa": "PNAD Contínua", "assunto": "Trabalho",
                    "URL": "https://sidra.ibge.gov.br/tabela/4099",
                    "periodicidade": {"frequencia": "trimestral", "inicio": 202501, "fim": 202603},
                    "nivelTerritorial": {"Administrativo": ["N1", "N3", "N6", "N7"], "Especial": [], "IBGE": []},
                    "variaveis": [{"id": 4099, "nome": "Taxa de desocupação", "unidade": "%"}],
                    "classificacoes": []},
           "periodos": [("202602", "2º trimestre 2026"), ("202603", "3º trimestre 2026")],
           "N6": ["2611606"],
           # Como na API real: a lista de localidades de N7 volta vazia, mas o SIDRA tem os valores.
           "N7": [], "sidra_N7": ["2601", "2301"]},
    6579: {"meta": {"id": 6579, "nome": "População residente estimada", "pesquisa": "Estimativas de População",
                    "assunto": "População", "URL": "https://sidra.ibge.gov.br/tabela/6579",
                    "periodicidade": {"frequencia": "anual", "inicio": 2024, "fim": 2026},
                    "nivelTerritorial": {"Administrativo": ["N1", "N3", "N6"], "Especial": [], "IBGE": []},
                    "variaveis": [{"id": 9324, "nome": "População residente estimada", "unidade": "Pessoas"}],
                    "classificacoes": []},
           "periodos": [("2024", "2024"), ("2025", "2025"), ("2026", "2026")],
           "N6": ["2611606", "2604106", "2605459", "2201606", "4302352", "5300108", "2903904"],
           "N3": ["26", "22", "43", "53", "29"]},
    9514: {"meta": {"id": 9514, "nome": "População residente, por sexo", "pesquisa": "Censo Demográfico",
                    "assunto": "População", "URL": "https://sidra.ibge.gov.br/tabela/9514",
                    "periodicidade": {"frequencia": "anual", "inicio": 2022, "fim": 2022},
                    "nivelTerritorial": {"Administrativo": ["N1", "N6"], "Especial": [], "IBGE": []},
                    "variaveis": [{"id": 93, "nome": "População residente", "unidade": "Pessoas"}],
                    "classificacoes": [{"id": 2, "nome": "Sexo", "categorias": [
                        {"id": 6794, "nome": "Total"}, {"id": 4, "nome": "Homens"}, {"id": 5, "nome": "Mulheres"}]}]},
           "periodos": [("2022", "2022")],
           "N6": ["2611606", "2604106"]},
}
CATALOGO = [{"id": "CD", "nome": "Censo Demográfico", "agregados": [{"id": "9514", "nome": "População residente, por sexo"}]},
            {"id": "EP", "nome": "Estimativas de População", "agregados": [{"id": "6579", "nome": "População residente estimada"}]},
            {"id": "IA", "nome": "Índice Nacional de Preços ao Consumidor Amplo", "agregados": [{"id": "1737", "nome": "IPCA - Variação mensal"}]}]


class RespostaFake:
    def __init__(self, corpo, status=200, tipo="application/json"):
        self._corpo, self.status, self.headers = io.BytesIO(corpo), status, {"Content-Type": tipo}

    def read(self, n=-1):
        return self._corpo.read(n)

    def geturl(self):
        return None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _municipio_json(m):
    uf = {"id": int(UF_CODIGO[m["uf"]]), "sigla": m["uf"], "nome": m["uf"]}
    return {"id": m["id"], "nome": m["nome"], "microrregiao": {"mesorregiao": {"UF": uf}}}


class ApiFalsa:
    """Responde pelas APIs do IBGE. valor(tabela, loc, var, per, cat) define o V do SIDRA;
    None omite o registro; falhar_sidra força HTTP 400 em pedidos do SIDRA."""

    def __init__(self, valor=None, falhar_sidra=False, html_sidra=False):
        self.valor = valor or (lambda t, loc, v, p, c: "100")
        self.falhar_sidra = falhar_sidra
        self.html_sidra = html_sidra
        self.chamadas = []

    def __call__(self, pedido, timeout=None):
        url = pedido.full_url
        self.chamadas.append(url)
        partes = urlsplit(url)
        caminho = unquote(partes.path)
        if partes.hostname == "apisidra.ibge.gov.br":
            if self.falhar_sidra:
                raise HTTPError(url, 400, "Bad Request", {}, None)
            if self.html_sidra:  # página de rejeição do firewall, com HTTP 200
                return RespostaFake(b"<html><title>Request Rejected</title></html>", tipo="text/html")
            return self._json(self._sidra(caminho))
        if caminho.startswith("/api/v1/localidades"):
            if "/estados/" in caminho:
                uf = caminho.split("/estados/")[1].split("/")[0].upper()
                uf = {v: k for k, v in UF_CODIGO.items()}.get(uf, uf)
                return self._json([_municipio_json(m) for m in MUNICIPIOS if m["uf"] == uf])
            return self._json([_municipio_json(m) for m in MUNICIPIOS])
        resto = caminho.replace("/api/v3/agregados", "").strip("/")
        if not resto:
            return self._json(CATALOGO)
        partes_t = resto.split("/")
        info = TABELAS.get(int(partes_t[0]))
        if info is None:
            raise HTTPError(url, 500, "Internal Server Error", {}, None)
        if partes_t[1] == "metadados":
            return self._json(info["meta"])
        if partes_t[1] == "periodos":
            return self._json([{"id": p, "literals": [r], "modificacao": "01/12/2026"} for p, r in info["periodos"]])
        if partes_t[1] == "localidades":
            nomes = {str(m["id"]): f"{m['nome']} ({m['uf']})" for m in MUNICIPIOS}
            return self._json([{"id": c, "nome": nomes.get(c, c), "nivel": {"id": partes_t[2]}}
                               for c in info.get(partes_t[2], [])])
        raise HTTPError(url, 500, "Internal Server Error", {}, None)

    def _sidra(self, caminho):
        pares = caminho.replace("/values/", "").split("/")
        params = dict(zip(pares[0::2], pares[1::2]))
        t = int(params["t"])
        nivel = next(k for k in params if k.startswith("n"))
        locs = params[nivel]
        cobertas = TABELAS[t].get("sidra_" + nivel.upper(), TABELAS[t].get(nivel.upper(), []))
        if locs == "all":
            locs = cobertas
        elif locs.startswith("in n2 "):  # UFs de uma Grande Região
            locs = [c for c in cobertas if c[0] == locs.split()[2]]
        elif locs.startswith("in "):
            uf = locs.split()[2]
            sigla = {v: k for k, v in UF_CODIGO.items()}.get(uf)
            if sigla is None and not uf.isdigit():
                raise HTTPError(caminho, 400, "Bad Request", {}, None)  # o SIDRA recusa sigla
            locs = [str(m["id"]) for m in MUNICIPIOS if m["uf"] == sigla]
        else:
            locs = locs.split(",")
        cats = [None]
        cab = {"NC": "Nível Territorial (Código)", "NN": "Nível Territorial", "MC": "Unidade de Medida (Código)",
               "MN": "Unidade de Medida", "V": "Valor", "D1C": "Município (Código)", "D1N": "Município",
               "D2C": "Variável (Código)", "D2N": "Variável", "D3C": "Ano (Código)", "D3N": "Ano"}
        classe = next((k for k in params if k.startswith("c") and k[1:].isdigit()), None)
        if classe:
            todas = TABELAS[t]["meta"]["classificacoes"][0]["categorias"]
            cats = todas if params[classe] == "all" else [c for c in todas if str(c["id"]) in params[classe].split(",")]
            cab.update({"D4C": "Sexo (Código)", "D4N": "Sexo"})
        nomes = {str(m["id"]): f"{m['nome']} ({m['uf']})" for m in MUNICIPIOS}
        nomes.update({"2601": "Recife (RM)", "2301": "Fortaleza (RM)"})
        linhas = [cab]
        for loc in locs:
            for v in params["v"].split(","):
                for p in params["p"].split(","):
                    for c in cats:
                        valor = self.valor(t, loc, v, p, c) if loc in cobertas else "..."
                        if valor is None:
                            continue
                        linha = {"NC": "6", "NN": "Município", "MC": "45", "MN": "Pessoas", "V": valor,
                                 "D1C": loc, "D1N": nomes.get(loc, loc), "D2C": v, "D2N": "Variável", "D3C": p, "D3N": p}
                        if c:
                            linha.update({"D4C": str(c["id"]), "D4N": c["nome"]})
                        linhas.append(linha)
        return linhas

    @staticmethod
    def _json(dados):
        return RespostaFake(json.dumps(dados).encode("utf-8"), tipo="text/html")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pasta = Path(self.tmp.name) / "projeto"
        self.lote_original = consultar.LOTE_MAXIMO

    def tearDown(self):
        consultar.LOTE_MAXIMO = self.lote_original
        self.tmp.cleanup()

    def consultar(self, api, **kw):
        argv = ["--pasta", str(self.pasta), "--modo", "diagnostico"]
        for chave, valor in kw.items():
            if chave == "classificacao":
                for c in valor:
                    argv += ["--classificacao", c]
            else:
                argv += [f"--{chave}", str(valor)]
        parser = _parser()
        return consultar.consultar(parser.parse_args(argv), abridor=api)

    def linhas_csv(self):
        with (self.pasta / "dados.csv").open(encoding="utf-8") as f:
            return list(csv.DictReader(f))


def _parser():
    p = consultar.argparse.ArgumentParser()
    p.add_argument("--tabela", type=int, required=True)
    p.add_argument("--variaveis", required=True)
    p.add_argument("--periodos", default="last")
    p.add_argument("--nivel", required=True)
    p.add_argument("--localidades", default="all")
    p.add_argument("--classificacao", action="append")
    p.add_argument("--decimais", default="s")
    p.add_argument("--pasta", required=True)
    p.add_argument("--modo", default="diagnostico")
    return p


class Funcoes(unittest.TestCase):
    def test_expandir_periodos(self):
        disp = ["202501", "202502", "202503", "202504"]
        self.assertEqual(ib.expandir_periodos("last", disp), (["202504"], []))
        self.assertEqual(ib.expandir_periodos("last 2", disp), (["202503", "202504"], []))
        self.assertEqual(ib.expandir_periodos("first", disp), (["202501"], []))
        self.assertEqual(ib.expandir_periodos("202502-202504", disp), (["202502", "202503", "202504"], []))
        self.assertEqual(ib.expandir_periodos("202501,209912", disp), (["202501"], ["209912"]))
        self.assertEqual(ib.expandir_periodos("all", disp)[0], disp)

    def test_sinais_convencionais_nao_viram_zero(self):
        self.assertEqual(ib.classificar_valor("-"), ("0", "zero_absoluto"))
        self.assertEqual(ib.classificar_valor("..."), ("", "nao_disponivel"))
        self.assertEqual(ib.classificar_valor(".."), ("", "nao_se_aplica"))
        self.assertEqual(ib.classificar_valor("X"), ("", "omitido_sigilo"))
        self.assertEqual(ib.classificar_valor("x"), ("", "omitido_sigilo"))
        self.assertEqual(ib.classificar_valor("1488920"), ("1488920", "valor"))
        self.assertEqual(ib.classificar_valor("-0.5"), ("-0.5", "valor"))
        self.assertEqual(ib.classificar_valor("abc"), ("", "nao_numerico"))

    def test_url_sidra_codifica_aninhamento_e_classificacao(self):
        url = ib.url_sidra(6579, "N6", "in N3 26", ["9324"], ["2025"], ["c2/all"])
        self.assertIn("/n6/in%20n3%2026/", url)
        self.assertIn("/c2/all/", url)
        self.assertTrue(url.endswith("/d/s/f/a/h/y"))
        self.assertIn("/n6/2611606,2604106/", ib.url_sidra(6579, "N6", ["2611606", "2604106"], ["9324"], ["2025"]))


class Consulta(Base):
    def test_amostra_sem_dado_municipal_fica_parcial(self):
        api = ApiFalsa()
        r = self.consultar(api, tabela=4099, variaveis="4099", periodos="202603", nivel="N6", localidades="in N3 26")
        self.assertEqual(r["coverage_status"], "parcial")
        self.assertIn("localidades_sem_dado_na_tabela", r["blocking_issues"])
        self.assertEqual(r["total_sem_dado"], 2)
        self.assertEqual(r["localidades_com_dado"], 1)
        self.assertEqual([l["Município (código)"] for l in self.linhas_csv()], ["2611606"])
        dados = json.loads((self.pasta / "manifesto.json").read_text(encoding="utf-8"))
        self.assertEqual(dados["completeness"], "partial")
        self.assertIn("3º trimestre 2026", (self.pasta / "dicionario.md").read_text(encoding="utf-8"))

    def test_nenhuma_localidade_com_dado_bloqueia_sem_consultar_valores(self):
        api = ApiFalsa()
        r = self.consultar(api, tabela=4099, variaveis="4099", periodos="202603", nivel="N6", localidades="2604106")
        self.assertEqual((r["execution_status"], r["coverage_status"]), ("bloqueado", "inexistente"))
        self.assertFalse(any("apisidra" in u for u in api.chamadas))

    def test_consulta_completa_com_manifesto_verificavel(self):
        r = self.consultar(ApiFalsa(), tabela=6579, variaveis="9324", periodos="2024-2026", nivel="N6",
                           localidades="in N3 26")
        self.assertEqual((r["coverage_status"], r["blocking_issues"]), ("completa", []))
        self.assertEqual((r["valores_esperados"], r["valores_recebidos"]), (9, 9))
        dados = json.loads((self.pasta / "manifesto.json").read_text(encoding="utf-8"))
        verificacao = manifesto.verificar(self.pasta, dados, exigir_completo=True, conferir_pasta=True,
                                          manifesto_caminho=self.pasta / "manifesto.json")
        self.assertTrue(verificacao["ok"], verificacao)
        for nome in ("dados.csv", "dicionario.md", "validacao.md"):
            self.assertTrue((self.pasta / nome).is_file())

    def test_variavel_inexistente_bloqueia_antes_do_sidra(self):
        api = ApiFalsa()
        r = self.consultar(api, tabela=6579, variaveis="999", periodos="last", nivel="N6")
        self.assertIn("variavel_inexistente_na_tabela", r["blocking_issues"])
        self.assertIn("9324", r["variaveis_disponiveis"])
        self.assertFalse(any("apisidra" in u for u in api.chamadas))

    def test_nivel_indisponivel(self):
        r = self.consultar(ApiFalsa(), tabela=9514, variaveis="93", periodos="2022", nivel="N3")
        self.assertIn("nivel_indisponivel_na_tabela", r["blocking_issues"])

    def test_periodo_ausente_e_declarado(self):
        r = self.consultar(ApiFalsa(), tabela=6579, variaveis="9324", periodos="2023,2025", nivel="N6",
                           localidades="2611606")
        self.assertIn("periodo_indisponivel", r["blocking_issues"])
        self.assertEqual(r["periodos_ausentes"], ["2023"])
        self.assertEqual(r["coverage_status"], "parcial")

    def test_sinais_entram_como_lacuna_e_traco_como_zero(self):
        valores = {"2611606": "1488920", "2604106": "...", "2605459": "-"}
        api = ApiFalsa(valor=lambda t, loc, v, p, c: valores[loc])
        r = self.consultar(api, tabela=6579, variaveis="9324", periodos="2025", nivel="N6", localidades="in N3 26")
        self.assertIn("valores_nao_disponiveis", r["blocking_issues"])
        por_loc = {l["Município (código)"]: l for l in self.linhas_csv()}
        self.assertEqual((por_loc["2604106"]["valor"], por_loc["2604106"]["situacao"]), ("", "nao_disponivel"))
        self.assertEqual((por_loc["2605459"]["valor"], por_loc["2605459"]["situacao"]), ("0", "zero_absoluto"))

    def test_sigilo_e_combinacao_que_nao_voltou(self):
        valores = {"2611606": "X", "2604106": None, "2605459": "10"}
        api = ApiFalsa(valor=lambda t, loc, v, p, c: valores[loc])
        r = self.consultar(api, tabela=6579, variaveis="9324", periodos="2025", nivel="N6", localidades="in N3 26")
        self.assertIn("valores_omitidos_por_sigilo", r["blocking_issues"])
        self.assertIn("combinacoes_ausentes", r["blocking_issues"])

    def test_all_em_municipio_grande_e_dividido_por_uf_sem_lista_de_codigos(self):
        """Regressão (revisão de 7/12/2026): o "all" virava lista de milhares de códigos e
        estourava o limite de URL do SIDRA."""
        consultar.LOTE_MAXIMO = 4
        api = ApiFalsa()
        r = self.consultar(api, tabela=6579, variaveis="9324", periodos="all", nivel="N6", localidades="all")
        chamadas = [unquote(urlsplit(u).path) for u in api.chamadas if "apisidra" in u]
        self.assertEqual(len(chamadas), 27 * 3)
        self.assertTrue(all("/n6/in n3 " in u for u in chamadas))
        self.assertEqual(r["lotes"], len(chamadas))
        self.assertEqual((r["valores_recebidos"], r["linhas_duplicadas"]), (21, 0))
        self.assertEqual(r["coverage_status"], "completa")

    def test_lista_explicita_respeita_o_limite_de_codigos_por_url(self):
        consultar.LOTE_MAXIMO = 4
        original = ib.MAX_CODIGOS_POR_URL
        ib.MAX_CODIGOS_POR_URL = 2
        self.addCleanup(setattr, ib, "MAX_CODIGOS_POR_URL", original)
        api = ApiFalsa()
        r = self.consultar(api, tabela=6579, variaveis="9324", periodos="all", nivel="N6",
                           localidades="2611606,2604106,2605459,2201606,2611606")
        for url in (unquote(urlsplit(u).path) for u in api.chamadas if "apisidra" in u):
            pares = url.split("/")
            n_loc = len(pares[pares.index("n6") + 1].split(","))
            n_per = len(pares[pares.index("p") + 1].split(","))
            self.assertLessEqual(n_loc, 2)
            self.assertLessEqual(n_loc * n_per, 4)
        # o código repetido no pedido é consultado uma vez só
        self.assertEqual((r["valores_recebidos"], r["linhas_duplicadas"], r["coverage_status"]), (12, 0, "completa"))

    def test_classificacao_multiplica_e_aparece_nas_colunas(self):
        r = self.consultar(ApiFalsa(), tabela=9514, variaveis="93", periodos="2022", nivel="N6",
                           localidades="2611606", classificacao=["c2/all"])
        self.assertEqual((r["valores_esperados"], r["valores_recebidos"]), (3, 3))
        self.assertEqual({l["Sexo"] for l in self.linhas_csv()}, {"Total", "Homens", "Mulheres"})

    def test_classificacao_inexistente(self):
        r = self.consultar(ApiFalsa(), tabela=9514, variaveis="93", periodos="2022", nivel="N6",
                           localidades="2611606", classificacao=["c99/all"])
        self.assertIn("classificacao_inexistente:c99", r["blocking_issues"])

    def test_lote_recusado_deixa_parcial(self):
        r = self.consultar(ApiFalsa(falhar_sidra=True), tabela=6579, variaveis="9324", periodos="2025",
                           nivel="N6", localidades="2611606")
        self.assertIn("lote_falhou:1.1", r["blocking_issues"])
        self.assertEqual(r["coverage_status"], "parcial")

    def test_tabela_inexistente_vira_erro_rotulado(self):
        """A API Agregados devolve HTTP 500 genérico para tabela inexistente."""
        with self.assertRaises(ib.ErroIBGE) as contexto:
            self.consultar(ApiFalsa(), tabela=123, variaveis="1", periodos="last", nivel="N1")
        self.assertEqual(contexto.exception.rotulo, "consulta_falhou")


class Robustez(Base):
    def test_nivel_especial_com_lista_vazia_consulta_o_sidra(self):
        """Regressão (avaliação de 7/12/2026): N7 com lista vazia era bloqueado sem rótulo."""
        api = ApiFalsa()
        r = self.consultar(api, tabela=4099, variaveis="4099", periodos="202603", nivel="N7", localidades="2601")
        self.assertEqual((r["coverage_status"], r["valores_recebidos"]), ("completa", 1))
        self.assertTrue(any("não lista localidades" in a for a in r["avisos"]))

    def test_nivel_especial_com_all_fica_com_universo_desconhecido(self):
        r = self.consultar(ApiFalsa(), tabela=4099, variaveis="4099", periodos="202603", nivel="N7", localidades="all")
        self.assertIn("universo_de_localidades_desconhecido", r["blocking_issues"])
        self.assertEqual(r["valores_recebidos"], 2)
        self.assertNotEqual(r["coverage_status"], "completa")

    def test_localidade_que_so_volta_com_lacuna_e_apontada(self):
        r = self.consultar(ApiFalsa(), tabela=4099, variaveis="4099", periodos="202603", nivel="N7",
                           localidades="2601,9999")
        self.assertEqual(r["localidades_so_com_lacuna"], ["9999"])
        self.assertIn("valores_nao_disponiveis", r["blocking_issues"])

    def test_bloqueio_sempre_tem_rotulo(self):
        r = self.consultar(ApiFalsa(), tabela=4099, variaveis="4099", periodos="202603", nivel="N6",
                           localidades="2604106")
        self.assertEqual(r["execution_status"], "bloqueado")
        self.assertTrue(r["blocking_issues"])

    def test_pasta_com_consulta_anterior_e_recusada(self):
        self.consultar(ApiFalsa(), tabela=6579, variaveis="9324", periodos="2025", nivel="N6", localidades="2611606")
        antes = (self.pasta / "dados.csv").read_bytes()
        r = self.consultar(ApiFalsa(), tabela=6579, variaveis="9324", periodos="2024", nivel="N6", localidades="2611606")
        self.assertEqual(r["blocking_issues"], ["pasta_ja_contem_consulta"])
        self.assertEqual((self.pasta / "dados.csv").read_bytes(), antes)

    def test_formato_largo_com_lacuna_visivel(self):
        valores = {"2611606": "1488920", "2604106": "...", "2605459": "-"}
        api = ApiFalsa(valor=lambda t, loc, v, p, c: valores[loc])
        r = self.consultar(api, tabela=6579, variaveis="9324", periodos="2024-2025", nivel="N6", localidades="in N3 26")
        self.assertEqual(r["formato_largo"], "dados_largo.csv")
        with (self.pasta / "dados_largo.csv").open(encoding="utf-8") as f:
            linhas = list(csv.reader(f))
        self.assertEqual(linhas[0][2:], ["2024", "2025"])
        por_codigo = {l[0]: l[2:] for l in linhas[1:]}
        self.assertEqual(por_codigo["2604106"], ["...", "..."])
        self.assertEqual(por_codigo["2605459"], ["0", "0"])

    def test_execucoes_de_apoio_nao_sobrescrevem_respostas(self):
        tabelas.descrever(9514, self.pasta, abridor=ApiFalsa())
        tabelas.descrever(9514, self.pasta, abridor=ApiFalsa())
        self.assertEqual(len([p for p in (self.pasta / "raw").iterdir() if p.is_dir()]), 2)


class Revisao(Base):
    """Regressões dos achados da revisão independente de 7/12/2026."""

    def test_aninhamento_fora_de_n6_nao_vira_lista_do_pais(self):
        consultar.LOTE_MAXIMO = 2
        api = ApiFalsa()
        r = self.consultar(api, tabela=6579, variaveis="9324", periodos="all", nivel="N3", localidades="in N2 2")
        chamadas = [unquote(urlsplit(u).path) for u in api.chamadas if "apisidra" in u]
        self.assertTrue(chamadas)
        self.assertTrue(all("/n3/in n2 2/" in u for u in chamadas))
        self.assertEqual(len(chamadas), 3)  # um período por lote
        self.assertEqual(r["valores_recebidos"], 9)  # PE, PI e BA, nunca RS ou DF
        self.assertIn("universo_de_localidades_desconhecido", r["blocking_issues"])

    def test_all_em_nivel_coberto_em_parte_nao_e_completo(self):
        r = self.consultar(ApiFalsa(), tabela=4099, variaveis="4099", periodos="last", nivel="N6", localidades="all")
        self.assertIn("nivel_com_cobertura_parcial", r["blocking_issues"])
        self.assertEqual(r["coverage_status"], "parcial")
        manifesto_json = json.loads((self.pasta / "manifesto.json").read_text(encoding="utf-8"))
        self.assertEqual(manifesto_json.get("completeness"), "partial")

    def test_lista_desconhecida_consulta_um_periodo_por_lote(self):
        api = ApiFalsa()
        self.consultar(api, tabela=4099, variaveis="4099", periodos="all", nivel="N7", localidades="all")
        self.assertEqual(len([u for u in api.chamadas if "apisidra" in u]), 2)

    def test_descoberta_e_consulta_na_mesma_pasta(self):
        tabelas.descrever(6579, self.pasta, abridor=ApiFalsa())
        r = self.consultar(ApiFalsa(), tabela=6579, variaveis="9324", periodos="2025", nivel="N6", localidades="2611606")
        self.assertEqual(r["coverage_status"], "completa")
        dados = json.loads((self.pasta / "manifesto.json").read_text(encoding="utf-8"))
        verificado = manifesto.verificar(self.pasta, dados, conferir_pasta=True,
                                         manifesto_caminho=self.pasta / "manifesto.json")
        self.assertTrue(verificado["ok"], verificado)
        brutos = [i for i in dados["files"] if i["role"] == "raw"]
        self.assertTrue(brutos)
        self.assertTrue(all(i["retrieved_at_basis"] == "download" and i["origin"] == "url" for i in brutos))
        self.assertEqual(len([p for p in (self.pasta / "raw").iterdir() if p.is_dir()]), 2)

    def test_periodos_invalidos_nao_somem(self):
        disp = ["2024", "2025", "2026"]
        self.assertEqual(ib.expandir_periodos("2026-2024,2025", disp), (["2025"], ["2026-2024"]))
        self.assertEqual(ib.expandir_periodos("last 0", disp), ([], ["last 0"]))
        self.assertEqual(ib.buracos_nas_faixas("2001-2005", ["2001", "2002", "2004", "2005"]), ["2003"])
        r = self.consultar(ApiFalsa(), tabela=6579, variaveis="9324", periodos="2026-2024,2025", nivel="N6",
                           localidades="2611606")
        self.assertIn("periodo_indisponivel", r["blocking_issues"])
        self.assertNotEqual(r["coverage_status"], "completa")

    def test_classificacao_conferida_nos_metadados(self):
        casos = {("c2/999",): "categoria_inexistente:c2/999",
                 ("c2/4", "c2/5"): "classificacao_repetida:c2",
                 ("c2",): "classificacao_mal_formada:c2"}
        for i, (classes, rotulo) in enumerate(casos.items()):
            with self.subTest(classes=classes):
                self.pasta = Path(self.tmp.name) / f"c{i}"
                r = self.consultar(ApiFalsa(), tabela=9514, variaveis="93", periodos="2022", nivel="N6",
                                   localidades="2611606", classificacao=list(classes))
                self.assertEqual(r["execution_status"], "bloqueado")
                self.assertIn(rotulo, r["blocking_issues"])

    def test_sigla_da_uf_vira_codigo(self):
        api = ApiFalsa()
        r = self.consultar(api, tabela=6579, variaveis="9324", periodos="2025", nivel="N6", localidades="in N3 PE")
        self.assertEqual((r["valores_recebidos"], r["coverage_status"]), (3, "completa"))
        self.assertTrue(all("in n3 26" in unquote(u) for u in api.chamadas if "apisidra" in u))
        r = self.consultar(ApiFalsa(), tabela=6579, variaveis="9324", periodos="2025", nivel="N6",
                           localidades="in N3 XX", pasta=Path(self.tmp.name) / "xx")
        self.assertEqual(r["blocking_issues"], ["localidade_mae_invalida"])

    def test_pagina_de_rejeicao_nao_entra_como_dado(self):
        r = self.consultar(ApiFalsa(html_sidra=True), tabela=6579, variaveis="9324", periodos="2025", nivel="N6",
                           localidades="2611606")
        self.assertIn("lote_falhou:1.1", r["blocking_issues"])
        rejeitadas = list((self.pasta / "raw").rglob("*.rejeitada.txt"))
        self.assertEqual(len(rejeitadas), 1)
        self.assertFalse([p for p in (self.pasta / "raw").rglob("valores_*.json") if not p.name.endswith(".meta.json")])
        entradas = json.loads((self.pasta / "manifesto.json").read_text(encoding="utf-8"))["files"]
        papel = {Path(e["path"]).name: e["role"] for e in entradas}
        self.assertEqual(papel[rejeitadas[0].name], "documentation")
        dados = json.loads((self.pasta / "manifesto.json").read_text(encoding="utf-8"))
        verificado = manifesto.verificar(self.pasta, dados, conferir_pasta=True,
                                         manifesto_caminho=self.pasta / "manifesto.json")
        self.assertTrue(verificado["ok"], verificado)


class Tabelas(Base):
    def test_busca_ignora_acentos_e_exige_todas_as_palavras(self):
        r = tabelas.buscar("populacao residente", self.pasta, abridor=ApiFalsa())
        self.assertEqual({t["tabela"] for t in r["tabelas"]}, {9514, 6579})
        r = tabelas.buscar("indice precos", self.pasta, abridor=ApiFalsa())
        self.assertEqual([t["tabela"] for t in r["tabelas"]], [1737])
        r = tabelas.buscar("transporte aereo", self.pasta, abridor=ApiFalsa())
        self.assertIn("nenhuma_tabela_encontrada", r["blocking_issues"])

    def test_metadados_resumidos(self):
        r = tabelas.descrever(9514, self.pasta, abridor=ApiFalsa())
        self.assertEqual(r["niveis_territoriais"], ["N1", "N6"])
        self.assertEqual(r["classificacoes"][0]["codigo"], "c2")
        self.assertEqual(r["ultimo_periodo"], ["2022"])

    def test_localidades_mostra_cobertura_parcial_do_nivel(self):
        r = tabelas.localidades(4099, "N6", self.pasta, codigos="2611606,2604106", abridor=ApiFalsa())
        self.assertEqual((r["com_dado"], r["sem_dado"]), (["2611606"], ["2604106"]))
        self.assertIn("nivel_com_cobertura_parcial", r["blocking_issues"])
        r = tabelas.localidades(9514, "N3", self.pasta, abridor=ApiFalsa())
        self.assertIn("nivel_indisponivel_na_tabela", r["blocking_issues"])

    def test_lista_vazia_nao_e_cobertura_completa(self):
        r = tabelas.localidades(4099, "N7", self.pasta, abridor=ApiFalsa())
        self.assertEqual(r["coverage_status"], "desconhecida")
        self.assertIn("lista_de_localidades_vazia_na_api", r["blocking_issues"])


class Localidades(Base):
    def test_resolver_ambiguo_ausente_e_resolvido(self):
        r = localidades.resolver(["recife", "Bom Jesus", "Caruru"], self.pasta, abridor=ApiFalsa())
        self.assertEqual([x["codigo"] for x in r["resolvidos"]], ["2611606"])
        self.assertEqual({o["uf"] for o in r["ambiguos"][0]["opcoes"]}, {"PI", "RS"})
        self.assertEqual([m["nome"] for m in r["ambiguos"][0]["nomes_que_comecam_igual"]], ["Bom Jesus da Lapa"])
        self.assertEqual(r["nao_encontrados"][0]["sugestoes"][0]["nome"], "Caruaru")
        self.assertEqual(set(r["blocking_issues"]), {"nome_ambiguo", "nome_nao_encontrado"})

    def test_resolver_com_uf_desfaz_a_ambiguidade(self):
        r = localidades.resolver(["Bom Jesus"], self.pasta, uf="PI", abridor=ApiFalsa())
        self.assertEqual(r["resolvidos"][0]["codigo"], "2201606")
        self.assertEqual(r["blocking_issues"], [])

    def test_contar_aponta_registros_especiais(self):
        r = localidades.contar(self.pasta, abridor=ApiFalsa())
        self.assertEqual(r["registros"], len(MUNICIPIOS))
        self.assertEqual({e["codigo"] for e in r["registros_especiais"]}, {"5300108", "2605459"})


@unittest.skipUnless(os.environ.get("GOVBR_TESTE_REDE") == "1", "defina GOVBR_TESTE_REDE=1 para consultar as APIs reais")
class RedeReal(Base):
    def test_ipca_primeiro_trimestre_2025(self):
        """Valores oficiais: 0,16% e 1,31% (variável 63); 2,04% acumulado em março (variável 69)."""
        r = self.consultar(None, tabela=1737, variaveis="63,69", periodos="202501-202503", nivel="N1")
        self.assertEqual(r["coverage_status"], "completa")
        valores = {(l["Variável (código)"], l["Mês (código)"]): l["valor"] for l in self.linhas_csv()}
        self.assertEqual(valores[("63", "202502")], "1.31")
        self.assertEqual(valores[("69", "202503")], "2.04")

    def test_pnad_nao_tem_municipio_do_interior(self):
        r = self.consultar(None, tabela=4099, variaveis="4099", periodos="last", nivel="N6",
                           localidades="2611606,2604106")
        self.assertIn("localidades_sem_dado_na_tabela", r["blocking_issues"])


if __name__ == "__main__":
    unittest.main()
