"""Regressao de seguranca dos scripts de download e acesso a URLs externas.

Cada teste aqui FALHA na implementacao anterior a correcao e PASSA depois
dela. Os tres defeitos cobertos:

  1. FONTES_OFICIAIS_PADRAO aponta para local inexistente na copia da skill
     (skills/govbr-dados/scripts/baixar.py resolvia para
     skills/govbr-dados/fontes-oficiais.csv, que nao existe; o arquivo real
     esta em skills/govbr-dados/references/fontes-oficiais.csv);
  2. host_permitido aceitava qualquer host com allowlist vazia ou ausente
     (fail-open): baixar() sem allowlist baixava de host arbitrario;
  3. IPv4 mapeado em IPv6 (::ffff:a.b.c.d) escapava do bloqueio de destino
     privado/loopback.

Uso: python -m unittest tests.test_baixar_seguranca -v  (a partir da raiz)
ou:  python scripts/testes.py
"""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
NUCLEO_BAIXAR = RAIZ / "nucleo" / "scripts" / "baixar.py"
SKILL_BAIXAR = RAIZ / "skills" / "govbr-dados" / "scripts" / "baixar.py"


def carregar_baixar(caminho):
    """Carrega baixar.py de um caminho, com o contrato_saida vizinho a ele."""
    pasta = str(Path(caminho).parent)
    nome = "baixar_regressao_" + Path(caminho).parent.parent.name
    anterior = sys.modules.get("contrato_saida")
    for mod in ("contrato_saida", nome):
        sys.modules.pop(mod, None)
    sys.path.insert(0, pasta)
    try:
        spec = importlib.util.spec_from_file_location(nome, caminho)
        modulo = importlib.util.module_from_spec(spec)
        sys.modules[nome] = modulo
        spec.loader.exec_module(modulo)
        return modulo
    finally:
        sys.path.remove(pasta)
        sys.modules.pop("contrato_saida", None)
        if anterior is not None:
            sys.modules["contrato_saida"] = anterior


class RespostaFake:
    def __init__(self, status=200, corpo=b"{}"):
        self.status = status
        self.corpo = corpo
        self.headers = {"Content-Type": "application/json"}

    def read(self, n=-1):
        if n is None or n < 0:
            n = len(self.corpo)
        dados, self.corpo = self.corpo[:n], self.corpo[n:]
        return dados

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def geturl(self):
        return "https://example.org/x"


def abrir_com(*resultados):
    fila = list(resultados)
    chamadas = []

    def abridor(pedido, timeout):
        chamadas.append(pedido.full_url)
        item = fila.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    abridor.chamadas = chamadas
    return abridor


class DefeitoCaminhoFontesOficiais(unittest.TestCase):
    def test_fontes_oficiais_padrao_existe_no_nucleo_e_na_skill(self):
        for caminho in (NUCLEO_BAIXAR, SKILL_BAIXAR):
            with self.subTest(caminho=str(caminho)):
                baixar = carregar_baixar(caminho)
                padrao = baixar.FONTES_OFICIAIS_PADRAO
                self.assertIsNotNone(padrao, "FONTES_OFICIAIS_PADRAO nao pode ser None")
                self.assertTrue(Path(padrao).is_file(),
                                f"FONTES_OFICIAIS_PADRAO nao existe: {padrao}")
                hosts = baixar.hosts_de_fontes_oficiais(padrao)
                self.assertIn("dados.gov.br", hosts)
                self.assertIn("api.crossref.org", hosts)


