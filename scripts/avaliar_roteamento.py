"""Avalia se cada pedido aciona a skill certa (roteamento) e confere o catálogo.

O agente escolhe a skill pela descrição. Com muitas skills vizinhas, o risco é
acionar a errada ou nenhuma. Este script trabalha com três arquivos de
avaliacoes/: catalogo.json (skills planejadas e perfis de agente),
roteamento-casos.json (pedidos com a skill esperada) e as respostas
registradas de um modelo ou de uma plataforma.

Comandos:
    python scripts/avaliar_roteamento.py estatico
        Confere, sem modelo: gatilhos negativos que apontam para skill
        inexistente, casos com skill desconhecida, perfis acima do limite do
        Copilot, skills sem casos e pares de descrições parecidas sem caso
        que os separe.
    python scripts/avaliar_roteamento.py prompt --saida PROMPT.md
        Grava o texto para pedir a um modelo que escolha a skill de cada
        pedido, só com as skills instaladas. É uma aproximação: o acionamento
        nativo de cada plataforma pode diferir e deve ser registrado à parte
        com "metodo": "nativo".
    python scripts/avaliar_roteamento.py pontuar RESPOSTAS.json [--minimo 0.9]
        Pontua respostas no formato
        [{"id": "...", "resposta": "govbr-x ou nenhuma", "plataforma": "...",
          "modelo": "...", "data": "AAAA-MM-DD", "metodo": "prompt|nativo"}].

Caso com skill esperada ainda não instalada usa "enquanto_ausente", quando há;
sem isso, fica fora da pontuação e aparece como não avaliável. Acurácia não é
aprovação: é uma medida para comparar versões das descrições.
"""
import argparse
import json
import re
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "nucleo" / "scripts"))

import contrato_saida  # noqa: E402

NENHUMA = "nenhuma"
LIMIAR_VIZINHANCA = 0.06
MINIMO_CASOS_POR_SKILL = 2
MINIMO_CASOS_NENHUMA = 3
PADRAO_GATILHO = re.compile(r"\(use (govbr-[a-z0-9-]+)\)")
PALAVRAS_VAZIAS = set("""
para pelo pela pelos pelas como com sem uma umas uns que quando onde qual quais
este esta estes estas esse essa esses essas isso isto nao não usar use mais
servico serviço publico público publicos públicos brasileiros brasileiro
entre sobre desde ate até cada todo toda todos todas seus suas dele dela
""".split())


def ler_frontmatter(caminho):
    texto = caminho.read_text(encoding="utf-8")
    if not texto.startswith("---"):
        return {}
    bloco = texto.split("---", 2)[1]
    campos, chave, dobrado = {}, None, []
    for linha in bloco.splitlines():
        if chave and (linha.startswith("  ") or not linha.strip()):
            dobrado.append(linha.strip())
            continue
        if chave:
            campos[chave] = " ".join(p for p in dobrado if p)
            chave, dobrado = None, []
        m = re.match(r"^([a-z_]+):\s*(.*)$", linha)
        if not m:
            continue
        nome, valor = m.groups()
        if valor in (">", "|", ">-", "|-"):
            chave = nome
            continue
        if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
            valor = valor[1:-1]
        campos[nome] = valor
    if chave:
        campos[chave] = " ".join(p for p in dobrado if p)
    return campos


def skills_instaladas(raiz):
    resultado = {}
    for pasta in sorted((raiz / "skills").glob("*")):
        arquivo = pasta / "SKILL.md"
        if arquivo.is_file():
            campos = ler_frontmatter(arquivo)
            resultado[pasta.name] = campos.get("description", "")
    return resultado


def carregar(raiz):
    pasta = raiz / "avaliacoes"
    catalogo = json.loads((pasta / "catalogo.json").read_text(encoding="utf-8"))
    casos = json.loads((pasta / "roteamento-casos.json").read_text(encoding="utf-8"))
    return catalogo, casos


def alvo(caso, instaladas):
    """Skill que o caso espera hoje, ou None quando o caso ainda não é avaliável."""
    esperado = caso["esperado"]
    if esperado == NENHUMA or esperado in instaladas:
        return esperado
    reserva = caso.get("enquanto_ausente")
    if reserva and (reserva == NENHUMA or reserva in instaladas):
        return reserva
    return None


def tokens(texto):
    """Palavras de conteúdo da descrição, sem o gatilho negativo e sem o prefixo govbr."""
    texto = PADRAO_GATILHO.sub(" ", texto).replace("govbr-", " ")
    palavras = re.findall(r"[a-zà-ú]{4,}", texto.lower())
    return {p for p in palavras if p not in PALAVRAS_VAZIAS}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a | b else 0.0


