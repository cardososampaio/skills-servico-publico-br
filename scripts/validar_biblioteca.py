"""Valida as skills da biblioteca contra o contrato descrito em CONTRATO.md.

O que é verificado em cada pasta de skills/:
  - SKILL.md em UTF-8 sem BOM, com frontmatter YAML e só campos do padrão aberto;
  - nome em kebab-case, com o prefixo da biblioteca e igual ao nome da pasta;
  - descrição dentro do limite e com gatilho negativo ("não usar para ...");
  - corpo com as oito seções obrigatórias, na ordem, nenhuma vazia, e dentro
    dos limites de linhas e de caracteres;
  - references/, assets/ e evals/ sem subpastas; scripts/ com no máximo um nível;
  - links relativos resolvem; sem caminhos no estilo Windows;
  - arquivos do núcleo idênticos à origem em nucleo/;
  - imports de scripts limitados à biblioteca padrão e aos pacotes do perfil;
  - pelo menos três casos de avaliação com os campos obrigatórios;
  - sem cache de Python nem padrões de segredo em texto ou código;
  - nenhum nome ou descrição repetido entre skills.

Saída: uma linha por skill e a lista de problemas. Com --json, a estrutura
completa. Código de saída 1 se houver qualquer erro; avisos não reprovam.

Uso:
    python validar_biblioteca.py [--skill NOME] [--json]
"""
import argparse
import ast
import json
import re
import sys
from pathlib import Path

PREFIXO = "govbr-"
SECOES = [
    "Quando usar", "Quando não usar", "Antes de começar", "Fluxo de trabalho",
    "Regras", "Entrega e revisão humana", "Exemplos e casos de borda", "Referências",
]
CAMPOS_PERMITIDOS = {"name", "description", "license", "compatibility", "metadata"}
PACOTES_NUCLEO = {
    "pandas", "numpy", "scipy", "matplotlib", "openpyxl", "docx", "pptx", "pypdf",
    "reportlab", "playwright", "PIL", "fitz", "pymupdf", "pdfplumber",
}
PACOTES_ESTENDIDO = {"duckdb", "polars", "pandera", "statsmodels", "requests"}
LIMITE_LINHAS = 500
LIMITE_LINHAS_REFERENCIAS = 150
LIMITE_CARACTERES = 20_000
LIMITE_DESCRICAO = 1024
ALVO_DESCRICAO = 350
EXTENSOES_TEXTO = {".md", ".txt", ".json", ".csv", ".yaml", ".yml", ".py"}
RESULTADOS_AVALIACAO = ("atendeu", "parcial", "nao_atendeu")
PADRAO_SEGREDO = re.compile(
    r"""(api[_-]?key|access[_-]?token|token|senha|password|secret)\s*[=:]\s*["']?[A-Za-z0-9_\-\.]{16,}""", re.I)
