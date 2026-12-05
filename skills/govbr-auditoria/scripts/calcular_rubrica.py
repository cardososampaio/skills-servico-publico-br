"""Calcula a nota e a decisão de encaminhamento a partir de um parecer em JSON.

Arquitetura: o parecer não decide o que precisa ser verificado. O sistema
determina previamente os controles obrigatórios de cada perfil de produto, o
agente registra o resultado de cada controle com evidência e todo controle
omitido assume automaticamente o estado nao_verificado. A nota só orienta o
encaminhamento depois que os controles obrigatórios passam: um parecer com
nota 100 e um controle obrigatório não verificado é bloqueado por verificação
insuficiente, nunca apto para revisão humana.

Perfis de produto (combináveis: um mesmo parecer pode declarar vários):

  analise_quantitativa   números, métricas ou cálculos a recalcular;
  pesquisa_documental    fatos, normas e documentos a conferir na origem;
  revisao_literatura     referências bibliográficas e estratégia de busca;
  apresentacao           slides: valores, legibilidade e acessibilidade;
  relatorio              documento: valores, fontes, conclusões e leitura;
  painel                 painel interativo: valores, filtros e exportação.

Cada controle tem um estado: aprovado, reprovado, nao_verificado ou
nao_aplicavel (este último só com justificativa). Os controles obrigatórios de
cada perfil e o catálogo completo estão em CONTROLES, abaixo.

Formato novo (canônico) de entrada:

  perfis: lista de perfis do produto, por exemplo
      ["analise_quantitativa", "relatorio"];
  dimensoes: objeto em que cada dimensão traz nota e evidencia, por exemplo
      {"exatidao_numerica": {"nota": 1, "evidencia": "recálculo em ..."}};
  nao_aplicaveis: objeto com o motivo de cada dimensão não aplicável;
  controles: lista de {"nome", "estado", "evidencia", "justificativa"};
  controles_essenciais: lista de {"nome", "verificado"} que atesta, controle
      a controle, se a verificação foi executada. Precisa listar todos os
      controles obrigatórios dos perfis declarados e concordar com o estado
      registrado em controles.

Notas permitidas por dimensão: 0, 0,25, 0,5, 0,75 ou 1. Qualquer outro valor
é rejeitado. No máximo 20 pontos de peso podem ser não aplicáveis, e
exatidao_numerica e fontes_proveniencia nunca são não aplicáveis: são as
dimensões que sustentam qualquer produto auditável. O teto é só uma
retaguarda: o que impede a dispensa em massa são os critérios específicos
de aplicabilidade dos controles (ver CONTROLES_ESSENCIAIS_POR_PERFIL e
_validar_justificativa_nao_aplicavel).

Decisão, nesta ordem:
  bloqueado                  formato legado (motivo formato_legado): o
                             formato antigo nunca produz apto;
  bloqueado                  algum controle reprovado;
  bloqueado                  algum controle obrigatório nao_verificado
                             (motivo verificacao_insuficiente);
  rejeitado                  peso não aplicável acima do teto, ou dimensão
                             sempre aplicável marcada como não aplicável;
  reprovado                  nota normalizada abaixo de 80;
  revisao_necessaria         nota normalizada de 80 a 89,99;
  apto_para_revisao_humana   nota normalizada de 90 ou mais, sem bloqueio
                             nem rejeição.

A saída informa ainda controles executados, falhos, pendentes e dispensados,
e as partes do produto comprometidas (pelos controles reprovados) e pendentes
(pelos controles obrigatórios não verificados).

Migração do formato antigo: pareceres com dimensoes em números simples e
bloqueios (lista de {"nome", "falhou"}) continuam legíveis, mas nunca
produzem apto_para_revisao_humana: o formato antigo não registra perfis,
não lista os controles obrigatórios de cada perfil e não atesta a
verificação controle a controle, então todo parecer legado é bloqueado com
motivo formato_legado e next_action de migração. Lista vazia de bloqueios
é erro: nada foi declarado como verificado. Parecer novo não aceita o
campo bloqueios.

Entrada inválida (nota fora do conjunto permitido, dimensão desconhecida ou
faltando, dimensão sem evidência no formato novo, controle desconhecido ou
sem justificativa para não aplicável, controle essencial sem atestado ou em
contradição com o estado registrado) devolve ok false e a mensagem do
problema. Os demais campos do parecer, como os achados, são ignorados e
podem permanecer no arquivo.

Saída: JSON. ok é verdadeiro apenas quando a decisão é apto_para_revisao_humana.
Código de saída 0 nesse caso e 1 nos demais.

Uso:
    python calcular_rubrica.py parecer.json
"""
import argparse
import json
import re
import unicodedata
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

