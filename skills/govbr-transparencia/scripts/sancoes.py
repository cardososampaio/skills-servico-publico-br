"""Confere a vigência das sanções do CEIS ou do CNEP numa data de referência.

Presença no cadastro não é sanção vigente: o arquivo do dia traz sanções vencidas e
sanções sem data final. O script classifica cada sanção pela data de início e pela
data final na data de referência e, para os CPF ou CNPJ pedidos, devolve a situação
de cada um, com categoria, abrangência, esfera e órgão sancionador. Não decide o
alcance jurídico da abrangência: isso vai à revisão humana.

Aceita o CSV ou o ZIP do download oficial (ceis, cnep) e o dados.json gravado por
api.py nas consultas ceis e cnep. CNPJ é comparado também pela raiz (8 dígitos), porque
a sanção pode estar registrada em outro estabelecimento da mesma empresa.

Uso:
    python sancoes.py ARQUIVO --data-referencia 2026-12-08 --codigos 11222333000181,22333444000181
        --pasta PROJETO [--data-arquivo 2026-11-30]

Grava em PROJETO: sancoes_vigencia.csv (só os registros dos códigos pedidos) e
sancoes_vigencia.md. À conversa vão só a situação por código e as contagens.
"""
import argparse
import csv
import io
import json
import re
import sys
import zipfile
from collections import Counter
from datetime import date
from pathlib import Path

import contrato_saida
import transparencia_comum as tc

COLUNAS_CSV = {
    "codigo": "CPF OU CNPJ DO SANCIONADO", "nome": "NOME DO SANCIONADO", "cadastro": "CADASTRO",
    "categoria": "CATEGORIA DA SANÇÃO", "inicio": "DATA INÍCIO SANÇÃO", "fim": "DATA FINAL SANÇÃO",
    "abrangencia": "ABRAGÊNCIA DA SANÇÃO", "orgao": "ÓRGÃO SANCIONADOR", "esfera": "ESFERA ÓRGÃO SANCIONADOR",
    "uf": "UF ÓRGÃO SANCIONADOR", "id": "CÓDIGO DA SANÇÃO", "tipo_pessoa": "TIPO DE PESSOA",
}
SITUACOES = ("vigente", "prazo_indeterminado", "sem_data_final", "sem_prazo_por_natureza", "futura", "encerrada",
             "data_invalida")
# Categorias do CNEP sem prazo por natureza (observadas em 7/12/2026): não têm data final e não são impedimento
# com vigência; vão à revisão como registro, sem gerar pendência de data.
NATUREZA_SEM_PRAZO = ("multa", "publicacao extraordinaria", "perdimento de bens")
PERMANENTES = ("sem prazo", "dissolucao compulsoria")


def _texto(item, *chaves):
    for chave in chaves:
        atual = item
        for parte in chave.split("."):
            atual = atual.get(parte) if isinstance(atual, dict) else None
        if atual not in (None, ""):
            return str(atual)
    return ""


def _de_api(item):
    codigo = _texto(item, "sancionado.codigoFormatado", "pessoa.cnpjFormatado", "pessoa.cpfFormatado")
    return {"codigo": tc.so_digitos(codigo), "nome": _texto(item, "sancionado.nome", "pessoa.nome"),
            "cadastro": _texto(item, "cadastro") or "API", "categoria": _texto(item, "tipoSancao.descricaoResumida"),
            "inicio": _texto(item, "dataInicioSancao"), "fim": _texto(item, "dataFimSancao"),
            "abrangencia": _texto(item, "abrangenciaDefinidaDecisaoJudicial"),
            "orgao": _texto(item, "orgaoSancionador.nome"), "esfera": _texto(item, "orgaoSancionador.esfera"),
            "uf": _texto(item, "orgaoSancionador.siglaUf"), "id": _texto(item, "id"),
            "tipo_pessoa": "F" if _texto(item, "pessoa.cpfFormatado") else "J"}


