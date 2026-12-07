"""Confere um CSV do Portal da Transparência, baixado ou fornecido pelo servidor.

Lê o arquivo por streaming, sem levar linhas à conversa:
  - codificação (UTF-8, UTF-8 com BOM ou ISO-8859-1) e separador, pelo cabeçalho;
  - campos entre aspas com quebra de linha contam como um registro só;
  - registro com número de campos diferente do cabeçalho vai para rejeitadas.csv, com
    o número do registro e a linha física, e nunca é descartado em silêncio;
  - colunas de valor (nome começando por "Valor" ou indicadas com --valor) são somadas
    em decimal, com vírgula decimal convertida, negativos contados e texto não numérico
    contado à parte; --agrupar dá as somas por uma coluna;
  - avisos de leitura: estágios da despesa em colunas separadas, liquidação sem valor,
    código de município SIAFI, competência diferente da referência, colunas com dado
    pessoal e cadastro de sanções que exige conferência de vigência.

Uso:
    python conferir_csv.py ARQUIVO.csv --pasta PROJETO [--agrupar COLUNA] [--valor COLUNA]
    python conferir_csv.py PACOTE.zip --pasta PROJETO      (confere cada CSV do ZIP)

Grava em PROJETO: validacao.md, conferencia.json e, se houver, rejeitadas.csv.
Os totais são de conferência da extração; cruzamento e indicador ficam com a govbr-dados.
"""
import argparse
import codecs
import csv
import io
import json
import re
import sys
import zipfile
from decimal import Decimal
from pathlib import Path

import contrato_saida
import transparencia_comum as tc

csv.field_size_limit(10_000_000)
AMOSTRA = 65536
SEPARADORES = (";", ",", "\t", "|")
ESTAGIOS = (("empenhad", "empenhado"), ("liquidad", "liquidado"), ("restos a pagar", "restos_a_pagar"),
            ("pago", "pago"))
# Colunas que podem identificar pessoa física (favorecido e sancionado podem ser PF).
PESSOAS = {"favorecido", "beneficiario", "servidor", "portador", "sancionado", "pessoa", "titular",
           "pensionista", "militar", "viajante", "proponente", "participante", "vencedor", "emitente",
           "destinatario", "fornecedor", "contratado"}
CPF_MASCARADO = re.compile(r"\*{3}\.\d{3}\.\d{3}-\*{2}")


def detectar_codificacao(inicio):
    if inicio.startswith(codecs.BOM_UTF8):
        return "utf-8-sig"
    # Até 3 bytes finais podem ser um caractere multibyte cortado pela amostra.
    for corte in range(0, 4):
        try:
            inicio[:len(inicio) - corte].decode("utf-8")
            return "utf-8"
        except UnicodeDecodeError:
            continue
    return "latin-1"


def detectar_separador(linha):
    fora, contagem, aspas = [], {s: 0 for s in SEPARADORES}, False
    for c in linha:
        if c == '"':
            aspas = not aspas
        elif not aspas and c in contagem:
            contagem[c] += 1
    sep = max(SEPARADORES, key=lambda s: contagem[s])
    return sep if contagem[sep] else ";"


def _abrir(fonte):
    """fonte: Path de arquivo ou (zipfile.ZipFile, nome_membro). Devolve stream binário."""
    if isinstance(fonte, tuple):
        return fonte[0].open(fonte[1])
    return open(fonte, "rb")


def _papel_coluna(nome):
    n = tc.normalizar(nome)
    palavras = set(n.split())
    papeis = []
    if (n.startswith("valor") or n.startswith("vl ")) and "conversao" not in n:
        papeis.append("valor")
        for trecho, estagio in ESTAGIOS:
            if trecho in n:
                papeis.append(f"estagio:{estagio}")
                break
    if (palavras & {"cpf", "nis"} or palavras & PESSOAS or n in ("favorecido", "codigo favorecido")
            or ("nome" in palavras and palavras & PESSOAS)):
        papeis.append("pessoal")
    return papeis


