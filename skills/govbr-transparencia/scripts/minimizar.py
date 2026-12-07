"""Detecta e suprime identificadores pessoais diretos em CSV e texto, por script local.

Serve para minimizar um arquivo antes que qualquer parte dele chegue à conversa
com o modelo. O script nunca imprime os valores encontrados: devolve contagens
por tipo, por coluna (CSV) ou números de linha (texto).

Tipos detectados por padrão e dígito verificador:
  cpf          11 dígitos, com ou sem máscara, com dígitos verificadores válidos
  cpf_parcial  CPF mascarado no formato ***.123.456-** (Portal da Transparência)
  nis          NIS/PIS/PASEP/NIT válido, só quando formatado (123.45678.90-1) ou
               em coluna cujo nome indica NIS, PIS, PASEP ou NIT
  email        endereço de e-mail
  telefone     número brasileiro com DDD e separador, parênteses ou +55;
               sequências de dígitos sem formatação não são contadas
  cnpj         14 caracteres, numérico ou alfanumérico, com dígitos verificadores
               válidos. Identifica pessoa jurídica; é contado à parte e só é
               suprimido quando pedido (--tipos), porque o CNPJ de empresário
               individual pode identificar uma pessoa.

Colunas cujo nome sugere identificador indireto (nome, nascimento, endereço,
CEP, sexo, raça ou cor, idade, matrícula e outros) são listadas para avaliação
humana. O script não decide se um conjunto de colunas permite identificar
alguém.

Limites que o resultado sempre declara: expressão regular não reconhece nome de
pessoa em texto livre nem identificador escrito por extenso; nenhum achado não
quer dizer ausência de dado pessoal; pseudonimização não é anonimização; células
pequenas e cruzamentos podem reidentificar mesmo sem identificador direto.

Uso:
    python minimizar.py detectar ARQUIVO [--modo diagnostico|estrito]
    python minimizar.py suprimir ARQUIVO --saida COPIA
        [--tipos cpf,cpf_parcial,nis,email,telefone] [--remover-colunas a,b]
        [--pseudonimizar]
    python minimizar.py celulas TABELA.csv --coluna-contagem COLUNA --limite N
        [--saida COPIA]

suprimir grava uma cópia e nunca altera o original. Sem --pseudonimizar, cada
achado vira um marcador fixo ([CPF], [EMAIL] etc.). Com --pseudonimizar, vira um
código estável por HMAC-SHA256, e a chave vem da variável de ambiente
GOVBR_CHAVE_PSEUDONIMO; sem a chave, o comando é bloqueado, porque um hash sem
chave de CPF pode ser revertido por força bruta. A chave nunca é impressa.

celulas marca, numa tabela já agregada, as linhas com contagem maior que zero e
menor que o limite informado. Não há limite padrão: nenhum número garante
anonimato, e o limite é decisão do órgão. A supressão complementar (totais que
permitem recalcular a célula suprimida) não é verificada.

Arquivos .csv e .tsv são lidos como tabela (separador detectado entre ; , tab e |);
os demais, como texto. Codificação: UTF-8, com recuo para Latin-1. O arquivo é lido
inteiro na memória; 100 mil linhas levam cerca de 2 segundos. Arquivo muito grande
deve ser dividido antes.
"""
import argparse
import csv
import hashlib
import hmac
import os
import re
import sys
import unicodedata
from pathlib import Path

import contrato_saida

TIPOS_DIRETOS = ("cpf", "cpf_parcial", "nis", "email", "telefone")
TIPOS_TODOS = TIPOS_DIRETOS + ("cnpj",)
MARCADOR = {"cpf": "[CPF]", "cpf_parcial": "[CPF]", "nis": "[NIS]", "email": "[EMAIL]",
            "telefone": "[TELEFONE]", "cnpj": "[CNPJ]"}
VARIAVEL_CHAVE = "GOVBR_CHAVE_PSEUDONIMO"
MAX_LINHAS_LISTADAS = 20
LIMITES = [
    "Expressão regular não reconhece nome de pessoa em texto livre nem identificador escrito por extenso.",
    "Nenhum achado não quer dizer ausência de dado pessoal.",
    "Pseudonimização não é anonimização.",
    "Células pequenas e cruzamentos podem reidentificar mesmo sem identificador direto.",
]