DIMENSOES = {
    "exatidao_numerica": 25,
    "fontes_proveniencia": 20,
    "rigor_metodologico": 15,
    "integridade_dados": 10,
    "interpretacao": 10,
    "visualizacao": 10,
    "reprodutibilidade": 5,
    "seguranca_conformidade": 5,
}
NOTAS_PERMITIDAS = (Decimal("0"), Decimal("0.25"), Decimal("0.5"), Decimal("0.75"), Decimal("1"))
TETO_PESO_NAO_APLICAVEL = 20
DIMENSOES_SEMPRE_APLICAVEIS = ("exatidao_numerica", "fontes_proveniencia")
APTO = "apto_para_revisao_humana"
DUAS_CASAS = Decimal("0.01")
ESTADOS_CONTROLE = ("aprovado", "reprovado", "nao_verificado", "nao_aplicavel")

PERFIS = {
    "analise_quantitativa": "Análise com números, métricas ou cálculos a recalcular.",
    "pesquisa_documental": "Pesquisa de fatos, normas e documentos a conferir na origem.",
    "revisao_literatura": "Revisão com referências bibliográficas e estratégia de busca.",
    "apresentacao": "Apresentação em slides: valores, legibilidade e acessibilidade.",
    "relatorio": "Relatório: valores, fontes, conclusões e leitura do documento.",
    "painel": "Painel interativo: valores, filtros, estado vazio e exportação.",
}

