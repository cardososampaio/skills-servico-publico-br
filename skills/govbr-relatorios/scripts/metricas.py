"""Fonte única de verdade para métricas de publicação. Só biblioteca padrão.

As skills govbr-relatorios e govbr-apresentacoes leem a mesma tabela de
métricas com este módulo e nunca duplicam a lógica de carregar, formatar e
resolver valores. O texto do produto referencia a métrica por
``{{m:metric_id}}`` e o valor inserido vem do valor original registrado na
tabela; a representação formatada (``0,125`` / ``12,5%`` / ``aprox. 13%``)
deriva do original pela regra de apresentação, sem reescrever o original.

Esquema do CSV (ver nucleo/metricas.md): colunas obrigatórias ``metric_id``,
``value`` e ``unit``; período (``reference_period``) e fonte (``source_id``)
ausentes viram pendência, não recusa; valor ausente, vazio, não numérico ou
não finito recusa o documento quando a métrica é referenciada (a carga da
tabela não recusa por linha não usada).
Cada valor inserido é registrado com o valor original, o valor exibido, a
unidade, o período, o recorte, a fonte, o estado de verificação e a
localização (``onde``), para que o verificador confira o número por valor
normalizado, e não por substring.

O hash de um arquivo (ver manifesto.py) demonstra integridade, não
autenticidade nem sustentação: a localização pertinente (página, seção,
tabela, trecho) é registrada nos campos de fonte e de localização, e o
estado de verificação diz se a origem foi conferida.

Os verificadores de produto final (govbr-apresentacoes e govbr-relatorios)
conferem os números efetivamente presentes no produto contra o registro
``<arquivo>.numeros.json`` e a tabela canônica, com as funções abaixo:
``registros_por_numero`` indexa o registro por valor e unidade,
``extrair_numeros`` extrai os números de um texto com valor e unidade e
mascara identificadores administrativos (normas, processos, SEI, datas),
``vincular_numero`` liga um número encontrado à métrica correspondente e
``conferir_registro_com_tabela`` confere o registro contra a tabela.
"""
import csv
import json
import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

PADRAO_METRICA = re.compile(r"\{\{\s*m:([\w.\-]+)(?:\|(\d+|aprox))?\s*\}\}")
PADRAO_NUMERO_TEXTO = re.compile(r"R\$\s?|%|p\.p\.")

COLUNAS_OBRIGATORIAS = ("metric_id", "value", "unit")
COLUNAS_CONHECIDAS = (
    "metric_id", "value", "unit", "definition", "estimand", "grain",
    "reference_period", "population", "scope", "filters", "numerator",
    "denominator", "formula", "source_id", "manifest_id", "code_path",
    "uncertainty", "rounding", "validation_status", "presentation",
)
# Nomes aceitos como sinônimo da coluna canônica; a linha guardada usa o nome canônico.
ALIASES = {"source": "source_id", "method": "formula", "precision": "rounding",
           "period": "reference_period"}
ESTADOS_VERIFICACAO = ("verificado", "indicio", "nao_verificado", "indisponivel",
                       "bloqueado", "exige_credencial")
APRESENTACOES = ("auto", "percent", "percent_points", "approx", "currency", "plain")

PACOTES = {"docx": "python-docx", "pptx": "python-pptx", "PIL": "Pillow",
           "matplotlib": "matplotlib", "pymupdf": "PyMuPDF", "fitz": "PyMuPDF",
           "numpy": "numpy", "pandas": "pandas"}
# Módulos que são arquivos da própria skill ou do núcleo, não pacotes pip.
MODULOS_LOCAIS = ("metricas", "cores", "grafico", "auditar_texto", "renderizar",
                  "manifesto", "conciliar", "indicadores", "validar_csv",
                  "paginacao", "baixar", "verificar_referencias")


