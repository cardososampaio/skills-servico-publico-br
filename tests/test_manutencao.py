"""Testes do validador, do sincronizador do núcleo e do empacotador do Copilot."""
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import empacotar_copilot  # noqa: E402
import sincronizar_nucleo  # noqa: E402
import validar_biblioteca as vb  # noqa: E402

SKILL = """---
name: govbr-teste
description: "Faz o levantamento quando há pedido de dados. Não usar para parecer (use govbr-outro)."
license: MIT
compatibility: "Python 3.10+"
metadata:
  versao: "1.0"
---

# Teste

## Quando usar

Use em pedidos de dados.

## Quando não usar

Use govbr-outro para pareceres.

## Antes de começar

Classifique os dados.

## Fluxo de trabalho

1. Leia a fonte.

## Regras

- Nunca invente número.

## Entrega e revisão humana

Entregue como minuta.

## Exemplos e casos de borda

- Denominador zero devolve ausência.

## Referências

- [Governança](references/governanca-e-dados.md)
"""

CASOS = [{"id": f"c{i}", "titulo": f"Caso {i}", "cenario": "Cenário", "comportamentos_esperados": ["Comportamento"]}
         for i in (1, 2, 3)]


class Biblioteca:
    """Biblioteca mínima em pasta temporária: núcleo com um arquivo e uma skill válida."""

    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name)
        nucleo = self.raiz / "nucleo"
        (nucleo / "scripts").mkdir(parents=True)
        (nucleo / "governanca-e-dados.md").write_text("# Governança\n", encoding="utf-8")
        (nucleo / "scripts" / "exemplo.py").write_text("import json\n", encoding="utf-8")
        (nucleo / "distribuicao.json").write_text(json.dumps({
            "governanca-e-dados.md": ["*"], "scripts/exemplo.py": ["govbr-teste"]}), encoding="utf-8")
        self.skill = self.criar_skill("govbr-teste")

    def criar_skill(self, nome, texto=SKILL):
        pasta = self.raiz / "skills" / nome
        (pasta / "references").mkdir(parents=True)
        (pasta / "SKILL.md").write_text(texto, encoding="utf-8")
        (pasta / "references" / "governanca-e-dados.md").write_text("# Governança\n", encoding="utf-8")
        (pasta / "evals").mkdir()
        (pasta / "evals" / "casos.json").write_text(json.dumps(CASOS), encoding="utf-8")
        return pasta

    def erros(self, nome="govbr-teste"):
        return next(r for r in vb.validar_biblioteca(self.raiz, nome))["erros"]

    def fechar(self):
        self.tmp.cleanup()


