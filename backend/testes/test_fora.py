"""Raio-x, selo e API de parceiros (04/11). Nenhum teste usa a internet: a página vem pronta (mock)."""
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptador import raiox  # noqa: E402

try:
    from fastapi.testclient import TestClient
    from adaptador import api, api_fora, cache, contas
except ImportError:  # pragma: no cover
    TestClient = None

EXEMPLOS = Path(__file__).resolve().parents[1] / "exemplos"

PAGINA_RUIM = """<html><head><meta name="viewport" content="width=device-width, user-scalable=no">
<style>.p { font-size: 10px; text-align: justify; }</style></head><body>
<h1>Curso</h1><h3>Aula 1</h3>
<img src="foto.png"><a href="/x">clique aqui</a><input type="text" name="q"><button><svg></svg></button>
<p>Esta é uma frase muito comprida que tem palavras demais para alguém que está aprendendo a ler com calma e atenção,
por isso ela passa muito do limite de vinte palavras que o Manual pede, ex. este caso.</p>
<video src="a.mp4"></video></body></html>"""

PAGINA_BOA = """<html lang="pt-BR"><head><title>Aula de ciências</title>
<meta name="viewport" content="width=device-width, initial-scale=1"></head><body>
<a href="#conteudo">Pular para o conteúdo</a><main id="conteudo"><h1>O ciclo da água</h1><h2>Evaporação</h2>
<p>O sol aquece a água do mar. A água vira vapor e sobe.</p>
<img src="ciclo.png" alt="Desenho do ciclo da água: sol, mar, nuvem e chuva.">
<a href="lista.pdf">Baixar a lista de exercícios (PDF)</a>
<label for="nome">Seu nome</label><input id="nome"><button>Enviar</button></main></body></html>"""


class TestRaioX(unittest.TestCase):
    def test_pagina_ruim_tem_nota_baixa_e_diz_o_que_corrigir(self):
        r = raiox.analisar_html(PAGINA_RUIM, "https://exemplo.com")
        falhas = {i["titulo"] for i in r["itens"] if not i["ok"] and not i["nao_se_aplica"]}
        for esperado in ("Idioma da página declarado", "Imagens com texto alternativo", "Links que dizem para onde vão",
                         "Campos de formulário com rótulo", "Botões com nome", "Zoom liberado", "Vídeos com legenda",
                         "Títulos em ordem (um h1, sem pular nível)", "Letra de tamanho legível", "Sem abreviações",
                         "Texto alinhado à esquerda, sem justificar"):
            self.assertIn(esperado, falhas)
        self.assertLess(r["nota"], 40)
        self.assertFalse(r["selo"])
        self.assertTrue(r["nao_conferido"])                 # o relatório diz o que NÃO conferiu

    def test_pagina_boa_ganha_selo(self):
        r = raiox.analisar_html(PAGINA_BOA, "https://escola.exemplo/aula")
        self.assertGreaterEqual(r["nota"], raiox.NOTA_DO_SELO, [i for i in r["itens"] if not i["ok"]])
        self.assertTrue(r["selo"])

    def test_endereco_interno_e_recusado(self):
        for url in ("http://127.0.0.1:8000/admin", "http://localhost/", "http://10.0.0.5/", "http://169.254.169.254/latest",
                    "file:///etc/passwd", "ftp://exemplo.com/x", "http://user:senha@exemplo.com/"):
            with self.assertRaises(raiox.ErroRaioX, msg=url):
                raiox.buscar(url)

    def test_redirecionamento_para_dentro_e_recusado(self):
        class Resposta(Exception):
            pass
        import urllib.error
        chamadas = []

        def abrir(pedido, timeout=0):
            chamadas.append(pedido.full_url)
            raise urllib.error.HTTPError(pedido.full_url, 302, "x", {"Location": "http://127.0.0.1/admin"}, None)
        with mock.patch.object(raiox, "_endereco_publico", side_effect=lambda h: h != "127.0.0.1"), \
                mock.patch("urllib.request.OpenerDirector.open", side_effect=abrir):
            with self.assertRaises(raiox.ErroRaioX):
                raiox.buscar("https://site-publico.exemplo/")
        self.assertEqual(len(chamadas), 1)                 # nem chegou a pedir o endereço interno

    def test_selo_diz_que_e_automatico_e_tem_data(self):
        svg = raiox.selo_svg({"nota": 91, "data": "2026-11-04", "url": "x"})
        self.assertIn("Raio-x automático", svg)
        self.assertIn("04/11/2026", svg)
        self.assertIn("91/100", svg)
        self.assertIn("sem raio-x", raiox.selo_svg(None))

    def test_raiox_de_material(self):
        from adaptador import leitores
        with tempfile.TemporaryDirectory() as d:
            doc = leitores.ler(EXEMPLOS / "aula-ciclo-da-agua.txt", Path(d))
        r = raiox.analisar_documento(doc)
        self.assertEqual(r["tipo"], "material")
        self.assertTrue(0 <= r["nota"] <= 100)