def mensagem_dependencia(erro):
    """Mensagem de instalação para um ImportError, sem traceback.

    Módulo local ausente é distribuição incompleta (rode sincronizar_nucleo);
    módulo de terceiros vira o pacote a instalar.
    """
    nome = getattr(erro, "name", None) or str(erro)
    if nome in MODULOS_LOCAIS:
        return (f"módulo '{nome}' não encontrado: arquivo da skill ou do núcleo ausente. "
                "Rode python scripts/sincronizar_nucleo.py na raiz da biblioteca "
                "e rode o comando novamente.")
    pacote = PACOTES.get(nome, nome)
    return (f"dependência ausente: módulo '{nome}' (pacote {pacote}). "
            f"Instale com pip install {pacote} e rode o comando novamente.")


def formatar_numero(valor, casas):
    """Decimal em formato brasileiro, com arredondamento comercial (metade para cima)."""
    d = Decimal(valor).quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)
    inteiro, _, fracao = f"{abs(d):,.{casas}f}".partition(".")
    return ("-" if d < 0 else "") + inteiro.replace(",", ".") + ("," + fracao if fracao else "")


def _casas_da_linha(linha, padrao):
    arred = (linha.get("rounding") or "").strip()
    if arred.isdigit():
        return int(arred)
    return padrao


def formatar_metrica(linha, casas=None, aproximar=False):
    """Formata o valor original pela regra de apresentação da linha.

    Devolve (texto, valor_exibido): o texto vai para o produto e o valor
    exibido (Decimal, sem unidade) é o número que o verificador procura no
    documento: o valor original após o arredondamento da apresentação
    (64,53 com zero casas exibe 65, e o exibido é 65). O valor original
    nunca é reescrito: ``percent`` multiplica a proporção por 100 só na
    exibição, e ``approx`` arredonda só na exibição.
    """
    bruto = (linha.get("value") or "").strip()
    if not bruto:
        raise ValueError(f"métrica {linha.get('metric_id')} sem valor: ausência não vira zero")
    try:
        valor = Decimal(bruto)
    except InvalidOperation:
        raise ValueError(f"métrica {linha.get('metric_id')} com valor não numérico: {bruto}")
    if not valor.is_finite():
        raise ValueError(f"métrica {linha.get('metric_id')} com valor não finito: {bruto}")
    unidade = (linha.get("unit") or "").strip()
    regra = (linha.get("presentation") or "auto").strip().lower()
    if regra not in APRESENTACOES:
        raise ValueError(f"métrica {linha.get('metric_id')} com presentation inválida: {regra}")
    if aproximar or regra == "approx":
        casas = 0
        exibido = valor * 100 if regra == "percent" else valor
        unidade_exibicao = "%" if regra == "percent" else unidade
        texto = "aprox. " + _com_unidade(formatar_numero(exibido, 0), unidade_exibicao, regra)
        return texto, exibido.quantize(Decimal(1), rounding=ROUND_HALF_UP)
    if regra == "percent":
        # O original é uma proporção (0,125); a exibição é o percentual (12,5%).
        casas = _casas_da_linha(linha, 1) if casas is None else casas
        exibido = (valor * 100).quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)
        return _com_unidade(formatar_numero(exibido, casas), "%", regra), exibido
    if regra == "percent_points" or unidade == "%":
        casas = _casas_da_linha(linha, len(bruto.partition(".")[2])) if casas is None else casas
        exibido = valor.quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)
        return f"{formatar_numero(exibido, casas)}%", exibido
    casas = _casas_da_linha(linha, len(bruto.partition(".")[2])) if casas is None else casas
    exibido = valor.quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)
    return _com_unidade(formatar_numero(exibido, casas), unidade, regra), exibido


def _com_unidade(numero, unidade, regra):
    if regra in ("plain",):
        return numero
    if unidade in ("BRL", "R$") or regra == "currency":
        return f"R$ {numero}"
    if unidade in ("pp", "p.p."):
        return f"{numero} p.p."
    if unidade == "%":
        return f"{numero}%"
    return f"{numero} {unidade}".strip()


