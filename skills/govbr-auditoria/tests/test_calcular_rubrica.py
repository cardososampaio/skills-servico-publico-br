"""Testes de calcular_rubrica.py. Rodar na raiz da biblioteca:

    py -B -m unittest discover -s skills/govbr-auditoria/tests -v

Os testes de Rubrica e FaixasDeDecisao cobrem o formato antigo (dimensoes em
números e bloqueios), que continua legível. Os testes de NotasDiscretas,
TetoNaoAplicavel, ControlesObrigatorios e FormatoNovo cobrem os defeitos
corrigidos e o formato novo (perfis, controles por perfil e
controles_essenciais).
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
    """Parecer no formato antigo: nota máxima em todas as dimensões e nenhum
    bloqueio falho."""
    base = {"dimensoes": {nome: 1 for nome in calcular_rubrica.DIMENSOES},
            "nao_aplicaveis": {}, "bloqueios": [{"nome": "controle", "falhou": False}]}
    base.update(campos)
    return base


def parecer_novo(**campos):
    """Parecer no formato novo: perfis analise_quantitativa e relatorio, nota
    máxima com evidência em cada dimensão e todos os controles obrigatórios
    aprovados com evidência e atestados."""
    perfis = ["analise_quantitativa", "relatorio"]
    obrigatorios = calcular_rubrica.controles_obrigatorios(perfis)
    base = {
        "perfis": perfis,
        "dimensoes": {nome: {"nota": 1, "evidencia": f"evidência de {nome}"}
                      for nome in calcular_rubrica.DIMENSOES},
        "nao_aplicaveis": {},
        "controles": [{"nome": nome, "estado": "aprovado",
                       "evidencia": f"execução de {nome}"} for nome in obrigatorios],
        "controles_essenciais": [{"nome": nome, "verificado": True}
                                 for nome in obrigatorios],
    }
    base.update(campos)
    return base


def erro_esperado(teste, entrada, trecho):
    with teste.assertRaises(ValueError) as contexto:
        calcular_rubrica.validar(entrada)
    teste.assertIn(trecho, str(contexto.exception))


class Rubrica(unittest.TestCase):
    def test_notas_maximas_dao_apto_para_revisao_humana(self):
        r = calcular_rubrica.avaliar(parecer_novo())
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
        r = calcular_rubrica.avaliar(parecer_novo(achados=[{"id": "A-1"}], tipo_de_revisao="autorrevisao"))
        self.assertEqual(r["decisao"], APTO)

    def test_zero_na_exatidao_numerica_reprova(self):
        p = parecer()
        p["dimensoes"]["exatidao_numerica"] = 0
        r = calcular_rubrica.avaliar(p)
        self.assertEqual((r["nota_bruta"], r["nota_normalizada"], r["decisao"]), (75, 75, "reprovado"))


class NotasDiscretas(unittest.TestCase):
    """A rubrica só admite 0, 0,25, 0,5, 0,75 ou 1. Antes, qualquer valor
    entre 0 e 1 era aceito: nota 0,93 passava sem fundamento na rubrica."""

    def test_nota_093_e_erro(self):
        for nota in (0.93, 0.3, 0.9, 0.1, 0.99):
            with self.subTest(nota=nota):
                p = parecer()
                p["dimensoes"]["interpretacao"] = nota
                erro_esperado(self, p, "fora do conjunto permitido")

    def test_notas_permitidas_sao_aceitas(self):
        for nota in (0, 0.25, 0.5, 0.75, 1):
            with self.subTest(nota=nota):
                p = parecer()
                p["dimensoes"]["interpretacao"] = nota
                r = calcular_rubrica.avaliar(p)
                self.assertEqual(r["formato"], "legado")

    def test_nota_093_e_erro_no_formato_novo(self):
        p = parecer_novo()
        p["dimensoes"]["interpretacao"] = {"nota": 0.93, "evidencia": "evidência"}
        erro_esperado(self, p, "fora do conjunto permitido")


class TetoNaoAplicavel(unittest.TestCase):
    """Antes, o peso das dimensões não aplicáveis era redistribuído sem
    limite: 2 dimensões com nota 1 e 6 como não aplicáveis davam 100 e
    "apto". Agora o parecer é rejeitado."""

    def test_seis_dimensoes_nao_aplicaveis_rejeitam(self):
        # O exemplo do defeito: só exatidao_numerica e fontes_proveniencia
        # com nota 1, as outras 6 como não aplicáveis.
        p = parecer(dimensoes={"exatidao_numerica": 1, "fontes_proveniencia": 1},
                    nao_aplicaveis={nome: "motivo" for nome in calcular_rubrica.DIMENSOES
                                    if nome not in ("exatidao_numerica", "fontes_proveniencia")})
        r = calcular_rubrica.avaliar(p)
        self.assertEqual((r["nota_normalizada"], r["decisao"], r["ok"]), (100, "rejeitado", False))
        self.assertEqual(r["motivo"], "nao_aplicaveis_em_excesso")

    def test_teto_de_20_pontos(self):
        # visualizacao (10) + reprodutibilidade (5) + seguranca (5) = 20: no teto.
        p = parecer_novo()
        for nome in ("visualizacao", "reprodutibilidade", "seguranca_conformidade"):
            del p["dimensoes"][nome]
        p["nao_aplicaveis"] = {"visualizacao": "sem gráfico", "reprodutibilidade": "sem código",
                               "seguranca_conformidade": "sem dado pessoal"}
        r = calcular_rubrica.avaliar(p)
        self.assertEqual((r["peso_aplicavel"], r["decisao"]), (80, APTO))
        # Mais 10 pontos de não aplicável passa do teto e rejeita.
        p["nao_aplicaveis"]["interpretacao"] = "sem interpretação"
        del p["dimensoes"]["interpretacao"]
        r = calcular_rubrica.avaliar(p)
        self.assertEqual(r["decisao"], "rejeitado")

    def test_exatidao_numerica_nunca_e_nao_aplicavel(self):
        p = parecer()
        del p["dimensoes"]["exatidao_numerica"]
        p["nao_aplicaveis"] = {"exatidao_numerica": "produto sem números"}
        r = calcular_rubrica.avaliar(p)
        self.assertEqual((r["decisao"], r["motivo"]), ("rejeitado", "dimensao_sempre_aplicavel"))

    def test_fontes_proveniencia_nunca_e_nao_aplicavel(self):
        p = parecer()
        del p["dimensoes"]["fontes_proveniencia"]
        p["nao_aplicaveis"] = {"fontes_proveniencia": "produto sem fontes"}
        r = calcular_rubrica.avaliar(p)
        self.assertEqual((r["decisao"], r["motivo"]), ("rejeitado", "dimensao_sempre_aplicavel"))

    def test_bloqueio_prevalece_sobre_rejeicao(self):
        p = parecer(dimensoes={"exatidao_numerica": 1, "fontes_proveniencia": 1},
                    nao_aplicaveis={nome: "motivo" for nome in calcular_rubrica.DIMENSOES
                                    if nome not in ("exatidao_numerica", "fontes_proveniencia")},
                    bloqueios=[{"nome": "seguranca", "falhou": True}])
        r = calcular_rubrica.avaliar(p)
        self.assertEqual((r["decisao"], r["motivo"]), ("bloqueado", "controle_reprovado"))


class ControlesObrigatorios(unittest.TestCase):
    """Antes, controles essenciais não verificados não impediam o "apto" e
    lista vazia de bloqueios era aceita. Agora, controle obrigatório omitido
    ou não verificado bloqueia por verificação insuficiente."""

    def test_controles_essenciais_ausentes_sao_erro(self):
        p = parecer_novo()
        del p["controles_essenciais"]
        erro_esperado(self, p, "controles_essenciais ausentes")

    def test_controles_essenciais_vazios_sao_erro(self):
        erro_esperado(self, parecer_novo(controles_essenciais=[]), "controles_essenciais ausentes")

    def test_lista_de_bloqueios_vazia_e_erro(self):
        erro_esperado(self, parecer(bloqueios=[]), "bloqueios vazios")

    def test_controle_obrigatorio_sem_atestado_e_erro(self):
        p = parecer_novo()
        p["controles_essenciais"] = [c for c in p["controles_essenciais"]
                                     if c["nome"] != "recalculo_independente"]
        erro_esperado(self, p, "controle obrigatorio sem atestado: recalculo_independente")

    def test_atestado_em_contradicao_e_erro(self):
        p = parecer_novo()
        p["controles"] = [c for c in p["controles"] if c["nome"] != "recalculo_independente"]
        p["controles"].append({"nome": "recalculo_independente", "estado": "nao_verificado"})
        erro_esperado(self, p, "declarado verificado sem registro de execucao")
        p = parecer_novo()
        p["controles_essenciais"] = [
            {"nome": c["nome"], "verificado": c["nome"] != "recalculo_independente"}
            for c in p["controles_essenciais"]]
        erro_esperado(self, p, "declarado nao verificado mas com estado aprovado")

    def test_nota_100_com_controle_obrigatorio_nao_verificado_bloqueia(self):
        p = parecer_novo()
        for controle in p["controles"]:
            if controle["nome"] == "recalculo_independente":
                controle["estado"] = "nao_verificado"
                del controle["evidencia"]
        for essencial in p["controles_essenciais"]:
            if essencial["nome"] == "recalculo_independente":
                essencial["verificado"] = False
        r = calcular_rubrica.avaliar(p)
        self.assertEqual((r["nota_normalizada"], r["decisao"], r["motivo"], r["ok"]),
                         (100, "bloqueado", "verificacao_insuficiente", False))
        self.assertEqual(r["controles"]["pendentes"], ["recalculo_independente"])
        self.assertEqual(r["partes_pendentes"], ["metricas_centrais"])

    def test_controle_obrigatorio_omitido_dos_controles_bloqueia(self):
        p = parecer_novo()
        p["controles"] = [c for c in p["controles"] if c["nome"] != "conciliacao_metricas"]
        for essencial in p["controles_essenciais"]:
            if essencial["nome"] == "conciliacao_metricas":
                essencial["verificado"] = False
        r = calcular_rubrica.avaliar(p)
        self.assertEqual((r["decisao"], r["motivo"]), ("bloqueado", "verificacao_insuficiente"))
        self.assertIn("conciliacao_metricas", r["controles"]["pendentes"])

    def test_controles_obrigatorios_sao_a_uniao_dos_perfis(self):
        obrigatorios = calcular_rubrica.controles_obrigatorios(
            ["analise_quantitativa", "pesquisa_documental"])
        self.assertIn("recalculo_independente", obrigatorios)
        self.assertIn("fonte_primaria_conferida", obrigatorios)
        self.assertIn("sem_fonte_inventada", obrigatorios)
        self.assertNotIn("filtros_e_vazio", obrigatorios)

    def test_apresentacao_e_relatorio_tem_obrigatorios_distintos(self):
        apresentacao = calcular_rubrica.controles_obrigatorios(["apresentacao"])
        relatorio = calcular_rubrica.controles_obrigatorios(["relatorio"])
        self.assertIn("fontes_nos_slides", apresentacao)
        self.assertNotIn("fontes_nos_slides", relatorio)
        self.assertIn("acessibilidade", apresentacao)
        self.assertNotIn("acessibilidade", relatorio)
        self.assertIn("rastreabilidade_afirmacoes", relatorio)
        self.assertNotIn("rastreabilidade_afirmacoes", apresentacao)


class FormatoNovo(unittest.TestCase):
    def test_parecer_novo_completo_da_apto(self):
        r = calcular_rubrica.avaliar(parecer_novo())
        self.assertEqual((r["decisao"], r["ok"], r["formato"]), (APTO, True, "novo"))
        self.assertEqual(r["perfis"], ["analise_quantitativa", "relatorio"])
        self.assertEqual(r["controles"]["pendentes"], [])
        self.assertEqual(r["controles"]["falhos"], [])
        self.assertEqual(r["partes_comprometidas"], [])
        self.assertEqual(r["partes_pendentes"], [])

    def test_nota_95_com_controle_reprovado_bloqueia(self):
        p = parecer_novo()
        p["dimensoes"]["integridade_dados"] = {"nota": 0.75, "evidencia": "evidência"}
        p["dimensoes"]["reprodutibilidade"] = {"nota": 0.5, "evidencia": "evidência"}
        for controle in p["controles"]:
            if controle["nome"] == "sem_fonte_inventada":
                controle["estado"] = "reprovado"
                controle["evidencia"] = "a referência X não existe no Crossref nem no OpenAlex"
        r = calcular_rubrica.avaliar(p)
        self.assertEqual((r["nota_normalizada"], r["decisao"], r["motivo"], r["ok"]),
                         (95, "bloqueado", "controle_reprovado", False))
        self.assertEqual(r["controles"]["falhos"], ["sem_fonte_inventada"])
        self.assertEqual(r["partes_comprometidas"], ["fontes"])

    def test_controle_obrigatorio_nao_aplicavel_com_justificativa_e_dispensado(self):
        p = parecer_novo(perfis=["painel"])
        obrigatorios = calcular_rubrica.controles_obrigatorios(["painel"])
        p["controles"] = [{"nome": nome, "estado": "aprovado", "evidencia": f"execução de {nome}"}
                          for nome in obrigatorios if nome != "exportacao"]
        p["controles"].append({"nome": "exportacao", "estado": "nao_aplicavel",
                               "justificativa": "painel sem função de exportação"})
        p["controles_essenciais"] = [{"nome": nome, "verificado": True} for nome in obrigatorios]
        r = calcular_rubrica.avaliar(p)
        self.assertEqual(r["decisao"], APTO)
        self.assertEqual(r["controles"]["dispensados"], ["exportacao"])

    def test_controle_nao_aplicavel_sem_justificativa_e_erro(self):
        p = parecer_novo()
        p["controles"].append({"nome": "filtros_e_vazio", "estado": "nao_aplicavel"})
        erro_esperado(self, p, "sem justificativa")


class RegressaoRodadaCorrecoes(unittest.TestCase):
    """Defeitos reproduzidos pela avaliação independente da versão revisada.

    Antes da correção, os três primeiros testes falhavam: o legado dava
    apto, o N/A em massa com "motivo" era aceito e o N/A em massa com
    justificativa específica em controles essenciais também dava apto.
    """

    def test_formato_legado_nunca_produz_apto(self):
        # Todas as dimensões com nota 1 e um único bloqueio arbitrário
        # com falhou=false: antes, nota 100 e apto_para_revisao_humana.
        p = {"dimensoes": {nome: 1 for nome in calcular_rubrica.DIMENSOES},
             "bloqueios": [{"nome": "controle", "falhou": False}]}
        r = calcular_rubrica.avaliar(p)
        self.assertEqual((r["decisao"], r["motivo"], r["ok"]),
                         ("bloqueado", "formato_legado", False))
        self.assertIn("migrar", r["next_action"])
        self.assertIn("formato_legado", r["blocking_issues"])

    def test_nao_aplicavel_em_massa_com_justificativa_generica_e_erro(self):
        perfis = ["analise_quantitativa"]
        obrigatorios = calcular_rubrica.controles_obrigatorios(perfis)
        p = parecer_novo(perfis=perfis)
        p["controles"] = [{"nome": nome, "estado": "nao_aplicavel",
                           "justificativa": "motivo"} for nome in obrigatorios]
        p["controles_essenciais"] = [{"nome": nome, "verificado": True}
                                     for nome in obrigatorios]
        erro_esperado(self, p, "justificativa generica")

    def test_controles_essenciais_nunca_sao_nao_aplicaveis(self):
        perfis = ["analise_quantitativa"]
        obrigatorios = calcular_rubrica.controles_obrigatorios(perfis)
        p = parecer_novo(perfis=perfis)
        p["controles"] = [{"nome": nome, "estado": "nao_aplicavel",
                           "justificativa": f"controle {nome} nao se aplica "
                                            "a este produto quantitativo especifico"}
                          for nome in obrigatorios]
        p["controles_essenciais"] = [{"nome": nome, "verificado": True}
                                     for nome in obrigatorios]
        erro_esperado(self, p, "controle essencial nao pode ser nao aplicavel")

    def test_vocabulario_do_contrato_semantico(self):
        r = calcular_rubrica.avaliar(parecer_novo())
        self.assertEqual((r["verification_status"], r["coverage_status"]),
                         ("verificado", "completa"))
        self.assertNotIn(r["coverage_status"], ("integral",))
        self.assertNotIn(r["verification_status"], ("bloqueado", "erro"))
        p = {"dimensoes": {nome: 1 for nome in calcular_rubrica.DIMENSOES},
             "bloqueios": [{"nome": "controle", "falhou": False}]}
        r = calcular_rubrica.avaliar(p)
        self.assertEqual(r["coverage_status"], "completa")
        self.assertEqual(r["verification_status"], "nao_verificado")

    def test_controle_desconhecido_e_erro(self):
        p = parecer_novo()
        p["controles"].append({"nome": "controle_inventado", "estado": "aprovado",
                               "evidencia": "x"})
        erro_esperado(self, p, "controle desconhecido")

    def test_perfil_desconhecido_e_erro(self):
        erro_esperado(self, parecer_novo(perfis=["planilha"]), "perfil desconhecido")

    def test_dimensao_sem_evidencia_e_erro(self):
        p = parecer_novo()
        p["dimensoes"]["interpretacao"] = {"nota": 1}
        erro_esperado(self, p, "dimensao sem evidencia")

    def test_controle_aprovado_sem_evidencia_e_erro(self):
        p = parecer_novo()
        p["controles"][0] = {"nome": p["controles"][0]["nome"], "estado": "aprovado"}
        erro_esperado(self, p, "controle sem evidencia")

    def test_misturar_bloqueios_e_perfis_e_erro(self):
        p = parecer_novo()
        p["bloqueios"] = [{"nome": "x", "falhou": False}]
        erro_esperado(self, p, "mistura formato legado")

    def test_perfis_ausentes_no_formato_novo_sao_erro(self):
        p = parecer_novo()
        del p["perfis"]
        erro_esperado(self, p, "perfis ausentes")


class FaixasDeDecisao(unittest.TestCase):
    def test_limites(self):
        casos = {Decimal("79.99"): "reprovado", Decimal("80"): "revisao_necessaria",
                 Decimal("89.99"): "revisao_necessaria", Decimal("90"): APTO}
        for nota, decisao in casos.items():
            with self.subTest(nota=nota):
                decisao_obtida, _ = calcular_rubrica.decidir(normalizada=nota)
                self.assertEqual(decisao_obtida, decisao)

    def test_bloqueio_vence_a_nota(self):
        decisao, motivo = calcular_rubrica.decidir(normalizada=Decimal("100"), falhos=["seguranca"])
        self.assertEqual((decisao, motivo), ("bloqueado", "controle_reprovado"))

    def test_verificacao_insuficiente_vence_a_nota(self):
        decisao, motivo = calcular_rubrica.decidir(normalizada=Decimal("100"),
                                                    pendentes=["recalculo_independente"])
        self.assertEqual((decisao, motivo), ("bloqueado", "verificacao_insuficiente"))

    def test_rejeicao_vence_a_nota(self):
        decisao, motivo = calcular_rubrica.decidir(normalizada=Decimal("100"),
                                                    rejeitado="nao_aplicaveis_em_excesso")
        self.assertEqual((decisao, motivo), ("rejeitado", "nao_aplicaveis_em_excesso"))

    def test_decisao_usa_a_nota_arredondada(self):
        # Com visualizacao fora (peso 90) e nota 0,63982 em exatidao_numerica, a
        # nota normalizada exata é 89,995: vira 90,00. O cálculo direto aceita
        # Decimal; a validação do parecer rejeitaria 0,63982 por não estar no
        # conjunto permitido.
        notas = {nome: Decimal(1) for nome in calcular_rubrica.DIMENSOES}
        del notas["visualizacao"]
        notas["exatidao_numerica"] = Decimal("0.63982")
        bruta, normalizada = calcular_rubrica.calcular(notas)
        self.assertEqual((bruta, normalizada), (Decimal("81"), Decimal("90")))
        decisao, _ = calcular_rubrica.decidir(normalizada=normalizada)
        self.assertEqual(decisao, APTO)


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
        codigo, r = self.rodar(parecer_novo())
        self.assertEqual((codigo, r["ok"], r["decisao"]), (0, True, APTO))

    def test_legado_nunca_sai_com_zero(self):
        codigo, r = self.rodar(parecer())
        self.assertEqual((codigo, r["ok"], r["decisao"], r["motivo"]),
                         (1, False, "bloqueado", "formato_legado"))

    def test_parecer_novo_apto_sai_com_zero(self):
        codigo, r = self.rodar(parecer_novo())
        self.assertEqual((codigo, r["ok"], r["decisao"], r["formato"]), (0, True, APTO, "novo"))

    def test_decisao_que_nao_e_apto_sai_com_um(self):
        codigo, r = self.rodar(parecer(bloqueios=[{"nome": "seguranca", "falhou": True}]))
        self.assertEqual((codigo, r["ok"], r["decisao"]), (1, False, "bloqueado"))

    def test_rejeitado_sai_com_um(self):
        p = parecer(dimensoes={"exatidao_numerica": 1, "fontes_proveniencia": 1},
                    nao_aplicaveis={nome: "motivo" for nome in calcular_rubrica.DIMENSOES
                                    if nome not in ("exatidao_numerica", "fontes_proveniencia")})
        codigo, r = self.rodar(p)
        self.assertEqual((codigo, r["ok"], r["decisao"]), (1, False, "rejeitado"))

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