@unittest.skipIf(TestClient is None, "fastapi/httpx não instalados")
class TestRotasDeFora(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self._antigos = (api.SAIDA, api.ENVIOS, cache.PASTA, contas.BANCO, api._DADOS)
        api.SAIDA, api.ENVIOS, cache.PASTA, contas.BANCO = base / "saida", base / "envios", base / "cache", base / "t.db"
        api._DADOS = base
        api_fora._pedidos.clear()
        self._p = [mock.patch.object(api.ia, "obter_provedor", return_value=None),
                   mock.patch.object(api, "_do_proprio_computador", return_value=True)]
        for p in self._p:
            p.start()
        self.c = TestClient(api.app, headers={"X-Prisma": "1"})

    def tearDown(self):
        for t in threading.enumerate():
            if t.name.startswith("parceiro-"):
                t.join(timeout=30)
        for p in self._p:
            p.stop()
        api.SAIDA, api.ENVIOS, cache.PASTA, contas.BANCO, api._DADOS = self._antigos
        self.tmp.cleanup()

    def test_raiox_de_pagina_e_selo(self):
        with mock.patch.object(raiox, "buscar", return_value=("https://escola.exemplo/aula", PAGINA_BOA)):
            r = self.c.post("/api/raio-x/pagina", json={"url": "escola.exemplo/aula"})
        self.assertEqual(r.status_code, 200, r.text)
        chave = r.json()["chave"]
        self.assertEqual(self.c.get(f"/api/raio-x/{chave}").json()["nota"], r.json()["nota"])
        selo = self.c.get(f"/api/selo/{chave}.svg")
        self.assertEqual(selo.headers["content-type"], "image/svg+xml")
        self.assertIn("raio-x PRISMA", selo.text)

    def test_raiox_gratis_tem_limite_por_dia(self):
        with mock.patch.object(raiox, "buscar", return_value=("https://x.exemplo/", PAGINA_BOA)):
            for _ in range(api_fora.RAIOX_POR_DIA):
                self.assertEqual(self.c.post("/api/raio-x/pagina", json={"url": "x.exemplo"}).status_code, 200)
            self.assertEqual(self.c.post("/api/raio-x/pagina", json={"url": "x.exemplo"}).status_code, 429)

    def test_raiox_de_material_enviado(self):
        with open(EXEMPLOS / "aula-ciclo-da-agua.txt", "rb") as f:
            r = self.c.post("/api/raio-x/material", files={"arquivo": ("aula.txt", f, "text/plain")})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["tipo"], "material")

    def test_api_de_parceiro_do_comeco_ao_fim(self):
        novo = self.c.post("/api/admin/parceiros", json={"nome": "Plataforma Exemplo", "limite_mes": 2}).json()["novo"]
        chave = novo["chave"]
        self.assertTrue(chave.startswith("prisma_"))
        self.assertNotIn(chave, str(contas.listar_parceiros()))          # a lista mostra só o começo
        sem = self.c.post("/api/v1/materiais", files={"arquivo": ("a.txt", b"Texto.", "text/plain")})
        self.assertEqual(sem.status_code, 401)
        cab = {"Authorization": f"Bearer {chave}"}
        # a plataforma de fora NÃO manda o X-Prisma do nosso site: o cliente do teste também não (05/11)
        self.c = TestClient(api.app)
        with open(EXEMPLOS / "aula-ciclo-da-agua.txt", "rb") as f:
            r = self.c.post("/api/v1/materiais?versoes=universal,ampliada", headers=cab,
                            files={"arquivo": ("aula.txt", f, "text/plain")})
        self.assertEqual(r.status_code, 202, r.text)
        id_ = r.json()["id"]
        for _ in range(60):
            s = self.c.get(f"/api/v1/materiais/{id_}", headers=cab).json()
            if s["estado"] != "processando":
                break
            time.sleep(0.25)
        self.assertEqual(s["estado"], "rascunho", s)
        self.assertIn("aviso", s)                                         # rascunho: revisão humana (P10)
        baixar = s["versoes"]["ampliada"]["baixar"]
        pagina = self.c.get(baixar, headers=cab)
        self.assertEqual(pagina.status_code, 200)
        self.assertIn("<html", pagina.text)
        # link de leitura: abre sem a chave, com as imagens no mesmo caminho; link errado não abre
        abrir = s["versoes"]["ampliada"]["abrir"]
        self.assertEqual(self.c.get(abrir).status_code, 200)
        self.assertEqual(self.c.get(abrir.replace(abrir.split("/")[5], "errado")).status_code, 404)
        # outro parceiro não vê o material deste
        outro = TestClient(api.app, headers={"X-Prisma": "1"}).post("/api/admin/parceiros", json={"nome": "Outra"}).json()["novo"]["chave"]
        self.assertEqual(self.c.get(f"/api/v1/materiais/{id_}", headers={"Authorization": f"Bearer {outro}"}).status_code, 404)
        # caminho para fora da pasta não passa
        self.assertEqual(self.c.get(f"/api/v1/materiais/{id_}/../estado.json", headers=cab).status_code, 404)
        # limite do mês (2): o segundo passa, o terceiro não
        self.assertEqual(self.c.post("/api/v1/materiais", headers=cab, files={"arquivo": ("b.txt", b"Oi. Tudo bem.", "text/plain")}).status_code, 202)
        self.assertEqual(self.c.post("/api/v1/materiais", headers=cab, files={"arquivo": ("c.txt", b"Oi.", "text/plain")}).status_code, 429)
        # chave revogada para de funcionar
        TestClient(api.app, headers={"X-Prisma": "1"}).post(f"/api/admin/parceiros/{novo['id']}/revogar")
        self.assertEqual(self.c.get(f"/api/v1/materiais/{id_}", headers=cab).status_code, 401)