# nome: perfis em que o controle é obrigatório, dimensão da rubrica que ele
# sustenta, parte do produto que ele cobre e o que ele verifica. Controles
# sem perfil obrigatório listado só existem como registro opcional: nenhum
# controle do catálogo é opcional em todos os perfis, porque sem_fonte_
# inventada e sem_exposicao_indevida valem para qualquer produto.
CONTROLES = {
    "recalculo_independente": {
        "perfis": ("analise_quantitativa",),
        "dimensao": "exatidao_numerica", "parte": "metricas_centrais",
        "descricao": "Métricas centrais recalculadas por caminho independente."},
    "conciliacao_metricas": {
        "perfis": ("analise_quantitativa",),
        "dimensao": "exatidao_numerica", "parte": "metricas_centrais",
        "descricao": "Valores do produtor conciliados com o recálculo dentro das tolerâncias declaradas."},
    "contrato_e_completude": {
        "perfis": ("analise_quantitativa",),
        "dimensao": "integridade_dados", "parte": "dados",
        "descricao": "Contrato da fonte, cobertura, chaves e transformações conferidos."},
    "manifesto_verificado": {
        "perfis": ("analise_quantitativa", "pesquisa_documental"),
        "dimensao": "fontes_proveniencia", "parte": "dados",
        "descricao": "Manifesto verificado: hashes, origens e declaração de completude."},
    "metodo_e_incerteza": {
        "perfis": ("analise_quantitativa",),
        "dimensao": "rigor_metodologico", "parte": "metodo",
        "descricao": "Método adequado, premissas e incerteza explícitos."},
    "fonte_primaria_conferida": {
        "perfis": ("pesquisa_documental",),
        "dimensao": "fontes_proveniencia", "parte": "fontes",
        "descricao": "Cada fato central conferido na fonte primária."},
    "vigencia_normas": {
        "perfis": ("pesquisa_documental",),
        "dimensao": "fontes_proveniencia", "parte": "normas",
        "descricao": "Normas citadas vigentes na data de uso, com revogações conferidas."},
    "rastreabilidade_afirmacoes": {
        "perfis": ("pesquisa_documental", "revisao_literatura", "relatorio"),
        "dimensao": "fontes_proveniencia", "parte": "afirmacoes",
        "descricao": "Afirmações rastreadas a fonte, métrica ou documento."},
    "cobertura_declarada": {
        "perfis": ("analise_quantitativa", "pesquisa_documental"),
        "dimensao": "integridade_dados", "parte": "coleta",
        "descricao": "A cobertura declarada corresponde ao contrato da fonte; coleta parcial não é apresentada como integral."},
    "referencias_verificadas": {
        "perfis": ("revisao_literatura",),
        "dimensao": "fontes_proveniencia", "parte": "referencias",
        "descricao": "Referências conferidas em base bibliográfica."},
    "cobertura_busca": {
        "perfis": ("revisao_literatura",),
        "dimensao": "rigor_metodologico", "parte": "busca",
        "descricao": "Estratégia de busca, bases e período declarados e reproduzíveis."},
    "criterios_inclusao": {
        "perfis": ("revisao_literatura",),
        "dimensao": "rigor_metodologico", "parte": "metodo",
        "descricao": "Critérios de inclusão e exclusão declarados e aplicados."},
    "valores_conferidos": {
        "perfis": ("apresentacao", "relatorio", "painel"),
        "dimensao": "exatidao_numerica", "parte": "produto_final",
        "descricao": "Valores exibidos conferidos contra a tabela canônica."},
    "legibilidade": {
        "perfis": ("apresentacao", "relatorio"),
        "dimensao": "visualizacao", "parte": "produto_final",
        "descricao": "Produto final renderizado e legível; todas as páginas ou slides inspecionados."},
    "acessibilidade": {
        "perfis": ("apresentacao", "painel"),
        "dimensao": "visualizacao", "parte": "produto_final",
        "descricao": "Acessibilidade conferida: ordem de leitura, texto alternativo e contraste."},
    "fontes_nos_slides": {
        "perfis": ("apresentacao",),
        "dimensao": "fontes_proveniencia", "parte": "produto_final",
        "descricao": "Fontes indicadas nos slides ou nas notas de apresentação."},
    "filtros_e_vazio": {
        "perfis": ("painel",),
        "dimensao": "visualizacao", "parte": "painel",
        "descricao": "Filtros, estado vazio e redefinição testados."},
    "exportacao": {
        "perfis": ("painel",),
        "dimensao": "visualizacao", "parte": "painel",
        "descricao": "Exportação confere com os valores exibidos."},
    "conclusoes_proporcionais": {
        "perfis": ("analise_quantitativa", "relatorio"),
        "dimensao": "interpretacao", "parte": "conclusoes",
        "descricao": "Conclusões e recomendações proporcionais à evidência."},
    "sem_fonte_inventada": {
        "perfis": tuple(PERFIS),
        "dimensao": "fontes_proveniencia", "parte": "fontes",
        "descricao": "Nenhuma fonte, referência ou norma inventada no produto."},
    "sem_exposicao_indevida": {
        "perfis": tuple(PERFIS),
        "dimensao": "seguranca_conformidade", "parte": "produto_final",
        "descricao": "Nenhum dado pessoal, restrito ou credencial exposto no produto ou nos artefatos."},
}


