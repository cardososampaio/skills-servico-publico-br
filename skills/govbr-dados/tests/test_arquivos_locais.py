"""Testes da leitura de arquivos locais: perfil_arquivo.py, replicas.py e a
entrada por arquivo de ponderacao.py. Todos os dados são sintéticos.

    py -B -m unittest discover -s skills/govbr-dados/tests -v

Os valores de réplica foram calculados à mão pela fórmula da variância.
"""
import contextlib
import io
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import perfil_arquivo  # noqa: E402
import ponderacao  # noqa: E402
import replicas  # noqa: E402
import tabela  # noqa: E402

# Peso final 1 para todos. Réplica 1 dobra a linha 1; réplica 2 dobra a linha 3.
MICRODADOS = ("AREA,A4,PESO,REP1,REP2\n"
              "1,1,1,2,1\n"
              "1,0,1,1,1\n"
              "2,1,1,1,2\n"
              "2,97,1,1,1\n")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pasta = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def grava(self, nome, texto, codificacao="utf-8"):
        caminho = self.pasta / nome
        caminho.write_text(texto, encoding=codificacao)
        return caminho


class Replicas(Base):
    def pedir(self, **campos):
        self.grava("m.csv", MICRODADOS)
        entrada = {"arquivo": "m.csv", "peso": "PESO", "replicas": "REP", "quantidade": 2, "escala": "1",
                   "centro": "estimativa", "variavel": "A4", "valores_caso": ["1"], "minimo_por_grupo": 1}
        entrada.update(campos)
        return replicas.avaliar(entrada, self.pasta)

    def test_proporcao_e_erro_pela_formula(self):
        r = self.pedir()
        self.assertTrue(r["ok"], r["problemas"])
        total = r["resultados"][0]
        # Estimativa 2/4; réplicas 3/5 e 3/5; erro = raiz(2 * 0,1^2).
        self.assertEqual((total["n"], total["estimativa"]), (4, 0.5))
        self.assertAlmostEqual(total["erro_padrao"], math.sqrt(0.02), places=7)
        self.assertAlmostEqual(total["margem"], 1.96 * math.sqrt(0.02), places=6)

    def test_centro_na_media_muda_o_erro(self):
        # Réplicas iguais entre si: em torno da própria média, o erro é zero.
        self.assertEqual(self.pedir(centro="media")["resultados"][0]["erro_padrao"], 0.0)

    def test_escala_e_centro_sao_obrigatorios(self):
        for campo in ("escala", "centro", "quantidade"):
            r = self.pedir(**{campo: None})
            self.assertFalse(r["ok"])
            self.assertIn(campo, r["problemas"][0])

    def test_numero_de_replicas_tem_de_conferir(self):
        self.assertIn("esperadas 3", self.pedir(quantidade=3)["problemas"][0])

    def test_grupos_e_exclusao_da_base(self):
        r = self.pedir(grupos=["AREA"], excluir_da_base=["97"])
        por_grupo = {tuple(x["grupo"].values()): (x["n"], x["estimativa"]) for x in r["resultados"]}
        self.assertEqual(por_grupo, {(): (3, 0.66666667), ("1",): (2, 0.5), ("2",): (1, 1.0)})
        self.assertEqual(r["fora_da_base"], 1)

    def test_conferencia_com_publicado(self):
        certo = self.pedir(conferir=[{"estimativa": "0.5", "erro_padrao": "0.1414", "tolerancia": "0.0001"}])
        self.assertTrue(certo["reproduziu_publicado"])
        errado = self.pedir(conferir=[{"erro_padrao": "0.2", "tolerancia": "0.001"}])
        self.assertFalse(errado["ok"])
        self.assertFalse(errado["reproduziu_publicado"])
        self.assertTrue(any("não publique" in a for a in errado["avisos"]))

    def test_sem_conferencia_avisa_que_nao_foi_validado(self):
        r = self.pedir()
        self.assertIsNone(r["reproduziu_publicado"])
        self.assertTrue(any("Nenhum valor publicado" in a for a in r["avisos"]))

    def test_grupo_pequeno_e_suprimido_sem_nomear(self):
        r = self.pedir(grupos=["AREA"], minimo_por_grupo=3)
        self.assertEqual([x["grupo"] for x in r["resultados"]], [{}])
        self.assertTrue(any("suprimidos" in a for a in r["avisos"]))

    def test_recusa_agrupar_por_identificador(self):
        self.assertIn("identificador", self.pedir(grupos=["CPF"])["problemas"][0])


