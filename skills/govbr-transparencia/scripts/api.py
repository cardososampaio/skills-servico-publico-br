"""Consulta a API do Portal da Transparência com a chave do próprio usuário (Perfil Estendido).

A chave vem só da variável de ambiente PORTAL_TRANSPARENCIA_CHAVE e nunca é gravada:
vai no cabeçalho chave-api-dados, que baixar.py não registra, e é retirada de toda
mensagem. Sem a variável, o script para antes de qualquer pedido (chave_api_ausente).

A consulta é validada contra a especificação oficial (assets/api-caminhos.json):
caminho existente, parâmetros conhecidos e parâmetros obrigatórios presentes. A coleta
paginada segue até a primeira página vazia, que é o único sinal de fim (a API não
informa total). Erro, limite de taxa ou limite de páginas no meio tornam a coleta
parcial, com a página onde parou; --pagina-inicial retoma na mesma pasta.

Uso:
    python api.py ceis --param codigoSancionado=11222333000181 --pasta PROJETO
    python api.py despesas/documentos-por-favorecido --param codigoPessoa=... --param fase=3
        --param ano=2025 --pasta PROJETO [--intervalo 1.0] [--max-paginas 200]
    python api.py despesas/documentos-por-favorecido ... --pasta PROJETO --pagina-inicial 4

Grava em PROJETO: raw/<data e hora UTC>/pagina-NNNN.json (com .meta.json), coleta.json
(páginas obtidas e situação), dados.json, dados.csv, validacao.md e manifesto.json.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote, urlencode

import contrato_saida
import transparencia_comum as tc

ESPERAR = time.sleep  # os testes trocam por função sem espera
TAMANHO_PAGINA = 15  # observado em 7/12/2026; usado só para aviso
# Consultas sem dado de pessoa física (as demais são registradas como pessoais).
SEM_DADO_PESSOAL = {"orgaos-siafi", "orgaos-siape", "despesas/por-orgao", "despesas/por-funcional-programatica",
                    "despesas/por-funcional-programatica/movimentacao-liquida", "despesas/funcional-programatica/acoes",
                    "despesas/funcional-programatica/funcoes", "despesas/funcional-programatica/listar",
                    "despesas/funcional-programatica/programas", "despesas/funcional-programatica/subfuncoes",
                    "despesas/plano-orcamentario", "despesas/tipo-transferencia", "licitacoes/modalidades",
                    "licitacoes/ugs", "convenios/tipo-instrumento", "situacao-imovel", "orcamento-despesa",
                    "orcamento-receita", "receitas", "servidores/funcoes-e-cargos"}


def ler_especificacao(caminho=tc.CAMINHOS_API):
    return json.loads(Path(caminho).read_text(encoding="utf-8"))["caminhos"]


def validar_pedido(espec, caminho, parametros):
    """Confere caminho e parâmetros contra a especificação. Devolve (url_base, paginada)."""
    caminho = caminho.strip().strip("/")
    if caminho.startswith("api-de-dados/"):
        caminho = caminho[len("api-de-dados/"):]
    if caminho not in espec:
        raise tc.ErroTransparencia("caminho_inexistente", caminho)
    item = espec[caminho]
    conhecidos = {p["nome"]: p for p in item["parametros"]}
    desconhecidos = sorted(set(parametros) - set(conhecidos))
    if desconhecidos:
        raise tc.ErroTransparencia("parametro_desconhecido", ", ".join(desconhecidos))
    faltam = sorted(n for n, p in conhecidos.items() if p["obrigatorio"] and n != "pagina" and n not in parametros)
    if faltam:
        raise tc.ErroTransparencia("parametro_obrigatorio_ausente", ", ".join(faltam))
    if "pagina" in parametros:
        raise tc.ErroTransparencia("pagina_e_controlada_pelo_script", "use --pagina-inicial")
    url = tc.BASE_API + caminho
    consulta = {}
    for nome, valor in parametros.items():
        if conhecidos[nome]["no"] == "path":
            url = url.replace("{" + nome + "}", quote(str(valor), safe=""))
        else:
            consulta[nome] = valor
    paginada = "pagina" in conhecidos and item["resposta"] == "lista"
    return caminho, url, consulta, paginada, item.get("filtros", "")


def ler_json(caminho):
    """Lê JSON em UTF-8; se não decodificar, em Latin-1 (a API declara ISO-8859-1 em respostas de erro)."""
    bruto = Path(caminho).read_bytes()
    try:
        texto = bruto.decode("utf-8")
    except UnicodeDecodeError:
        texto = bruto.decode("latin-1")
    return json.loads(texto)


PADRAO_CHAVE = re.compile(r"^[0-9a-fA-F]{32}$")


def parece_chave(valor):
    """Chave da API observada: 32 caracteres hexadecimais. Código numérico puro não conta."""
    valor = str(valor).strip()
    return bool(PADRAO_CHAVE.match(valor)) and not valor.isdigit()


def _assinatura(caminho, consulta):
    return hashlib.sha256(json.dumps([caminho, sorted(consulta.items())], ensure_ascii=False).encode()).hexdigest()[:16]


def _chave_registro(registro):
    """Identificador do registro, quando a resposta traz id. Sem id, registros iguais podem ser legítimos
    (duas parcelas de mesmo valor): não são descartados."""
    if isinstance(registro, dict) and registro.get("id") not in (None, ""):
        return f"id:{registro['id']}"
    return None


def _achatar(item, prefixo=""):
    saida = {}
    if isinstance(item, dict):
        for k, v in item.items():
            saida.update(_achatar(v, f"{prefixo}{k}."))
    elif isinstance(item, list):
        saida[prefixo[:-1]] = json.dumps(item, ensure_ascii=False)
    elif isinstance(item, float):
        saida[prefixo[:-1]] = repr(item).replace(".", ",")
    else:
        saida[prefixo[:-1]] = "" if item is None else item
    return saida


def _obter_pagina(url, consulta, pagina, raw, chave, abridor):
    q = dict(consulta)
    if pagina is not None:
        q["pagina"] = str(pagina)
    endereco = url + ("?" + urlencode(q) if q else "")
    nome = f"pagina-{pagina:04d}.json" if pagina is not None else "resposta.json"
    destino = raw / nome
    meta = tc.baixar_url(endereco, destino, cabecalhos={tc.CABECALHO_CHAVE: chave, "Accept": "application/json"},
                         tipo_esperado="application/json", abridor=abridor, timeout=90)
    if not meta.get("ok"):
        status = meta.get("http_status")
        if destino.exists() and tc.parece_desafio(destino):
            tc.marcar_rejeitado(destino)
            return None, "desafio_anti_robo", status
        if destino.exists():
            tc.marcar_rejeitado(destino)
        rotulo = {401: "chave_recusada", 400: "pedido_recusado", 403: "acesso_recusado",
                  404: "caminho_inexistente", 405: "desafio_anti_robo",
                  429: "limite_de_taxa"}.get(status, "falha_de_acesso")
        if meta.get("resultado") == "bloqueado":
            rotulo = "acesso_recusado"
        return None, rotulo, status
    try:
        dados = ler_json(destino)
    except (OSError, ValueError):
        rotulo = "desafio_anti_robo" if tc.parece_desafio(destino) else "resposta_nao_json"
        tc.marcar_rejeitado(destino)
        return None, rotulo, meta.get("http_status")
    return dados, None, meta.get("http_status")


def consultar(args, ambiente=None, abridor=None):
    chave = tc.obter_chave(ambiente)
    pasta = Path(args.pasta)
    parametros = {}
    for par in args.param or []:
        if "=" not in par:
            raise tc.ErroTransparencia("parametro_mal_formado", "use nome=valor em cada --param")
        nome, valor = par.split("=", 1)
        if parece_chave(nome) or parece_chave(valor):
            raise tc.ErroTransparencia("chave_em_parametro", "a chave não pode ir em --param; use a variável "
                                       + tc.VARIAVEL_CHAVE)
        parametros[nome.strip()] = valor.strip()
    espec = ler_especificacao()
    caminho, url, consulta, paginada, filtros = validar_pedido(espec, args.caminho, parametros)
    if chave is None:
        return contrato_saida.montar_saida(
            execution_status="bloqueado", validation_status="valido", verification_status="nao_verificado",
            coverage_status="inexistente", blocking_issues=["chave_api_ausente"],
            next_action=(f"A API exige chave do próprio servidor. Cadastre-se em {tc.CADASTRO_CHAVE} (conta gov.br), "
                         f"receba a chave por e-mail e defina a variável de ambiente {tc.VARIAVEL_CHAVE} no terminal "
                         "ou nos segredos da plataforma. Não cole a chave na conversa. Sem chave, use o download "
                         "oficial (baixar_conjunto.py) quando o conjunto existir."),
            dados={"caminho": caminho, "consulta": consulta})
    if any(chave in str(v) for v in parametros.values()):
        raise tc.ErroTransparencia("chave_em_parametro", "a chave não pode ir em --param")
    pasta.mkdir(parents=True, exist_ok=True)
    assinatura = _assinatura(caminho, consulta)
    estado_arq = pasta / "coleta.json"
    estado = json.loads(estado_arq.read_text(encoding="utf-8")) if estado_arq.is_file() else None
    if estado and estado.get("assinatura") != assinatura:
        raise tc.ErroTransparencia("pasta_de_outra_consulta", "use uma pasta por consulta")
    if estado is None:
        estado = {"caminho": caminho, "consulta": consulta, "assinatura": assinatura, "paginas": {},
                  "fim_observado": None, "interrupcoes": []}
    raw = tc.pasta_da_execucao(pasta)
    inicio = max(1, args.pagina_inicial)
    pendencias, interrupcao = [], None
    if not paginada:
        dados, rotulo, status = _obter_pagina(url, consulta, None, raw, chave, abridor)
        if rotulo:
            interrupcao = {"pagina": None, "rotulo": rotulo, "http_status": status}
        else:
            estado["paginas"] = {"1": {"arquivo": str((raw / "resposta.json").relative_to(pasta)),
                                       "registros": 1 if isinstance(dados, dict) else len(dados or [])}}
            estado["fim_observado"] = 1
    else:
        pagina = inicio
        obtidas = 0
        while True:
            if obtidas >= args.max_paginas:
                interrupcao = {"pagina": pagina, "rotulo": "limite_de_paginas", "http_status": None}
                break
            if obtidas:
                ESPERAR(args.intervalo)
            dados, rotulo, status = _obter_pagina(url, consulta, pagina, raw, chave, abridor)
            obtidas += 1
            if rotulo:
                interrupcao = {"pagina": pagina, "rotulo": rotulo, "http_status": status}
                break
            if not isinstance(dados, list):
                tc.marcar_rejeitado(raw / f"pagina-{pagina:04d}.json")
                interrupcao = {"pagina": pagina, "rotulo": "resposta_inesperada", "http_status": status}
                break
            estado["paginas"][str(pagina)] = {"arquivo": str((raw / f"pagina-{pagina:04d}.json").relative_to(pasta)),
                                              "registros": len(dados)}
            if not dados:
                estado["fim_observado"] = pagina
                for k in [k for k in estado["paginas"] if int(k) > pagina]:
                    del estado["paginas"][k]
                break
            pagina += 1
    if interrupcao:
        estado["interrupcoes"].append(interrupcao)
        pendencias.append(interrupcao["rotulo"])
    estado_arq.write_text(json.dumps(estado, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return _consolidar(pasta, estado, paginada, pendencias, interrupcao, filtros, chave)


def _consolidar(pasta, estado, paginada, pendencias, interrupcao, filtros, chave):
    paginas = {int(k): v for k, v in estado["paginas"].items()}
    fim = estado.get("fim_observado")
    faltando = []
    if paginada:
        ultima = fim if fim else (max(paginas) if paginas else 0)
        faltando = [p for p in range(1, ultima + 1) if p not in paginas]
    registros, vistos, repetidos, sem_id = [], set(), 0, 0
    for p in sorted(paginas):
        dados = ler_json(pasta / paginas[p]["arquivo"])
        for item in (dados if isinstance(dados, list) else [dados]):
            k = _chave_registro(item)
            if k is None:
                sem_id += 1
            elif k in vistos:
                repetidos += 1
                continue
            else:
                vistos.add(k)
            registros.append(item)
    if repetidos:
        # a paginação deslocou: alguma página trouxe registro de outra, e outro registro pode ter ficado de fora
        pendencias.append("registros_repetidos_entre_paginas")
    execucoes = {Path(v["arquivo"]).parent.name for v in paginas.values()}
    completa = bool(fim) and not faltando and not interrupcao and not repetidos
    if faltando:
        pendencias.append("paginas_faltando")
    tamanhos = [v["registros"] for k, v in sorted(paginas.items()) if fim is None or k < fim]
    avisos = []
    if paginada and any(t > TAMANHO_PAGINA for t in tamanhos):
        avisos.append("pagina_maior_que_o_observado")
    if paginada and len(execucoes) > 1:
        avisos.append("paginas_de_execucoes_diferentes")
    if sem_id:
        avisos.append("registros_sem_identificador")
    (pasta / "dados.json").write_text(json.dumps({"caminho": estado["caminho"], "consulta": estado["consulta"],
                                                  "registros": registros}, ensure_ascii=False, indent=1) + "\n",
                                      encoding="utf-8")
    linhas = [_achatar(r) for r in registros]
    colunas = []
    for linha in linhas:
        colunas += [c for c in linha if c not in colunas]
    with open(pasta / "dados.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=colunas or ["vazio"], delimiter=";")
        w.writeheader()
        w.writerows(linhas)
    if completa:
        situacao = "completa"
    elif paginas:
        situacao = "parcial"
    else:
        situacao = "inexistente" if interrupcao else "desconhecida"
    md = [f"# Coleta da API: {estado['caminho']}", "",
          f"- Consulta: {json.dumps(estado['consulta'], ensure_ascii=False)}",
          f"- Páginas obtidas: {sorted(paginas)}; fim observado (página vazia): {fim or 'não'}",
          f"- Registros: {len(registros)} (repetidos descartados: {repetidos})",
          f"- Cobertura: {situacao}"]
    for i in estado.get("interrupcoes", []):
        md.append(f"- Interrupção na página {i['pagina']}: {i['rotulo']} (HTTP {i['http_status']})")
    if filtros:
        md.append(f"- Filtros mínimos da especificação: {filtros}")
    md.append("")
    md.append("Total calculado sobre coleta parcial não é total. Lista vazia só afirma ausência na consulta e "
              "na data, com a coleta completa.")
    (pasta / "validacao.md").write_text(tc.redigir("\n".join(md) + "\n", chave), encoding="utf-8")
    classificacao = "publico_agregado_nao_pessoal" if estado["caminho"] in SEM_DADO_PESSOAL else "pessoal"
    justificativa = (f"todas as páginas de 1 a {fim - 1} obtidas e página {fim} vazia" if completa and fim and fim > 1
                     else "consulta sem paginação ou primeira página vazia" if completa else
                     f"coleta interrompida: {', '.join(sorted(set(pendencias)))}")
    tc.registrar_manifesto(pasta, f"transparencia-api-{estado['assinatura']}", periodo="nao_informado",
                           classificacao=classificacao, completa=completa, justificativa=justificativa,
                           gerados=[("dados.json", "processed", "registros das páginas, sem repetição"),
                                    ("dados.csv", "processed", "dados.json achatado"),
                                    ("coleta.json", "documentation", "páginas obtidas e interrupções"),
                                    ("validacao.md", "documentation", "resumo da coleta")])
    proxima = ""
    if interrupcao and interrupcao["pagina"]:
        proxima = (f"Coleta parcial. Retome com --pagina-inicial {interrupcao['pagina']} na mesma pasta "
                   "(com intervalo maior se foi limite de taxa). Não apresente soma desta coleta como total.")
    elif interrupcao:
        proxima = "Consulta falhou; registre a falha e não preencha com outro dado."
    elif repetidos:
        proxima = ("Registros repetidos entre páginas: a paginação mudou durante a coleta. Refaça a coleta inteira "
                   "numa pasta nova e não apresente soma desta coleta como total.")
    if interrupcao and interrupcao["rotulo"] == "chave_recusada":
        proxima = (f"A API recusou a chave (HTTP 401). Confira a variável {tc.VARIAVEL_CHAVE} ou gere outra chave em "
                   f"{tc.CADASTRO_CHAVE}. Não cole a chave na conversa.")
    if interrupcao and interrupcao["rotulo"] == "pedido_recusado":
        proxima = f"A API recusou o pedido (HTTP 400). Confira os filtros mínimos e o período máximo: {filtros}"
    if interrupcao and interrupcao["rotulo"] in ("desafio_anti_robo", "acesso_recusado"):
        proxima = "A API respondeu com verificação humana. Não contorne: registre e use download oficial ou arquivo fornecido."
    return contrato_saida.montar_saida(
        execution_status="concluido_com_pendencias" if pendencias else "concluido",
        validation_status="valido", verification_status="verificado" if completa else "parcialmente_verificado",
        coverage_status=situacao, blocking_issues=sorted(set(pendencias)),
        next_action=tc.redigir(proxima, chave),
        dados={"caminho": estado["caminho"], "consulta": estado["consulta"], "registros": len(registros),
               "paginas_obtidas": sorted(paginas), "fim_observado": fim, "paginas_faltando": faltando,
               "repetidos": repetidos, "avisos": avisos,
               "arquivos_gerados": ["dados.json", "dados.csv", "coleta.json", "validacao.md", "manifesto.json"]})


def principal(argv=None, ambiente=None, abridor=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("caminho", help="ex.: ceis, despesas/documentos-por-favorecido")
    parser.add_argument("--param", action="append", help="nome=valor; repetível")
    parser.add_argument("--pasta", required=True)
    parser.add_argument("--pagina-inicial", type=int, default=1)
    parser.add_argument("--max-paginas", type=int, default=200)
    parser.add_argument("--intervalo", type=float, default=1.0, help="segundos entre páginas")
    parser.add_argument("--modo", choices=contrato_saida.MODOS, default="estrito")
    args = parser.parse_args(argv)
    chave = tc.obter_chave(ambiente)
    try:
        resultado = consultar(args, ambiente=ambiente, abridor=abridor)
    except tc.ErroTransparencia as erro:
        resultado = contrato_saida.montar_saida(
            execution_status="falhou", validation_status="invalido", verification_status="nao_verificado",
            coverage_status="inexistente", blocking_issues=[erro.rotulo],
            next_action="Corrija o pedido conforme assets/api-caminhos.json (caminho, parâmetros e filtros mínimos).",
            dados={"detalhe": tc.redigir(erro.detalhe, chave)})
    texto = tc.redigir(json.dumps(resultado, ensure_ascii=False, indent=2), chave)
    print(texto)
    return contrato_saida.decidir_exit(resultado, args.modo)


if __name__ == "__main__":
    sys.exit(principal())
