"""Testes de retorno_economico.py. Rodar na raiz da biblioteca:

    py -B -m unittest discover -s skills/govbr-dados/tests -v

Os valores esperados de valor presente foram conferidos à mão contra a fórmula
VP = VF / (1 + r)^t; os de diferenças em diferenças seguem a definição do método.
"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import retorno_economico as re_  # noqa: E402


def acb(beneficios, custos, taxas):
    return re_.avaliar({"acb": {"beneficios": beneficios, "custos": custos, "taxas": taxas}})


class AnaliseCustoBeneficio(unittest.TestCase):
    def test_taxa_muda_o_sinal_do_vpl_e_gera_aviso(self):
        # Custo de 70 hoje e benefício de 100 em dez anos: 100/1,05^10 = 61,391325...
        r = acb(["0"] + ["0"] * 9 + ["100"], ["70"] + ["0"] * 10, ["0.02", "0.05"])
        self.assertTrue(r["ok"], r["problemas"])
        dois, cinco = r["acb"]["cenarios"]
        self.assertEqual(cinco["vp_beneficios"], "61.391325")
        self.assertEqual(cinco["vpl"], "-8.608675")
        self.assertEqual(dois["vpl"], "12.034830")
        self.assertTrue(any("sinal do VPL" in a for a in r["acb"]["avisos"]))

    def test_tir_zera_o_vpl(self):
        r = acb(["0", "110"], ["100", "0"], ["0.05"])
        self.assertEqual(Decimal(r["acb"]["tir"]), Decimal("0.100000"))
        self.assertEqual(r["acb"]["cenarios"][0]["rbc"], "1.047619")

    def test_tir_nao_unica_vira_aviso_e_nao_numero(self):
        # Fluxo líquido -100, +230, -132 muda de sinal duas vezes (raízes 10% e 20%).
        r = acb(["0", "230", "0"], ["100", "0", "132"], ["0.15"])
        self.assertIsNone(r["acb"]["tir"])
        self.assertTrue(any("TIR" in a for a in r["acb"]["avisos"]))

    def test_custo_zero_deixa_rbc_indefinida(self):
        r = acb(["10"], ["0"], ["0.05"])
        self.assertIsNone(r["acb"]["cenarios"][0]["rbc"])

    def test_recusa_float_e_listas_desiguais(self):
        r = re_.avaliar({"acb": {"beneficios": [1.5], "custos": ["1"], "taxas": ["0.05"]}})
        self.assertFalse(r["ok"])
        r = acb(["1", "2"], ["1"], ["0.05"])
        self.assertFalse(r["ok"])
        self.assertIn("mesmo número de períodos", r["problemas"][0])


class PesosDistributivos(unittest.TestCase):
    def test_grupo_mais_pobre_tem_peso_maior_que_um(self):
        r = re_.avaliar({"pesos": {"renda_mediana_populacao": "800", "epsilons": ["1"],
                                   "grupos": [{"nome": "A", "renda_mediana": "200", "beneficio": "10"},
                                              {"nome": "B", "renda_mediana": "1600", "beneficio": "10"}]}})
        self.assertTrue(r["ok"], r["problemas"])
        a, b = (g["ponderacoes"][0] for g in r["pesos"]["grupos"])
        self.assertEqual((a["peso"], a["beneficio_ponderado"]), ("4.000000", "40.000000"))
        self.assertEqual((b["peso"], b["beneficio_ponderado"]), ("0.500000", "5.000000"))

    def test_epsilon_zero_nao_pondera(self):
        r = re_.avaliar({"pesos": {"renda_mediana_populacao": "800", "epsilons": ["0"],
                                   "grupos": [{"renda_mediana": "200", "beneficio": "10"}]}})
        self.assertEqual(r["pesos"]["grupos"][0]["ponderacoes"][0]["peso"], "1.000000")

    def test_renda_nao_positiva_e_recusada(self):
        r = re_.avaliar({"pesos": {"renda_mediana_populacao": "800", "epsilons": ["1"],
                                   "grupos": [{"renda_mediana": "0", "beneficio": "10"}]}})
        self.assertFalse(r["ok"])


class DiferencasEmDiferencas(unittest.TestCase):
    def test_subtrai_a_variacao_da_comparacao(self):
        r = re_.avaliar({"dd": {"tratados_antes": "107", "tratados_depois": "120",
                                "comparacao_antes": "99", "comparacao_depois": "108"}})
        self.assertEqual(r["dd"]["diferenca_em_diferencas"], "4")
        self.assertIn("não testa tendências paralelas", r["dd"]["aviso"])

    def test_campo_faltante_reprova(self):
        r = re_.avaliar({"dd": {"tratados_antes": "1"}})
        self.assertFalse(r["ok"])


class LinhaDeComando(unittest.TestCase):
    def executar(self, conteudo):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "entrada.json"
            caminho.write_text(conteudo, encoding="utf-8")
            saida = io.StringIO()
            with contextlib.redirect_stdout(saida):
                codigo = re_.principal([str(caminho)])
        return codigo, json.loads(saida.getvalue())

    def test_float_no_json_e_lido_como_decimal_exato(self):
        codigo, r = self.executar('{"acb": {"beneficios": [0, 110], "custos": [100, 0], "taxas": [0.1]}}')
        self.assertEqual(codigo, 0)
        self.assertEqual(r["acb"]["cenarios"][0]["vpl"], "0.000000")

    def test_secao_desconhecida_sai_com_codigo_1(self):
        codigo, r = self.executar('{"acb": {"beneficios": ["1"], "custos": ["1"], "taxas": ["0"]}, "x": 1}')
        self.assertEqual(codigo, 1)
        self.assertIn("seções desconhecidas", r["problemas"][0])

    def test_entrada_vazia_sai_com_codigo_1(self):
        codigo, r = self.executar("{}")
        self.assertEqual((codigo, r["ok"]), (1, False))


if __name__ == "__main__":
    unittest.main()