def conferir_estatico(raiz):
    instaladas = skills_instaladas(raiz)
    catalogo, casos = carregar(raiz)
    planejadas = [p["nome"] for p in catalogo.get("planejadas", [])]
    conhecidas = set(instaladas) | set(planejadas)
    erros, avisos = [], []

    for nome in planejadas:
        if nome in instaladas:
            avisos.append(f"planejada_ja_instalada:{nome}")
    for nome, descricao in instaladas.items():
        for destino in PADRAO_GATILHO.findall(descricao):
            if destino == nome:
                erros.append(f"gatilho_negativo_aponta_para_si:{nome}")
            elif destino not in instaladas:
                erros.append(f"gatilho_negativo_para_skill_inexistente:{nome}->{destino}")

    ids = [c.get("id") for c in casos]
    for repetido in sorted(i for i, n in Counter(ids).items() if n > 1):
        erros.append(f"caso_repetido:{repetido}")
    for caso in casos:
        cid = caso.get("id", "?")
        if not caso.get("pedido"):
            erros.append(f"caso_sem_pedido:{cid}")
        if caso.get("esperado") not in conhecidas | {NENHUMA}:
            erros.append(f"caso_com_skill_desconhecida:{cid}->{caso.get('esperado')}")
        reserva = caso.get("enquanto_ausente")
        if reserva and reserva not in set(instaladas) | {NENHUMA}:
            erros.append(f"reserva_nao_instalada:{cid}->{reserva}")
        for vizinha in caso.get("vizinhas", []):
            if vizinha not in conhecidas:
                erros.append(f"vizinha_desconhecida:{cid}->{vizinha}")
            if vizinha == caso.get("esperado"):
                erros.append(f"vizinha_igual_a_esperada:{cid}")

    limite = catalogo.get("limite_skills_por_agente_copilot", 8)
    perfis = {}
    for perfil, membros in catalogo.get("perfis_agente", {}).items():
        if len(membros) > limite:
            erros.append(f"perfil_acima_do_limite:{perfil}:{len(membros)}>{limite}")
        for membro in membros:
            if membro not in conhecidas:
                erros.append(f"perfil_com_skill_desconhecida:{perfil}->{membro}")
        presentes = [m for m in membros if m in instaladas]
        perfis[perfil] = {"skills": len(membros), "instaladas": len(presentes),
                          "caracteres_de_descricao_instaladas": sum(len(instaladas[m]) for m in presentes)}

    contagem = Counter(c.get("esperado") for c in casos)
    for nome in sorted(conhecidas):
        if contagem[nome] < MINIMO_CASOS_POR_SKILL:
            avisos.append(f"poucos_casos:{nome}:{contagem[nome]}")
    if contagem[NENHUMA] < MINIMO_CASOS_NENHUMA:
        avisos.append(f"poucos_casos_sem_skill:{contagem[NENHUMA]}")

    pares = []
    separados = {frozenset((c["esperado"], v)) for c in casos for v in c.get("vizinhas", [])}
    toks = {n: tokens(d) for n, d in instaladas.items()}
    for a, b in combinations(sorted(instaladas), 2):
        similaridade = round(jaccard(toks[a], toks[b]), 3)
        if similaridade >= LIMIAR_VIZINHANCA:
            coberto = frozenset((a, b)) in separados
            pares.append({"par": [a, b], "similaridade": similaridade, "tem_caso": coberto})
            if not coberto:
                avisos.append(f"par_vizinho_sem_caso:{a}|{b}")

    avaliaveis = sum(1 for c in casos if alvo(c, instaladas) is not None)
    return contrato_saida.montar_saida(
        execution_status="concluido",
        validation_status="invalido" if erros else "valido",
        verification_status="nao_aplicavel", coverage_status="completa",
        blocking_issues=erros,
        next_action="Corrija os itens de blocking_issues no catálogo, nos casos ou nas descrições." if erros else "",
        dados={"skills_instaladas": len(instaladas), "skills_planejadas": len(planejadas),
               "casos": len(casos), "casos_avaliaveis_hoje": avaliaveis,
               "caracteres_de_descricao_instaladas": sum(len(d) for d in instaladas.values()),
               "perfis": perfis, "pares_vizinhos": pares, "avisos": sorted(avisos)})


def montar_prompt(raiz):
    instaladas = skills_instaladas(raiz)
    _, casos = carregar(raiz)
    linhas = [
        "# Escolha de skill",
        "",
        "Você tem as skills abaixo, cada uma com a descrição que o agente vê.",
        "Para cada pedido, responda qual skill acionaria antes de qualquer outra ação,",
        f'ou "{NENHUMA}" se nenhuma se aplica. Não explique.',
        "",
        "## Skills",
        "",
    ]
    linhas += [f"- `{nome}`: {descricao}" for nome, descricao in instaladas.items()]
    linhas += ["", "## Pedidos", ""]
    usados = [c for c in casos if alvo(c, instaladas) is not None]
    linhas += [f"- `{c['id']}`: {c['pedido']}" for c in usados]
    linhas += ["", "## Formato da resposta", "",
               'Uma lista JSON: [{"id": "...", "resposta": "nome-da-skill ou nenhuma"}].', ""]
    return "\n".join(linhas), len(usados)


