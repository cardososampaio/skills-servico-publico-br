"""Os pacotes publicados em baixar/ precisam refletir as skills atuais: quem
instala pelo ZIP não pode receber uma versão antiga. Se falhar, rode
python scripts/empacotar_copilot.py --baixar
"""
import sys
import unittest
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import empacotar_copilot as pacotes  # noqa: E402


class PacotesParaBaixar(unittest.TestCase):
    def test_cada_skill_tem_os_dois_formatos_atualizados(self):
        skills = sorted(p for p in (RAIZ / "skills").iterdir() if p.is_dir())
        self.assertTrue(skills)
        for pasta in skills:
            esperado = {a.relative_to(pasta).as_posix(): pacotes.conteudo(a)
                        for a in pacotes.arquivos_da_skill(pasta)}
            esperado["LICENSE.txt"] = pacotes.conteudo(RAIZ / "LICENSE")
            for formato, com_pasta, sufixo in pacotes.FORMATOS_PARA_BAIXAR:
                with self.subTest(skill=pasta.name, formato=formato):
                    prefixo = f"{pasta.name}/" if com_pasta else ""
                    with zipfile.ZipFile(RAIZ / "baixar" / formato / f"{pasta.name}{sufixo}.zip") as z:
                        obtido = {nome: z.read(nome) for nome in z.namelist()}
                    self.assertEqual(obtido, {prefixo + k: v for k, v in esperado.items()})
                    self.assertIn(prefixo + "SKILL.md", obtido)


if __name__ == "__main__":
    unittest.main()
