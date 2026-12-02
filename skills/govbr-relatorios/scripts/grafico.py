"""Desenha gráficos legíveis e honestos para slides e relatórios.

A imagem é gerada no tamanho exato em que será usada, para que o tamanho da
fonte em pontos seja o que a pessoa vai ler. Regras aplicadas:
  - barras começam no zero; eixo não é truncado;
  - até 8 categorias em barras, 12 pontos por linha e 2 séries;
  - valor ausente (null) não vira zero: a barra fica vazia e a linha é interrompida;
  - números no formato brasileiro (1.234,5) e rótulo direto, sem caixa de legenda;
  - um destaque por gráfico, na cor de acento; o resto em cinza;
  - o título vai no slide ou na legenda do documento, não dentro da imagem.

Devolve o texto alternativo, escrito a partir dos dados, para ser gravado no
arquivo. Os valores vêm da tabela de métricas: o gráfico não calcula nada.

Especificação (JSON):
    {"tipo": "barras" | "barras-h" | "linha",
     "rotulos": ["2023", "2024", "2025"],
     "valores": [10.5, 12, null]                  # ou
     "series": [{"nome": "Pago", "valores": [...]}, ...],
     "unidade": "%", "prefixo": "R$ ", "casas": 1, "destaque": [2],
     "eixo_y": "texto opcional do eixo"}

Uso:
    python grafico.py especificacao.json grafico.png --largura 8 --altura 4.5 [--paleta governo_federal]
"""
import argparse
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

TIPOS = ("barras", "barras-h", "linha")
LIMITES = {"barras": 8, "barras-h": 8, "linha": 12}
PALETAS = {
    # Neutra: contraste de pelo menos 4,5:1 sobre branco para as duas cores.
    "neutro": {"destaque": "#1B4F9C", "base": "#5F6B78", "segunda": "#B35900", "texto": "#1F2328", "grade": "#D5D9DE"},
    # Cores do Manual de Uso da Marca do Governo Federal (Secom, v1.3) que passam
    # no contraste de 3:1 para gráficos. Verde-Amazônia e Amarelo-Sol não passam sobre branco.
    "governo_federal": {"destaque": "#183EFF", "base": "#3C3C3C", "segunda": "#FF0000", "texto": "#000000", "grade": "#D9D9D9"},
}


def formatar(valor, casas=0, prefixo="", unidade=""):
    """Número no padrão brasileiro: ponto de milhar, vírgula decimal."""
    if valor is None:
        return "sem dado"
    d = Decimal(str(valor)).quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)
    inteiro, _, fracao = f"{abs(d):,.{casas}f}".partition(".")
    texto = inteiro.replace(",", ".") + ("," + fracao if fracao else "")
    sinal = "-" if d < 0 else ""
    espaco = "" if unidade in ("", "%") else " "
    return f"{sinal}{prefixo}{texto}{espaco}{unidade}"


def validar(spec):
    """Confere a especificação. Levanta ValueError com a correção a fazer."""
    tipo = spec.get("tipo")
    if tipo not in TIPOS:
        raise ValueError(f"tipo deve ser um de {TIPOS}")
    rotulos = spec.get("rotulos") or []
    series = spec.get("series") or [{"nome": "", "valores": spec.get("valores") or []}]
    if not rotulos:
        raise ValueError("rotulos vazios")
    if len(rotulos) > LIMITES[tipo]:
        raise ValueError(f"{len(rotulos)} categorias; o limite para {tipo} é {LIMITES[tipo]}. Agrupe ou divida o gráfico")
    if len(series) > 2:
        raise ValueError("no máximo 2 séries por gráfico")
    if tipo != "linha" and len(series) > 1:
        raise ValueError("barras aceitam uma série; para comparar duas, use linha ou dois gráficos")
    for s in series:
        if len(s.get("valores", [])) != len(rotulos):
            raise ValueError("cada série precisa de um valor por rótulo (use null para ausente)")
        for v in s["valores"]:
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float, str))):
                raise ValueError(f"valor inválido: {v!r}")
    if len(series) == 2 and not all(s.get("nome") for s in series):
        raise ValueError("com duas séries, cada uma precisa de nome")
    if all(v is None for s in series for v in s["valores"]):
        raise ValueError("nenhum valor informado")
    return tipo, rotulos, series


def texto_alternativo(spec):
    """Descrição do gráfico a partir dos dados, para leitores de tela."""
    tipo, rotulos, series = validar(spec)
    casas, prefixo, unidade = spec.get("casas", 0), spec.get("prefixo", ""), spec.get("unidade", "")
    nome_tipo = {"barras": "Gráfico de barras", "barras-h": "Gráfico de barras horizontais", "linha": "Gráfico de linha"}[tipo]
    partes = []
    for s in series:
        valores = "; ".join(f"{r}: {formatar(v, casas, prefixo, unidade)}" for r, v in zip(rotulos, s["valores"]))
        partes.append(f"{s['nome']}: {valores}" if s.get("nome") else valores)
    return f"{nome_tipo}. " + ". ".join(partes) + "."


