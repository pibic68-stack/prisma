"""Testes do que entrou depois do hackathon (02/11): IA trocável, conceitos obrigatórios, planos de professor,
piloto, demonstração pelo apelido e administração (zerar com cópia)."""
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptador import conceitos, ia  # noqa: E402
from adaptador.modelo import Bloco, Documento  # noqa: E402

try:
    from fastapi.testclient import TestClient
    from adaptador import admin, api, cache, contas, demo
    from testes.test_api import Base, CODIGO
except ImportError:  # pragma: no cover
    TestClient = None
    Base = unittest.TestCase


class TestConceitos(unittest.TestCase):
    def test_casa_sem_acento_maiuscula_e_plural(self):
        self.assertTrue(conceitos.contem("A água dos Lençóis Freáticos", "lençol freático"))
        self.assertTrue(conceitos.contem("Condensações acontecem", "condensação"))
        self.assertFalse(conceitos.contem("O vapor vira nuvem", "condensação"))
        self.assertTrue(conceitos.contem("o lençol de água freático", "lençol freático"))   # até 2 palavras no meio

    def test_faltando(self):
        self.assertEqual(conceitos.faltando("A condensação e a evaporação", "A água vira vapor e evaporação",
                                            ["condensação", "evaporação", "precipitação"]), ["condensação"])

    def test_regra_sem_ia_acha_palavras_tecnicas_repetidas_ou_em_titulo(self):
        doc = Documento("Ciclo", [Bloco("titulo", texto="A evaporação"),
                                  Bloco("paragrafo", texto="A condensação forma nuvens. Sem condensação não chove."),
                                  Bloco("paragrafo", texto="Uma situação qualquer.")])
        achados = conceitos.candidatos_sem_ia(doc)
        self.assertIn("evaporação", achados)
        self.assertIn("condensação", achados)
        self.assertNotIn("situação", achados)

    def test_leitura_facil_pede_de_novo_quando_some_um_conceito(self):
        pedidos = []

        class IA:
            nome = "falsa"

            def gerar(self, sistema, usuario, imagem=None):
                pedidos.append(json.loads(usuario))
                # 1ª vez esquece o conceito; na nova tentativa, mantém
                texto = "A água vira nuvem." if len(pedidos) == 1 else "A condensação faz a água virar nuvem."
                return json.dumps({"textos": [{"i": 0, "texto": texto}], "glossario": []})

        with tempfile.TemporaryDirectory() as d, mock.patch.object(ia.cache, "PASTA", Path(d)):
            textos, _, avisos = ia.leitura_facil(IA(), ["A condensação ocorre quando o vapor esfria e forma as nuvens no céu."],
                                                  "lf2", 15, obrigatorios=[["condensação"]])
        self.assertIn("condensação", textos[0])
        self.assertEqual(pedidos[0]["manter"], [["condensação"]])
        self.assertEqual(len(pedidos), 2)
        self.assertEqual(avisos, [])


def resposta_http(corpo: dict):
    f = io.BytesIO(json.dumps(corpo).encode("utf-8"))
    f.__enter__ = lambda s=f: s
    f.__exit__ = lambda *a: None
    return f


class TestServicosDeIA(unittest.TestCase):
    def setUp(self):
        self.env = mock.patch.object(ia, "_env", return_value={})
        self.env.start()

    def tearDown(self):
        self.env.stop()

    def test_groq_no_texto_e_gemini_na_imagem(self):
        with mock.patch.dict(os.environ, {"PRISMA_IA": "groq", "GROQ_API_KEY": "g", "PRISMA_IA_IMAGEM": "gemini",
                                          "GEMINI_API_KEY": "k"}, clear=False):
            r = ia.obter_provedor()
        self.assertEqual(r.para("texto").nome, "groq")
        self.assertEqual(r.para("texto").modelo, ia.CATALOGO["groq"]["modelo"])
        self.assertEqual(r.para("imagem").nome, "gemini")
        self.assertEqual(r.para("audio").nome, "groq")          # sem escolha própria: a mesma do texto

    def test_servico_so_de_texto_nao_descreve_imagem(self):
        with mock.patch.dict(os.environ, {"PRISMA_IA": "cerebras", "CEREBRAS_API_KEY": "c"}, clear=False):
            r = ia.obter_provedor()
        self.assertIsNone(r.para("imagem"))
        with self.assertRaises(ia.ErroIA) as c:
            r.gerar("s", "u", (b"x", "image/png"))
        self.assertIn("Administração", str(c.exception))

    def test_formato_openai_manda_mensagens_e_le_resposta(self):
        enviado = {}

        def falso(pedido, timeout=0):
            enviado["url"] = pedido.full_url
            enviado["corpo"] = json.loads(pedido.data)
            enviado["auth"] = pedido.headers.get("Authorization")
            return resposta_http({"choices": [{"message": {"content": "<think>hum</think> Olá"}}]})

        p = ia.CompativelOpenAI("groq", "https://api.groq.com/openai/v1", "chave", "modelo-x")
        with mock.patch.object(ia.urllib.request, "urlopen", falso):
            self.assertEqual(p.gerar("sis", "oi"), "Olá")
        self.assertTrue(enviado["url"].endswith("/chat/completions"))
        self.assertEqual(enviado["corpo"]["messages"][0], {"role": "system", "content": "sis"})
        self.assertEqual(enviado["auth"], "Bearer chave")

    def test_salvar_config_mantem_outras_linhas(self):
        with tempfile.TemporaryDirectory() as d:
            arq = Path(d) / ".env"
            arq.write_text("# comentário\nGEMINI_API_KEY=antiga\nOUTRA=1\n", encoding="utf-8")
            with mock.patch.object(ia, "ARQUIVO_ENV", arq), mock.patch.dict(os.environ, {}, clear=False):
                ia.salvar_config({"PRISMA_IA": "groq", "GROQ_API_KEY": "nova", "GEMINI_API_KEY": "antiga"})
                texto = arq.read_text(encoding="utf-8")
                os.environ.pop("PRISMA_IA", None)
                os.environ.pop("GROQ_API_KEY", None)
                os.environ.pop("GEMINI_API_KEY", None)
        self.assertIn("# comentário", texto)
        self.assertIn("OUTRA=1", texto)
        self.assertIn("PRISMA_IA=groq", texto)
        self.assertIn("GROQ_API_KEY=nova", texto)


