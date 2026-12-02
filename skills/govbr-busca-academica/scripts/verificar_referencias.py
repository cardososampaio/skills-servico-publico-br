"""Confere referências bibliográficas contra o registro oficial de cada DOI.

Uma referência só é verificada quando o DOI existe e o título e o ano
informados correspondem ao registro. DOI existente não prova que a
referência aponte para o documento certo, nem que a afirmação atribuída a ele
esteja no texto.

Entrada: CSV com as colunas doi,titulo,ano (ano pode ficar vazio).
Saída: verificacao.csv e verificacao.json na pasta indicada por --saida.

Situações possíveis:
  verificada      DOI encontrado, título semelhante e ano compatível;
  divergente      DOI encontrado, mas título ou ano não correspondem;
  nao_encontrada  DOI não existe no Crossref nem no OpenAlex;
  doi_invalido    fora do formato de DOI;
  erro            falha de rede ou resposta inválida após a consulta;
  nao_verificado  modo --offline: só a forma do DOI foi examinada.

O Crossref é consultado primeiro e o OpenAlex como alternativa. A ausência
em ambas não prova inexistência: documentos brasileiros e antigos podem
estar fora dessas bases. Sem rede (por exemplo, no sandbox do Copilot), use
--offline e confira cada referência pela ferramenta de busca do agente.
"""
import argparse
import csv
import json
import re
import time
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

PADRAO_DOI = re.compile(r"10\.\d{4,9}/\S+", re.I)
SITUACOES = ("verificada", "divergente", "nao_encontrada", "doi_invalido", "erro", "nao_verificado")
CAMPOS = ("doi", "situacao", "similaridade", "titulo_informado", "ano_informado",
          "titulo_registro", "anos_registro", "base", "mensagem")


def normalizar_doi(doi):
    doi = (doi or "").strip()
    doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", doi, flags=re.I)
    return doi.rstrip(".,;)")


def normalizar_titulo(texto):
    """Minúsculas, sem acentos e só com letras e dígitos, para comparar títulos."""
    sem_acento = unicodedata.normalize("NFKD", texto or "")
    apenas_letras = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", apenas_letras.lower()))


def similaridade(a, b):
    return SequenceMatcher(None, normalizar_titulo(a), normalizar_titulo(b)).ratio()


def _abrir(url, abridor, timeout):
    pedido = Request(url, headers={"User-Agent": "govbr-skills/1.0"})
    with abridor(pedido, timeout=timeout) as resposta:
        return json.loads(resposta.read().decode("utf-8"))


def registrar_crossref(doi, abridor, timeout, email=""):
    """Devolve (títulos, anos) do registro Crossref do DOI."""
    contato = f"?mailto={quote(email)}" if email else ""
    dados = _abrir(f"https://api.crossref.org/works/{quote(doi, safe='')}{contato}", abridor, timeout)
    mensagem = dados.get("message", {})
    datas = mensagem.get("issued", {}).get("date-parts") or []
    return list(mensagem.get("title") or [""]), [parte[0] for parte in datas if parte]


def registrar_openalex(doi, abridor, timeout):
    """Devolve (títulos, anos) do registro OpenAlex do DOI."""
    dados = _abrir(f"https://api.openalex.org/works/doi:{quote(doi, safe='')}", abridor, timeout)
    return [dados.get("title") or ""], [dados.get("publication_year")]


def buscadores_padrao(abridor, timeout, email=""):
    """Ordem de consulta: Crossref, depois OpenAlex."""
    return (
        ("crossref", lambda doi: registrar_crossref(doi, abridor, timeout, email)),
        ("openalex", lambda doi: registrar_openalex(doi, abridor, timeout)),
    )