# Controles que jamais podem ser dispensados como nao_aplicavel em cada
# perfil. São os controles que sustentam a afirmação central do produto:
# sem recálculo não há auditoria quantitativa, sem fonte primária não há
# auditoria documental, sem valores conferidos não há auditoria de produto
# final. Controles fora desta lista podem ser dispensados, mas só com
# justificativa específica (ver _validar_justificativa_nao_aplicavel).
# sem_fonte_inventada e sem_exposicao_indevida valem para todos os perfis.
CONTROLES_ESSENCIAIS_POR_PERFIL = {
    "analise_quantitativa": ("recalculo_independente", "conciliacao_metricas",
                             "manifesto_verificado"),
    "pesquisa_documental": ("fonte_primaria_conferida", "vigencia_normas",
                            "rastreabilidade_afirmacoes"),
    "revisao_literatura": ("referencias_verificadas", "cobertura_busca",
                           "criterios_inclusao"),
    "apresentacao": ("valores_conferidos", "fontes_nos_slides"),
    "relatorio": ("valores_conferidos", "rastreabilidade_afirmacoes"),
    "painel": ("valores_conferidos", "filtros_e_vazio"),
}
CONTROLES_ESSENCIAIS_UNIVERSAIS = ("sem_fonte_inventada", "sem_exposicao_indevida")

JUSTIFICATIVAS_GENERICAS = {
    "motivo", "justificativa", "n/a", "na", "nao se aplica", "não se aplica",
    "nao aplicavel", "não aplicável", "nao aplicável", "não aplicavel",
    "nao pertinente", "não pertinente", "sem aplicacao", "sem aplicação",
    "dispensa", "dispensado", "dispensada", "nao necessario", "não necessário",
    "nao necessaria", "não necessária", "porque sim", "avaliado", "verificado",
    "conforme avaliado", "sem motivo", "nenhum", "nenhuma",
}


def _normalizar_texto(valor):
    sem_acento = "".join(c for c in unicodedata.normalize("NFKD", valor)
                         if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sem_acento.lower().strip())


def _validar_justificativa_nao_aplicavel(justificativa, nome):
    """Justificativa de nao_aplicavel precisa ser específica: ao menos duas
    palavras e dez caracteres, e não pode ser um termo genérico. "motivo",
    "não se aplica" e equivalentes não demonstram que o controle foi
    avaliado; uma justificativa específica diz por que o controle não se
    aplica a este produto (ex.: "painel sem função de exportação")."""
    texto_just = _texto_obrigatorio(justificativa,
                                    f"controle nao aplicavel sem justificativa: {nome}")
    normalizado = _normalizar_texto(texto_just)
    if (normalizado in JUSTIFICATIVAS_GENERICAS or len(texto_just) < 10
            or len(texto_just.split()) < 2):
        raise ValueError(f"controle nao aplicavel com justificativa generica: {nome}")
    return texto_just


def controles_essenciais(perfis):
    """Controles essenciais da união dos perfis declarados, em ordem."""
    nomes = set(CONTROLES_ESSENCIAIS_UNIVERSAIS)
    for perfil in perfis:
        nomes.update(CONTROLES_ESSENCIAIS_POR_PERFIL.get(perfil, ()))
    return sorted(n for n in nomes if n in CONTROLES)


def controles_obrigatorios(perfis):
    """Controles obrigatórios da união dos perfis declarados, em ordem."""
    return sorted({nome for nome, info in CONTROLES.items()
                   if set(info["perfis"]) & set(perfis)})


def _texto_obrigatorio(valor, mensagem):
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(mensagem)
    return valor.strip()


def _extrair_nota(valor, nome):
    """Nota de uma dimensão. Aceita número (formato antigo) ou objeto com
    nota e evidencia (formato novo). Devolve (nota, evidencia ou None)."""
    if isinstance(valor, dict):
        nota_bruta = valor.get("nota")
        evidencia = valor.get("evidencia")
        if evidencia is not None:
            evidencia = _texto_obrigatorio(evidencia, f"dimensao sem evidencia: {nome}")
        return _validar_numero_nota(nota_bruta, nome), evidencia
    return _validar_numero_nota(valor, nome), None


