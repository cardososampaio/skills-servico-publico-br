"""Testes de scripts/avaliar_roteamento.py. Rodar na raiz da biblioteca:

    py -m unittest discover -s tests -v
"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import avaliar_roteamento as ar  # noqa: E402


def skill(raiz, nome, descricao, bloco=False):
    pasta = raiz / "skills" / nome
    pasta.mkdir(parents=True)
    if bloco:
        cabecalho = f"name: {nome}\ndescription: >\n  {descricao}\n"
    else:
        cabecalho = f'name: {nome}\ndescription: "{descricao}"\n'
    (pasta / "SKILL.md").write_text(f"---\n{cabecalho}---\n\n# Título\n", encoding="utf-8")


def avaliacoes(raiz, catalogo, casos):
    pasta = raiz / "avaliacoes"
    pasta.mkdir()
    (pasta / "catalogo.json").write_text(json.dumps(catalogo), encoding="utf-8")
    (pasta / "roteamento-casos.json").write_text(json.dumps(casos), encoding="utf-8")


class Biblioteca(unittest.TestCase):
    """Os arquivos reais de avaliacoes/ precisam passar na conferência estática."""

    def test_catalogo_e_casos_reais_sem_bloqueio(self):
        saida = ar.conferir_estatico(RAIZ)
        self.assertEqual(saida["blocking_issues"], [])
        self.assertGreaterEqual(saida["casos"], 40)

    def test_perfis_reais_respeitam_limite_do_copilot(self):
        catalogo, _ = ar.carregar(RAIZ)
        limite = catalogo["limite_skills_por_agente_copilot"]
        for membros in catalogo["perfis_agente"].values():
            self.assertLessEqual(len(membros), limite)


class Ficticia(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name)
        skill(self.raiz, "govbr-a", "Analisa dados públicos e planilhas. Não usar para auditoria (use govbr-b).")
        skill(self.raiz, "govbr-b", "Audita planilhas e dados públicos. Não usar para coleta (use govbr-a).", bloco=True)
        self.catalogo = {"limite_skills_por_agente_copilot": 2,
                         "planejadas": [{"nome": "govbr-c", "fase": 1}],
                         "perfis_agente": {"p": ["govbr-a", "govbr-b"]}}
        self.casos = [
            {"id": "a1", "pedido": "x", "esperado": "govbr-a", "vizinhas": ["govbr-b"]},
            {"id": "a2", "pedido": "x", "esperado": "govbr-a", "vizinhas": []},
            {"id": "b1", "pedido": "x", "esperado": "govbr-b", "vizinhas": ["govbr-a"]},
            {"id": "b2", "pedido": "x", "esperado": "govbr-b", "vizinhas": []},
            {"id": "c1", "pedido": "x", "esperado": "govbr-c", "enquanto_ausente": "govbr-a", "vizinhas": []},
            {"id": "c2", "pedido": "x", "esperado": "govbr-c", "vizinhas": []},
            {"id": "n1", "pedido": "x", "esperado": "nenhuma", "vizinhas": []},
            {"id": "n2", "pedido": "x", "esperado": "nenhuma", "vizinhas": []},
            {"id": "n3", "pedido": "x", "esperado": "nenhuma", "vizinhas": []},
        ]

    def tearDown(self):
        self.tmp.cleanup()

    def estatico(self):
        avaliacoes(self.raiz, self.catalogo, self.casos)
        return ar.conferir_estatico(self.raiz)

    def test_le_descricao_em_bloco(self):
        self.assertIn("Audita", ar.skills_instaladas(self.raiz)["govbr-b"])

    def test_biblioteca_coerente_passa(self):
        saida = self.estatico()
        self.assertEqual(saida["blocking_issues"], [])
        self.assertEqual(saida["casos_avaliaveis_hoje"], 8)
        self.assertTrue(all(p["tem_caso"] for p in saida["pares_vizinhos"]))

    def test_gatilho_para_skill_inexistente(self):
        skill(self.raiz, "govbr-d", "Faz algo. Não usar para outra coisa (use govbr-z).")
        saida = self.estatico()
        self.assertIn("gatilho_negativo_para_skill_inexistente:govbr-d->govbr-z", saida["blocking_issues"])

    def test_perfil_acima_do_limite_e_caso_desconhecido(self):
        self.catalogo["perfis_agente"]["p"].append("govbr-c")
        self.casos.append({"id": "x1", "pedido": "x", "esperado": "govbr-x", "vizinhas": []})
        saida = self.estatico()
        self.assertIn("perfil_acima_do_limite:p:3>2", saida["blocking_issues"])
        self.assertIn("caso_com_skill_desconhecida:x1->govbr-x", saida["blocking_issues"])

    def test_par_vizinho_sem_caso_vira_aviso(self):
        self.casos = [c for c in self.casos if not c.get("vizinhas")]
        saida = self.estatico()
        self.assertIn("par_vizinho_sem_caso:govbr-a|govbr-b", saida["avisos"])

    def test_alvo_usa_reserva_enquanto_skill_nao_existe(self):
        instaladas = ar.skills_instaladas(self.raiz)
        self.assertEqual(ar.alvo(self.casos[4], instaladas), "govbr-a")
        self.assertIsNone(ar.alvo(self.casos[5], instaladas))

    def test_pontuar(self):
        avaliacoes(self.raiz, self.catalogo, self.casos)
        base = {"plataforma": "teste", "modelo": "m", "metodo": "prompt"}
        respostas = [dict(base, id="a1", resposta="govbr-a"), dict(base, id="a2", resposta="govbr-b"),
                     dict(base, id="b1", resposta="govbr-b"), dict(base, id="n1", resposta="govbr-a"),
                     dict(base, id="c1", resposta="govbr-a"), dict(base, id="zz", resposta="govbr-a")]
        saida = ar.pontuar(self.raiz, respostas)
        grupo = saida["grupos"][0]
        self.assertEqual((grupo["avaliados"], grupo["acertos"]), (5, 3))
        self.assertEqual(grupo["confusoes"], {"govbr-a->govbr-b": 1, "nenhuma->govbr-a": 1})
        self.assertEqual(grupo["acionamento_indevido"], 1)
        self.assertEqual(grupo["faltantes"], ["b2", "n2", "n3"])
        self.assertEqual(saida["coverage_status"], "parcial")
        self.assertEqual(saida["ids_desconhecidos"], ["zz"])
        self.assertEqual(saida["casos_nao_avaliaveis"], ["c2"])

    def test_prompt_lista_so_avaliaveis(self):
        avaliacoes(self.raiz, self.catalogo, self.casos)
        texto, usados = ar.montar_prompt(self.raiz)
        self.assertEqual(usados, 8)
        self.assertIn("`govbr-a`", texto)
        self.assertNotIn("`c2`", texto)

    def test_cli_estrito_falha_com_bloqueio(self):
        self.casos.append({"id": "a1", "pedido": "x", "esperado": "govbr-a"})
        avaliacoes(self.raiz, self.catalogo, self.casos)
        with contextlib.redirect_stdout(io.StringIO()) as saida:
            codigo = ar.principal(["--raiz", str(self.raiz), "estatico"])
        self.assertEqual(codigo, 1)
        self.assertIn("caso_repetido:a1", json.loads(saida.getvalue())["blocking_issues"])


if __name__ == "__main__":
    unittest.main()
