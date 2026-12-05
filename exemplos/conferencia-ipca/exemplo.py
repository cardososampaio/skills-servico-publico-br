"""Exemplo ponta a ponta da skill govbr-dados com dados reais.

Baixa a variação mensal do IPCA de duas fontes oficiais (IBGE e Banco Central),
valida o arquivo tratado, registra tudo no manifesto, concilia as duas fontes e
monta a planilha. Rodar a partir desta pasta, com rede:

    python exemplo.py

O que o exemplo mostra:
  - leitura dos descritores da tabela antes de consultar (evita variável errada);
  - coleta com baixar.py, preservando os bytes e gravando o hash;
  - contrato de dados e validação com validar_csv.py;
  - conciliação entre fontes independentes com conciliar.py;
  - planilha com openpyxl seguindo as regras de acessibilidade de planilhas.
"""
import argparse
import json
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "nucleo" / "scripts"))

import baixar  # noqa: E402
import conciliar  # noqa: E402
import manifesto  # noqa: E402
import validar_csv  # noqa: E402

PERIODOS = ("202501", "202502", "202503")
TABELA = "1737"      # IPCA - série histórica (verificado nos descritores em 2/12/2026)
VARIÁVEL = "63"      # IPCA - variação mensal, em por cento
URL_IBGE = (f"https://servicodados.ibge.gov.br/api/v3/agregados/{TABELA}/periodos/"
            f"{'%7C'.join(PERIODOS)}/variaveis/{VARIÁVEL}?localidades=N1[all]")
URL_BCB = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?dataInicial=01/01/2025&dataFinal=01/04/2025&formato=json"
CONTRATO = {
    "dataset_id": "ipca_mensal_brasil", "producer": "IBGE e Banco Central do Brasil",
    "classification": "publico_agregado_nao_pessoal", "encoding": "utf-8", "delimiter": ",",
    "min_rows": len(PERIODOS) * 2, "primary_key": ["fonte", "periodo"], "allow_extra_columns": False,
    "columns": {
        "fonte": {"type": "string", "nullable": False, "allowed": ["IBGE", "BCB"]},
        "periodo": {"type": "string", "nullable": False, "pattern": "[0-9]{6}"},
        "valor": {"type": "decimal", "nullable": False},
        "unidade": {"type": "string", "nullable": False, "allowed": ["%"]},
    },
}


def mes_bc(data):
    """Converte '01/01/2025' em '202501'."""
    dia, mes, ano = data.split("/")
    return f"{ano}{mes}"