def ler_registros(caminho):
    """Devolve (registros, origem). Cada registro é um dicionário com as chaves de COLUNAS_CSV."""
    caminho = Path(caminho)
    if caminho.suffix.lower() == ".json":
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        if isinstance(dados, dict):
            dados = dados.get("registros", [])
        return [_de_api(x) for x in dados if isinstance(x, dict)], "api"
    if zipfile.is_zipfile(caminho):
        with zipfile.ZipFile(caminho) as z:
            membros = [n for n in z.namelist() if n.lower().endswith(".csv")]
            if len(membros) != 1:
                raise tc.ErroTransparencia("zip_inesperado", f"{len(membros)} CSV no ZIP")
            bruto = z.read(membros[0])
    else:
        bruto = caminho.read_bytes()
    try:
        texto = bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = bruto.decode("latin-1")
    leitor = csv.DictReader(io.StringIO(texto, newline=""), delimiter=";")
    cab = [c.strip() for c in (leitor.fieldnames or [])]
    faltam = [c for c in ("codigo", "inicio", "fim") if COLUNAS_CSV[c] not in cab]
    if faltam:
        raise tc.ErroTransparencia("colunas_de_sancao_ausentes", ", ".join(COLUNAS_CSV[c] for c in faltam))
    registros, irregulares = [], 0
    for linha in leitor:
        if None in linha or any(v is None for v in linha.values()):
            irregulares += 1
            continue
        linha = {k.strip(): (v or "").strip() for k, v in linha.items()}
        reg = {chave: linha.get(coluna, "") for chave, coluna in COLUNAS_CSV.items()}
        reg["codigo"] = tc.so_digitos(reg["codigo"])
        registros.append(reg)
    if irregulares:
        raise tc.ErroTransparencia("registros_fora_do_padrao", f"{irregulares} linha(s); confira com conferir_csv.py")
    return registros, "download"


def classificar(reg, referencia):
    inicio, fim = tc.data_br(reg["inicio"]), tc.data_br(reg["fim"])
    fim_invalido = bool(reg["fim"]) and fim is None and tc.normalizar(reg["fim"]) != "sem informacao"
    if (reg["inicio"] and inicio is None) or fim_invalido:
        return "data_invalida"
    if inicio and inicio > referencia:
        return "futura"
    if fim is None:
        categoria = tc.normalizar(reg["categoria"])
        if any(t in categoria for t in PERMANENTES):
            return "prazo_indeterminado"
        if any(categoria.startswith(t) for t in NATUREZA_SEM_PRAZO):
            return "sem_prazo_por_natureza"
        return "sem_data_final"
    if fim < referencia:
        return "encerrada"
    return "vigente"


def chaves_do_codigo(codigo):
    """Formas de comparar: exata (com zeros à esquerda recompostos) e raiz do CNPJ."""
    d = tc.so_digitos(codigo)
    raiz = d.zfill(14)[:8] if len(d) in (13, 14) else None
    return formas_do_codigo(d), raiz


def formas_do_codigo(d):
    """O cadastro traz códigos com 7 a 9 dígitos (zeros à esquerda perdidos): compara as formas completas."""
    formas = {d}
    if len(d) < 11:
        formas |= {d.zfill(11), d.zfill(14)}
    elif len(d) < 14:
        formas.add(d.zfill(14))
    return formas


def situacao_do_codigo(classes):
    if not classes:
        return "ausente_no_arquivo"
    if {"vigente", "prazo_indeterminado"} & classes:
        return "com_sancao_vigente"
    if {"sem_data_final", "data_invalida"} & classes:
        return "a_conferir"
    if "futura" in classes:
        return "sancao_futura"
    if "sem_prazo_por_natureza" in classes:
        return "registro_sem_prazo_de_vigencia"
    return "so_sancoes_encerradas"