@unittest.skipIf(TestClient is None, "fastapi/httpx não instalados")
class TestPlanosEPiloto(Base):
    def test_gratis_sem_codigo_e_com_limite_de_turma(self):
        c = self.cliente()
        r = c.post("/api/contas/professor", json={"nome": "Ana", "email": "ana@x.br", "senha": "senha-forte-1", "plano": "gratis"})
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(c.get("/api/eu").json()["plano"]["plano"], "gratis")
        self.assertEqual(c.post("/api/turmas", json={"nome": "6º ano"}).status_code, 201)
        r = c.post("/api/turmas", json={"nome": "7º ano"})
        self.assertEqual(r.status_code, 402)

    def test_gratis_tem_limite_de_materiais_por_mes(self):
        c = self.cliente()
        c.post("/api/contas/professor", json={"nome": "Ana", "email": "ana@x.br", "senha": "senha-forte-1", "plano": "gratis"})
        t = c.post("/api/turmas", json={"nome": "6º ano"}).json()
        with mock.patch.dict(contas.PLANOS_PROFESSOR["gratis"], {"materiais_por_mes": 1}):
            self.assertEqual(self.enviar_aula(c, t["id"]).status_code, 201)
            r = self.enviar_aula(c, t["id"])
        self.assertEqual(r.status_code, 402)
        self.assertIn("por mês", r.json()["detail"])

    def test_professor_mais_pede_periodo(self):
        r = self.cliente().post("/api/contas/professor", json={"nome": "Bia", "email": "b@x.br", "senha": "senha-forte-1", "plano": "mais"})
        self.assertEqual(r.status_code, 400)
        r = self.cliente().post("/api/contas/professor", json={"nome": "Bia", "email": "b@x.br", "senha": "senha-forte-1",
                                                               "plano": "mais", "periodo": "anual"})
        self.assertEqual(r.status_code, 201, r.text)

    def test_codigo_de_piloto_libera_tudo_e_conta_os_usos(self):
        cod = contas.criar_codigos_piloto(1, "teste", 30, limite=1)[0]
        c = self.cliente()
        r = c.post("/api/contas/professor", json={"nome": "Caio", "email": "c@x.br", "senha": "senha-forte-1",
                                                  "codigo_escola": cod.lower()})
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(c.get("/api/eu").json()["plano"]["plano"], "piloto")
        self.assertEqual(contas.listar_pilotos()[0]["usos"], 1)
        r = self.cliente().post("/api/contas/professor", json={"nome": "Dani", "email": "d@x.br", "senha": "senha-forte-1",
                                                               "codigo_escola": cod})
        self.assertEqual(r.status_code, 403)            # o código valia para uma conta só


