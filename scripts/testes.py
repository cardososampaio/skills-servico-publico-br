"""Executa todos os testes da biblioteca com um comando.

Percorre tests/ (testes do núcleo e dos scripts de manutenção) e a pasta
tests/ de cada skill. Uso na raiz da biblioteca:

    python testes.py
"""
import sys
import unittest
from pathlib import Path

# Testes não devem deixar cache de Python na árvore de arquivos.
sys.dont_write_bytecode = True

RAIZ = Path(__file__).resolve().parents[1]


def principal():
    suíte = unittest.TestSuite()
    carregador = unittest.TestLoader()
    pastas = [RAIZ / "tests"] + sorted(p for p in (RAIZ / "skills").glob("*/tests") if p.is_dir())
    for pasta in pastas:
        sys.path.insert(0, str(pasta))
        suíte.addTests(carregador.discover(str(pasta), pattern="test_*.py", top_level_dir=str(pasta)))
    resultado = unittest.TextTestRunner(verbosity=1).run(suíte)
    raise SystemExit(0 if resultado.wasSuccessful() else 1)


if __name__ == "__main__":
    principal()