def carregar_csv(caminho):
    """Lê a tabela de métricas. Devolve (metricas, pendencias).

    Erros (ValueError) recusam a tabela: coluna obrigatória ausente e
    metric_id repetido ou vazio. Valor ausente, vazio, não numérico, não
    finito, unidade ausente ou presentation inválida recusam só quando a
    métrica é usada (em formatar_metrica): a carga não recusa por linha que
    o documento não referencia.
    Pendências (lista de textos) não recusam: período ou fonte ausentes e
    estado de verificação diferente de ``verificado``.
    """
    with open(caminho, encoding="utf-8", newline="") as f:
        leitor = csv.DictReader(f, strict=True)
        campos = [ALIASES.get(c, c) for c in (leitor.fieldnames or [])]
        faltando = [c for c in COLUNAS_OBRIGATORIAS if c not in campos]
        if faltando:
            raise ValueError(f"tabela de métricas sem coluna obrigatória: {', '.join(faltando)}")
        linhas = []
        desconhecidas = sorted(set(campos) - set(COLUNAS_CONHECIDAS))
        for bruta in leitor:
            linha = {ALIASES.get(k, k): (v or "").strip() for k, v in bruta.items() if k is not None}
            linhas.append({c: linha.get(c, "") for c in COLUNAS_CONHECIDAS if c in linha or c in COLUNAS_OBRIGATORIAS})
    metricas, pendencias = {}, []
    if desconhecidas:
        pendencias.append(f"colunas fora do esquema, ignoradas: {', '.join(desconhecidas)}")
    if not linhas:
        # Tabela vazia (só cabeçalho): o modelo ainda não tem métricas; vira
        # pendência, e qualquer {{m:...}} será recusado na resolução.
        pendencias.append("tabela de métricas vazia")
        return metricas, pendencias
    for linha in linhas:
        metric_id = linha.get("metric_id", "")
        if not metric_id:
            raise ValueError("tabela de métricas com linha sem metric_id")
        if metric_id in metricas:
            raise ValueError(f"tabela de métricas com metric_id repetido: {metric_id}")
        metricas[metric_id] = linha
        if not (linha.get("reference_period") or "").strip():
            pendencias.append(f"métrica {metric_id} sem reference_period")
        if not (linha.get("source_id") or "").strip():
            pendencias.append(f"métrica {metric_id} sem source_id")
        estado = (linha.get("validation_status") or "").strip()
        if not estado:
            pendencias.append(f"métrica {metric_id} sem estado de verificação")
        elif estado not in ESTADOS_VERIFICACAO:
            pendencias.append(f"métrica {metric_id} com estado de verificação inválido: {estado}")
        elif estado != "verificado":
            pendencias.append(f"métrica {metric_id} com estado de verificação: {estado}")
    return metricas, pendencias


def resolver_texto(texto, metricas, onde=None):
    """Substitui ``{{m:id}}`` pelo valor formatado da tabela.

    Sintaxe: ``{{m:id}}`` usa a regra de apresentação da linha;
    ``{{m:id|2}}`` força 2 casas decimais; ``{{m:id|aprox}}`` força a forma
    aproximada. Devolve (texto_resolvido, inseridos, erros): métrica ausente
    é erro e o marcador fica no texto para o verificador reprovar.
    Cada inserção registra valor original, valor exibido, unidade, período,
    recorte, fonte, estado de verificação e localização (``onde``).
    """
    inseridos, erros = [], []

    def trocar(m):
        metric_id, modificador = m.group(1), m.group(2)
        linha = metricas.get(metric_id)
        if linha is None:
            erros.append(f"métrica não encontrada na tabela: {metric_id}")
            return m.group(0)
        try:
            if modificador == "aprox":
                texto_formatado, exibido = formatar_metrica(linha, aproximar=True)
            elif modificador:
                texto_formatado, exibido = formatar_metrica(linha, casas=int(modificador))
            else:
                texto_formatado, exibido = formatar_metrica(linha)
        except ValueError as erro:
            erros.append(str(erro))
            return m.group(0)
        registro = {"metric_id": metric_id, "texto": texto_formatado,
                    "valor": (linha.get("value") or "").strip(),
                    "valor_exibido": format(exibido.normalize(), "f"),
                    "unidade": (linha.get("unit") or "").strip(),
                    "reference_period": (linha.get("reference_period") or "").strip(),
                    "scope": (linha.get("scope") or "").strip(),
                    "source_id": (linha.get("source_id") or "").strip(),
                    "validation_status": (linha.get("validation_status") or "").strip()}
        if onde:
            registro["onde"] = onde
        inseridos.append(registro)
        return texto_formatado

    return PADRAO_METRICA.sub(trocar, texto), inseridos, erros