def validar_codigo(texto):
    """Devolve os dígitos do CPF (11) ou CNPJ (14) com dígito verificador válido, ou None."""
    d = tc.so_digitos(texto)
    if len(d) == 11 and len(set(d)) > 1:
        for n in (9, 10):
            soma = sum(int(d[i]) * (n + 1 - i) for i in range(n))
            if (soma * 10 % 11) % 10 != int(d[n]):
                return None
        return d
    if len(d) == 14 and len(set(d)) > 1:
        for n in (12, 13):
            pesos = list(range(n - 7, 1, -1)) + list(range(9, 1, -1))
            resto = sum(int(d[i]) * pesos[i] for i in range(n)) % 11
            if (0 if resto < 2 else 11 - resto) != int(d[n]):
                return None
        return d
    return None


def separar_codigos(texto):
    """Aceita vírgula, ponto e vírgula, espaço ou quebra de linha. Devolve (válidos, inválidos)."""
    validos, invalidos = [], []
    for parte in re.split(r"[,;\s]+", texto or ""):
        if not parte.strip():
            continue
        codigo = validar_codigo(parte)
        (validos if codigo else invalidos).append(codigo or parte.strip()[:20])
    return validos, invalidos


def conferir(caminho, referencia, codigos, pasta, data_arquivo=None, invalidos=()):
    registros, origem = ler_registros(caminho)
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    nome = Path(caminho).name
    m = re.match(r"(\d{8})_", nome)
    if data_arquivo is None and not m and zipfile.is_zipfile(caminho):
        with zipfile.ZipFile(caminho) as z:
            m = next((re.match(r"(\d{8})_", Path(n).name) for n in z.namelist()
                      if re.match(r"\d{8}_", Path(n).name)), None)
    if data_arquivo is None and m:
        data_arquivo = tc.data_br(m.group(1))
    if data_arquivo is None and origem == "api":
        datas = {tc.data_br(x) for x in _datas_referencia_api(caminho)} - {None}
        data_arquivo = max(datas) if datas else None
    contagem = Counter(classificar(r, referencia) for r in registros)
    cadastros = sorted({r["cadastro"] for r in registros if r["cadastro"]})
    por_codigo, linhas_saida = {}, []
    for pedido in codigos:
        exatas, raiz = chaves_do_codigo(pedido)
        achados = []
        for r in registros:
            if exatas & formas_do_codigo(r["codigo"]):
                achados.append((r, "exata"))
            elif raiz and len(r["codigo"]) in (13, 14) and r["codigo"].zfill(14)[:8] == raiz:
                achados.append((r, "mesma_raiz_outro_estabelecimento"))
        classes, classes_raiz = set(), set()
        detalhes = []
        for r, forma in achados:
            classe = classificar(r, referencia)
            (classes if forma == "exata" else classes_raiz).add(classe)
            detalhe = {"sancao": r["id"], "cadastro": r["cadastro"], "comparacao": forma, "situacao": classe,
                       "categoria": r["categoria"], "inicio": r["inicio"], "fim": r["fim"] or "sem data final",
                       "abrangencia": r["abrangencia"] or "não informada", "orgao": r["orgao"],
                       "esfera": r["esfera"], "uf": r["uf"]}
            detalhes.append(detalhe)
            linhas_saida.append({"codigo_pedido": tc.so_digitos(pedido), "codigo_registro": r["codigo"],
                                 "nome": r["nome"], **detalhe})
        situacao = situacao_do_codigo(classes)
        if not classes and {"vigente", "prazo_indeterminado", "sem_data_final", "data_invalida"} & classes_raiz:
            situacao = "sancao_so_em_outro_estabelecimento"
        por_codigo[tc.so_digitos(pedido)] = {"situacao": situacao, "registros": detalhes}
    _gravar(pasta, linhas_saida, por_codigo, referencia, data_arquivo, nome, cadastros)
    avisos, pendencias = [], []
    if invalidos:
        pendencias.append("codigo_invalido")
        avisos.append({"rotulo": "codigo_invalido",
                       "detalhe": f"{len(invalidos)} código(s) sem 11 ou 14 dígitos ou com dígito verificador "
                                  "inválido não foram conferidos"})
    if not codigos:
        pendencias.append("nenhum_codigo_valido")
    if data_arquivo is None:
        pendencias.append("data_do_arquivo_desconhecida")
    elif data_arquivo > referencia:
        pendencias.append("arquivo_posterior_a_referencia")
        avisos.append({"rotulo": "arquivo_posterior_a_referencia",
                       "detalhe": f"arquivo de {data_arquivo.isoformat()}, referência {referencia.isoformat()}: o "
                                  "cadastro de hoje não guarda todas as sanções já encerradas, e a ausência nele "
                                  "não mostra a situação na data passada"})
    elif data_arquivo < referencia:
        avisos.append({"rotulo": "arquivo_anterior_a_referencia",
                       "detalhe": f"arquivo de {data_arquivo.isoformat()}, referência {referencia.isoformat()}: "
                                  "baixe o cadastro do dia antes de decidir"})
    if any(v["situacao"] == "ausente_no_arquivo" for v in por_codigo.values()):
        avisos.append({"rotulo": "ausencia_so_neste_cadastro",
                       "detalhe": f"ausência vale só para {', '.join(cadastros) or 'este arquivo'}, nesta data e se "
                                  "o arquivo for o cadastro completo; não prova inexistência de sanção"})
    outros = {"CEIS", "CNEP"} - {c.upper() for c in cadastros}
    if outros:
        avisos.append({"rotulo": "outros_cadastros_nao_consultados", "detalhe": sorted(outros)})
    if any(v["situacao"] == "a_conferir" for v in por_codigo.values()):
        pendencias.append("sancao_sem_data_final_a_conferir")
    if any(v["situacao"] == "sancao_so_em_outro_estabelecimento" for v in por_codigo.values()):
        pendencias.append("sancao_em_outro_estabelecimento_a_avaliar")
    if any(v["situacao"] == "registro_sem_prazo_de_vigencia" for v in por_codigo.values()) or \
            contagem.get("sem_prazo_por_natureza"):
        avisos.append({"rotulo": "sancao_sem_prazo_por_natureza",
                       "detalhe": "multa, publicação extraordinária e perdimento de bens não têm data final; "
                                  "não são impedimento com vigência, e o efeito vai à revisão jurídica"})
    if any(d["comparacao"] != "exata" for v in por_codigo.values() for d in v["registros"]):
        avisos.append({"rotulo": "sancao_em_outro_estabelecimento",
                       "detalhe": "há sanção registrada em CNPJ da mesma raiz; confira se alcança o fornecedor"})
    if contagem.get("encerrada"):
        avisos.append({"rotulo": "arquivo_traz_sancoes_encerradas",
                       "detalhe": f"{contagem['encerrada']} de {len(registros)} sanções do arquivo já terminaram "
                                  "na data de referência"})
    avisos.append({"rotulo": "abrangencia_exige_revisao",
                   "detalhe": "a situação considera só as datas; o alcance para o órgão contratante depende da "
                              "abrangência, da esfera e da norma, e vai à revisão jurídica"})
    return contrato_saida.montar_saida(
        execution_status="concluido_com_pendencias" if pendencias else "concluido",
        validation_status="valido", verification_status="parcialmente_verificado" if pendencias else "verificado",
        coverage_status="desconhecida", blocking_issues=pendencias,
        next_action=" ".join(PROXIMA[p] for p in pendencias if p in PROXIMA),
        dados={"arquivo": nome, "origem": origem, "cadastros": cadastros,
               "data_referencia": referencia.isoformat(),
               "data_arquivo": data_arquivo.isoformat() if data_arquivo else None,
               "registros_no_arquivo": len(registros), "situacao_das_sancoes": dict(contagem),
               "por_codigo": por_codigo, "avisos": avisos,
               "arquivos_gerados": ["sancoes_vigencia.csv", "sancoes_vigencia.md"]})


