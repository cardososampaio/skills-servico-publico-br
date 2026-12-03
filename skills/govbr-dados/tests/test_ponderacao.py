"""Testes de ponderacao.py. Rodar na raiz da biblioteca:

    py -B -m unittest discover -s skills/govbr-dados/tests -v

Os valores esperados foram obtidos à mão pela definição de cada método. No
raking, confere-se também a invariante do ajuste proporcional iterativo: a razão
de produtos cruzados da amostra se mantém depois de ajustar as margens.
"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import ponderacao  # noqa: E402


def um_canal(**campos):
    """Online: 2.000 na população, 300 respostas, 240 casos. Balcão: 3.000, 100, 40."""
    entrada = {"metodo": "pos_estratificacao", "variaveis": ["canal"],
               "celulas": [{"canal": "online", "n": 300, "casos": 240},
                           {"canal": "balcao", "n": 100, "casos": 40}],
               "populacao": [{"canal": "online", "total": 2000}, {"canal": "balcao", "total": 3000}]}
    entrada.update(campos)
    return entrada


def duas_variaveis(**campos):
    celulas = [("x1", "y1", 40, 20), ("x1", "y2", 10, 8), ("x2", "y1", 20, 5), ("x2", "y2", 30, 15)]
    entrada = {"metodo": "raking", "variaveis": ["x", "y"],
               "celulas": [{"x": x, "y": y, "n": n, "casos": c} for x, y, n, c in celulas],
               "populacao": {"x": {"x1": 600, "x2": 400}, "y": {"y1": 500, "y2": 500}}}
    entrada.update(campos)
    return entrada


class PosEstratificacao(unittest.TestCase):
    def test_devolve_bruto_e_ajustado_pela_composicao_da_populacao(self):
        r = ponderacao.avaliar(um_canal())
        self.assertTrue(r["ok"], r["problemas"])
        self.assertEqual(r["bruto"]["proporcao"], 0.7)
        self.assertEqual(r["ajustado"]["proporcao"], 0.56)
        self.assertEqual(r["ajustado"]["diferenca_do_bruto_pp"], -14.0)

    def test_diagnostico_de_pesos_desiguais(self):
        d = ponderacao.avaliar(um_canal())["diagnostico"]
        self.assertEqual((d["peso_maximo"], d["razao_maior_menor"]), (30.0, 4.5))
        # n efetivo = 5000^2 / (300*(20/3)^2 + 100*30^2)
        self.assertEqual((d["n_efetivo"], d["efeito_da_ponderacao"]), (241.9, 1.6533))

    def test_nunca_informa_margem_de_erro_e_avisa(self):
        r = ponderacao.avaliar(um_canal())
        self.assertNotIn("margem", json.dumps({k: v for k, v in r.items() if k != "avisos"}))
        self.assertTrue(any("Sem margem de erro amostral" in a for a in r["avisos"]))
        self.assertTrue(any("Sem variável de conferência" in a for a in r["avisos"]))

    def test_limites_sem_suposicao_e_cenarios(self):
        r = ponderacao.avaliar(um_canal(cenarios_pp=[0, -10]))
        self.assertEqual(r["limites_sem_suposicao"], {"minimo": 0.056, "maximo": 0.976})
        # Com delta zero o cenário repete o ajustado; -10 p.p. atinge os 4.600 ausentes.
        self.assertEqual([c["proporcao"] for c in r["cenarios"]], [0.56, 0.468])

    def test_cenario_nao_passa_de_zero_nem_de_um(self):
        r = ponderacao.avaliar(um_canal(cenarios_pp=[100, -100]))
        self.assertEqual([c["proporcao"] for c in r["cenarios"]], [0.976, 0.056])

    def test_celula_sem_respondentes_interrompe(self):
        r = ponderacao.avaliar(um_canal(populacao=[{"canal": "online", "total": 2000},
                                                   {"canal": "balcao", "total": 3000},
                                                   {"canal": "telefone", "total": 50}]))
        self.assertFalse(r["ok"])
        self.assertIn("sem respondentes", r["problemas"][0])
        self.assertNotIn("ajustado", r)

    def test_mais_respondentes_que_populacao_interrompe(self):
        r = ponderacao.avaliar(um_canal(populacao=[{"canal": "online", "total": 200},
                                                   {"canal": "balcao", "total": 3000}]))
        self.assertIn("duplicidades", r["problemas"][0])

    def test_conferencia_mede_variavel_que_nao_entrou_no_ajuste(self):
        celulas = [{"canal": "online", "faixa": "jovem", "n": 200, "casos": 170},
                   {"canal": "online", "faixa": "adulto", "n": 100, "casos": 70},
                   {"canal": "balcao", "faixa": "jovem", "n": 20, "casos": 10},
                   {"canal": "balcao", "faixa": "adulto", "n": 80, "casos": 30}]
        r = ponderacao.avaliar(um_canal(celulas=celulas, conferencia={"faixa": {"jovem": 1500, "adulto": 3500}}))
        self.assertTrue(r["ok"], r["problemas"])
        self.assertEqual(r["ajustado"]["proporcao"], 0.56)
        jovem = r["conferencia"]["faixa"][0]
        # Ajustado: 200*20/3 + 20*30 = 1933,33 de 5.000.
        self.assertEqual((jovem["populacao_pct"], jovem["respondentes_bruto_pct"],
                          jovem["respondentes_ajustado_pct"]), (30.0, 55.0, 38.6667))

    def test_conferencia_com_total_diferente_e_recusada(self):
        celulas = [{"canal": "online", "faixa": "a", "n": 300, "casos": 240},
                   {"canal": "balcao", "faixa": "a", "n": 100, "casos": 40}]
        r = ponderacao.avaliar(um_canal(celulas=celulas, conferencia={"faixa": {"a": 4999}}))
        self.assertIn("totais somam", r["problemas"][0])


class Raking(unittest.TestCase):
    def test_reproduz_as_margens_e_preserva_a_razao_cruzada(self):
        r = ponderacao.avaliar(duas_variaveis())
        self.assertTrue(r["ok"], r["problemas"])
        m = {(p["x"], p["y"]): p["peso"] * p["respondentes"] for p in r["pesos"]}
        self.assertAlmostEqual(m["x1", "y1"] + m["x1", "y2"], 600, places=2)
        self.assertAlmostEqual(m["x1", "y1"] + m["x2", "y1"], 500, places=2)
        razao = m["x1", "y1"] * m["x2", "y2"] / (m["x1", "y2"] * m["x2", "y1"])
        self.assertAlmostEqual(razao, (40 * 30) / (10 * 20), places=3)

    def test_com_uma_variavel_iguala_a_pos_estratificacao(self):
        r = ponderacao.avaliar(um_canal(metodo="raking",
                                        populacao={"canal": {"online": 2000, "balcao": 3000}}))
        self.assertEqual(r["ajustado"]["proporcao"], 0.56)

    def test_totais_que_nao_fecham_sao_recusados(self):
        r = ponderacao.avaliar(duas_variaveis(populacao={"x": {"x1": 600, "x2": 400},
                                                         "y": {"y1": 500, "y2": 501}}))
        self.assertIn("não somam a mesma população", r["problemas"][0])

    def test_categoria_sem_respondentes_interrompe(self):
        r = ponderacao.avaliar(duas_variaveis(populacao={"x": {"x1": 600, "x2": 300, "x3": 100},
                                                         "y": {"y1": 500, "y2": 500}}))
        self.assertIn("categorias sem respondentes", r["problemas"][0])


class Entradas(unittest.TestCase):
    def test_recusa_contagem_fracionaria_e_casos_acima_de_n(self):
        for celula in ({"canal": "online", "n": 1.5, "casos": 1}, {"canal": "online", "n": 1, "casos": 2}):
            r = ponderacao.avaliar(um_canal(celulas=[celula]))
            self.assertFalse(r["ok"])

    def test_recusa_campo_desconhecido_e_celula_repetida(self):
        self.assertIn("desconhecidos", ponderacao.avaliar(um_canal(margem="3"))["problemas"][0])
        repetida = [{"canal": "online", "n": 1, "casos": 1}] * 2
        self.assertIn("repetida", ponderacao.avaliar(um_canal(celulas=repetida))["problemas"][0])

    def test_linha_de_comando_devolve_codigo(self):
        with tempfile.TemporaryDirectory() as pasta:
            for conteudo, codigo in ((um_canal(), 0), ({}, 1)):
                caminho = Path(pasta) / "entrada.json"
                caminho.write_text(json.dumps(conteudo), encoding="utf-8")
                saida = io.StringIO()
                with contextlib.redirect_stdout(saida):
                    self.assertEqual(ponderacao.principal([str(caminho)]), codigo)
                self.assertEqual(json.loads(saida.getvalue())["ok"], codigo == 0)


if __name__ == "__main__":
    unittest.main()