def normalizar_numero(texto):
    """Número em pt-BR (``1.234.567,50`` ou ``12,5%``) para Decimal, ou None."""
    s = (texto or "").strip()
    s = re.sub(r"^\s*R\$\s?", "", s).strip()
    s = s.rstrip("%").strip()
    s = re.sub(r"\s?(p\.p\.|mil|mi|bi)$", "", s, flags=re.I).strip()
    if not re.fullmatch(r"[-+−]?[\d.,]+", s):
        return None
    s = s.replace("−", "-")
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif s.count(".") > 1:
        s = s.replace(".", "")
    try:
        valor = Decimal(s)
    except InvalidOperation:
        return None
    return valor if valor.is_finite() else None


def numeros_registrados(registros):
    """Valores normalizados de um .numeros.json: original e exibido de cada métrica."""
    valores = set()
    for item in registros or []:
        for chave in ("valor", "valor_exibido"):
            numero = normalizar_numero(str(item.get(chave, ""))) if item.get(chave) not in (None, "") else None
            if numero is not None:
                valores.add(numero)
    return valores


# Unidade canônica de uma métrica: "R$" e "BRL" são a mesma unidade, assim
# como "p.p." e "pp". O verificador compara unidades normalizadas, para que
# "R$ 1,31" não case com a métrica de 1,31%.
ALIASES_UNIDADE = {"r$": "BRL", "brl": "BRL", "reais": "BRL", "real": "BRL",
                   "p.p.": "pp", "pp": "pp", "pontos percentuais": "pp",
                   "ponto percentual": "pp"}


def normalizar_unidade(unidade):
    """Unidade para a forma canônica, ou "" quando não há unidade."""
    u = (unidade or "").strip()
    return ALIASES_UNIDADE.get(u.lower(), u)


def unidade_de_texto(texto):
    """Unidade de um número como aparece no texto: "%", "BRL", "pp", "mil" ou ""."""
    s = (texto or "").strip()
    if s.startswith("R$"):
        return "BRL"
    if s.endswith("%"):
        return "%"
    m = re.search(r"(p\.p\.|mil|mi|bi)\s*$", s, re.I)
    if m:
        return normalizar_unidade(m.group(1))
    return ""


def registros_por_numero(registros):
    """Índice (valor normalizado, unidade normalizada) -> [registros] de um .numeros.json.

    Indexa o valor exibido e o valor original: o produto traz o valor exibido
    (65% para o original 64,53), e o original fica como segunda chave. Cada
    registro aparece uma vez por chave.
    """
    indice = {}
    for item in registros or []:
        unidade = normalizar_unidade(item.get("unidade", ""))
        for chave in ("valor_exibido", "valor"):
            bruto = item.get(chave)
            numero = normalizar_numero(str(bruto)) if bruto not in (None, "") else None
            if numero is None:
                continue
            lista = indice.setdefault((numero, unidade), [])
            if item not in lista:
                lista.append(item)
    return indice


def vincular_numero(trecho, valor, unidade, indice):
    """Vincula um número encontrado no produto ao registro de métricas.

    Devolve (registros, unidade_efetiva): os registros com o mesmo valor e a
    mesma unidade. Quando o número não traz unidade (valor de série de
    gráfico, por exemplo), casa por valor em qualquer unidade e a unidade
    efetiva vem do registro. Lista vazia quando não há métrica correspondente:
    o número não tem origem no registro.
    """
    candidatos = indice.get((valor, unidade))
    if candidatos:
        return list(candidatos), unidade
    if unidade == "":
        encontrados = []
        for (v, _u), registros in indice.items():
            if v == valor:
                encontrados.extend(registros)
        if encontrados:
            return encontrados, normalizar_unidade(encontrados[0].get("unidade", ""))
    return [], unidade