PADRAO_CNPJ = re.compile(
    r"(?<![A-Za-z0-9])([0-9A-Z]{2}\.[0-9A-Z]{3}\.[0-9A-Z]{3}/[0-9A-Z]{4}-[0-9]{2}"
    r"|[0-9A-Z]{12}[0-9]{2})(?![A-Za-z0-9])")
PADRAO_CPF = re.compile(r"(?<![\d.\-/])(\d{3}\.\d{3}\.\d{3}-\d{2}|\d{11})(?![\d\-/])")
PADRAO_CPF_PARCIAL = re.compile(r"\*{3}\.\d{3}\.\d{3}-\*{2}")
PADRAO_NIS_FORMATADO = re.compile(r"(?<![\d.\-])(\d{3}\.\d{5}\.\d{2}-\d)(?![\d\-])")
PADRAO_ONZE = re.compile(r"(?<![\d.\-/])(\d{11})(?![\d\-/])")
PADRAO_EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
PADRAO_TELEFONE = re.compile(
    r"(?<![\d\w])(?:(?:\+55[\s-]?)?\(\d{2}\)\s?|\+55[\s-]?\d{2}[\s-]|\d{2}[\s-])"
    r"9?\d{4}[\s-]\d{4}(?![\d\w])")

DICAS_NIS = ("nis", "pis", "pasep", "nit")
DICAS_DIRETAS = ("cpf", "cnpj", "email", "e_mail", "telefone", "celular", "fone") + DICAS_NIS
DICAS_INDIRETAS = (
    "nome", "nascimento", "nasc", "endereco", "logradouro", "cep", "bairro", "sexo",
    "genero", "raca", "cor", "etnia", "idade", "matricula", "siape", "placa", "rg",
    "identidade", "mae", "pai", "deficiencia", "religiao", "saude", "cid", "diagnostico",
    "ip", "geolocalizacao", "latitude", "longitude")


def so_digitos(texto):
    return re.sub(r"\D", "", texto)


def cpf_valido(texto):
    d = so_digitos(texto)
    if len(d) != 11 or d == d[0] * 11:
        return False
    for tamanho in (9, 10):
        soma = sum(int(d[i]) * (tamanho + 1 - i) for i in range(tamanho))
        resto = (soma * 10) % 11
        if resto == 10:
            resto = 0
        if resto != int(d[tamanho]):
            return False
    return True