class DefeitoAllowlistVazia(unittest.TestCase):
    def setUp(self):
        self.baixar = carregar_baixar(NUCLEO_BAIXAR)
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_host_permitido_recusa_conjunto_vazio_e_ausente(self):
        self.assertFalse(self.baixar.host_permitido("exemplo.com", set()))
        self.assertFalse(self.baixar.host_permitido("exemplo.com", None))

    def test_baixar_sem_allowlist_bloqueia_sem_pedido(self):
        abridor = abrir_com(RespostaFake())
        with self.assertRaises(ValueError) as ctx:
            self.baixar.baixar("https://example.org/x", self.root / "d.json",
                               abridor=abridor, esperar=lambda s: None)
        self.assertEqual(str(ctx.exception), "allowlist_ausente")
        self.assertEqual(abridor.chamadas, [])

    def test_baixar_com_allowlist_vazia_bloqueia_sem_pedido(self):
        abridor = abrir_com(RespostaFake())
        with self.assertRaises(ValueError) as ctx:
            self.baixar.baixar("https://example.org/x", self.root / "d.json",
                               abridor=abridor, esperar=lambda s: None,
                               hosts_permitidos=set())
        self.assertEqual(str(ctx.exception), "allowlist_vazia")
        self.assertEqual(abridor.chamadas, [])

    def test_baixar_com_csv_sem_hosts_bloqueia(self):
        vazio = self.root / "fontes.csv"
        vazio.write_text("portal,documentacao\n,\n", encoding="utf-8")
        abridor = abrir_com(RespostaFake())
        with self.assertRaises(ValueError) as ctx:
            self.baixar.baixar("https://example.org/x", self.root / "d.json",
                               abridor=abridor, esperar=lambda s: None,
                               fontes_csv=vazio)
        self.assertEqual(str(ctx.exception), "allowlist_vazia")
        self.assertEqual(abridor.chamadas, [])

    def test_cli_sem_allowlist_recusa_e_informa_o_motivo(self):
        # Sem --hosts-permitidos, sem --fontes-oficiais e sem nenhum CSV
        # padrao ao alcance do script, o CLI nao pode baixar nada: saida
        # diferente de zero e motivo explicito. O script roda a partir de
        # uma copia isolada, sem fontes-oficiais.csv por perto; antes da
        # correcao, o download ocorria (exit 0).
        with tempfile.TemporaryDirectory() as tmp:
            isolado = Path(tmp) / "baixar.py"
            isolado.write_bytes(SKILL_BAIXAR.read_bytes())
            (Path(tmp) / "contrato_saida.py").write_bytes(
                (SKILL_BAIXAR.parent / "contrato_saida.py").read_bytes())
            processo = subprocess.run(
                [sys.executable, str(isolado), "https://example.org/x",
                 str(Path(tmp) / "d.json"), "--modo", "diagnostico"],
                capture_output=True, text=True, timeout=60)
        self.assertNotEqual(processo.returncode, 0)
        self.assertIn("allowlist_ausente", processo.stdout + processo.stderr)

    def test_cli_com_allowlist_padrao_recusa_host_fora_da_lista(self):
        # Com o caminho padrao corrigido, a skill encontra o CSV e a
        # allowlist passa a valer: host fora dela e recusado.
        with tempfile.TemporaryDirectory() as tmp:
            processo = subprocess.run(
                [sys.executable, str(SKILL_BAIXAR), "https://example.org/x",
                 str(Path(tmp) / "d.json"), "--modo", "diagnostico"],
                capture_output=True, text=True, timeout=60)
        self.assertNotEqual(processo.returncode, 0)
        self.assertIn("host_nao_permitido", processo.stdout + processo.stderr)

    def test_cli_com_fontes_oficiais_inexistente_recusa(self):
        with tempfile.TemporaryDirectory() as tmp:
            processo = subprocess.run(
                [sys.executable, str(SKILL_BAIXAR), "https://example.org/x",
                 str(Path(tmp) / "d.json"), "--fontes-oficiais",
                 str(Path(tmp) / "nao-existe.csv"), "--modo", "diagnostico"],
                capture_output=True, text=True, timeout=60)
        self.assertNotEqual(processo.returncode, 0)
        self.assertIn("allowlist_invalida", processo.stdout + processo.stderr)