PROXIMA = {
    "codigo_invalido": "Corrija os códigos recusados (CPF com 11 dígitos, CNPJ com 14, dígito verificador válido) e rode de novo.",
    "nenhum_codigo_valido": "Informe ao menos um CPF ou CNPJ válido em --codigos.",
    "data_do_arquivo_desconhecida": "Informe a data do arquivo com --data-arquivo.",
    "arquivo_posterior_a_referencia": "Para data passada, use o cadastro publicado naquela data ou consulte o órgão "
                                      "sancionador; o arquivo de hoje não basta.",
    "sancao_sem_data_final_a_conferir": "Confira com o órgão sancionador o prazo das sanções sem data final.",
    "sancao_em_outro_estabelecimento_a_avaliar": "Há sanção vigente em outro estabelecimento da mesma empresa: "
                                                 "leve à revisão jurídica antes de concluir.",
}


def _datas_referencia_api(caminho):
    try:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if isinstance(dados, dict):
        dados = dados.get("registros", [])
    return [x.get("dataReferencia") for x in dados if isinstance(x, dict) and x.get("dataReferencia")]


def _gravar(pasta, linhas, por_codigo, referencia, data_arquivo, nome, cadastros):
    campos = ["codigo_pedido", "codigo_registro", "nome", "sancao", "cadastro", "comparacao", "situacao",
              "categoria", "inicio", "fim", "abrangencia", "orgao", "esfera", "uf"]
    with open(pasta / "sancoes_vigencia.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, delimiter=";")
        w.writeheader()
        w.writerows(linhas)
    md = [f"# Vigência das sanções em {referencia.strftime('%d/%m/%Y')}", "",
          f"Arquivo {nome} ({', '.join(cadastros) or 'cadastro não identificado'}), "
          f"de {data_arquivo.strftime('%d/%m/%Y') if data_arquivo else 'data desconhecida'}.", ""]
    for codigo, info in por_codigo.items():
        md.append(f"- {codigo}: {info['situacao']}")
        for d in info["registros"]:
            md.append(f"  - {d['cadastro']} {d['sancao']}: {d['situacao']}; {d['categoria']}; "
                      f"{d['inicio']} a {d['fim']}; abrangência {d['abrangencia']}; {d['orgao']} "
                      f"({d['esfera']}, {d['uf']}); comparação {d['comparacao']}")
    md += ["", "Situação calculada pelas datas. Alcance da abrangência para o órgão: revisão jurídica.",
           "Ausência só vale para o cadastro e a data do arquivo."]
    (pasta / "sancoes_vigencia.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def principal(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("arquivo")
    parser.add_argument("--data-referencia", required=True, help="AAAA-MM-DD")
    parser.add_argument("--codigos", default="", help="CPF ou CNPJ separados por vírgula, ponto e vírgula ou espaço")
    parser.add_argument("--data-arquivo", help="AAAA-MM-DD; sem ela, lida do nome AAAAMMDD_*")
    parser.add_argument("--pasta", required=True)
    parser.add_argument("--modo", choices=contrato_saida.MODOS, default="diagnostico")
    args = parser.parse_args(argv)
    referencia = tc.data_br(args.data_referencia)
    data_arquivo = tc.data_br(args.data_arquivo) if args.data_arquivo else None
    codigos, invalidos = separar_codigos(args.codigos)
    try:
        if referencia is None or (args.data_arquivo and data_arquivo is None):
            raise tc.ErroTransparencia("data_invalida", "use AAAA-MM-DD")
        resultado = conferir(args.arquivo, referencia, codigos, args.pasta, data_arquivo, invalidos)
        tc.registrar_saidas(Path(args.pasta), ["sancoes_vigencia.csv", "sancoes_vigencia.md"],
                            f"transparencia-sancoes-{referencia.isoformat()}", "pessoal")
    except (tc.ErroTransparencia, OSError, ValueError) as erro:
        rotulo = getattr(erro, "rotulo", "arquivo_ilegivel")
        resultado = contrato_saida.montar_saida(
            execution_status="falhou", validation_status="nao_verificado", verification_status="erro",
            blocking_issues=[rotulo], next_action="Confira o arquivo (CSV ou ZIP do CEIS ou CNEP, ou dados.json da API).",
            dados={"detalhe": str(getattr(erro, "detalhe", erro))[:300]})
    return contrato_saida.imprimir(resultado, modo=args.modo)


if __name__ == "__main__":
    sys.exit(principal())