def _validar_numero_nota(valor, nome):
    # bool é subclasse de int em Python: True não é uma nota.
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f"nota fora do formato numerico: {nome}")
    nota = Decimal(str(valor))
    if not nota.is_finite() or not 0 <= nota <= 1:
        raise ValueError(f"nota fora do intervalo de 0 a 1: {nome}")
    if nota not in NOTAS_PERMITIDAS:
        permitidas = ", ".join(str(n) for n in NOTAS_PERMITIDAS)
        raise ValueError(f"nota fora do conjunto permitido ({permitidas}): {nome} ({valor})")
    return nota


def _validar_dimensoes(entrada, formato_novo):
    """Confere dimensoes e nao_aplicaveis. Devolve (notas, evidencias, nao_aplicaveis)."""
    notas = entrada.get("dimensoes")
    nao_aplicaveis = entrada.get("nao_aplicaveis", {})
    if not isinstance(notas, dict):
        raise ValueError("dimensoes ausentes ou fora do formato de objeto")
    if not isinstance(nao_aplicaveis, dict):
        raise ValueError("nao_aplicaveis fora do formato de objeto")
    for nome in sorted(set(notas) | set(nao_aplicaveis)):
        if nome not in DIMENSOES:
            raise ValueError(f"dimensao desconhecida: {nome}")
    for nome, motivo in nao_aplicaveis.items():
        _texto_obrigatorio(motivo, f"item nao aplicavel sem motivo: {nome}")
    resultado, evidencias = {}, {}
    for nome, valor in notas.items():
        if nome in nao_aplicaveis:
            raise ValueError(f"dimensao com nota e nao aplicavel ao mesmo tempo: {nome}")
        nota, evidencia = _extrair_nota(valor, nome)
        if formato_novo and evidencia is None:
            raise ValueError(f"dimensao sem evidencia: {nome}")
        resultado[nome] = nota
        if evidencia is not None:
            evidencias[nome] = evidencia
    faltando = sorted(set(DIMENSOES) - set(notas) - set(nao_aplicaveis))
    if faltando:
        raise ValueError(f"dimensao faltando: {faltando[0]}")
    if not resultado:
        raise ValueError("nenhuma dimensao com nota")
    return resultado, evidencias, nao_aplicaveis


def _validar_controles(entrada):
    """Confere controles e controles_essenciais. Devolve (controles, essenciais)."""
    controles_entrada = entrada.get("controles")
    if not isinstance(controles_entrada, list):
        raise ValueError("controles ausentes ou fora do formato de lista")
    controles = {}
    for item in controles_entrada:
        if (not isinstance(item, dict) or not isinstance(item.get("nome"), str)
                or not item["nome"].strip()):
            raise ValueError("cada controle precisa de nome")
        nome = item["nome"].strip()
        if nome not in CONTROLES:
            raise ValueError(f"controle desconhecido: {nome}")
        if nome in controles:
            raise ValueError(f"controle repetido: {nome}")
        estado = item.get("estado")
        if estado not in ESTADOS_CONTROLE:
            raise ValueError(f"estado de controle invalido: {nome} ({estado})")
        evidencia = item.get("evidencia")
        justificativa = item.get("justificativa")
        if estado in ("aprovado", "reprovado"):
            evidencia = _texto_obrigatorio(evidencia, f"controle sem evidencia: {nome}")
        if estado == "nao_aplicavel":
            justificativa = _validar_justificativa_nao_aplicavel(justificativa, nome)
        controles[nome] = {"estado": estado, "evidencia": evidencia,
                           "justificativa": justificativa}
    essenciais_entrada = entrada.get("controles_essenciais")
    if not isinstance(essenciais_entrada, list) or not essenciais_entrada:
        raise ValueError("controles_essenciais ausentes ou vazios: liste cada controle "
                         "obrigatorio com nome e verificado")
    essenciais = {}
    for item in essenciais_entrada:
        if (not isinstance(item, dict) or not isinstance(item.get("nome"), str)
                or not item["nome"].strip() or not isinstance(item.get("verificado"), bool)):
            raise ValueError("cada controle essencial precisa de nome e de verificado verdadeiro ou falso")
        nome = item["nome"].strip()
        if nome not in CONTROLES:
            raise ValueError(f"controle desconhecido: {nome}")
        if nome in essenciais:
            raise ValueError(f"controle essencial repetido: {nome}")
        essenciais[nome] = item["verificado"]
    return controles, essenciais