def conferir_registro_com_tabela(registros, tabela):
    """Confere cada registro de .numeros.json contra a tabela canônica.

    ``tabela`` é o dict de carregar_csv: metric_id -> linha. Devolve a lista
    de divergências (textos); vazia quando registro e tabela concordam sobre
    métrica, valor original, valor exibido e unidade.
    """
    divergencias = []
    for item in registros or []:
        metric_id = item.get("metric_id", "")
        linha = tabela.get(metric_id)
        if linha is None:
            divergencias.append(f"métrica {metric_id} do registro não está na tabela canônica")
            continue
        try:
            original = Decimal((linha.get("value") or "").strip())
        except InvalidOperation:
            divergencias.append(f"métrica {metric_id} com valor não numérico na tabela canônica")
            continue
        try:
            texto_canonico, exibido = formatar_metrica(linha)
        except ValueError as erro:
            divergencias.append(f"métrica {metric_id}: {erro}")
            continue
        bruto = item.get("valor")
        if bruto not in (None, "") and normalizar_numero(str(bruto)) != original:
            divergencias.append(f"métrica {metric_id}: registro diz {bruto}, "
                                f"tabela canônica diz {linha.get('value')}")
        bruto = item.get("valor_exibido")
        if bruto not in (None, "") and normalizar_numero(str(bruto)) != exibido:
            divergencias.append(f"métrica {metric_id}: valor exibido no registro ({bruto}) "
                                f"difere do formato canônico ({texto_canonico})")
        if normalizar_unidade(item.get("unidade", "")) != normalizar_unidade(linha.get("unit", "")):
            divergencias.append(f"métrica {metric_id}: unidade no registro ({item.get('unidade')}) "
                                f"difere da tabela canônica ({linha.get('unit')})")
    return divergencias


def localizar_tabela_canonica(caminho, indicada=None):
    """Localiza a tabela canônica de métricas para um produto.

    Ordem: o caminho indicado; ``metricas-publicacao.csv`` ao lado do produto;
    qualquer ``metricas*.csv`` ao lado do produto. Devolve (caminho, None) ou
    (None, aviso) quando não há tabela: a conferência contra a tabela não é
    feita, e o registro .numeros.json continua sendo conferido.
    """
    if indicada:
        indicado = Path(indicada)
        if indicado.is_file():
            return indicado, None
        return None, f"tabela canônica indicada não encontrada: {indicada}"
    pasta = Path(caminho).resolve().parent
    candidato = pasta / "metricas-publicacao.csv"
    if candidato.is_file():
        return candidato, None
    outros = sorted(pasta.glob("metricas*.csv"))
    if outros:
        return outros[0], None
    return None, ("tabela canônica de métricas não localizada: conferência contra a "
                  "tabela não feita; conferido apenas o registro .numeros.json")


def carregar_registro_e_tabela(caminho, metricas_csv=None):
    """Carrega o registro .numeros.json e a tabela canônica de um produto.

    Devolve (registros, tabela, avisos): registros é None quando não há
    .numeros.json ao lado do produto; tabela é None quando não há tabela
    canônica ou ela não pôde ser carregada (com aviso) — nesse caso a
    conferência contra a tabela é pulada, e o registro continua conferido.
    """
    origem = Path(str(caminho) + ".numeros.json")
    if not origem.is_file():
        return None, None, []
    registros = json.loads(origem.read_text(encoding="utf-8"))
    tabela_caminho, aviso_tabela = localizar_tabela_canonica(caminho, metricas_csv)
    avisos = [aviso_tabela] if aviso_tabela else []
    tabela = None
    if tabela_caminho is not None:
        try:
            tabela, pendencias = carregar_csv(tabela_caminho)
            avisos += [f"tabela canônica: {p}" for p in pendencias]
        except (OSError, ValueError) as erro:
            avisos.append(f"tabela canônica não carregada ({tabela_caminho.name}): {erro}")
    return registros, tabela, avisos