class ValidarBiblioteca(unittest.TestCase):
    def setUp(self):
        self.b = Biblioteca()
        # A skill de teste precisa trazer a cópia do núcleo prevista na
        # distribuição: o validador reprova a cópia ausente (distribuição
        # incompleta), não só a divergente. O sincronizador tem os próprios
        # testes para o caso da cópia ausente, por isso a cópia entra aqui,
        # e não no construtor compartilhado.
        scripts = self.b.skill / "scripts"
        scripts.mkdir(exist_ok=True)
        (scripts / "exemplo.py").write_text("import json\n", encoding="utf-8")

    def tearDown(self):
        self.b.fechar()

    def test_skill_valida_passa(self):
        self.assertEqual(self.b.erros(), [])

    def test_nome_diferente_da_pasta(self):
        self.b.skill.joinpath("SKILL.md").write_text(SKILL.replace("govbr-teste", "govbr-outro"), encoding="utf-8")
        self.assertTrue(any("difere do nome da pasta" in e for e in self.b.erros()))

    def test_sem_gatilho_negativo(self):
        self.b.skill.joinpath("SKILL.md").write_text(SKILL.replace(" Não usar para parecer (use govbr-outro).", ""), encoding="utf-8")
        self.assertTrue(any("gatilho negativo" in e for e in self.b.erros()))

    def test_campo_fora_do_padrao(self):
        self.b.skill.joinpath("SKILL.md").write_text(SKILL.replace("license: MIT", "license: MIT\nallowed-tools: Bash"), encoding="utf-8")
        self.assertTrue(any("campos fora do padrão" in e for e in self.b.erros()))

    def test_secao_a_menos(self):
        self.b.skill.joinpath("SKILL.md").write_text(SKILL.replace("## Regras\n\n- Nunca invente número.\n\n", ""), encoding="utf-8")
        self.assertTrue(any(e.startswith("seções:") for e in self.b.erros()))

    def test_secao_vazia(self):
        self.b.skill.joinpath("SKILL.md").write_text(SKILL.replace("- Nunca invente número.", ""), encoding="utf-8")
        self.assertTrue(any("seção vazia: Regras" in e for e in self.b.erros()))

    def test_acima_do_limite_de_caracteres(self):
        self.b.skill.joinpath("SKILL.md").write_text(SKILL + "x" * 20_000, encoding="utf-8")
        self.assertTrue(any("caracteres" in e for e in self.b.erros()))

    def test_subpasta_em_references(self):
        (self.b.skill / "references" / "sub").mkdir()
        self.assertTrue(any("references/ deve ser plano" in e for e in self.b.erros()))

    def test_link_sem_destino(self):
        self.b.skill.joinpath("SKILL.md").write_text(SKILL.replace("references/governanca-e-dados.md", "references/inexistente.md"), encoding="utf-8")
        self.assertTrue(any("link sem destino" in e for e in self.b.erros()))

    def test_cache_de_python(self):
        (self.b.skill / "references" / "__pycache__").mkdir()
        self.assertTrue(any("arquivo de cache" in e for e in self.b.erros()))

    def test_import_fora_do_perfil(self):
        scripts = self.b.skill / "scripts"
        scripts.mkdir(exist_ok=True)
        (scripts / "a.py").write_text('"""Perfil Núcleo."""\nimport requests\n', encoding="utf-8")
        (scripts / "b.py").write_text('"""Perfil Estendido."""\nimport requests\nimport pandas\n', encoding="utf-8")
        self.assertEqual(self.b.erros(), ["import fora do perfil em a.py: requests"])

    def test_poucos_casos_de_avaliacao(self):
        (self.b.skill / "evals" / "casos.json").write_text(json.dumps(CASOS[:2]), encoding="utf-8")
        self.assertTrue(any("pelo menos 3 casos" in e for e in self.b.erros()))

    def test_copia_do_nucleo_divergente(self):
        (self.b.skill / "references" / "governanca-e-dados.md").write_text("# Editado à mão\n", encoding="utf-8")
        self.assertTrue(any("cópia do núcleo divergente" in e for e in self.b.erros()))

    def test_padrao_de_segredo(self):
        (self.b.skill / "references" / "notas.md").write_text('api_key = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"\n', encoding="utf-8")
        self.assertTrue(any("possível segredo" in e for e in self.b.erros()))

    def test_descricao_repetida_entre_skills(self):
        self.b.criar_skill("govbr-teste2")
        self.assertTrue(any("description repetida" in e for r in vb.validar_biblioteca(self.b.raiz) for e in r["erros"]))

    def test_description_em_bloco_multilinha(self):
        texto = SKILL.replace('description: "Faz o levantamento quando há pedido de dados. Não usar para parecer (use govbr-outro)."',
                              "description: >-\n  Faz o levantamento quando há pedido de dados.\n  Não usar para parecer (use govbr-outro).")
        self.b.skill.joinpath("SKILL.md").write_text(texto, encoding="utf-8")
        self.assertEqual(self.b.erros(), [])

    def test_aviso_quando_avaliacao_nao_registrada(self):
        resultado = next(r for r in vb.validar_biblioteca(self.b.raiz))
        self.assertTrue(any("registro.json ausente" in a for a in resultado["avisos"]))


class BlocosDeCodigo(unittest.TestCase):
    def test_link_em_exemplo_de_codigo_nao_e_conferido(self):
        texto = "a\n~~~\n```grafico\n{}\n```\n![x](mapa.png)\n~~~\n[b](falta.md)\n"
        restante = vb.sem_blocos_de_codigo(texto)
        self.assertNotIn("mapa.png", restante)
        self.assertIn("falta.md", restante)