if __name__ == "__main__":
    unittest.main()


@unittest.skipIf(TestClient is None, "fastapi/httpx não instalados")
class TestCopiaDeSeguranca(unittest.TestCase):
    """05/11: cópia completa (banco + materiais) e restauração que guarda o que existia antes."""

    def test_fazer_e_restaurar(self):
        from adaptador import copia
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            antigos = (api.SAIDA, api.ENVIOS, contas.BANCO, api._DADOS)
            api.SAIDA, api.ENVIOS, contas.BANCO, api._DADOS = base / "saida", base / "envios", base / "t.db", base
            try:
                with mock.patch.dict(os.environ, {"PRISMA_COPIAS": str(base / "copias")}):
                    contas.criar_parceiro("Plataforma", 5)                      # algo no banco
                    (api.SAIDA / "abc").mkdir(parents=True)
                    (api.SAIDA / "abc" / "universal.html").write_text("<p>versão</p>", encoding="utf-8")
                    arq = copia.fazer("teste")
                    self.assertEqual(len(copia.listar()), 1)
                    # estraga tudo e restaura
                    shutil.rmtree(api.SAIDA)
                    contas.BANCO.unlink()
                    antes = copia.restaurar(arq)
                    self.assertTrue((api.SAIDA / "abc" / "universal.html").exists())
                    self.assertEqual(contas.listar_parceiros()[0]["nome"], "Plataforma")
                    self.assertIn("antes-de-restaurar", antes.name)
                    ruim = base / "ruim.zip"
                    import zipfile
                    with zipfile.ZipFile(ruim, "w") as z:
                        z.writestr("saida/../../fora.txt", "x")
                    with self.assertRaises(ValueError):
                        copia.restaurar(ruim)
            finally:
                api.SAIDA, api.ENVIOS, contas.BANCO, api._DADOS = antigos