class Perfil(Base):
    def arquivo(self):
        linhas = ["nome,cpf,canal,satisfeito,comentario,responsavel_nome"]
        for i in range(30):
            linhas.append(f"Pessoa {i},529.982.247-25,online,{'Sim' if i % 3 else 'Não'},"
                          f"texto longo e particular de alguem numero {i} com mais detalhes,Servidora X")
        linhas.append("Pessoa 99,529.982.247-25,telefone,Sim,curto,Servidora X")
        return self.grava("r.csv", "\n".join(linhas) + "\n")

    def test_nao_exibe_valores_de_colunas_com_sinal(self):
        r = perfil_arquivo.perfil(self.arquivo())
        saida = json.dumps(r, ensure_ascii=False)
        for segredo in ("Pessoa", "529.982", "particular", "Servidora"):
            self.assertNotIn(segredo, saida)
        self.assertTrue(r["possivel_dado_pessoal"])
        self.assertEqual(r["linhas"], 31)

    def test_lista_categorias_seguras_e_omite_as_raras(self):
        colunas = {c["coluna"]: c for c in perfil_arquivo.perfil(self.arquivo())["colunas"]}
        self.assertEqual(colunas["canal"]["categorias"], {"online": 30})
        self.assertEqual(colunas["canal"]["categorias_com_menos_de_5"], 1)
        self.assertNotIn("categorias", colunas["cpf"])
        self.assertIn("valores_parecem_cpf", colunas["cpf"]["sinais"])

    def test_formato_nao_tabular_informa_so_tamanho(self):
        r = perfil_arquivo.perfil(self.grava("x.pdf", "abc"))
        self.assertEqual((r["tabular"], r["bytes"]), (False, 3))

    def test_cpf_com_digito_errado_nao_conta(self):
        self.assertTrue(perfil_arquivo.cpf_valido("529.982.247-25"))
        self.assertFalse(perfil_arquivo.cpf_valido("529.982.247-26"))
        self.assertFalse(perfil_arquivo.cpf_valido("111.111.111-11"))


class Leitura(Base):
    def test_separador_e_codificacao(self):
        with tabela.ler(self.grava("a.csv", "região;valor\nNorte;1\n", "latin-1"), codificacao="latin-1") as (c, linhas):
            self.assertEqual((c, list(linhas)), (["região", "valor"], [["Norte", "1"]]))

    def test_xlsx(self):
        try:
            import openpyxl
        except ImportError:
            self.skipTest("openpyxl ausente")
        livro = openpyxl.Workbook()
        livro.active.append(["canal", "n"])
        livro.active.append(["online", 3.0])
        livro.save(self.pasta / "a.xlsx")
        with tabela.ler(self.pasta / "a.xlsx") as (colunas, linhas):
            self.assertEqual((colunas, list(linhas)), (["canal", "n"], [["online", "3"]]))

    def test_formato_desconhecido(self):
        with self.assertRaises(ValueError):
            with tabela.ler(self.grava("a.sav", "x")):
                pass

    def test_categoria_normaliza_codigo(self):
        self.assertEqual([tabela.categoria(v) for v in (" 1 ", "1.0", "01", "1.5")], ["1", "1", "01", "1.5"])


class PonderacaoPorArquivo(Base):
    def entrada(self, **campos):
        linhas = ["cpf,canal,satisfeito"]
        linhas += [f"{i},online,{'Sim' if i < 240 else 'Nao'}" for i in range(300)]
        linhas += [f"{i},balcao,{'Sim' if i < 40 else 'Nao'}" for i in range(100)]
        linhas.append("x,balcao,")
        self.grava("r.csv", "\n".join(linhas) + "\n")
        entrada = {"metodo": "pos_estratificacao", "variaveis": ["canal"],
                   "arquivo": {"caminho": "r.csv", "desfecho": "satisfeito", "valores_caso": ["Sim"]},
                   "populacao": [{"canal": "online", "total": 2000}, {"canal": "balcao", "total": 3000}]}
        entrada.update(campos)
        return entrada

    def test_agrega_o_arquivo_e_conta_exclusoes(self):
        r = ponderacao.avaliar(self.entrada(), self.pasta)
        self.assertTrue(r["ok"], r["problemas"])
        self.assertEqual((r["bruto"]["proporcao"], r["ajustado"]["proporcao"]), (0.7, 0.56))
        self.assertEqual(r["origem"], {"linhas_lidas": 401, "linhas_excluidas_por_vazio": 1})
        self.assertTrue(any("ficaram fora" in a for a in r["avisos"]))

    def test_linha_de_comando_resolve_caminho_pela_pasta_da_entrada(self):
        caminho = self.grava("entrada.json", json.dumps(self.entrada()))
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            self.assertEqual(ponderacao.principal([str(caminho)]), 0, saida.getvalue())

    def test_recusa_ajustar_por_identificador_e_duas_entradas(self):
        r = ponderacao.avaliar(self.entrada(variaveis=["cpf"]), self.pasta)
        self.assertIn("identificador", r["problemas"][0])
        r = ponderacao.avaliar(self.entrada(celulas=[]), self.pasta)
        self.assertIn("não os dois", r["problemas"][0])


if __name__ == "__main__":
    unittest.main()