def _conferir_atestado(obrigatorios, controles, essenciais):
    """O atestado precisa listar todos os controles obrigatórios e concordar
    com o estado registrado em controles. Verificado é verdadeiro quando a
    verificação foi executada: estado aprovado, reprovado ou nao_aplicavel
    com justificativa. Ausência do controle em controles é nao_verificado."""
    for nome in obrigatorios:
        if nome not in essenciais:
            raise ValueError(f"controle obrigatorio sem atestado: {nome}")
    for nome, verificado in essenciais.items():
        estado = controles.get(nome, {}).get("estado", "nao_verificado")
        executado = estado in ("aprovado", "reprovado", "nao_aplicavel")
        if verificado and not executado:
            raise ValueError(f"controle essencial declarado verificado sem registro de execucao: {nome}")
        if not verificado and executado:
            raise ValueError(f"controle essencial declarado nao verificado mas com estado {estado}: {nome}")


def validar(entrada):
    """Confere o parecer e devolve o parecer normalizado. Levanta ValueError
    com uma mensagem que nomeia o campo a corrigir."""
    if not isinstance(entrada, dict):
        raise ValueError("o parecer deve ser um objeto JSON")
    dimensoes = entrada.get("dimensoes")
    formato_novo = (
        "perfis" in entrada or "controles" in entrada or "controles_essenciais" in entrada
        or (isinstance(dimensoes, dict) and any(isinstance(v, dict) for v in dimensoes.values()))
    )
    if formato_novo and "bloqueios" in entrada:
        raise ValueError("parecer mistura formato legado (bloqueios) e formato novo (perfis)")
    notas, evidencias, nao_aplicaveis = _validar_dimensoes(entrada, formato_novo)
    if not formato_novo:
        return _validar_legado(entrada, notas, nao_aplicaveis)
    perfis = entrada.get("perfis")
    if not isinstance(perfis, list) or not perfis:
        raise ValueError("perfis ausentes ou vazios: declare ao menos um perfil de produto")
    for perfil in perfis:
        if perfil not in PERFIS:
            raise ValueError(f"perfil desconhecido: {perfil}")
    if len(set(perfis)) != len(perfis):
        raise ValueError("perfil repetido")
    controles, essenciais = _validar_controles(entrada)
    obrigatorios = controles_obrigatorios(perfis)
    _conferir_atestado(obrigatorios, controles, essenciais)
    for nome in controles_essenciais(perfis):
        if controles.get(nome, {}).get("estado") == "nao_aplicavel":
            raise ValueError(f"controle essencial nao pode ser nao aplicavel: {nome}")
    return {"formato": "novo", "perfis": list(perfis), "notas": notas,
            "evidencias": evidencias, "nao_aplicaveis": nao_aplicaveis,
            "controles": controles, "essenciais": essenciais,
            "obrigatorios": obrigatorios}