PADRAO_LINK = re.compile(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
PADRAO_CAMINHO_WINDOWS = re.compile(r"[A-Za-z]:\\|(?<![\w`])[\w.-]+\\[\w.-]+")


def limpar_valor(valor):
    valor = valor.strip()
    if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "'\"":
        return valor[1:-1]
    return valor


def ler_frontmatter(texto):
    """Lê um frontmatter simples: chave e valor na mesma linha, mapa aninhado
    sob metadata: e blocos com > ou |. Levanta ValueError se não conseguir ler."""
    linhas = texto.split("\n")
    if not linhas or linhas[0].strip() != "---":
        raise ValueError("sem frontmatter")
    fim = next((i for i in range(1, len(linhas)) if linhas[i].strip() == "---"), None)
    if fim is None:
        raise ValueError("frontmatter sem fechamento")
    campos, atual, aninhado = {}, None, None
    for linha in linhas[1:fim]:
        if not linha.strip() or linha.lstrip().startswith("#"):
            continue
        recuo = len(linha) - len(linha.lstrip(" "))
        if recuo > 0 and atual is not None:
            if aninhado is not None:
                m = re.match(r"\s*([A-Za-z0-9_-]+):\s*(.*)$", linha)
                if m:
                    aninhado[m.group(1)] = limpar_valor(m.group(2))
            else:
                campos[atual] = (campos[atual] + " " + linha.strip()).strip()
            continue
        m = re.match(r"([A-Za-z_-]+):\s*(.*)$", linha)
        if not m:
            raise ValueError("linha fora do formato chave: valor")
        chave, valor = m.group(1), m.group(2).strip()
        atual, aninhado = chave, None
        if valor in (">", "|", ">-", "|-"):
            campos[chave] = ""
        elif valor == "":
            aninhado = {} if chave == "metadata" else None
            campos[chave] = {} if aninhado is not None else ""
        else:
            campos[chave] = limpar_valor(valor)
    return campos, "\n".join(linhas[fim + 1:])


def titulos_h2(corpo):
    """Títulos de segundo nível fora de blocos de código."""
    titulos, em_codigo = [], False
    for linha in corpo.split("\n"):
        if linha.lstrip().startswith("```"):
            em_codigo = not em_codigo
        elif not em_codigo and re.match(r"## ", linha):
            titulos.append(linha[3:].strip())
    return titulos


def secoes_vazias(corpo):
    """Seções de segundo nível sem texto nem comando, ignorando blocos de código."""
    vazias, atual, tem_conteudo, em_codigo = [], None, False, False
    for linha in corpo.split("\n"):
        if linha.lstrip().startswith("```"):
            em_codigo = not em_codigo
            tem_conteudo = tem_conteudo or not em_codigo
        elif not em_codigo and re.match(r"## ", linha):
            if atual is not None and not tem_conteudo:
                vazias.append(atual)
            atual, tem_conteudo = linha[3:].strip(), False
        elif atual is not None and linha.strip():
            tem_conteudo = True
    if atual is not None and not tem_conteudo:
        vazias.append(atual)
    return vazias


def ler_python(arquivo):
    """Devolve (módulos importados, docstring). (None, None) se houver erro de sintaxe."""
    try:
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
    except (SyntaxError, ValueError):
        return None, None
    nomes = set()
    for no in ast.walk(arvore):
        if isinstance(no, ast.Import):
            nomes.update(alias.name.split(".")[0] for alias in no.names)
        elif isinstance(no, ast.ImportFrom) and no.level == 0 and no.module:
            nomes.add(no.module.split(".")[0])
    return nomes, ast.get_docstring(arvore) or ""


def validar_estrutura(pasta):
    erros = []
    for sub in ("references", "assets", "evals"):
        base = pasta / sub
        if base.is_dir() and any(p.is_dir() for p in base.iterdir()):
            erros.append(f"{sub}/ deve ser plano (sem subpastas)")
    scripts = pasta / "scripts"
    if scripts.is_dir():
        for p in scripts.iterdir():
            if p.is_dir() and p.name != "__pycache__" and any(q.is_dir() for q in p.iterdir()):
                erros.append("scripts/ admite no máximo um nível de subpasta")
    for p in sorted(pasta.rglob("*")):
        if p.name == "__pycache__" or p.suffix == ".pyc":
            erros.append(f"arquivo de cache: {p.relative_to(pasta).as_posix()}")
    return erros


def sem_blocos_de_codigo(texto):
    """Remove blocos de código cercados por ``` ou ~~~. O bloco só fecha com a mesma
    cerca que o abriu, para que um exemplo com ``` dentro de ~~~ continue sendo exemplo."""
    saida, cerca = [], None
    for linha in texto.split("\n"):
        marca = re.match(r"\s*(`{3,}|~{3,})", linha)
        if cerca is None and marca:
            cerca = marca.group(1)
        elif cerca is not None and marca and marca.group(1) == cerca and not linha.strip()[len(cerca):]:
            cerca = None
        elif cerca is None:
            saida.append(linha)
    return "\n".join(saida)


def validar_links(arquivo):
    """Links relativos precisam apontar para arquivo existente. Em Markdown, o
    caminho é relativo à pasta do arquivo que contém o link. Links dentro de
    blocos de código são exemplos de sintaxe e não são conferidos."""
    erros = []
    texto = arquivo.read_text(encoding="utf-8")
    for destino in PADRAO_LINK.findall(sem_blocos_de_codigo(texto) if arquivo.suffix == ".md" else texto):
        if re.match(r"^(https?:|mailto:|#)", destino):
            continue
        alvo = destino.split("#")[0]
        if not alvo:
            continue
        if "\\" in alvo:
            erros.append(f"link com barra invertida em {arquivo.name}: {destino}")
        elif not (arquivo.parent / alvo).exists():
            erros.append(f"link sem destino em {arquivo.name}: {alvo}")
    if PADRAO_CAMINHO_WINDOWS.search(texto):
        erros.append(f"caminho no estilo Windows em {arquivo.name}")
    return erros


def validar_imports(pasta):
    """Scripts usam só a biblioteca padrão e os pacotes do Perfil Núcleo. Os do
    Perfil Estendido só são aceitos em arquivo que declare esse perfil no docstring."""
    erros, scripts = [], pasta / "scripts"
    if not scripts.is_dir():
        return erros
    arquivos = sorted(scripts.rglob("*.py"))
    locais = {p.stem for p in arquivos} | {p.parent.name for p in arquivos if p.parent != scripts}
    for arquivo in arquivos:
        nomes, docstring = ler_python(arquivo)
        if nomes is None:
            erros.append(f"erro de sintaxe em {arquivo.name}")
            continue
        for nome in sorted(nomes - set(sys.stdlib_module_names) - locais - PACOTES_NUCLEO):
            if nome in PACOTES_ESTENDIDO and "Perfil Estendido" in docstring:
                continue
            erros.append(f"import fora do perfil em {arquivo.name}: {nome}")
    return erros


def validar_avaliacoes(pasta, publicacao=False):
    erros, avisos = [], []
    casos_arquivo = pasta / "evals" / "casos.json"
    if not casos_arquivo.is_file():
        return ["evals/casos.json ausente"], avisos
    try:
        casos = json.loads(casos_arquivo.read_text(encoding="utf-8"))
    except ValueError:
        return ["evals/casos.json inválido"], avisos
    ids = [c.get("id") for c in casos]
    if len(casos) < 3:
        erros.append(f"são necessários pelo menos 3 casos de avaliação (há {len(casos)})")
    if len(set(ids)) != len(ids):
        erros.append("ids de casos repetidos")
    for caso in casos:
        for campo in ("id", "titulo", "cenario"):
            if not caso.get(campo):
                erros.append(f"caso sem {campo}")
        if not caso.get("comportamentos_esperados"):
            erros.append(f"caso {caso.get('id')} sem comportamentos_esperados")
    registro = pasta / "evals" / "registro.json"
    if not registro.is_file():
        mensagem = "evals/registro.json ausente: avaliação comportamental ainda não registrada"
        if publicacao:
            erros.append(mensagem + " (obrigatório para publicação)")
        else:
            avisos.append(mensagem)
        return erros, avisos
    try:
        registrados = {r.get("id"): r for r in json.loads(registro.read_text(encoding="utf-8"))}
    except (ValueError, AttributeError, TypeError):
        return erros + ["evals/registro.json inválido"], avisos
    for caso in casos:
        for modo in ("sem_skill", "com_skill"):
            resultado = registrados.get(caso.get("id"), {}).get(modo, {}).get("resultado")
            if resultado not in RESULTADOS_AVALIACAO:
                avisos.append(f"caso {caso.get('id')} sem resultado {modo} registrado")
    return erros, avisos


def validar_nucleo(pasta, raiz):
    """Uma cópia do núcleo que difira da origem indica que foi editada à mão;
    uma cópia prevista na distribuição e ausente indica distribuição incompleta."""
    erros, nucleo = [], raiz / "nucleo"
    if not nucleo.is_dir():
        return erros
    try:
        distribuicao = json.loads((nucleo / "distribuicao.json").read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return ["nucleo/distribuicao.json inválido ou ausente"]
    skill = pasta.name
    for chave, destinos in distribuicao.items():
        if skill not in destinos and "*" not in destinos:
            continue
        origem = nucleo / chave
        destino = pasta / ("scripts" if chave.startswith("scripts/") else "references") / Path(chave).name
        if not origem.is_file():
            erros.append(f"origem do núcleo ausente: nucleo/{chave}")
        elif not destino.is_file():
            erros.append(f"cópia do núcleo ausente: {destino.relative_to(pasta).as_posix()}")
        elif destino.read_bytes() != origem.read_bytes():
            erros.append(f"cópia do núcleo divergente: {destino.relative_to(pasta).as_posix()}")
    return erros


def validar_segredos(pasta):
    erros = []
    for arquivo in sorted(pasta.rglob("*")):
        if arquivo.is_file() and arquivo.suffix in EXTENSOES_TEXTO:
            try:
                texto = arquivo.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            if PADRAO_SEGREDO.search(texto):
                erros.append(f"possível segredo em {arquivo.relative_to(pasta).as_posix()}")
    return erros


def validar_skill(pasta, raiz, publicacao=False):
    skill = pasta.name
    erros, avisos, campos = [], [], {}
    caminho = pasta / "SKILL.md"
    if not caminho.is_file():
        return {"skill": skill, "erros": ["SKILL.md ausente"], "avisos": [], "campos": campos}
    bruto = caminho.read_bytes()
    if bruto.startswith(b"\xef\xbb\xbf"):
        erros.append("SKILL.md com BOM")
    if b"\r\n" in bruto:
        avisos.append("SKILL.md com fim de linha CRLF")
    texto = bruto.decode("utf-8", errors="replace")
    if len(texto) > LIMITE_CARACTERES:
        erros.append(f"SKILL.md com {len(texto)} caracteres (limite {LIMITE_CARACTERES})")
    if texto.count("\n") + 1 > LIMITE_LINHAS:
        erros.append(f"SKILL.md com mais de {LIMITE_LINHAS} linhas")
    try:
        campos, corpo = ler_frontmatter(texto)
    except ValueError as erro:
        erros.append(f"frontmatter: {erro}")
        return {"skill": skill, "erros": erros, "avisos": avisos, "campos": campos}
    if extras := set(campos) - CAMPOS_PERMITIDOS:
        erros.append(f"campos fora do padrão aberto: {sorted(extras)}")
    nome, descricao = campos.get("name", ""), campos.get("description", "")
    if nome != skill:
        erros.append(f"name ({nome!r}) difere do nome da pasta")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", nome) or len(nome) > 64:
        erros.append("name fora do kebab-case ou com mais de 64 caracteres")
    if not nome.startswith(PREFIXO):
        erros.append(f"name sem o prefixo {PREFIXO}")
    if not descricao or len(descricao) > LIMITE_DESCRICAO:
        erros.append(f"description vazia ou com mais de {LIMITE_DESCRICAO} caracteres")
    if len(descricao) > ALVO_DESCRICAO:
        avisos.append(f"description com {len(descricao)} caracteres (alvo {ALVO_DESCRICAO})")
    if "não usar" not in descricao.lower():
        erros.append('description sem gatilho negativo ("não usar para ...")')
    if len(campos.get("compatibility", "")) > 500:
        erros.append("compatibility com mais de 500 caracteres")
    primeiras = [linha for linha in corpo.split("\n") if linha.strip()]
    if not primeiras or not primeiras[0].startswith("# "):
        erros.append("corpo não começa com título de primeiro nível")
    if (achadas := titulos_h2(corpo)) != SECOES:
        erros.append(f"seções: esperado {SECOES}; encontrado {achadas}")
    for vazia in secoes_vazias(corpo):
        erros.append(f"seção vazia: {vazia}")
    erros += validar_estrutura(pasta)
    for arquivo in sorted((pasta / "references").glob("*.md")):
        linhas = len(arquivo.read_text(encoding="utf-8", errors="replace").splitlines())
        if linhas > LIMITE_LINHAS_REFERENCIAS:
            erros.append(f"{arquivo.name} com {linhas} linhas (limite {LIMITE_LINHAS_REFERENCIAS} do CONTRATO; dividir por assunto)")
    for arquivo in [caminho] + sorted((pasta / "references").glob("*.md")):
        erros += validar_links(arquivo)
    erros += validar_imports(pasta)
    e, a = validar_avaliacoes(pasta, publicacao)
    erros, avisos = erros + e, avisos + a
    erros += validar_nucleo(pasta, raiz)
    erros += validar_segredos(pasta)
    return {"skill": skill, "erros": sorted(set(erros)), "avisos": sorted(set(avisos)), "campos": campos}


def validar_biblioteca(raiz, apenas=None, publicacao=False):
    pasta_skills = raiz / "skills"
    if not pasta_skills.is_dir():
        return [{"skill": "(biblioteca)", "erros": ["pasta skills/ ausente"], "avisos": [], "campos": {}}]
    pastas = sorted(p for p in pasta_skills.iterdir() if p.is_dir() and (not apenas or p.name == apenas))
    resultados = [validar_skill(p, raiz, publicacao) for p in pastas]
    for i, a in enumerate(resultados):
        for b in resultados[i + 1:]:
            for chave in ("name", "description"):
                if a["campos"].get(chave) and a["campos"].get(chave) == b["campos"].get(chave):
                    a["erros"].append(f"{chave} repetida com {b['skill']}")
    return resultados


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--skill", help="valida só a skill informada")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--publicacao", action="store_true", help="portão de publicação: registro de avaliação ausente reprova")
    parser.add_argument("--raiz", default=str(Path(__file__).resolve().parents[1]))
    args = parser.parse_args()
    resultados = validar_biblioteca(Path(args.raiz).resolve(), args.skill, args.publicacao)
    if args.json:
        print(json.dumps(resultados, ensure_ascii=False, indent=2))
    else:
        for r in resultados:
            print(f"{'ERRO' if r['erros'] else 'OK   '} {r['skill']}")
            for problema in r["erros"]:
                print(f"  - erro: {problema}")
            for aviso in r["avisos"]:
                print(f"  - aviso: {aviso}")
    raise SystemExit(1 if any(r["erros"] for r in resultados) else 0)


if __name__ == "__main__":
    principal()
