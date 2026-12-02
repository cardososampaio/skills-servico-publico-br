"""Testes de calcular_rubrica.py. Rodar na raiz da biblioteca:

    py -B -m unittest discover -s skills/govbr-auditoria/tests -v
"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import calcular_rubrica  # noqa: E402

APTO = "apto_para_revisao_humana"


def parecer(**campos):
    """Parecer com nota máxima em todas as dimensões e nenhum bloqueio falho."""
    base = {"dimensoes": {nome: 1 for nome in calcular_rubrica.DIMENSOES},
            "nao_aplicaveis": {}, "bloqueios": [{"nome": "controle", "falhou": False}]}
    base.update(campos)
    return base


def erro_esperado(teste, entrada, trecho):
    with teste.assertRaises(ValueError) as contexto:
        calcular_rubrica.validar(entrada)
    teste.assertIn(trecho, str(contexto.exception))


class Rubrica(unittest.TestCase):
    def test_notas_maximas_dao_apto_para_revisao_humana(self):
        r = calcular_rubrica.avaliar(parecer())
        self.assertEqual((r["nota_bruta"], r["nota_normalizada"], r["peso_aplicavel"]), (100, 100, 100))
        self.assertEqual((r["decisao"], r["ok"], r["bloqueios_falhos"]), (APTO, True, []))

    def test_nao_aplicavel_redistribui_o_peso(self):
        p = parecer()
        del p["dimensoes"]["visualizacao"]
        p["nao_aplicaveis"] = {"visualizacao": "produto sem gráfico nem painel"}
        r = calcular_rubrica.avaliar(p)
        self.assertEqual((r["nota_bruta"], r["nota_normalizada"], r["peso_aplicavel"]), (90, 100, 90))
        self.assertEqual(r["nao_aplicaveis"], {"visualizacao": "produto sem gráfico nem painel"})

    def test_nao_aplicavel_sem_motivo_e_erro(self):
        p = parecer()
        del p["dimensoes"]["visualizacao"]
        p["nao_aplicaveis"] = {"visualizacao": "  "}
        erro_esperado(self, p, "sem motivo")

    def test_motivo_que_nao_e_texto_e_erro(self):
        p = parecer()
        del p["dimensoes"]["interpretacao"]
        p["nao_aplicaveis"] = {"interpretacao": True}
        erro_esperado(self, p, "sem motivo")

    def test_nota_fora_do_intervalo_e_erro(self):
        for nota in (1.5, -0.1, 2):
            p = parecer()
            p["dimensoes"]["interpretacao"] = nota
            erro_esperado(self, p, "fora do intervalo")

    def test_booleano_e_texto_nao_sao_notas(self):
        for nota in (True, "0.75", None):
            p = parecer()
            p["dimensoes"]["interpretacao"] = nota
            erro_esperado(self, p, "fora do formato")

    def test_valor_nao_finito_e_erro(self):
        p = parecer()
        p["dimensoes"]["interpretacao"] = float("nan")
        erro_esperado(self, p, "fora do intervalo")

    def test_dimensao_desconhecida_e_erro(self):
        p = parecer()
        p["dimensoes"]["exactidao"] = 1
        erro_esperado(self, p, "desconhecida")

    def test_dimensao_faltando_e_erro(self):
        p = parecer()
        del p["dimensoes"]["reprodutibilidade"]
        erro_esperado(self, p, "faltando: reprodutibilidade")

    def test_dimensoes_ausentes_e_erro(self):
        erro_esperado(self, {"nao_aplicaveis": {}, "bloqueios": []}, "dimensoes ausentes")

    def test_todas_as_dimensoes_nao_aplicaveis_e_erro(self):
        p = {"dimensoes": {}, "nao_aplicaveis": {nome: "motivo" for nome in calcular_rubrica.DIMENSOES},
             "bloqueios": []}
        erro_esperado(self, p, "nenhuma dimensao")

    def test_nota_e_nao_aplicavel_ao_mesmo_tempo_e_erro(self):
        p = parecer(nao_aplicaveis={"visualizacao": "produto sem gráfico"})
        erro_esperado(self, p, "ao mesmo tempo")

    def test_bloqueio_falho_bloqueia_mesmo_com_nota_maxima(self):
        p = parecer(bloqueios=[{"nome": "completude_e_consistencia", "falhou": True},
                               {"nome": "seguranca", "falhou": False}])
        r = calcular_rubrica.avaliar(p)
        self.assertEqual((r["decisao"], r["ok"], r["nota_normalizada"]), ("bloqueado", False, 100))
        self.assertEqual(r["bloqueios_falhos"], ["completude_e_consistencia"])

    def test_bloqueios_ausentes_ou_mal_formados_sao_erro(self):
        for bloqueios in (None, [{"nome": "x"}], [{"nome": "x", "falhou": "nao"}], [{"nome": "", "falhou": True}], "nenhum"):
            erro_esperado(self, parecer(bloqueios=bloqueios), "bloqueio")

    def test_campos_extras_do_parecer_sao_ignorados(self):
        r = calcular_rubrica.avaliar(parecer(achados=[{"id": "A-1"}], tipo_de_revisao="autorrevisao"))
        self.assertEqual(r["decisao"], APTO)

    def test_zero_na_exatidao_numerica_reprova(self):
        p = parecer()
        p["dimensoes"]["exatidao_numerica"] = 0
        r = calcular_rubrica.avaliar(p)
        self.assertEqual((r["nota_bruta"], r["nota_normalizada"], r["decisao"]), (75, 75, "reprovado"))


class FaixasDeDecisao(unittest.TestCase):
    def test_limites(self):
        casos = {Decimal("79.99"): "reprovado", Decimal("80"): "revisao_necessaria",
                 Decimal("89.99"): "revisao_necessaria", Decimal("90"): APTO}
        for nota, decisao in casos.items():
            with self.subTest(nota=nota):
                self.assertEqual(calcular_rubrica.decidir(nota, []), decisao)

    def test_bloqueio_vence_a_nota(self):
        self.assertEqual(calcular_rubrica.decidir(Decimal("100"), ["seguranca"]), "bloqueado")

    def test_decisao_usa_a_nota_arredondada(self):
        # Com visualizacao fora (peso 90) e nota 0,63982 em exatidao_numerica, a
        # nota normalizada exata é 89,995: vira 90,00 e a decisão é apto.
        p = parecer()
        del p["dimensoes"]["visualizacao"]
        p["nao_aplicaveis"] = {"visualizacao": "sem gráfico"}
        p["dimensoes"]["exatidao_numerica"] = 0.63982
        r = calcular_rubrica.avaliar(p)
        self.assertEqual((r["nota_bruta"], r["nota_normalizada"], r["decisao"]), (81, 90, APTO))


class LinhaDeComando(unittest.TestCase):
    def rodar(self, conteudo):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "parecer.json"
            caminho.write_text(conteudo if isinstance(conteudo, str) else json.dumps(conteudo), encoding="utf-8")
            saida = io.StringIO()
            argv = ["calcular_rubrica.py", str(caminho)]
            with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(saida):
                with self.assertRaises(SystemExit) as fim:
                    calcular_rubrica.principal()
            return fim.exception.code, json.loads(saida.getvalue())

    def test_apto_sai_com_zero(self):
        codigo, r = self.rodar(parecer())
        self.assertEqual((codigo, r["ok"], r["decisao"]), (0, True, APTO))

    def test_decisao_que_nao_e_apto_sai_com_um(self):
        codigo, r = self.rodar(parecer(bloqueios=[{"nome": "seguranca", "falhou": True}]))
        self.assertEqual((codigo, r["ok"], r["decisao"]), (1, False, "bloqueado"))

    def test_entrada_invalida_sai_com_um(self):
        for conteudo in ("{", json.dumps(parecer(dimensoes={"exatidao_numerica": 7}))):
            codigo, r = self.rodar(conteudo)
            self.assertEqual((codigo, r["ok"]), (1, False))
            self.assertIn("tipo_erro", r)

    def test_arquivo_ausente_sai_com_um(self):
        with tempfile.TemporaryDirectory() as tmp:
            saida = io.StringIO()
            with mock.patch.object(sys, "argv", ["calcular_rubrica.py", str(Path(tmp) / "nao_existe.json")]):
                with contextlib.redirect_stdout(saida):
                    with self.assertRaises(SystemExit) as fim:
                        calcular_rubrica.principal()
            self.assertEqual(fim.exception.code, 1)
            self.assertEqual(json.loads(saida.getvalue())["tipo_erro"], "FileNotFoundError")


if __name__ == "__main__":
    unittest.main()