def conferir(fonte, nome, *, valores=(), agrupar=None, rejeitadas=None, limite_grupos=500):
    """Lê a fonte e devolve o resumo da conferência (dicionário serializável).
    rejeitadas: caminho do CSV onde gravar os registros fora do padrão (opcional)."""
    with _abrir(fonte) as bruto:
        inicio = bruto.read(AMOSTRA)
    codificacao = detectar_codificacao(inicio)
    resumo = _ler(fonte, nome, codificacao, valores, agrupar, rejeitadas, limite_grupos)
    if resumo.get("_trocar_codificacao"):
        # UTF-8 na amostra e byte inválido adiante: relê tudo em ISO-8859-1.
        resumo = _ler(fonte, nome, "latin-1", valores, agrupar, rejeitadas, limite_grupos)
        resumo["avisos"].append({"rotulo": "codificacao_inconsistente",
                                 "detalhe": "início em UTF-8 e bytes inválidos adiante; lido em ISO-8859-1"})
        resumo["pendencias"].append("codificacao_inconsistente")
    return resumo


def _ler(fonte, nome, codificacao, valores, agrupar, caminho_rejeitadas, limite_grupos):
    resumo = {"arquivo": nome, "codificacao": codificacao, "separador": None, "colunas": [],
              "registros_lidos": 0, "registros_validos": 0, "registros_rejeitados": 0,
              "linhas_vazias": 0, "rejeitados_amostra": [], "somas": {}, "grupos": {},
              "avisos": [], "pendencias": []}
    rej_arquivo = rej_escritor = None
    with _abrir(fonte) as bruto:
        texto = io.TextIOWrapper(bruto, encoding=codificacao, errors="strict", newline="")
        try:
            primeira = texto.readline()
            sep = detectar_separador(primeira)
            resumo["separador"] = sep
            cab = next(csv.reader([primeira], delimiter=sep), [])
            cab = [c.strip() for c in cab]
            if not cab or not any(cab):
                resumo["pendencias"].append("arquivo_sem_cabecalho")
                return resumo
            resumo["colunas"] = cab
            papeis = {c: _papel_coluna(c) for c in cab}
            automaticas = [c for c in cab if "valor" in papeis[c]]
            nao_somadas = [c for c in automaticas if "unitario" in tc.normalizar(c)]
            if any("convertid" in tc.normalizar(c) for c in cab):
                nao_somadas += [c for c in automaticas if "original" in tc.normalizar(c)]
            if nao_somadas:
                resumo["avisos"].append({"rotulo": "colunas_de_valor_nao_somadas",
                                         "detalhe": {"colunas": nao_somadas,
                                                     "motivo": "valor unitário não é total; valor original pode "
                                                               "estar em moeda estrangeira (use a coluna convertida "
                                                               "para R$). Some com --valor só se fizer sentido"}})
            pedidas = [c for c in valores if c in cab and (c not in automaticas or c in nao_somadas)]
            col_valor = [c for c in automaticas if c not in nao_somadas] + pedidas
            faltam = [c for c in valores if c not in cab]
            if faltam:
                resumo["pendencias"].append("coluna_de_valor_inexistente")
                resumo["avisos"].append({"rotulo": "coluna_de_valor_inexistente", "detalhe": faltam})
            if agrupar and agrupar not in cab:
                resumo["pendencias"].append("coluna_de_agrupamento_inexistente")
                agrupar = None
            idx = {c: i for i, c in enumerate(cab)}
            somas = {c: {"soma": Decimal(0), "validos": 0, "vazios": 0, "nao_numericos": 0,
                         "negativos": 0, "soma_negativos": Decimal(0)} for c in col_valor}
            grupos, grupos_excedidos = {}, False
            comp = next((c for c in cab if tc.normalizar(c) == "mes competencia"), None)
            ref = next((c for c in cab if tc.normalizar(c) == "mes referencia"), None)
            dif_comp_ref = 0
            mascarados = 0
            extra = next((c for c in cab if tc.normalizar(c) == "extraorcamentario"), None)
            extra_somas = {c: Decimal(0) for c in col_valor}
            extra_registros = 0
            leitor = csv.reader(texto, delimiter=sep)
            consumidas = 0
            for registro in leitor:
                # Linha física do início do registro: cabeçalho + linhas já lidas + 1.
                inicio_reg = consumidas + 2
                consumidas = leitor.line_num
                if not registro or (len(registro) == 1 and not registro[0].strip()):
                    resumo["linhas_vazias"] += 1
                    continue
                resumo["registros_lidos"] += 1
                if len(registro) != len(cab):
                    resumo["registros_rejeitados"] += 1
                    if len(resumo["rejeitados_amostra"]) < 20:
                        resumo["rejeitados_amostra"].append(
                            {"registro": resumo["registros_lidos"], "linha_fisica": inicio_reg,
                             "campos": len(registro), "esperado": len(cab)})
                    if caminho_rejeitadas is not None:
                        if rej_escritor is None:
                            Path(caminho_rejeitadas).parent.mkdir(parents=True, exist_ok=True)
                            rej_arquivo = open(caminho_rejeitadas, "w", encoding="utf-8", newline="")
                            rej_escritor = csv.writer(rej_arquivo, delimiter=";")
                            rej_escritor.writerow(["arquivo", "registro", "linha_fisica", "campos", "esperado", "conteudo"])
                        rej_escritor.writerow([nome, resumo["registros_lidos"], inicio_reg, len(registro), len(cab),
                                               sep.join(registro)])
                    continue
                resumo["registros_validos"] += 1
                if comp and ref and registro[idx[comp]] != registro[idx[ref]]:
                    dif_comp_ref += 1
                if resumo["registros_validos"] <= 5000:
                    mascarados += sum(1 for v in registro if CPF_MASCARADO.fullmatch(v.strip()))
                eh_extra = bool(extra) and tc.normalizar(registro[idx[extra]]) == "sim"
                extra_registros += eh_extra
                chave_grupo = registro[idx[agrupar]].strip() if agrupar else None
                for c in col_valor:
                    s = somas[c]
                    bruto_v = registro[idx[c]].strip()
                    if not bruto_v:
                        s["vazios"] += 1
                        continue
                    v = tc.numero_br(bruto_v)
                    if v is None:
                        s["nao_numericos"] += 1
                        continue
                    s["validos"] += 1
                    s["soma"] += v
                    if eh_extra:
                        extra_somas[c] += v
                    if v < 0:
                        s["negativos"] += 1
                        s["soma_negativos"] += v
                    if agrupar:
                        if chave_grupo not in grupos and len(grupos) >= limite_grupos:
                            grupos_excedidos = True
                            continue
                        g = grupos.setdefault(chave_grupo, {})
                        g[c] = g.get(c, Decimal(0)) + v
                if agrupar:
                    g = grupos.get(chave_grupo)
                    if g is not None:
                        g["_registros"] = g.get("_registros", 0) + 1
        except UnicodeDecodeError:
            if codificacao == "utf-8":
                return {"_trocar_codificacao": True}
            raise
        except csv.Error as erro:
            resumo["pendencias"].append("csv_ilegivel")
            resumo["avisos"].append({"rotulo": "csv_ilegivel", "detalhe": str(erro)[:200]})
            return resumo
        finally:
            if rej_arquivo is not None:
                rej_arquivo.close()
    resumo["somas"] = {c: {k: (str(v) if isinstance(v, Decimal) else v) for k, v in s.items()}
                       for c, s in somas.items()}
    if agrupar:
        resumo["grupos"] = {"coluna": agrupar, "excedeu_limite": grupos_excedidos,
                            "valores": {k: {c: (str(v) if isinstance(v, Decimal) else v) for c, v in g.items()}
                                        for k, g in sorted(grupos.items())}}
        if grupos_excedidos:
            resumo["pendencias"].append("grupos_acima_do_limite")
    if extra and extra_registros:
        resumo["extraorcamentario"] = {"coluna": extra, "registros": extra_registros,
                                       "somas": {c: str(v) for c, v in extra_somas.items()}}
        resumo["avisos"].append({"rotulo": "extraorcamentario_misturado",
                                 "detalhe": f"{extra_registros} registro(s) extraorçamentários entram nas somas; "
                                            "separe-os antes de falar em despesa orçamentária paga"})
    _avisos(resumo, nome, cab, papeis, col_valor, somas, dif_comp_ref, mascarados, comp, ref)
    return resumo


