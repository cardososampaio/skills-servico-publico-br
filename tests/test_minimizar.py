"""Testes de nucleo/scripts/minimizar.py. Rodar na raiz da biblioteca:

    py -m unittest discover -s tests -v

Todos os identificadores são sintéticos: números montados para ter dígitos
verificadores válidos, sem relação com pessoas ou empresas.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

_AQUI = Path(__file__).resolve().parent
for _candidato in (_AQUI.parent / "nucleo" / "scripts", _AQUI):
    if (_candidato / "minimizar.py").is_file():
        sys.path.insert(0, str(_candidato))
        break

import minimizar  # noqa: E402

CPF = "111.444.777-35"
CPF_LIMPO = "11144477735"
CPF_INVALIDO = "111.444.777-36"
CNPJ = "11.222.333/0001-81"
CNPJ_ALFANUMERICO = "12.ABC.345/01DE-35"
NIS = "120.54582.37-0"


def rodar(argv, env=None):
    saida = io.StringIO()
    antigo = dict(os.environ)
    if env is not None:
        os.environ.clear()
        os.environ.update(env)
    try:
        with contextlib.redirect_stdout(saida):
            codigo = minimizar.principal(argv)
    finally:
        os.environ.clear()
        os.environ.update(antigo)
    return codigo, json.loads(saida.getvalue())


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def escrever(self, nome, texto, encoding="utf-8"):
        caminho = self.raiz / nome
        caminho.write_text(texto, encoding=encoding)
        return caminho


class DigitosVerificadores(unittest.TestCase):
    def test_cpf(self):
        self.assertTrue(minimizar.cpf_valido(CPF))
        self.assertTrue(minimizar.cpf_valido(CPF_LIMPO))
        self.assertFalse(minimizar.cpf_valido(CPF_INVALIDO))
        self.assertFalse(minimizar.cpf_valido("000.000.000-00"))

    def test_cnpj_numerico_e_alfanumerico(self):
        self.assertTrue(minimizar.cnpj_valido(CNPJ))
        self.assertTrue(minimizar.cnpj_valido(CNPJ_ALFANUMERICO))
        self.assertFalse(minimizar.cnpj_valido("11.222.333/0001-82"))

    def test_nis(self):
        self.assertTrue(minimizar.nis_valido(NIS))
        self.assertFalse(minimizar.nis_valido("120.54582.37-1"))


class Achados(unittest.TestCase):
    def tipos(self, texto, **opcoes):
        return [t for _, _, t in minimizar.achados(texto, **opcoes)]

    def test_cpf_dentro_de_cnpj_nao_conta_duas_vezes(self):
        self.assertEqual(self.tipos(f"Fornecedor {CNPJ}"), ["cnpj"])
        self.assertEqual(self.tipos("Fornecedor 11222333000181"), ["cnpj"])

    def test_cpf_em_razao_social_de_mei(self):
        self.assertEqual(self.tipos(f"MARIA EXEMPLO {CPF_LIMPO}"), ["cpf"])

    def test_cpf_invalido_nao_conta(self):
        self.assertEqual(self.tipos(f"protocolo {CPF_INVALIDO}"), [])

    def test_cpf_mascarado_do_portal(self):
        self.assertEqual(self.tipos("***.444.777-**"), ["cpf_parcial"])

    def test_email_e_telefone_formatado(self):
        self.assertEqual(self.tipos("fulano@exemplo.gov.br, (81) 99999-1234"), ["email", "telefone"])

    def test_numeros_sem_formatacao_nao_viram_telefone(self):
        self.assertEqual(self.tipos("valor 8199991234 e processo 23.2024.0001"), [])

    def test_nis_sem_mascara_so_quando_pedido(self):
        limpo = NIS.replace(".", "").replace("-", "")
        self.assertEqual(self.tipos(limpo), [])
        self.assertEqual(self.tipos(limpo, nis_sem_mascara=True), ["nis"])
        self.assertEqual(self.tipos(NIS), ["nis"])


class Detectar(Base):
    def test_tabela_conta_por_coluna_sem_imprimir_valores(self):
        arquivo = self.escrever("pagamentos.csv",
                                "nome_favorecido;cpf_favorecido;valor\n"
                                f"Maria Exemplo;{CPF};10,00\n"
                                f"João Exemplo;{CPF_INVALIDO};20,00\n")
        codigo, saida = rodar(["detectar", str(arquivo)])
        texto = json.dumps(saida, ensure_ascii=False)
        self.assertNotIn("444.777", texto)
        self.assertNotIn("Maria", texto)
        self.assertEqual(saida["analise"]["totais"], {"cpf": 1})
        self.assertEqual(saida["analise"]["colunas"], [{"coluna": "cpf_favorecido", "tipos": {"cpf": 1}}])
        self.assertIn("nome_favorecido", saida["analise"]["indiretas"])
        self.assertIn("identificador_direto_encontrado", saida["blocking_issues"])
        self.assertEqual(saida["verification_status"], "parcialmente_verificado")
        self.assertEqual(codigo, 1)

    def test_tabela_sem_achados_sai_zero_mas_declara_limites(self):
        arquivo = self.escrever("agregado.csv", "uf,total\nPE,10\nPB,4\n")
        codigo, saida = rodar(["detectar", str(arquivo)])
        self.assertEqual(codigo, 0)
        self.assertEqual(saida["blocking_issues"], [])
        self.assertEqual(saida["verification_status"], "parcialmente_verificado")
        self.assertTrue(saida["limites"])

    def test_coluna_de_cpf_sem_padrao_reconhecido(self):
        arquivo = self.escrever("x.csv", "cpf;valor\n[removido];1\n")
        _, saida = rodar(["detectar", str(arquivo), "--modo", "diagnostico"])
        self.assertIn("coluna_com_nome_de_identificador_sem_padrao_reconhecido", saida["blocking_issues"])

    def test_texto_latin1_lista_linhas(self):
        arquivo = self.escrever("oficio.txt", f"Ofício\nInteressado: José, CPF {CPF}\n", encoding="latin-1")
        _, saida = rodar(["detectar", str(arquivo), "--modo", "diagnostico"])
        self.assertEqual(saida["analise"]["codificacao"], "latin-1")
        self.assertEqual(saida["analise"]["linhas_com_achado"], {"cpf": [2]})

    def test_arquivo_ausente(self):
        codigo, saida = rodar(["detectar", str(self.raiz / "nao.csv")])
        self.assertEqual(codigo, 1)
        self.assertEqual(saida["execution_status"], "falhou")


class Suprimir(Base):
    def test_marcador_fixo_preserva_original_e_nao_deixa_residuo(self):
        conteudo = f"nome;cpf;email;cnpj\nMaria;{CPF};m@exemplo.gov.br;{CNPJ}\n"
        arquivo = self.escrever("base.csv", conteudo)
        copia = self.raiz / "base_min.csv"
        _, saida = rodar(["suprimir", str(arquivo), "--saida", str(copia),
                          "--remover-colunas", "nome", "--modo", "diagnostico"])
        self.assertEqual(arquivo.read_text(encoding="utf-8"), conteudo)
        texto = copia.read_text(encoding="utf-8")
        self.assertIn("[CPF]", texto)
        self.assertIn("[EMAIL]", texto)
        self.assertIn(CNPJ, texto)
        self.assertNotIn("Maria", texto)
        self.assertEqual(saida["transformacoes"], {"cpf": 1, "email": 1})
        self.assertEqual(saida["colunas_removidas"], ["nome"])
        self.assertEqual(saida["residuos"], {})
        self.assertNotIn("coluna_com_nome_de_identificador_sem_padrao_reconhecido", saida["blocking_issues"])

    def test_cnpj_so_quando_pedido(self):
        arquivo = self.escrever("f.csv", f"cnpj\n{CNPJ_ALFANUMERICO}\n")
        copia = self.raiz / "f_min.csv"
        _, saida = rodar(["suprimir", str(arquivo), "--saida", str(copia), "--tipos", "cnpj",
                          "--modo", "diagnostico"])
        self.assertIn("[CNPJ]", copia.read_text(encoding="utf-8"))
        self.assertEqual(saida["transformacoes"], {"cnpj": 1})

    def test_pseudonimizar_exige_chave(self):
        arquivo = self.escrever("p.csv", f"cpf\n{CPF}\n")
        codigo, saida = rodar(["suprimir", str(arquivo), "--saida", str(self.raiz / "p2.csv"),
                               "--pseudonimizar"], env={})
        self.assertEqual(codigo, 1)
        self.assertEqual(saida["blocking_issues"], ["chave_de_pseudonimizacao_ausente"])
        self.assertFalse((self.raiz / "p2.csv").exists())

    def test_pseudonimo_estavel_entre_formatos_e_sem_chave_na_saida(self):
        arquivo = self.escrever("p.csv", f"cpf;outro\n{CPF};{CPF_LIMPO}\n")
        copia = self.raiz / "p_min.csv"
        chave = "chave-de-teste-com-mais-de-16"
        _, saida = rodar(["suprimir", str(arquivo), "--saida", str(copia), "--pseudonimizar",
                          "--modo", "diagnostico"], env={minimizar.VARIAVEL_CHAVE: chave})
        linha = copia.read_text(encoding="utf-8").splitlines()[1].split(";")
        self.assertEqual(linha[0], linha[1])
        self.assertTrue(linha[0].startswith("CPF_"))
        self.assertNotIn(chave, json.dumps(saida))
        self.assertEqual(saida["metodo"], "pseudonimizacao_hmac_sha256")

    def test_saida_igual_ao_original_bloqueada(self):
        arquivo = self.escrever("a.txt", f"CPF {CPF}\n")
        codigo, saida = rodar(["suprimir", str(arquivo), "--saida", str(arquivo)])
        self.assertEqual(codigo, 1)
        self.assertIn("saida_igual_ao_original", saida["blocking_issues"])
        self.assertIn(CPF, arquivo.read_text(encoding="utf-8"))

    def test_tipo_desconhecido(self):
        arquivo = self.escrever("a.txt", "x\n")
        codigo, saida = rodar(["suprimir", str(arquivo), "--saida", str(self.raiz / "b.txt"),
                               "--tipos", "rg"])
        self.assertEqual(codigo, 1)
        self.assertEqual(saida["tipos_desconhecidos"], ["rg"])


class Celulas(Base):
    def test_marca_pequenas_e_exige_limite_explicito(self):
        arquivo = self.escrever("t.csv", "municipio;casos\nA;0\nB;3\nC;12\nD;2,0\n")
        copia = self.raiz / "t_sup.csv"
        codigo, saida = rodar(["celulas", str(arquivo), "--coluna-contagem", "casos",
                               "--limite", "5", "--saida", str(copia)])
        self.assertEqual(codigo, 1)
        self.assertEqual(saida["linhas_com_celula_pequena"], [3, 5])
        self.assertIn("supressao_complementar_nao_verificada", saida["blocking_issues"])
        self.assertIn("B;<5", copia.read_text(encoding="utf-8"))
        with self.assertRaises(SystemExit):
            with contextlib.redirect_stderr(io.StringIO()):
                minimizar.principal(["celulas", str(arquivo), "--coluna-contagem", "casos"])

    def test_coluna_ausente(self):
        arquivo = self.escrever("t.csv", "a;b\n1;2\n")
        codigo, saida = rodar(["celulas", str(arquivo), "--coluna-contagem", "casos", "--limite", "5"])
        self.assertEqual(codigo, 1)
        self.assertIn("coluna_de_contagem_ausente", saida["blocking_issues"])


if __name__ == "__main__":
    unittest.main()
