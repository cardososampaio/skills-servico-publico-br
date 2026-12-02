"""Contraste entre cores pela fórmula da WCAG 2.2.

Texto precisa de pelo menos 4,5:1 sobre o fundo (critério 1.4.3). Elementos
gráficos, como barras e linhas, precisam de 3:1 (critério 1.4.11). Manual de
marca não dispensa o contraste: cor institucional que não alcança a razão vai
para fundo, borda ou destaque, e o texto usa outra cor.

Uso:
    python cores.py "#183EFF" "#FFFFFF"
"""
import argparse
import json
import re

TEXTO_MINIMO = 4.5
GRAFICO_MINIMO = 3.0
PADRAO_HEX = re.compile(r"#?([0-9A-Fa-f]{6})")


def rgb(cor):
    """'#1A2B3C' ou '1A2B3C' -> (26, 43, 60)."""
    m = PADRAO_HEX.fullmatch(str(cor).strip())
    if not m:
        raise ValueError(f"cor fora do formato #RRGGBB: {cor}")
    h = m.group(1)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def luminancia(cor):
    """Luminância relativa da WCAG, de 0 (preto) a 1 (branco)."""
    def canal(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (canal(c) for c in rgb(cor))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(cor_a, cor_b):
    """Razão de contraste, de 1 a 21, arredondada a duas casas."""
    a, b = sorted((luminancia(cor_a), luminancia(cor_b)), reverse=True)
    return round((a + 0.05) / (b + 0.05), 2)


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("cor_a")
    parser.add_argument("cor_b")
    args = parser.parse_args()
    try:
        razao = contraste(args.cor_a, args.cor_b)
        resultado = {"ok": True, "contraste": razao, "texto_ok": razao >= TEXTO_MINIMO,
                     "grafico_ok": razao >= GRAFICO_MINIMO}
    except ValueError as erro:
        resultado = {"ok": False, "mensagem": str(erro)}
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    raise SystemExit(0 if resultado["ok"] else 1)


if __name__ == "__main__":
    principal()
