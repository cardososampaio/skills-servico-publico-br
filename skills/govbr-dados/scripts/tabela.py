"""Leitura de tabelas locais (CSV, TSV ou XLSX) para os scripts desta skill.

As linhas são lidas só dentro do processo: quem usa estas funções devolve
agregados e nunca imprime registros. Outros formatos (SPSS, Stata, largura
fixa, Parquet) devem ser convertidos para CSV no ambiente local.

Funções:
    ler(caminho, separador=None, codificacao="utf-8-sig", planilha=None)
        devolve (colunas, linhas), em que linhas é um iterador de listas de texto
    categoria(valor)
        normaliza um código para comparação: "1", " 1 " e "1.0" são a mesma categoria
    sugere_identificador(nome), recusar_identificadores(nomes)
        triagem de nomes de coluna que indicam dado pessoal
"""
import csv
import re
import unicodedata
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

INTEIRO_COM_ZERO = re.compile(r"([+-]?(?:0|[1-9][0-9]*))\.0+")
NOME_PESSOAL = re.compile(
    r"cpf|e_?mail|telefone|celular|matricula|siape|endereco|logradouro|nascimento|passaporte|prontuario"
    r"|(^|_)(rg|nis|pis|cns|cep|titulo_eleitor|responsavel|beneficiario|paciente|solicitante|requerente|titular)($|_)"
    r"|^nome($|_(?!municipio|orgao|unidade|uf|regiao|programa|acao|variavel|indicador))")
MAXIMO_GRUPOS = 6000


def normalizar(nome):
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", sem_acento.lower()).strip("_")


def sugere_identificador(nome):
    return bool(NOME_PESSOAL.search(normalizar(nome)))


def recusar_identificadores(nomes):
    """Agrupar por identificador faria a saída listar pessoas."""
    suspeitas = [n for n in nomes if sugere_identificador(n)]
    if suspeitas:
        raise ValueError(f"não agrupe por coluna que sugere identificador pessoal: {suspeitas}")


def categoria(valor):
    texto = str(valor).strip()
    achado = INTEIRO_COM_ZERO.fullmatch(texto)
    return achado.group(1) if achado else texto


def _celula(valor):
    if valor is None:
        return ""
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    if isinstance(valor, (date, datetime)):
        return valor.isoformat()
    return str(valor)


def _separador(primeira_linha):
    return max((",", ";", "\t", "|"), key=primeira_linha.count)


def _cabecalho(colunas):
    colunas = [c.strip() for c in colunas]
    if not colunas or not any(colunas):
        raise ValueError("arquivo sem cabeçalho")
    if len(set(colunas)) != len(colunas):
        raise ValueError("colunas com nomes repetidos")
    return colunas


@contextmanager
def ler(caminho, separador=None, codificacao="utf-8-sig", planilha=None):
    caminho = Path(caminho)
    sufixo = caminho.suffix.lower()
    if sufixo in (".xlsx", ".xlsm"):
        import openpyxl
        livro = openpyxl.load_workbook(caminho, read_only=True, data_only=True)
        try:
            aba = livro[planilha] if planilha else livro.worksheets[0]
            linhas = aba.iter_rows(values_only=True)
            colunas = _cabecalho([_celula(v) for v in next(linhas, ())])
            yield colunas, ([_celula(v) for v in linha[:len(colunas)]] for linha in linhas
                            if any(v not in (None, "") for v in linha))
        finally:
            livro.close()
    elif sufixo in (".csv", ".tsv", ".txt"):
        try:
            with caminho.open(encoding=codificacao, newline="") as f:
                primeira = f.readline()
                f.seek(0)
                leitor = csv.reader(f, delimiter=separador or _separador(primeira))
                colunas = _cabecalho(next(leitor, []))

                def linhas():
                    for numero, linha in enumerate(leitor, start=2):
                        if not linha:
                            continue
                        if len(linha) != len(colunas):
                            raise ValueError(f"linha {numero} com número de campos diferente do cabeçalho")
                        yield linha

                yield colunas, linhas()
        except UnicodeDecodeError:
            raise ValueError(f"codificação diferente de {codificacao}: informe, por exemplo, latin-1") from None
    else:
        raise ValueError(f"formato {sufixo or '(sem extensão)'} não lido: converta para CSV ou XLSX no ambiente local")


def indices(colunas, pedidas):
    faltam = [c for c in pedidas if c not in colunas]
    if faltam:
        raise ValueError(f"colunas ausentes no arquivo: {faltam}")
    return [colunas.index(c) for c in pedidas]