def desenhar(spec, destino, largura=8.0, altura=4.5, paleta="neutro", fonte="DejaVu Sans", tamanho=16, dpi=200):
    """Grava a imagem PNG e devolve o texto alternativo. Largura e altura em polegadas."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    tipo, rotulos, series = validar(spec)
    cores = PALETAS[paleta] if isinstance(paleta, str) else paleta
    casas, prefixo, unidade = spec.get("casas", 0), spec.get("prefixo", ""), spec.get("unidade", "")
    destaque = set(spec.get("destaque", []))
    plt.rcParams.update({"font.family": [fonte, "Carlito", "DejaVu Sans"], "font.size": tamanho,
                         "axes.edgecolor": cores["grade"], "text.color": cores["texto"],
                         "axes.labelcolor": cores["texto"], "xtick.color": cores["texto"], "ytick.color": cores["texto"]})
    figura, eixo = plt.subplots(figsize=(largura, altura), dpi=dpi)
    for lado in ("top", "right"):
        eixo.spines[lado].set_visible(False)
    numeros = [float(v) if v is not None else None for v in series[0]["valores"]]
    rotulo_valor = lambda v: formatar(v, casas, prefixo, unidade)

    if tipo in ("barras", "barras-h"):
        alturas = [v if v is not None else 0 for v in numeros]
        cor = [cores["destaque"] if i in destaque or not destaque else cores["base"] for i in range(len(rotulos))]
        if tipo == "barras":
            barras = eixo.bar(rotulos, alturas, color=cor)
            eixo.set_ylim(bottom=min(0, min(alturas)))
            eixo.yaxis.set_visible(False)
            eixo.spines["left"].set_visible(False)
        else:
            barras = eixo.barh(rotulos[::-1], alturas[::-1], color=cor[::-1])
            numeros = numeros[::-1]
            eixo.set_xlim(left=min(0, min(alturas)))
            eixo.xaxis.set_visible(False)
            eixo.spines["bottom"].set_visible(False)
        for barra, v in zip(barras, numeros):
            if v is not None and v < 0:
                continue
            if tipo == "barras-h":
                eixo.annotate(rotulo_valor(v), (barra.get_width(), barra.get_y() + barra.get_height() / 2),
                              xytext=(6, 0), textcoords="offset points", ha="left", va="center", fontsize=tamanho)
            else:
                eixo.annotate(rotulo_valor(v), (barra.get_x() + barra.get_width() / 2, barra.get_height()),
                              xytext=(0, 6), textcoords="offset points", ha="center", va="bottom", fontsize=tamanho)
        if any(v is not None and v < 0 for v in numeros):
            # Valor negativo: o rótulo fica junto ao zero, do lado positivo, para não cobrir
            # o nome da categoria (barras horizontais) nem o eixo (barras verticais).
            linha_zero = eixo.axvline if tipo == "barras-h" else eixo.axhline
            linha_zero(0, color=cores["texto"], linewidth=1)
            for barra, v in zip(barras, numeros):
                if v is None or v >= 0:
                    continue
                if tipo == "barras-h":
                    eixo.annotate(rotulo_valor(v), (0, barra.get_y() + barra.get_height() / 2), xytext=(6, 0),
                                  textcoords="offset points", ha="left", va="center", fontsize=tamanho)
                else:
                    eixo.annotate(rotulo_valor(v), (barra.get_x() + barra.get_width() / 2, 0), xytext=(0, 6),
                                  textcoords="offset points", ha="center", va="bottom", fontsize=tamanho)
            eixo.spines["left" if tipo == "barras-h" else "bottom"].set_visible(False)
        eixo.margins(y=0.15) if tipo == "barras" else eixo.margins(x=0.2)
    else:
        cores_series = [cores["destaque"], cores["segunda"]]
        for s, cor in zip(series, cores_series):
            valores = [float(v) if v is not None else float("nan") for v in s["valores"]]
            eixo.plot(rotulos, valores, color=cor, linewidth=3, marker="o", markersize=6)
            ultimo = max(i for i, v in enumerate(s["valores"]) if v is not None)
            texto = rotulo_valor(s["valores"][ultimo]) + (f"  {s['nome']}" if s.get("nome") else "")
            eixo.annotate(texto, (ultimo, valores[ultimo]), xytext=(8, 0), textcoords="offset points",
                          va="center", color=cor, fontsize=tamanho, fontweight="bold")
        eixo.grid(axis="y", color=cores["grade"], linewidth=1)
        eixo.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: rotulo_valor(v)))
        eixo.margins(x=0.08)
        eixo.set_xlim(right=len(rotulos) - 1 + 0.9)
    if spec.get("eixo_y"):
        eixo.set_ylabel(spec["eixo_y"])
    figura.tight_layout()
    figura.savefig(destino, dpi=dpi, facecolor="white")
    plt.close(figura)
    return texto_alternativo(spec)


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("especificacao")
    parser.add_argument("destino")
    parser.add_argument("--largura", type=float, default=8.0)
    parser.add_argument("--altura", type=float, default=4.5)
    parser.add_argument("--paleta", default="neutro", choices=sorted(PALETAS))
    args = parser.parse_args()
    try:
        spec = json.loads(Path(args.especificacao).read_text(encoding="utf-8"))
        alt = desenhar(spec, args.destino, args.largura, args.altura, args.paleta)
        resultado = {"ok": True, "imagem": args.destino, "texto_alternativo": alt}
    except (OSError, ValueError) as erro:
        resultado = {"ok": False, "mensagem": str(erro)}
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(0 if resultado["ok"] else 1)


if __name__ == "__main__":
    principal()