def _avisos(resumo, nome, cab, papeis, col_valor, somas, dif_comp_ref, mascarados, comp, ref):
    av, pend = resumo["avisos"], resumo["pendencias"]
    if resumo["registros_lidos"] == 0:
        av.append({"rotulo": "arquivo_sem_registros", "detalhe": "só o cabeçalho; ausência de registro no período"})
    if resumo["registros_rejeitados"]:
        pend.append("registros_fora_do_padrao")
        av.append({"rotulo": "registros_fora_do_padrao",
                   "detalhe": f"{resumo['registros_rejeitados']} registro(s) com número de campos diferente do "
                              "cabeçalho; fora das somas e listados em rejeitadas.csv para revisão"})
    for c, s in somas.items():
        if s["nao_numericos"]:
            pend.append("valores_nao_numericos")
            av.append({"rotulo": "valores_nao_numericos", "detalhe": f"{c}: {s['nao_numericos']} valor(es)"})
        if s["negativos"]:
            av.append({"rotulo": "valores_negativos",
                       "detalhe": f"{c}: {s['negativos']} negativo(s), somando {tc.brl(s['soma_negativos'])}; "
                                  "anulações e estornos entram na soma, não são descartados"})
    estagios = sorted({p.split(":")[1] for c in cab for p in papeis[c] if p.startswith("estagio:")})
    if len(estagios) > 1:
        av.append({"rotulo": "estagios_em_colunas_separadas",
                   "detalhe": f"{', '.join(estagios)}: estágios do mesmo gasto; nunca somar entre si"})
    if "restos_a_pagar" in estagios:
        av.append({"rotulo": "restos_a_pagar_separados",
                   "detalhe": "restos a pagar pagos são despesa de exercícios anteriores paga no período"})
    nome_n = tc.normalizar(nome)
    if nome_n.endswith("liquidacao csv") and not col_valor:
        av.append({"rotulo": "liquidacao_sem_valor",
                   "detalhe": "o valor liquidado está em Liquidacao_EmpenhosImpactados.csv"})
    if any("municipio siafi" in tc.normalizar(c) for c in cab):
        av.append({"rotulo": "codigo_municipio_siafi",
                   "detalhe": "código SIAFI não é o código IBGE; junção com IBGE exige tabela de correspondência"})
    if comp and ref and dif_comp_ref:
        av.append({"rotulo": "referencia_diferente_da_competencia",
                   "detalhe": f"{dif_comp_ref} registro(s) com mês de referência diferente da competência "
                              "(parcelas retroativas): defina a regra antes de somar"})
    pessoais = [c for c in cab if "pessoal" in papeis[c]]
    if pessoais or mascarados:
        av.append({"rotulo": "dados_pessoais",
                   "detalhe": {"colunas": pessoais, "cpf_mascarado_nas_primeiras_linhas": mascarados,
                               "regra": "não levar linhas à conversa; minimizar.py antes de compartilhar"}})
    if any("data final sancao" in tc.normalizar(c) for c in cab):
        av.append({"rotulo": "sancoes_exigem_vigencia",
                   "detalhe": "presença no cadastro não é sanção vigente; use sancoes.py com a data de referência"})