class SincronizarNucleo(unittest.TestCase):
    def setUp(self):
        self.b = Biblioteca()

    def tearDown(self):
        self.b.fechar()

    def test_copia_o_que_falta(self):
        r = sincronizar_nucleo.sincronizar(self.b.raiz)
        self.assertIn("govbr-teste/scripts/exemplo.py", r["copiados"])
        self.assertEqual((self.b.skill / "scripts" / "exemplo.py").read_text(encoding="utf-8"), "import json\n")

    def test_verificar_apos_copia_passa(self):
        sincronizar_nucleo.sincronizar(self.b.raiz)
        r = sincronizar_nucleo.sincronizar(self.b.raiz, verificar=True)
        self.assertTrue(r["ok"])
        self.assertFalse(r["copiados"])

    def test_verificar_detecta_divergencia(self):
        sincronizar_nucleo.sincronizar(self.b.raiz)
        (self.b.skill / "scripts" / "exemplo.py").write_text("import os\n", encoding="utf-8")
        r = sincronizar_nucleo.sincronizar(self.b.raiz, verificar=True)
        self.assertFalse(r["ok"])
        self.assertEqual(r["divergentes"], ["govbr-teste/scripts/exemplo.py"])
        self.assertEqual((self.b.skill / "scripts" / "exemplo.py").read_text(encoding="utf-8"), "import os\n")

    def test_asterisco_alcanca_todas_as_skills(self):
        # O arquivo distribuído com asterisco vai para todas; o restrito, só para a listada.
        self.b.criar_skill("govbr-teste2")
        sincronizar_nucleo.sincronizar(self.b.raiz)
        self.assertTrue((self.b.raiz / "skills" / "govbr-teste2" / "references" / "governanca-e-dados.md").is_file())
        self.assertFalse((self.b.raiz / "skills" / "govbr-teste2" / "scripts" / "exemplo.py").exists())

    def test_skill_inexistente_na_distribuicao(self):
        (self.b.raiz / "nucleo" / "distribuicao.json").write_text(
            json.dumps({"governanca-e-dados.md": ["govbr-fantasma"]}), encoding="utf-8")
        with self.assertRaises(ValueError):
            sincronizar_nucleo.sincronizar(self.b.raiz)


class EmpacotarCopilot(unittest.TestCase):
    def setUp(self):
        self.b = Biblioteca()
        scripts = self.b.skill / "scripts"
        scripts.mkdir()
        (scripts / "a.py").write_text("import json\n", encoding="utf-8")
        (scripts / "__pycache__").mkdir()
        (scripts / "__pycache__" / "a.cpython-314.pyc").write_bytes(b"x")
        (self.b.skill / "tests").mkdir()
        (self.b.skill / "tests" / "test_a.py").write_text("import unittest\n", encoding="utf-8")

    def tearDown(self):
        self.b.fechar()

    def test_zip_com_skill_md_na_raiz(self):
        r = empacotar_copilot.empacotar(self.b.skill, self.b.raiz / "dist")
        self.assertTrue(r["ok"], r["erros"])
        with zipfile.ZipFile(r["zip"]) as z:
            nomes = z.namelist()
        self.assertEqual(nomes[0], "SKILL.md")
        self.assertIn("references/governanca-e-dados.md", nomes)
        self.assertIn("scripts/a.py", nomes)
        self.assertFalse(any("tests/" in n or "evals/" in n or "__pycache__" in n for n in nomes))

    def test_tipo_de_arquivo_nao_aceito(self):
        (self.b.skill / "scripts" / "ambiente.toml").write_text("[projeto]\n", encoding="utf-8")
        r = empacotar_copilot.empacotar(self.b.skill, self.b.raiz / "dist")
        self.assertFalse(r["ok"])
        self.assertTrue(any("tipo de arquivo não aceito" in e for e in r["erros"]))

    def test_profundidade_acima_do_limite(self):
        fundo = self.b.skill / "scripts" / "a" / "b"
        fundo.mkdir(parents=True)
        (fundo / "c.py").write_text("import json\n", encoding="utf-8")
        r = empacotar_copilot.empacotar(self.b.skill, self.b.raiz / "dist")
        self.assertTrue(any("profundidade" in e for e in r["erros"]))


if __name__ == "__main__":
    unittest.main()