@unittest.skipIf(TestClient is None, "fastapi/httpx não instalados")
class TestDemoEAdmin(Base):
    def setUp(self):
        super().setUp()
        base = Path(self.tmp.name)
        self._extra = [mock.patch.object(demo, "ARQUIVO", base / "demo.json"),
                       mock.patch.object(admin, "PASTA_ARQUIVO", base / "arquivo"),
                       mock.patch.object(api, "DEMO_PUBLICA", True)]
        for p in self._extra:
            p.start()

    def tearDown(self):
        for p in self._extra:
            p.stop()
        super().tearDown()

    def test_demo_escolhe_aluno_pelo_apelido_mesmo_com_aluno_novo(self):
        demo.garantir()
        pid = demo._professor_id()
        turma = contas.turmas_do_professor(pid)[0]
        caio = next(a for a in turma["alunos"] if a["apelido"].startswith("Caio"))
        contas.criar_aluno(pid, turma["id"], "Aluno novo", [], [])
        contas.remover_aluno(pid, caio["id"])             # a posição de todo mundo muda; o apelido não
        c = self.cliente()
        r = c.post("/api/demo/entrar", json={"perfil": "aluno", "aluno": 1})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertTrue(r.json()["nome"].startswith("Caio"))

    def test_admin_fora_do_computador_e_recusado(self):
        self.assertEqual(self.cliente().get("/api/admin/estado").status_code, 403)

    def test_admin_com_senha(self):
        with mock.patch.dict(os.environ, {"PRISMA_ADMIN_SENHA": "segredo-do-time"}):
            c = TestClient(api.app, headers={"X-Prisma": "1", "X-Prisma-Admin": "segredo-do-time"})
            self.assertEqual(c.get("/api/admin/estado").status_code, 200)
            c2 = TestClient(api.app, headers={"X-Prisma": "1", "X-Prisma-Admin": "errada"})
            self.assertEqual(c2.get("/api/admin/estado").status_code, 403)

    def test_zerar_guarda_copia_e_recria_a_demo(self):
        c = self.professor()
        t, _ = self.turma_com_aluno(c)
        self.assertEqual(self.enviar_aula(c, t["id"]).status_code, 201)
        with mock.patch.object(api, "_do_proprio_computador", return_value=True):
            adm = self.cliente()
            self.assertEqual(adm.post("/api/admin/zerar", json={"confirmar": "nao"}).status_code, 422)
            r = adm.post("/api/admin/zerar", json={"confirmar": "ZERAR", "motivo": "teste"})
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json()["resumo"]["materiais"], 1)
            estado = adm.get("/api/admin/estado").json()
        self.assertEqual(estado["dados"]["materiais"], 0)
        self.assertEqual(estado["dados"]["professores"], 1)               # só a professora de demonstração
        self.assertEqual(len(estado["arquivos"]), 1)
        copia = admin.ver_arquivo(estado["arquivos"][0]["nome"])
        self.assertIn("prof@escola.br", [p["email"] for p in copia["lista_professores"]])
        self.assertEqual(c.get("/api/eu").json(), None)                  # sessões antigas foram junto


class TestBraille(unittest.TestCase):
    def test_grafia_braille_exemplos_do_mec(self):
        from adaptador.braille import para_braille
        # exemplos da Grafia Braille para a Língua Portuguesa (MEC, 2018): 17a, 4,5, 1º, A, ONU
        self.assertEqual(para_braille("17a"), "⠼⠁⠛⠐⠁")
        self.assertEqual(para_braille("4,5"), "⠼⠙⠂⠑")
        self.assertEqual(para_braille("1º"), "⠼⠂⠕")
        self.assertEqual(para_braille("A"), "⠨⠁")
        self.assertEqual(para_braille("ONU"), "⠨⠨⠕⠝⠥")
        self.assertEqual(para_braille("ação"), "⠁⠯⠜⠕")

    def test_arquivo_do_braille_facil(self):
        from adaptador.braille import para_braille_facil
        doc = Documento("Ciclo da água", [
            Bloco("titulo", texto="Ciclo da água", nivel=1),
            Bloco("paragrafo", texto="1. Observe a figura e responda."),
            Bloco("imagem", arquivo="img.png", alt="Sol aquecendo o mar."),
            Bloco("lista", itens=["a) evaporação ▲ (vermelho)", "b) chuva"]),
            Bloco("resposta", nivel=3)])
        txt = para_braille_facil(doc)
        self.assertIn("\r\n" + " " * 10 + "Ciclo da água\r\n", txt)            # 10 espaços centralizam
        self.assertIn("Descrição da imagem: Sol aquecendo o mar.", txt)
        self.assertIn("desenho em relevo", txt)                                # imagem de exercício: o transcritor decide
        self.assertIn("\r\n a) evaporação (vermelho)\r\n", txt)                # item começa com espaço; sem símbolo de cor
        txt.encode("cp1252")                                                   # o Braille Fácil lê ANSI


