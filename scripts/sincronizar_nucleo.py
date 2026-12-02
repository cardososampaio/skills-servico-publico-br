"""Copia os arquivos do núcleo para as skills, conforme nucleo/distribuicao.json.

O núcleo tem uma origem única para que duas skills nunca digam coisas
diferentes sobre a mesma regra. Cada arquivo do núcleo vai para a pasta
references/ (textos e dados) ou scripts/ (código) das skills indicadas.
Um asterisco inclui todas as pastas de skills/.

    {"governanca-e-dados.md": ["*"],
     "scripts/manifesto.py": ["govbr-dados", "govbr-auditoria"]}

Uso:
    python sincronizar_nucleo.py              copia o que faltar ou divergir
    python sincronizar_nucleo.py --verificar  só confere; código de saída 1 se divergir
"""
import argparse
import json
import shutil
from pathlib import Path


def destino_de(origem):
    """Caminho relativo dentro da skill: textos e dados em references/, código em scripts/."""
    subpasta = "scripts" if origem.parent.name == "scripts" else "references"
    return f"{subpasta}/{origem.name}"


def sincronizar(raiz, verificar=False, nome=None):
    """Copia ou confere. Em modo de cópia, devolve ok=True sempre; em modo de
    verificação, ok só se nenhuma cópia faltar ou divergir."""
    raiz = Path(raiz)
    nucleo = raiz / "nucleo"
    distribuicao = json.loads((nucleo / "distribuicao.json").read_text(encoding="utf-8"))
    pastas = sorted(p for p in (raiz / "skills").iterdir() if p.is_dir())
    nomes = {p.name for p in pastas}
    if nome and nome not in nomes:
        raise ValueError(f"skill inexistente: {nome}")
    for habilidades in distribuicao.values():
        desconhecidas = set(habilidades) - nomes - {"*"}
        if desconhecidas:
            raise ValueError(f"distribuicao.json aponta para skills inexistentes: {sorted(desconhecidas)}")
    if nome:
        pastas = [p for p in pastas if p.name == nome]
    relatorio = {"copiados": [], "iguais": [], "faltando": [], "divergentes": []}
    for arquivo, habilidades in distribuicao.items():
        origem = nucleo / arquivo
        if not origem.is_file():
            raise ValueError(f"arquivo do núcleo ausente: {arquivo}")
        for pasta in pastas:
            if "*" not in habilidades and pasta.name not in habilidades:
                continue
            destino = pasta / destino_de(origem)
            rotulo = f"{pasta.name}/{destino_de(origem)}"
            if not destino.is_file():
                relatorio["faltando"].append(rotulo)
            elif destino.read_bytes() == origem.read_bytes():
                relatorio["iguais"].append(rotulo)
                continue
            else:
                relatorio["divergentes"].append(rotulo)
            if not verificar:
                destino.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(origem, destino)
                relatorio["copiados"].append(rotulo)
    pendentes = len(relatorio["faltando"]) + len(relatorio["divergentes"])
    relatorio["ok"] = not pendentes if verificar else True
    return relatorio


def principal():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--verificar", action="store_true")
    parser.add_argument("--skill", help="sincroniza só a skill informada")
    parser.add_argument("--raiz", default=str(Path(__file__).resolve().parents[1]))
    args = parser.parse_args()
    try:
        relatorio = sincronizar(Path(args.raiz).resolve(), args.verificar, args.skill)
    except (OSError, ValueError) as erro:
        print(json.dumps({"ok": False, "mensagem": str(erro)}, ensure_ascii=False, indent=2))
        raise SystemExit(1)
    print(json.dumps(relatorio, ensure_ascii=False, indent=2))
    raise SystemExit(0 if relatorio["ok"] else 1)


if __name__ == "__main__":
    principal()