def _md_resumo(resumos):
    linhas = ["# Conferência dos arquivos", ""]
    for r in resumos:
        linhas += [f"## {r['arquivo']}", "",
                   f"- Codificação {r['codificacao']}, separador `{r['separador']}`, {len(r['colunas'])} colunas.",
                   f"- Registros lidos {r['registros_lidos']}, válidos {r['registros_validos']}, "
                   f"fora do padrão {r['registros_rejeitados']}, linhas vazias {r['linhas_vazias']}."]
        for c, s in r["somas"].items():
            linhas.append(f"- Soma de `{c}`: {tc.brl(Decimal(s['soma']))} em {s['validos']} valores "
                          f"({s['negativos']} negativos, {s['vazios']} vazios, {s['nao_numericos']} não numéricos).")
        for a in r["avisos"]:
            linhas.append(f"- Aviso `{a['rotulo']}`: {json.dumps(a['detalhe'], ensure_ascii=False)}")
        if r["pendencias"]:
            linhas.append(f"- Pendências: {', '.join(sorted(set(r['pendencias'])))}.")
        linhas.append("")
    linhas.append("Somas sem os registros fora do padrão. Totais de conferência da extração, não indicador.")
    return "\n".join(linhas) + "\n"


def conferir_caminho(caminho, pasta, *, valores=(), agrupar=None):
    """Confere um CSV ou cada CSV de um ZIP. Devolve a lista de resumos."""
    caminho, pasta = Path(caminho), Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    rejeitadas = pasta / "rejeitadas.csv"
    rejeitadas.unlink(missing_ok=True)
    resumos = []
    if zipfile.is_zipfile(caminho):
        with zipfile.ZipFile(caminho) as z:
            membros = [n for n in z.namelist() if n.lower().endswith((".csv", ".txt")) and not n.endswith("/")]
            if not membros:
                return [{"arquivo": caminho.name, "pendencias": ["zip_sem_csv"], "avisos": [], "somas": {},
                         "colunas": [], "registros_lidos": 0, "registros_validos": 0,
                         "registros_rejeitados": 0, "linhas_vazias": 0, "codificacao": None, "separador": None}]
            for membro in membros:
                resumos.append(conferir((z, membro), membro, valores=valores, agrupar=agrupar,
                                        rejeitadas=_rej_por_membro(rejeitadas, membro, len(membros))))
    else:
        resumos.append(conferir(caminho, caminho.name, valores=valores, agrupar=agrupar, rejeitadas=rejeitadas))
    (pasta / "validacao.md").write_text(_md_resumo(resumos), encoding="utf-8")
    (pasta / "conferencia.json").write_text(json.dumps(resumos, ensure_ascii=False, indent=1) + "\n",
                                            encoding="utf-8")
    return resumos