def nis_valido(texto):
    d = so_digitos(texto)
    if len(d) != 11 or d == d[0] * 11:
        return False
    pesos = (3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
    resto = sum(int(a) * b for a, b in zip(d[:10], pesos)) % 11
    dv = 11 - resto
    if dv >= 10:
        dv = 0
    return dv == int(d[10])


def cnpj_valido(texto):
    """Aceita CNPJ numérico e alfanumérico: cada caractere vale o código ASCII menos 48."""
    base = re.sub(r"[./-]", "", texto).upper()
    if len(base) != 14 or not base[12:].isdigit() or base == base[0] * 14:
        return False
    valores = [ord(c) - 48 for c in base]
    pesos = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    for posicao, lista in ((12, pesos), (13, [6] + pesos)):
        resto = sum(v * p for v, p in zip(valores[:posicao], lista)) % 11
        dv = 0 if resto < 2 else 11 - resto
        if dv != valores[posicao]:
            return False
    return True


def normalizar_nome(nome):
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", sem_acento.lower()).strip("_")


def partes_do_nome(nome):
    return set(normalizar_nome(nome).split("_"))


def coluna_indica(nome, dicas):
    partes = partes_do_nome(nome)
    normal = normalizar_nome(nome)
    return any(d in partes or (len(d) > 4 and d in normal) for d in dicas)


def achados(texto, nis_sem_mascara=False):
    """Devolve lista de (inicio, fim, tipo) sem sobreposição, na ordem de prioridade."""
    ocupado, resultado = [], []

    def livre(i, f):
        return all(f <= a or i >= b for a, b in ocupado)

    def registrar(i, f, tipo):
        ocupado.append((i, f))
        resultado.append((i, f, tipo))

    for m in PADRAO_EMAIL.finditer(texto):
        registrar(m.start(), m.end(), "email")
    for m in PADRAO_CNPJ.finditer(texto):
        if livre(m.start(), m.end()) and cnpj_valido(m.group(1)):
            registrar(m.start(), m.end(), "cnpj")
    for m in PADRAO_CPF_PARCIAL.finditer(texto):
        if livre(m.start(), m.end()):
            registrar(m.start(), m.end(), "cpf_parcial")
    for m in PADRAO_CPF.finditer(texto):
        if livre(m.start(), m.end()) and cpf_valido(m.group(1)):
            registrar(m.start(), m.end(), "cpf")
    for m in PADRAO_NIS_FORMATADO.finditer(texto):
        if livre(m.start(), m.end()) and nis_valido(m.group(1)):
            registrar(m.start(), m.end(), "nis")
    if nis_sem_mascara:
        for m in PADRAO_ONZE.finditer(texto):
            if livre(m.start(), m.end()) and nis_valido(m.group(1)):
                registrar(m.start(), m.end(), "nis")
    for m in PADRAO_TELEFONE.finditer(texto):
        if livre(m.start(), m.end()):
            registrar(m.start(), m.end(), "telefone")
    return sorted(resultado)


def ler_texto(caminho):
    dados = Path(caminho).read_bytes()
    for codificacao in ("utf-8-sig", "latin-1"):
        try:
            return dados.decode(codificacao), codificacao
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("latin-1", dados, 0, 1, "codificação não reconhecida")


def detectar_separador(amostra):
    try:
        return csv.Sniffer().sniff(amostra, delimiters=";,\t|").delimiter
    except csv.Error:
        primeira = amostra.splitlines()[0] if amostra else ""
        return max(";,\t|", key=primeira.count) if primeira else ";"


def eh_tabela(caminho):
    return Path(caminho).suffix.lower() in (".csv", ".tsv")


def ler_tabela(caminho):
    texto, codificacao = ler_texto(caminho)
    separador = detectar_separador(texto[:20000])
    linhas = list(csv.reader(texto.splitlines(), delimiter=separador))
    return linhas, separador, codificacao


def analisar_tabela(linhas):
    if not linhas:
        return {"linhas": 0, "colunas": [], "totais": {}, "indiretas": [], "dicas_diretas": []}
    cabecalho, corpo = linhas[0], linhas[1:]
    por_coluna = [dict() for _ in cabecalho]
    nis_coluna = [coluna_indica(n, DICAS_NIS) for n in cabecalho]
    for linha in corpo:
        for j, valor in enumerate(linha[:len(cabecalho)]):
            for _, _, tipo in achados(valor, nis_sem_mascara=nis_coluna[j]):
                por_coluna[j][tipo] = por_coluna[j].get(tipo, 0) + 1
    totais = {}
    colunas = []
    for nome, contagens in zip(cabecalho, por_coluna):
        if contagens:
            colunas.append({"coluna": nome, "tipos": dict(sorted(contagens.items()))})
            for tipo, n in contagens.items():
                totais[tipo] = totais.get(tipo, 0) + n
    indiretas = [n for n in cabecalho if coluna_indica(n, DICAS_INDIRETAS)
                 and not coluna_indica(n, DICAS_DIRETAS)]
    dicas_diretas = [n for n, c in zip(cabecalho, por_coluna)
                     if coluna_indica(n, DICAS_DIRETAS) and not c]
    return {"linhas": len(corpo), "colunas": colunas, "totais": dict(sorted(totais.items())),
            "indiretas": indiretas, "dicas_diretas": dicas_diretas}


def analisar_texto(texto):
    totais, linhas_com = {}, {}
    numero = 0
    for numero, linha in enumerate(texto.splitlines(), start=1):
        for _, _, tipo in achados(linha):
            totais[tipo] = totais.get(tipo, 0) + 1
            linhas_com.setdefault(tipo, [])
            if len(linhas_com[tipo]) < MAX_LINHAS_LISTADAS and numero not in linhas_com[tipo]:
                linhas_com[tipo].append(numero)
    return {"linhas": numero, "totais": dict(sorted(totais.items())),
            "linhas_com_achado": dict(sorted(linhas_com.items()))}


def pendencias_da_deteccao(analise, tipos_bloqueantes=TIPOS_DIRETOS):
    pendencias = []
    if any(analise["totais"].get(t) for t in tipos_bloqueantes):
        pendencias.append("identificador_direto_encontrado")
    if analise.get("indiretas"):
        pendencias.append("possivel_identificador_indireto")
    if analise.get("dicas_diretas"):
        pendencias.append("coluna_com_nome_de_identificador_sem_padrao_reconhecido")
    return pendencias


def cmd_detectar(args):
    caminho = Path(args.arquivo)
    if not caminho.is_file():
        return contrato_saida.montar_saida(
            execution_status="falhou", validation_status="nao_verificado",
            verification_status="erro", blocking_issues=["arquivo_ausente"],
            next_action="Informe um arquivo existente.", dados={"arquivo": caminho.name})
    if eh_tabela(caminho):
        linhas, separador, codificacao = ler_tabela(caminho)
        analise = analisar_tabela(linhas)
        analise.update({"formato": "tabela", "separador": separador, "codificacao": codificacao})
    else:
        texto, codificacao = ler_texto(caminho)
        analise = analisar_texto(texto)
        analise.update({"formato": "texto", "codificacao": codificacao})
    pendencias = pendencias_da_deteccao(analise)
    acao = ""
    if "identificador_direto_encontrado" in pendencias:
        acao = "Grave uma cópia minimizada com 'suprimir' e use só a cópia ou agregados na conversa."
    elif pendencias:
        acao = "Uma pessoa avalia as colunas listadas antes de qualquer linha ir à conversa."
    return contrato_saida.montar_saida(
        execution_status="concluido", validation_status="valido",
        verification_status="parcialmente_verificado", coverage_status="completa",
        blocking_issues=pendencias, next_action=acao,
        dados={"arquivo": caminho.name, "analise": analise, "limites": LIMITES})


def normalizar_valor(trecho, tipo):
    """Forma canônica do achado, para que o mesmo valor com ou sem máscara gere o mesmo código."""
    if tipo in ("cpf", "nis", "telefone"):
        digitos = so_digitos(trecho)
        return digitos[-11:] if tipo == "telefone" and digitos.startswith("55") and len(digitos) > 11 else digitos
    if tipo == "cnpj":
        return re.sub(r"[^0-9A-Za-z]", "", trecho).upper()
    if tipo == "cpf_parcial":
        return so_digitos(trecho)
    return trecho.strip().lower()


def substituidor(tipos, chave):
    def trocar(trecho, tipo):
        if chave is None:
            return MARCADOR[tipo]
        normal = normalizar_valor(trecho, tipo)
        codigo = hmac.new(chave, f"{tipo}:{normal}".encode(), hashlib.sha256).hexdigest()[:12]
        return f"{tipo.upper()}_{codigo}"

    def aplicar(valor, nis_sem_mascara=False):
        partes, posicao, contagem = [], 0, {}
        for inicio, fim, tipo in achados(valor, nis_sem_mascara):
            if tipo not in tipos:
                continue
            partes.append(valor[posicao:inicio])
            partes.append(trocar(valor[inicio:fim], tipo))
            posicao = fim
            contagem[tipo] = contagem.get(tipo, 0) + 1
        partes.append(valor[posicao:])
        return "".join(partes), contagem
    return aplicar


def somar(destino, origem):
    for tipo, n in origem.items():
        destino[tipo] = destino.get(tipo, 0) + n


def cmd_suprimir(args):
    caminho, saida = Path(args.arquivo), Path(args.saida)
    if not caminho.is_file():
        return contrato_saida.montar_saida(
            execution_status="falhou", validation_status="nao_verificado",
            verification_status="erro", blocking_issues=["arquivo_ausente"],
            next_action="Informe um arquivo existente.", dados={"arquivo": caminho.name})
    if saida.resolve() == caminho.resolve():
        return contrato_saida.montar_saida(
            execution_status="bloqueado", validation_status="nao_verificado",
            verification_status="nao_verificado", blocking_issues=["saida_igual_ao_original"],
            next_action="Indique outro caminho em --saida; o original não é alterado.")
    tipos = tuple(t.strip() for t in args.tipos.split(",") if t.strip())
    invalidos = [t for t in tipos if t not in TIPOS_TODOS]
    if invalidos:
        return contrato_saida.montar_saida(
            execution_status="falhou", validation_status="invalido",
            verification_status="nao_verificado", blocking_issues=["tipo_desconhecido"],
            next_action=f"Use tipos entre: {', '.join(TIPOS_TODOS)}.",
            dados={"tipos_desconhecidos": invalidos})
    chave = None
    if args.pseudonimizar:
        valor_chave = os.environ.get(VARIAVEL_CHAVE, "")
        if len(valor_chave) < 16:
            return contrato_saida.montar_saida(
                execution_status="bloqueado", validation_status="nao_verificado",
                verification_status="nao_verificado", blocking_issues=["chave_de_pseudonimizacao_ausente"],
                next_action=f"Defina a variável de ambiente {VARIAVEL_CHAVE} com ao menos 16 caracteres, "
                            "guardada fora do projeto, ou rode sem --pseudonimizar.")
        chave = valor_chave.encode()
    aplicar = substituidor(tipos, chave)
    remover = {normalizar_nome(c) for c in args.remover_colunas.split(",") if c.strip()}
    transformacoes, colunas_removidas, colunas_tratadas = {}, [], set()
    if eh_tabela(caminho):
        linhas, separador, codificacao = ler_tabela(caminho)
        cabecalho = linhas[0] if linhas else []
        manter = [j for j, n in enumerate(cabecalho) if normalizar_nome(n) not in remover]
        colunas_removidas = [n for j, n in enumerate(cabecalho) if j not in manter]
        nis_coluna = [coluna_indica(n, DICAS_NIS) for n in cabecalho]
        with saida.open("w", encoding="utf-8", newline="") as arquivo:
            escritor = csv.writer(arquivo, delimiter=separador)
            if linhas:
                escritor.writerow([cabecalho[j] for j in manter])
            for linha in linhas[1:]:
                nova = []
                for j in manter:
                    valor = linha[j] if j < len(linha) else ""
                    valor, contagem = aplicar(valor, nis_coluna[j])
                    somar(transformacoes, contagem)
                    if contagem:
                        colunas_tratadas.add(cabecalho[j])
                    nova.append(valor)
                escritor.writerow(nova)
        residuo = analisar_tabela(ler_tabela(saida)[0])
        # Coluna cujo conteúdo virou marcador ou pseudônimo não é pendência nova.
        residuo["dicas_diretas"] = [c for c in residuo["dicas_diretas"] if c not in colunas_tratadas]
    else:
        texto, codificacao = ler_texto(caminho)
        novas = []
        for linha in texto.split("\n"):
            linha, contagem = aplicar(linha)
            somar(transformacoes, contagem)
            novas.append(linha)
        saida.write_text("\n".join(novas), encoding="utf-8")
        residuo = analisar_texto(saida.read_text(encoding="utf-8"))
    residuos = {t: n for t, n in residuo["totais"].items() if t in tipos}
    pendencias = ["residuo_apos_supressao"] if residuos else []
    pendencias += pendencias_da_deteccao(residuo, tipos_bloqueantes=())
    metodo = "pseudonimizacao_hmac_sha256" if chave else "marcador_fixo"
    return contrato_saida.montar_saida(
        execution_status="concluido", validation_status="valido",
        verification_status="parcialmente_verificado", coverage_status="completa",
        blocking_issues=pendencias,
        next_action=("Revise a cópia: restaram achados dos tipos suprimidos." if residuos else
                     "Uma pessoa avalia as colunas listadas antes de a cópia ir à conversa." if pendencias else ""),
        dados={"arquivo": caminho.name, "copia": saida.name, "codificacao_origem": codificacao,
               "metodo": metodo, "tipos_suprimidos": list(tipos),
               "transformacoes": dict(sorted(transformacoes.items())),
               "colunas_removidas": colunas_removidas, "residuos": residuos,
               "colunas_para_avaliacao": residuo.get("indiretas", []), "limites": LIMITES})


def numero(valor):
    texto = valor.strip().replace(" ", "")
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return None


def cmd_celulas(args):
    caminho = Path(args.arquivo)
    if not caminho.is_file():
        return contrato_saida.montar_saida(
            execution_status="falhou", validation_status="nao_verificado",
            verification_status="erro", blocking_issues=["arquivo_ausente"],
            next_action="Informe um arquivo existente.", dados={"arquivo": caminho.name})
    if args.limite < 1:
        return contrato_saida.montar_saida(
            execution_status="falhou", validation_status="invalido",
            verification_status="nao_verificado", blocking_issues=["limite_invalido"],
            next_action="Informe em --limite um inteiro positivo definido pelo órgão.")
    linhas, separador, _ = ler_tabela(caminho)
    cabecalho = linhas[0] if linhas else []
    if args.coluna_contagem not in cabecalho:
        return contrato_saida.montar_saida(
            execution_status="falhou", validation_status="invalido",
            verification_status="nao_verificado", blocking_issues=["coluna_de_contagem_ausente"],
            next_action="Confira o nome da coluna de contagem no cabeçalho.",
            dados={"colunas": cabecalho})
    j = cabecalho.index(args.coluna_contagem)
    pequenas, nao_numericas = [], 0
    for i, linha in enumerate(linhas[1:], start=2):
        valor = numero(linha[j]) if j < len(linha) else None
        if valor is None:
            nao_numericas += 1
        elif 0 < valor < args.limite:
            pequenas.append(i)
    if args.saida:
        with Path(args.saida).open("w", encoding="utf-8", newline="") as arquivo:
            escritor = csv.writer(arquivo, delimiter=separador)
            for i, linha in enumerate(linhas, start=1):
                if i in pequenas:
                    linha = list(linha)
                    linha[j] = f"<{args.limite}"
                escritor.writerow(linha)
    pendencias = []
    if pequenas:
        pendencias.append("celula_pequena")
        pendencias.append("supressao_complementar_nao_verificada")
    if nao_numericas:
        pendencias.append("contagem_nao_numerica")
    return contrato_saida.montar_saida(
        execution_status="concluido", validation_status="valido" if not nao_numericas else "invalido",
        verification_status="parcialmente_verificado", coverage_status="completa",
        blocking_issues=pendencias,
        next_action=("Suprima ou agregue as linhas marcadas e confira se totais e margens permitem "
                     "recalculá-las." if pequenas else "Confira os valores não numéricos." if pendencias else ""),
        dados={"arquivo": caminho.name, "limite": args.limite, "linhas_avaliadas": len(linhas) - 1,
               "linhas_com_celula_pequena": pequenas[:MAX_LINHAS_LISTADAS],
               "total_celulas_pequenas": len(pequenas), "valores_nao_numericos": nao_numericas,
               "copia": Path(args.saida).name if args.saida else None, "limites": LIMITES})


def principal(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="comando", required=True)
    p = sub.add_parser("detectar")
    p.add_argument("arquivo")
    p = sub.add_parser("suprimir")
    p.add_argument("arquivo")
    p.add_argument("--saida", required=True)
    p.add_argument("--tipos", default=",".join(TIPOS_DIRETOS))
    p.add_argument("--remover-colunas", default="")
    p.add_argument("--pseudonimizar", action="store_true")
    p = sub.add_parser("celulas")
    p.add_argument("arquivo")
    p.add_argument("--coluna-contagem", required=True)
    p.add_argument("--limite", type=int, required=True)
    p.add_argument("--saida")
    for nome in ("detectar", "suprimir", "celulas"):
        sub.choices[nome].add_argument("--modo", choices=contrato_saida.MODOS, default="estrito")
    args = parser.parse_args(argv)
    comando = {"detectar": cmd_detectar, "suprimir": cmd_suprimir, "celulas": cmd_celulas}[args.comando]
    resultado = comando(args)
    # A verificação é sempre parcial por natureza (ver limites); o portão é blocking_issues.
    return contrato_saida.imprimir(resultado, modo=args.modo, exigir_verificacao=False)


if __name__ == "__main__":
    sys.exit(principal())