class DefeitoIpv4Mapeado(unittest.TestCase):
    def setUp(self):
        self.baixar = carregar_baixar(NUCLEO_BAIXAR)

    def test_ipv4_mapeado_privado_e_loopback_sao_bloqueados(self):
        self.assertTrue(self.baixar._ip_bloqueado("::ffff:127.0.0.1"))
        self.assertTrue(self.baixar._ip_bloqueado("::ffff:10.0.0.1"))
        self.assertTrue(self.baixar._ip_bloqueado("::ffff:192.168.1.1"))
        self.assertTrue(self.baixar._ip_bloqueado("::ffff:169.254.169.254"))

    def test_ipv4_mapeado_publico_nao_e_bloqueado(self):
        self.assertFalse(self.baixar._ip_bloqueado("::ffff:8.8.8.8"))

    def test_validar_destino_bloqueia_mapeado_privado_mesmo_na_allowlist(self):
        for url in ("https://[::ffff:127.0.0.1]/x", "https://[::ffff:10.0.0.1]/x"):
            with self.subTest(url=url):
                host = url.split("[")[1].split("]")[0]
                with self.assertRaises(ValueError) as ctx:
                    self.baixar.validar_destino(url, hosts_permitidos={host})
                self.assertEqual(str(ctx.exception), "destino_privado_bloqueado")

    def test_validar_destino_aceita_mapeado_publico_na_allowlist(self):
        host, _ips = self.baixar.validar_destino(
            "https://[::ffff:8.8.8.8]/x", hosts_permitidos={"::ffff:8.8.8.8"})
        self.assertEqual(host, "::ffff:8.8.8.8")

    def test_dns_que_resolve_para_mapeado_privado_e_bloqueado(self):
        with mock.patch.object(self.baixar, "_resolver_ips",
                               return_value=["::ffff:10.1.2.3"]):
            with self.assertRaises(ValueError) as ctx:
                self.baixar.validar_destino("https://example.org/x",
                                            hosts_permitidos={"example.org"})
            self.assertEqual(str(ctx.exception), "destino_privado_bloqueado")


class ProtecaoDemaisScripts(unittest.TestCase):
    """Mesma logica nos demais scripts que acessam URLs externas."""

    def test_verificar_links_bloqueia_destino_privado_literal(self):
        sys.path.insert(0, str(RAIZ / "skills" / "govbr-pesquisa-profunda" / "scripts"))
        try:
            import verificar_links
        finally:
            sys.path.remove(str(RAIZ / "skills" / "govbr-pesquisa-profunda" / "scripts"))
        casos = (
            ("https://127.0.0.1/x", "destino_privado_bloqueado"),
            ("https://10.0.0.5/x", "destino_privado_bloqueado"),
            ("https://169.254.169.254/x", "destino_privado_bloqueado"),
            ("https://[::1]/x", "destino_privado_bloqueado"),
            ("https://[::ffff:127.0.0.1]/x", "destino_privado_bloqueado"),
            ("https://[::ffff:10.0.0.1]/x", "destino_privado_bloqueado"),
            ("https://metadata.google.internal/x", "destino_metadados_bloqueado"),
        )
        for url, mensagem in casos:
            with self.subTest(url=url):
                abridor = mock.MagicMock(return_value=RespostaFake())
                resultado = verificar_links.verificar(url, abridor, 1, esperar=lambda s: None)
                self.assertEqual(resultado["estado"], "invalida")
                self.assertEqual(resultado["mensagem"], mensagem)
                abridor.assert_not_called()
        abridor = mock.MagicMock(return_value=RespostaFake())
        resultado = verificar_links.verificar("https://8.8.8.8/x", abridor, 1,
                                              esperar=lambda s: None)
        self.assertEqual(resultado["estado"], "ok")

    def test_academic_http_rejeita_ipv4_mapeado_privado(self):
        sys.path.insert(0, str(RAIZ / "skills" / "govbr-busca-academica" / "scripts"))
        try:
            from academic_core.http import allowed_url
        finally:
            sys.path.remove(str(RAIZ / "skills" / "govbr-busca-academica" / "scripts"))
        self.assertFalse(allowed_url("https://[::ffff:127.0.0.1]/x"))
        self.assertFalse(allowed_url("https://[::ffff:10.0.0.1]/x"))
        self.assertFalse(allowed_url("https://[::ffff:169.254.169.254]/x"))
        self.assertTrue(allowed_url("https://[::ffff:8.8.8.8]/x"))


if __name__ == "__main__":
    unittest.main()