@unittest.skipIf(TestClient is None, "fastapi/httpx não instalados")
class TestDoMeuJeitoNaBiblioteca(Base):
    def test_aluno_recebe_do_meu_jeito_com_os_ajustes_do_perfil(self):
        c = self.professor()
        t, a = self.turma_com_aluno(c, necessidades=("baixa_visao", "um_pedaco_por_vez", "braille"))
        m = self.enviar_aula(c, t["id"]).json()
        self.assertIn("braille", m["versoes"])
        self.assertEqual(c.post(f"/api/materiais/{m['id']}/aprovar").status_code, 200)
        aluno = self.cliente()
        r = aluno.post("/api/entrar", json={"perfil": "aluno", "turma": t["codigo"], "figuras": a["figuras"]})
        self.assertEqual(r.status_code, 200, r.text)
        item = aluno.get("/api/biblioteca").json()[0]
        jeito = item["versoes"]["combinada"]
        self.assertTrue(jeito["url"].endswith("#ajustes=grande,contraste,passos,ouvir"))
        self.assertTrue(jeito["recomendada"])
        self.assertNotIn("braille", item["versoes"])                      # o braille é para o CAP, não para a tela
        self.assertEqual(aluno.get(jeito["url"].split("#")[0]).status_code, 200)
        fb = c.get("/api/feedbacks").json()[0]
        self.assertEqual(fb["aberturas"]["combinada"]["alunos"], 1)
        with mock.patch.object(api, "_do_proprio_computador", return_value=True):
            csv = self.cliente().get("/api/admin/dados-piloto.csv")
        self.assertEqual(csv.status_code, 200)
        self.assertIn("combinada: 1 (1 alunos)", csv.text)
        self.assertNotIn(a["apelido"], csv.text)                          # planilha sem nome de aluno


class TestComparador(unittest.TestCase):
    def test_compara_e_gera_relatorio(self):
        from adaptador import comparar_ias

        class Parte:
            def __init__(self, nome):
                self.nome, self.modelo, self.assinatura = nome, "m", nome

            def gerar(self, sistema, usuario, imagem=None):
                if "conceitos-chave que um estudante" in sistema:
                    return json.dumps({"conceitos": ["evaporação"]})
                p = json.loads(usuario)
                return json.dumps({"textos": [{"i": k, "texto": "A água sobe. Isso é evaporação." if self.nome == "boa" else "A água sobe."}
                                              for k, _ in enumerate(p["textos"])], "glossario": []})

        def provedor_de(servico):
            return ia.Roteador({"texto": Parte(servico), "imagem": None, "audio": None})

        exemplo = Path(__file__).resolve().parents[1] / "exemplos" / "aula-ciclo-da-agua.txt"
        with tempfile.TemporaryDirectory() as d, mock.patch.object(ia.cache, "PASTA", Path(d) / "cache"), \
                mock.patch.object(ia, "obter_provedor", side_effect=lambda: provedor_de(os.environ["PRISMA_IA"])), \
                mock.patch.dict(os.environ, {}, clear=False):
            res = comparar_ias.rodar(["boa", "ruim"], [exemplo], Path(d), novas=False)
            arquivo = comparar_ias.relatorio(res, Path(d))
            texto = arquivo.read_text(encoding="utf-8")
            os.environ.pop("PRISMA_IA", None)
        boa, ruim = res
        self.assertEqual(boa["conceitos_sumidos"], [])
        self.assertEqual(boa["plano_b"], 0)
        # a IA "ruim" perde o conceito duas vezes: o trecho vai para o plano B (texto original dividido) e o conceito fica
        self.assertGreater(ruim["plano_b"], 0)
        self.assertEqual(ruim["conceitos_sumidos"], [])
        self.assertIn("Resumo por IA", texto)


class TestReservaEAgente(unittest.TestCase):
    def test_ia_reserva_entra_quando_a_principal_falha(self):
        class Quebra:
            nome, assinatura = "gemini", "gemini:x"

            def gerar(self, *a):
                raise ia.ErroIA("a IA do Google está sobrecarregada (erro 503)")

        class Boa:
            nome, assinatura = "groq", "groq:y"

            def gerar(self, *a):
                return "ok"

        r = ia.Roteador({"texto": Quebra(), "imagem": None, "audio": None}, {"texto": Boa()})
        self.assertEqual(r.gerar("s", "u"), "ok")
        with self.assertRaises(ia.ErroIA):
            ia.Roteador({"texto": Quebra(), "imagem": None, "audio": None}).gerar("s", "u")

    def test_pedido_vai_com_nome_proprio(self):
        # o Groq (atrás da Cloudflare) recusa o nome padrão do Python com 403 "error code: 1010"
        visto = {}

        def falso(pedido, timeout=0):
            visto["ua"] = pedido.get_header("User-agent")
            return resposta_http({"choices": [{"message": {"content": "oi"}}]})

        p = ia.CompativelOpenAI("groq", "https://api.groq.com/openai/v1", "k", "m")
        with mock.patch.object(ia.urllib.request, "urlopen", falso):
            p.gerar("s", "u")
        self.assertTrue(visto["ua"].startswith("PRISMA/"))