def _rej_por_membro(base, membro, total):
    if total == 1:
        return base
    return base.with_name(f"rejeitadas_{tc.nome_seguro(Path(membro).stem)}.csv")


def saida_de(resumos, coverage="desconhecida", dados_extra=None, pendencias_extra=()):
    pendencias = sorted({p for r in resumos for p in r["pendencias"]} | set(pendencias_extra))
    invalido = any(p in pendencias for p in ("registros_fora_do_padrao", "csv_ilegivel", "arquivo_sem_cabecalho",
                                             "valores_nao_numericos", "codificacao_inconsistente"))
    partes = []
    if "registros_fora_do_padrao" in pendencias:
        partes.append("Revise rejeitadas.csv; declare na entrega os registros fora do padrão e os totais com e "
                      "sem eles. Não descarte linhas sem dizer.")
    if "periodo_em_curso" in pendencias:
        partes.append("O período ainda não terminou: trate o total como parcial e baixe de novo depois do fechamento.")
    if "arquivo_nao_corresponde_ao_pedido" in pendencias:
        partes.append("O nome do arquivo não corresponde ao conjunto e ao período pedidos: confirme com o servidor.")
    if pendencias and not partes:
        partes.append("Leia os avisos de validacao.md e resolva as pendências antes de usar os números.")
    proxima = " ".join(partes)
    return contrato_saida.montar_saida(
        execution_status="concluido_com_pendencias" if pendencias else "concluido",
        validation_status="invalido" if invalido else "valido",
        verification_status="parcialmente_verificado" if pendencias else "verificado",
        coverage_status=coverage, blocking_issues=pendencias, next_action=proxima,
        dados={"arquivos": [{k: v for k, v in r.items() if k not in ("rejeitados_amostra",)} for r in resumos],
               "rejeitados_amostra": [x for r in resumos for x in r.get("rejeitados_amostra", [])][:20],
               **(dados_extra or {})})


def principal(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("arquivo")
    parser.add_argument("--pasta", required=True)
    parser.add_argument("--valor", action="append", default=[], help="coluna de valor; repetível")
    parser.add_argument("--agrupar", help="coluna para somas por grupo")
    parser.add_argument("--modo", choices=contrato_saida.MODOS, default="diagnostico")
    args = parser.parse_args(argv)
    caminho = Path(args.arquivo)
    if not caminho.is_file():
        resultado = contrato_saida.montar_saida(
            execution_status="falhou", validation_status="nao_verificado", verification_status="erro",
            blocking_issues=["arquivo_inexistente"], next_action="Informe o caminho do CSV ou do ZIP.")
        return contrato_saida.imprimir(resultado, modo=args.modo)
    resumos = conferir_caminho(caminho, args.pasta, valores=args.valor, agrupar=args.agrupar)
    pasta = Path(args.pasta)
    pessoal = any(a["rotulo"] == "dados_pessoais" for r in resumos for a in r["avisos"])
    nomes = ["validacao.md", "conferencia.json"] + sorted(p.name for p in pasta.glob("rejeitadas*.csv"))
    tc.registrar_saidas(pasta, nomes, f"transparencia-conferencia-{tc.nome_seguro(caminho.name)}",
                        "pessoal" if pessoal else "nao_informada")
    return contrato_saida.imprimir(saida_de(resumos), modo=args.modo)


if __name__ == "__main__":
    sys.exit(principal())