def principal(saida=None):
    projeto = Path(saida or tempfile.mkdtemp(prefix="exemplo-ipca-"))
    if any(projeto.iterdir()) if projeto.is_dir() else projeto.exists():
        raise ValueError("Use uma pasta nova ou vazia para preservar os dados da execução anterior.")
    for pasta in ("raw", "processed", "evidence", "outputs"):
        (projeto / pasta).mkdir(parents=True, exist_ok=True)
    resumo = {"projeto": str(projeto), "fontes": []}

    # 1. Coleta: bytes originais preservados, com hash e data em arquivo ao lado.
    # Allowlist explícita: sem ela, baixar() recusa o download (fail-closed).
    origens = {
        "IBGE": baixar.baixar(URL_IBGE, projeto / "raw" / "ibge_agregados_1737.json", tipo_esperado="application/json",
                              hosts_permitidos={"servicodados.ibge.gov.br"}),
        "BCB": baixar.baixar(URL_BCB, projeto / "raw" / "bcb_sgs_433.json", tipo_esperado="application/json",
                             hosts_permitidos={"api.bcb.gov.br"}),
    }
    for fonte, meta in origens.items():
        resumo["fontes"].append({"fonte": fonte, "resultado": meta["resultado"], "bytes": meta["bytes"], "sha256": meta["sha256"]})
    if not all(m["resultado"] == "ok" for m in origens.values()):
        resumo["erro"] = "coleta_incompleta"
        return resumo

    # 2. Tratamento: uma linha por fonte e período, valor como texto decimal exato.
    ibge = json.loads((projeto / "raw" / "ibge_agregados_1737.json").read_text(encoding="utf-8"))
    serie_ibge = ibge[0]["resultados"][0]["series"][0]["serie"]
    bcb = json.loads((projeto / "raw" / "bcb_sgs_433.json").read_text(encoding="utf-8"))
    serie_bcb = {mes_bc(item["data"]): item["valor"] for item in bcb}
    linhas = [("fonte", "periodo", "valor", "unidade")]
    linhas += [("IBGE", p, str(Decimal(serie_ibge[p])), "%") for p in PERIODOS if p in serie_ibge]
    linhas += [("BCB", p, str(Decimal(serie_bcb[p])), "%") for p in PERIODOS if p in serie_bcb]
    tratado = projeto / "processed" / "ipca_mensal.csv"
    tratado.write_text("\n".join(",".join(l) for l in linhas) + "\n", encoding="utf-8")

    # 3. Validação contra o contrato.
    resumo["validacao"] = validar_csv.validar(tratado, CONTRATO)
    if not resumo["validacao"]["ok"]:
        return resumo

    # 4. Manifesto: cada arquivo com hash, origem e data de coleta.
    # Classificação explícita (dados públicos agregados, sem dado pessoal) e
    # completude com justificativa: o contrato novo reprova manifesto sem
    # classificação e "complete" sem o critério de cobertura.
    for arquivo, fonte in (("raw/ibge_agregados_1737.json", "IBGE"), ("raw/bcb_sgs_433.json", "BCB")):
        meta = origens[fonte]
        registro = manifesto.entrada(projeto / arquivo, projeto, meta["url"], "2025-01 a 2025-03",
                                     meta["consulta_redigida"], "raw", meta["recuperado_em"],
                                     classificacao="publico_agregado_nao_pessoal")
        manifesto.adicionar(projeto / "manifesto.json", registro, "exemplo-ipca-2025")
    registro = manifesto.entrada(tratado, projeto, origens["IBGE"]["url"], "2025-01 a 2025-03",
                                 "Derivado dos arquivos raw do IBGE e BCB neste manifesto", "processed",
                                 classificacao="publico_agregado_nao_pessoal")
    manifesto.adicionar(projeto / "manifesto.json", registro, "exemplo-ipca-2025")
    completo = len(linhas) - 1 == len(PERIODOS) * 2
    manifesto.definir_completude(
        projeto / "manifesto.json",
        "complete" if completo else "partial",
        "Cobertura: os tres periodos pedidos (202501 a 202503) nas duas fontes; "
        f"{len(linhas) - 1} linhas = {len(PERIODOS)} periodos x 2 fontes." if completo else
        "Cobertura parcial: nem todos os periodos pedidos nas duas fontes; ver linhas do CSV tratado.")
    dados_manifesto = json.loads((projeto / "manifesto.json").read_text(encoding="utf-8"))
    resumo["manifesto"] = manifesto.verificar(projeto, dados_manifesto, exigir_completo=True)

    # 5. Conciliação: a mesma métrica por dois produtores independentes.
    for fonte in ("IBGE", "BCB"):
        with (projeto / "evidence" / f"{fonte.lower()}.csv").open("w", encoding="utf-8") as f:
            f.write("metric_id,value,unit,reference_period,scope\n")
            for linha in linhas[1:]:
                if linha[0] == fonte:
                    f.write(f"ipca_mensal_{linha[1]},{linha[2]},%,{linha[1][:4]}-M{linha[1][4:]},Brasil\n")
    resumo["conciliacao"] = conciliar.comparar(projeto / "evidence" / "ibge.csv", projeto / "evidence" / "bcb.csv", {})

    # 6. Planilha.
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook()
    ws = wb.active
    ws.title = "IPCA mensal"
    ws.append(["Fonte", "Mês", "Variação mensal (%)"])
    for fonte, periodo, valor, _ in linhas[1:]:
        ws.append([fonte, f"{periodo[:4]}-{periodo[4:]}", float(valor)])
    for linha in ws.iter_rows(min_row=2, min_col=3, max_col=3):
        linha[0].number_format = "0.00"
    ws.freeze_panes = "A2"
    ws.column_dimensions["C"].width = 22
    fontes = wb.create_sheet("Fontes")
    fontes.append(["Fonte", "Endereço", "Data de coleta (UTC)", "SHA-256 do arquivo recebido"])
    for fonte, meta in origens.items():
        fontes.append([fonte, meta["url"], meta["recuperado_em"], meta["sha256"]])
    for aba in (ws, fontes):
        for celula in aba[1]:
            celula.font = Font(bold=True)
    wb.save(projeto / "outputs" / "ipca_mensal_2025_jan_mar.xlsx")
    resumo["planilha"] = "outputs/ipca_mensal_2025_jan_mar.xlsx"
    return resumo


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Confere a série mensal do IPCA em duas fontes oficiais.")
    parser.add_argument("--saida", type=Path, help="Pasta nova ou vazia; por padrão, usa uma pasta temporária.")
    resultado = principal(parser.parse_args().saida)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(0 if resultado.get("conciliacao", {}).get("ok") and resultado.get("manifesto", {}).get("ok") else 1)