def pontuar(raiz, respostas, minimo=None):
    instaladas = skills_instaladas(raiz)
    _, casos = carregar(raiz)
    por_id = {c["id"]: c for c in casos}
    alvos = {cid: alvo(c, instaladas) for cid, c in por_id.items()}
    avaliaveis = {cid for cid, a in alvos.items() if a is not None}
    grupos, desconhecidos = {}, []
    for r in respostas:
        if r.get("id") not in por_id:
            desconhecidos.append(r.get("id"))
            continue
        chave = (r.get("plataforma", "?"), r.get("modelo", "?"), r.get("metodo", "prompt"))
        grupos.setdefault(chave, {})[r["id"]] = (r.get("resposta") or "").strip()
    resultado_grupos, pendencias = [], []
    for (plataforma, modelo, metodo), respondidos in sorted(grupos.items()):
        acertos, confusoes, por_skill = 0, Counter(), {}
        indevidos = omissoes = 0
        for cid in sorted(avaliaveis & set(respondidos)):
            esperado, resposta = alvos[cid], respondidos[cid]
            certo = resposta == esperado
            acertos += certo
            estat = por_skill.setdefault(esperado, {"casos": 0, "acertos": 0})
            estat["casos"] += 1
            estat["acertos"] += certo
            if not certo:
                confusoes[f"{esperado}->{resposta}"] += 1
                indevidos += esperado == NENHUMA
                omissoes += resposta == NENHUMA
        avaliados = len(avaliaveis & set(respondidos))
        faltantes = sorted(avaliaveis - set(respondidos))
        acuracia = round(acertos / avaliados, 3) if avaliados else None
        if faltantes:
            pendencias.append(f"respostas_ausentes:{plataforma}/{modelo}/{metodo}")
        if minimo is not None and (acuracia is None or acuracia < minimo):
            pendencias.append(f"acuracia_abaixo_do_minimo:{plataforma}/{modelo}/{metodo}")
        resultado_grupos.append({
            "plataforma": plataforma, "modelo": modelo, "metodo": metodo,
            "avaliados": avaliados, "acertos": acertos, "acuracia": acuracia,
            "acionamento_indevido": indevidos, "omissao": omissoes,
            "confusoes": dict(confusoes.most_common()), "por_skill": por_skill,
            "faltantes": faltantes})
    if not grupos:
        pendencias.append("sem_respostas")
    completa = grupos and not any(p.startswith("respostas_ausentes") for p in pendencias)
    return contrato_saida.montar_saida(
        execution_status="concluido", validation_status="valido",
        verification_status="verificado" if completa else "parcialmente_verificado",
        coverage_status="completa" if completa else "parcial",
        blocking_issues=pendencias,
        next_action="Registre as respostas faltantes ou revise as descrições das skills confundidas." if pendencias else "",
        dados={"casos_avaliaveis": len(avaliaveis),
               "casos_nao_avaliaveis": sorted(set(por_id) - avaliaveis),
               "ids_desconhecidos": desconhecidos, "grupos": resultado_grupos})


def principal(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--raiz", default=str(RAIZ))
    sub = parser.add_subparsers(dest="comando", required=True)
    sub.add_parser("estatico")
    p = sub.add_parser("prompt")
    p.add_argument("--saida", required=True)
    p = sub.add_parser("pontuar")
    p.add_argument("respostas")
    p.add_argument("--minimo", type=float)
    for nome in ("estatico", "prompt", "pontuar"):
        sub.choices[nome].add_argument("--modo", choices=contrato_saida.MODOS, default="estrito")
    args = parser.parse_args(argv)
    raiz = Path(args.raiz).resolve()
    if args.comando == "estatico":
        resultado = conferir_estatico(raiz)
    elif args.comando == "prompt":
        texto, usados = montar_prompt(raiz)
        Path(args.saida).write_text(texto, encoding="utf-8")
        resultado = contrato_saida.montar_saida(
            execution_status="concluido", validation_status="valido",
            verification_status="nao_aplicavel", coverage_status="completa",
            dados={"arquivo": Path(args.saida).name, "pedidos": usados})
    else:
        try:
            respostas = json.loads(Path(args.respostas).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            resultado = contrato_saida.montar_saida(
                execution_status="falhou", validation_status="invalido",
                verification_status="erro", blocking_issues=["respostas_ilegiveis"],
                next_action="Informe uma lista JSON de respostas.")
        else:
            resultado = pontuar(raiz, respostas, args.minimo)
    return contrato_saida.imprimir(resultado, modo=args.modo, exigir_verificacao=False)


if __name__ == "__main__":
    sys.exit(principal())
