"""Converte documentos com o LibreOffice e gera imagens das páginas para revisão.

O PDF gerado pelo LibreOffice é o que a pessoa vai ver ao imprimir ou abrir
fora do Word e do PowerPoint, e serve para medir fontes, contar páginas e
montar a folha de contato. Sem LibreOffice, a renderização fica
`nao_verificado`: o script não simula resultado.

Funções importáveis:
    achar_soffice()                    caminho do LibreOffice ou None
    converter(arquivo, pasta, "pdf")   caminho do arquivo convertido
    paginas_png(pdf, pasta, largura)   lista de imagens, uma por página
    folha_de_contato(imagens, destino) uma imagem com as páginas lado a lado

Uso:
    python renderizar.py arquivo.pptx --saida pasta
"""
import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

CAMINHOS = (
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    "/usr/bin/soffice", "/usr/bin/libreoffice", "/usr/lib/libreoffice/program/soffice",
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
)


def achar_soffice():
    """Procura o LibreOffice na variável SOFFICE, no PATH e nos locais usuais."""
    candidatos = [os.environ.get("SOFFICE"), shutil.which("soffice"), shutil.which("libreoffice"), *CAMINHOS]
    return next((c for c in candidatos if c and Path(c).is_file()), None)


def converter(arquivo, pasta, formato="pdf", tempo=180):
    """Converte com o LibreOffice em modo sem interface e devolve o caminho gerado."""
    soffice = achar_soffice()
    if not soffice:
        raise FileNotFoundError("LibreOffice não encontrado; defina a variável SOFFICE")
    arquivo, pasta = Path(arquivo).resolve(), Path(pasta).resolve()
    pasta.mkdir(parents=True, exist_ok=True)
    # Perfil temporário: evita conflito com uma instância do LibreOffice já aberta.
    with tempfile.TemporaryDirectory() as perfil:
        subprocess.run([soffice, f"-env:UserInstallation={Path(perfil).as_uri()}", "--headless",
                        "--convert-to", formato, "--outdir", str(pasta), str(arquivo)],
                       check=True, capture_output=True, timeout=tempo)
    saida = pasta / f"{arquivo.stem}.{formato}"
    if not saida.is_file():
        raise RuntimeError("o LibreOffice não gerou o arquivo convertido")
    return saida


def paginas_png(pdf, pasta, largura=960, limite=60):
    """Uma imagem PNG por página, com a largura indicada em pixels."""
    import pymupdf
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    imagens = []
    with pymupdf.open(pdf) as doc:
        for i, pagina in enumerate(doc):
            if i >= limite:
                break
            zoom = largura / pagina.rect.width
            destino = pasta / f"pagina-{i + 1:03d}.png"
            pagina.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom)).save(destino)
            imagens.append(destino)
    return imagens


def folha_de_contato(imagens, destino, colunas=3, margem=16):
    """Junta as páginas numa grade, com borda cinza para separar fundos brancos."""
    from PIL import Image, ImageOps
    if not imagens:
        return None
    figuras = [ImageOps.expand(Image.open(p).convert("RGB"), border=2, fill="#9AA0A6") for p in imagens]
    w = max(f.width for f in figuras)
    h = max(f.height for f in figuras)
    linhas = -(-len(figuras) // colunas)
    folha = Image.new("RGB", (colunas * w + (colunas + 1) * margem, linhas * h + (linhas + 1) * margem), "white")
    for i, figura in enumerate(figuras):
        x = margem + (i % colunas) * (w + margem)
        y = margem + (i // colunas) * (h + margem)
        folha.paste(figura, (x, y))
    folha.save(destino)
    return Path(destino)


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("arquivo")
    parser.add_argument("--saida", required=True)
    args = parser.parse_args()
    try:
        pdf = Path(args.arquivo) if args.arquivo.lower().endswith(".pdf") else converter(args.arquivo, args.saida)
        imagens = paginas_png(pdf, Path(args.saida) / "paginas")
        folha = folha_de_contato(imagens, Path(args.saida) / "folha-de-contato.png")
        resultado = {"ok": True, "pdf": str(pdf), "paginas": len(imagens), "folha": str(folha)}
    except (OSError, RuntimeError, subprocess.SubprocessError, ImportError) as erro:
        resultado = {"ok": False, "renderizacao": "nao_verificado", "mensagem": str(erro)[:300]}
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(0 if resultado["ok"] else 1)


if __name__ == "__main__":
    principal()