# Identificadores administrativos: números que não são métricas e não entram
# na conferência — normas, processos, SEI, datas e períodos de referência.
# A máscara preserva o tamanho do trecho (espaços), para não deslocar os
# demais números do texto.
PADROES_ADMINISTRATIVOS = (
    # Norma com número e ano: Lei 14.133/2021, Decreto 10.000/2020, Lei 8.666.
    re.compile(r"\b(?:lei|decreto|portaria|resolução|resolucao|instrução normativa|instrucao normativa|medida provisória|medida provisoria|emenda constitucional|lei complementar)\s+(?:n\.?\s*º?\s*)?[\d.,/]+", re.I),
    # Processo ou SEI com ano: 12345.678901/2024-12, 00000.000000/2026-00, 12/2026.
    re.compile(r"\b\d[\d.]*\/\d{4}(?:-\d{2})?\b"),
    # Processo ou SEI sem ano: grupos longos de dígitos separados por ponto.
    re.compile(r"\b\d{4,}\.\d{4,}\b"),
    # Datas: 02/12/2026, 4 de dezembro de 2026, 2026-12-04, 2025-02.
    re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b"),
    re.compile(r"\b\d{1,2}\s+de\s+(?:janeiro|fevereiro|março|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\s+de\s+\d{4}\b", re.I),
    re.compile(r"\b\d{4}-\d{2}(?:-\d{2})?\b"),
)


def mascarar_identificadores(texto):
    """Texto com identificadores administrativos substituídos por espaços.

    Normas (Lei 14.133/2021), processos e SEI (12345.678901/2024-12), datas
    (4 de dezembro de 2026, 02/12/2026) e períodos (2025-02) não são
    métricas: mascarados antes da extração, não geram falso erro nem falso
    acerto. O tamanho é preservado para as posições não se deslocarem.
    """
    mascarado = texto or ""
    for padrao in PADROES_ADMINISTRATIVOS:
        mascarado = padrao.sub(lambda m: " " * len(m.group(0)), mascarado)
    return mascarado


# Número que pode ser uma métrica no produto final: com vírgula decimal,
# percentual, valor em reais, pontos percentuais, milhar com ponto ou sufixo
# mil/mi/bi. Anos, contagens e números de tabela não casam: um número sem
# unidade e sem vírgula decimal não é conferido.
PADRAO_NUMERO_PRODUTO = re.compile(r"""
    (?:R\$\s?)?\d{1,3}(?:\.\d{3})+(?:,\d+)?(?:\s?(?:%|p\.p\.))?  # 1.234.567,50 | 14.133
  | (?:R\$\s?)?\d+,\d+(?:\s?(?:%|p\.p\.|mil|mi|bi))?             # 12,5% | 1,31 | 2,5 mil
  | \d+\s?%                                                       # 65%
  | \d+\s?(?:p\.p\.|mil|mi|bi)\b                                 # 5 p.p. | 2 mil
  | R\$\s?\d[\d.,]*                                               # R$ 10
""", re.VERBOSE | re.IGNORECASE)


def extrair_numeros(texto):
    """Números de um texto, com valor normalizado e unidade.

    Devolve [(trecho, Decimal, unidade_normalizada)]. Identificadores
    administrativos são mascarados antes (ver mascarar_identificadores) e
    um número que faz parte de um token maior (dígito, ponto, barra ou
    vírgula colados antes ou depois) é descartado, para que "345.678" dentro
    de "12345.678901" não vire métrica.
    """
    mascarado = mascarar_identificadores(texto)
    achados = []
    for m in PADRAO_NUMERO_PRODUTO.finditer(mascarado):
        inicio, fim = m.span()
        antes = mascarado[inicio - 1] if inicio > 0 else ""
        depois = mascarado[fim] if fim < len(mascarado) else ""
        depois2 = mascarado[fim + 1] if fim + 1 < len(mascarado) else ""
        if antes.isdigit():
            continue
        if depois.isdigit() or (depois in "./" and depois2.isdigit()) or (depois == "," and depois2.isdigit()):
            continue
        trecho = m.group(0)
        numero = normalizar_numero(trecho)
        if numero is None:
            continue
        achados.append((trecho, numero, normalizar_unidade(unidade_de_texto(trecho))))
    return achados