def verificar_referencia(referencia, buscadores, limite_similaridade=0.85):
    """Compara uma referência (doi, titulo, ano) com os registros das bases.
    Um 404 em uma base faz a consulta seguir para a próxima; outro erro de
    rede interrompe a verificação da referência."""
    doi = normalizar_doi(referencia.get("doi"))
    if not PADRAO_DOI.fullmatch(doi):
        return {"doi": doi or referencia.get("doi"), "situacao": "doi_invalido"}
    titulo = (referencia.get("titulo") or "").strip()
    ano = str(referencia.get("ano") or "").strip()
    resultado = {"doi": doi, "titulo_informado": titulo, "ano_informado": ano or None}
    try:
        for nome, consultar in buscadores:
            try:
                titulos, anos = consultar(doi)
            except HTTPError as erro:
                if erro.code == 404:
                    continue
                raise
            encontrado = next((t for t in titulos if t), "")
            if not encontrado:
                continue
            anos_registro = sorted({int(a) for a in anos if str(a).isdigit()})
            resultado.update(
                titulo_registro=encontrado,
                anos_registro=anos_registro,
                similaridade=round(similaridade(titulo, encontrado), 3),
                base=nome,
            )
            titulo_igual = not titulo or resultado["similaridade"] >= limite_similaridade
            # Diferença de um ano é comum entre publicação impressa e online.
            ano_igual = (not ano.isdigit()) or int(ano) in anos_registro or any(abs(int(ano) - a) == 1 for a in anos_registro)
            resultado["situacao"] = "verificada" if titulo_igual and ano_igual else "divergente"
            return resultado
        resultado["situacao"] = "nao_encontrada"
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError, AttributeError) as erro:
        resultado.update(situacao="erro", mensagem=str(erro)[:200])
    return resultado


def ler_referencias(caminho):
    """Lê CSV ou JSON com as colunas doi, titulo e ano."""
    caminho = Path(caminho)
    if caminho.suffix.lower() == ".json":
        itens = json.loads(caminho.read_text(encoding="utf-8"))
        return [{"doi": i.get("doi", ""), "titulo": i.get("titulo", ""), "ano": i.get("ano", "")} for i in itens]
    with caminho.open(encoding="utf-8", newline="") as f:
        return [{"doi": r.get("doi", ""), "titulo": r.get("titulo", ""), "ano": r.get("ano", "")}
                for r in csv.DictReader(f)]


def verificar_lista(referencias, *, offline=False, abridor=urlopen, timeout=30,
                    email="", pausa=0.2, esperar=time.sleep, limite_similaridade=0.85):
    """Verifica cada referência, com uma pequena pausa entre consultas para
    respeitar os limites das bases. No modo offline, só a forma do DOI."""
    if offline:
        return [{"doi": normalizar_doi(r.get("doi")),
                 "situacao": "nao_verificado" if PADRAO_DOI.fullmatch(normalizar_doi(r.get("doi"))) else "doi_invalido"}
                for r in referencias]
    buscadores = buscadores_padrao(abridor, timeout, email)
    resultados = []
    for referencia in referencias:
        resultados.append(verificar_referencia(referencia, buscadores, limite_similaridade))
        esperar(pausa)
    return resultados


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("referencias", help="CSV ou JSON com doi, titulo e ano")
    parser.add_argument("--saida", required=True)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--email", default="", help="contato para o Crossref")
    parser.add_argument("--limite", type=float, default=0.85, help="similaridade mínima de título")
    args = parser.parse_args()
    try:
        resultados = verificar_lista(ler_referencias(args.referencias), offline=args.offline,
                                     limite_similaridade=args.limite)
    except (OSError, ValueError, KeyError, csv.Error) as erro:
        resultados = [{"situacao": "erro", "mensagem": str(erro)[:200]}]
    pasta = Path(args.saida)
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "verificacao.json").write_text(
        json.dumps(resultados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (pasta / "verificacao.csv").open("w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=CAMPOS, extrasaction="ignore")
        escritor.writeheader()
        escritor.writerows(resultados)
    resumo = {s: sum(1 for r in resultados if r["situacao"] == s) for s in SITUACOES}
    problemas = resumo["divergente"] + resumo["nao_encontrada"] + resumo["doi_invalido"] + resumo["erro"]
    print(json.dumps({"ok": problemas == 0 and resultados, "total": len(resultados), "resumo": resumo},
                     ensure_ascii=False, indent=2))
    raise SystemExit(0 if problemas == 0 and resultados else 1)


if __name__ == "__main__":
    principal()