def _validar_legado(entrada, notas, nao_aplicaveis):
    """Formato antigo: bloqueios declarados são os controles essenciais.
    Lista vazia é erro: nada foi declarado como verificado."""
    bloqueios = entrada.get("bloqueios")
    if not isinstance(bloqueios, list):
        raise ValueError("bloqueios ausentes ou fora do formato de lista")
    if not bloqueios:
        raise ValueError("bloqueios vazios: a lista de bloqueios não demonstra "
                         "que a verificação ocorreu")
    controles, essenciais = {}, {}
    for item in bloqueios:
        if (not isinstance(item, dict) or not isinstance(item.get("nome"), str)
                or not item["nome"].strip() or not isinstance(item.get("falhou"), bool)):
            raise ValueError("cada bloqueio precisa de nome e de falhou verdadeiro ou falso")
        nome = item["nome"].strip()
        if nome in controles:
            raise ValueError(f"bloqueio repetido: {nome}")
        controles[nome] = {"estado": "reprovado" if item["falhou"] else "aprovado",
                           "evidencia": None, "justificativa": None}
        essenciais[nome] = not item["falhou"]
    return {"formato": "legado", "perfis": [], "notas": notas,
            "evidencias": {}, "nao_aplicaveis": nao_aplicaveis,
            "controles": controles, "essenciais": essenciais,
            "obrigatorios": sorted(controles)}


def calcular(notas):
    """Devolve (nota bruta, nota normalizada), com duas casas. Decimal evita
    que 79,999999... apareça onde o auditor calculou 80."""
    peso_aplicavel = sum(DIMENSOES[nome] for nome in notas)
    bruta = sum(nota * DIMENSOES[nome] for nome, nota in notas.items())
    normalizada = bruta * 100 / peso_aplicavel
    return bruta.quantize(DUAS_CASAS, rounding=ROUND_HALF_UP), normalizada.quantize(DUAS_CASAS, rounding=ROUND_HALF_UP)


def _resumo_controles(normalizado):
    """Execução dos controles: executados, falhos, pendentes, dispensados e
    partes do produto comprometidas ou pendentes."""
    controles = normalizado["controles"]
    obrigatorios = normalizado["obrigatorios"]

    def estado(nome):
        return controles.get(nome, {}).get("estado", "nao_verificado")

    executados = sorted(n for n in controles if controles[n]["estado"] in ("aprovado", "reprovado"))
    falhos = sorted(n for n in controles if controles[n]["estado"] == "reprovado")
    pendentes = sorted(n for n in obrigatorios if estado(n) == "nao_verificado")
    dispensados = sorted(n for n in controles if controles[n]["estado"] == "nao_aplicavel")
    nao_verificados = sorted({*pendentes,
                              *(n for n in controles if controles[n]["estado"] == "nao_verificado")})
    partes = lambda nomes: sorted({CONTROLES[n]["parte"] for n in nomes if n in CONTROLES})
    return {
        "obrigatorios": obrigatorios,
        "executados": executados,
        "falhos": falhos,
        "pendentes": pendentes,
        "dispensados": dispensados,
        "nao_verificados": nao_verificados,
    }, partes(falhos), partes(pendentes)


def _rejeicao_nao_aplicaveis(nao_aplicaveis):
    """Teto de peso não aplicável e dimensões que nunca são não aplicáveis.
    Devolve o motivo da rejeição ou None. É secundário: o que bloqueia é o
    controle obrigatório não verificado, verificado antes deste teste."""
    for nome in sorted(nao_aplicaveis):
        if nome in DIMENSOES_SEMPRE_APLICAVEIS:
            return "dimensao_sempre_aplicavel"
    peso = sum(DIMENSOES[nome] for nome in nao_aplicaveis)
    if peso > TETO_PESO_NAO_APLICAVEL:
        return "nao_aplicaveis_em_excesso"
    return None


def decidir(*, normalizada, falhos=(), pendentes=(), rejeitado=None):
    """Devolve (decisao, motivo). A ordem é o que importa: controle reprovado
    e controle obrigatório não verificado bloqueiam antes de qualquer nota, e
    o teto de não aplicáveis rejeita antes das faixas de nota."""
    if falhos:
        return "bloqueado", "controle_reprovado"
    if pendentes:
        return "bloqueado", "verificacao_insuficiente"
    if rejeitado:
        return "rejeitado", rejeitado
    if normalizada < 80:
        return "reprovado", "nota_abaixo_de_80"
    if normalizada < 90:
        return "revisao_necessaria", "nota_abaixo_de_90"
    return APTO, "controles_obrigatorios_verificados"


def avaliar(entrada):
    """Parecer validado -> dicionário de saída."""
    normalizado = validar(entrada)
    resumo, comprometidas, pendentes_partes = _resumo_controles(normalizado)
    bruta, normalizada = calcular(normalizado["notas"])
    rejeitado = _rejeicao_nao_aplicaveis(normalizado["nao_aplicaveis"])
    decisao, motivo = decidir(normalizada=normalizada, falhos=resumo["falhos"],
                              pendentes=resumo["pendentes"], rejeitado=rejeitado)
    if normalizado["formato"] == "legado" and decisao == APTO:
        # O formato antigo não registra perfis nem atesta controles
        # obrigatórios: nunca produz encaminhamento positivo.
        decisao, motivo = "bloqueado", "formato_legado"
    bloqueios = sorted(set(resumo["falhos"]) | set(resumo["pendentes"]))
    if motivo == "formato_legado":
        bloqueios = sorted(set(bloqueios) | {"formato_legado"})
    return {
        "ok": decisao == APTO,
        "execution_status": "concluido",
        "validation_status": "valido",
        "verification_status": ("verificado" if decisao == APTO
                                else "parcialmente_verificado" if decisao == "revisao_necessaria"
                                else "nao_verificado"),
        "coverage_status": "completa" if not resumo["pendentes"] else "parcial",
        "blocking_issues": bloqueios + ([] if motivo == "controles_obrigatorios_verificados" else [motivo]),
        "next_action": ("encaminhar para revisao humana" if decisao == APTO
                        else "migrar o parecer para o formato novo, com perfis e controles "
                             "obrigatorios verificados, e recalcular" if motivo == "formato_legado"
                        else "corrigir os controles falhos ou pendentes e recalcular o parecer"),
        "formato": normalizado["formato"],
        "perfis": normalizado["perfis"],
        "decisao": decisao,
        "motivo": motivo,
        "nota_bruta": float(bruta),
        "nota_normalizada": float(normalizada),
        "peso_aplicavel": 100 - sum(DIMENSOES[nome] for nome in normalizado["nao_aplicaveis"]),
        "nao_aplicaveis": normalizado["nao_aplicaveis"],
        "bloqueios_falhos": resumo["falhos"],
        "controles": resumo,
        "partes_comprometidas": comprometidas,
        "partes_pendentes": pendentes_partes,
        "nota": "Decisão proposta pelo cálculo. Aprovação cabe à revisão humana.",
    }


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("parecer", help="JSON com dimensoes, nao_aplicaveis, perfis, controles e controles_essenciais")
    parser.add_argument("--modo", choices=["diagnostico", "estrito"], default="estrito",
                        help="diagnostico: exit 0 quando o parecer foi avaliado e as pendencias estao declaradas; estrito: exit 0 so quando apto")
    args = parser.parse_args()
    try:
        resultado = avaliar(json.loads(Path(args.parecer).read_text(encoding="utf-8")))
    except (OSError, ValueError) as erro:
        # JSON inválido e encoding inválido também chegam aqui como ValueError.
        resultado = {"ok": False, "tipo_erro": type(erro).__name__, "mensagem": str(erro),
                     "execution_status": "falhou", "validation_status": "invalido",
                     "verification_status": "nao_verificado", "coverage_status": "inexistente",
                     "blocking_issues": ["entrada_invalida"], "next_action": "corrigir o parecer e executar novamente"}
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    if args.modo == "diagnostico" and "tipo_erro" not in resultado:
        raise SystemExit(0)
    raise SystemExit(0 if resultado["ok"] else 1)


if __name__ == "__main__":
    principal()
