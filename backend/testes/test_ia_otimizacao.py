"""IA no máximo do grátis (10/12): cota do dia, formato fixo, cache que percebe o pedido mudado, modelo por tarefa.

Tudo com uma IA de mentira (sem internet). A medição com a IA de verdade é o `adaptador/banco_tarefas.py`.
"""
from __future__ import annotations

import io
import json
import re
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from adaptador import atividade, cache, cota, criacao, ia


def _http(corpo: dict):
    f = io.BytesIO(json.dumps(corpo).encode("utf-8"))
    f.__enter__ = lambda s=f: s
    f.__exit__ = lambda *a: None
    return f


def _erro(codigo: int, corpo: dict) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("https://x", codigo, "erro", {}, io.BytesIO(json.dumps(corpo).encode("utf-8")))


POR_DIA = {"error": {"code": 429, "details": [
    {"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [
        {"quotaMetric": "generativelanguage.googleapis.com/generate_content_free_tier_requests",
         "quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier", "quotaValue": "20"}]},
    {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "41s"}]}}
POR_MINUTO = {"error": {"code": 429, "details": [
    {"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [
        {"quotaId": "GenerateRequestsPerMinutePerProjectPerModel-FreeTier", "quotaValue": "15"}]},
    {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "3s"}]}}
OK = {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}


class ComCotaIsolada(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._arquivo, cota.ARQUIVO = cota.ARQUIVO, Path(self._tmp.name) / "cota-ia.json"
        self._cache, cache.PASTA = cache.PASTA, Path(self._tmp.name) / "cache"
        ia._ULTIMO_BOM.update(modelo="", quando=0.0)

    def tearDown(self):
        cota.ARQUIVO, cache.PASTA = self._arquivo, self._cache
        self._tmp.cleanup()


class TestLer429(unittest.TestCase):
    def test_cota_do_dia(self):
        self.assertEqual(cota.ler_429(json.dumps(POR_DIA)), (True, 41.0, 20))

    def test_limite_por_minuto(self):
        self.assertEqual(cota.ler_429(json.dumps(POR_MINUTO)), (False, 3.0, None))

    def test_corpo_ilegivel_vira_por_minuto(self):
        self.assertEqual(cota.ler_429("<html>erro</html>"), (False, None, None))

    def test_mensagem_que_fala_do_dia(self):
        corpo = json.dumps({"error": {"message": "You exceeded your current quota: requests per day"}})
        self.assertTrue(cota.ler_429(corpo)[0])


class TestCota(ComCotaIsolada):
    def test_conta_e_esgota(self):
        cota.registrar("m1")
        cota.registrar("m1")
        cota.esgotar("m2", 20)
        r = cota.resumo()["modelos"]
        self.assertEqual(r["m1"]["pedidos"], 2)
        self.assertTrue(r["m2"]["esgotado"])
        self.assertEqual(r["m2"]["limite"], 20)
        self.assertTrue(cota.apertada())
        self.assertFalse(cota.apertada(["m1"]))

    def test_dia_novo_zera(self):
        cota.esgotar("m1")
        dados = json.loads(cota.ARQUIVO.read_text(encoding="utf-8"))
        dados["dia"] = "2000-01-01"
        cota.ARQUIVO.write_text(json.dumps(dados), encoding="utf-8")
        self.assertFalse(cota.esgotado("m1"))


class TestGeminiComCota(ComCotaIsolada):
    def test_cota_do_dia_passa_para_o_reserva_sem_esperar(self):
        chamadas = []

        def abrir(pedido, timeout=0):
            alvo = pedido.full_url + (pedido.data or b"").decode("utf-8")    # interactions: o modelo vai no corpo
            chamadas.append(alvo)
            if "m-principal" in alvo:
                raise _erro(429, POR_DIA)
            return _http(OK)
        g = ia.Gemini("chave", "m-principal", ["m-reserva"])
        with mock.patch("urllib.request.urlopen", abrir), mock.patch("time.sleep") as dormir:
            self.assertEqual(g.gerar("sistema", "oi"), "ok")
        dormir.assert_not_called()                       # nada de esperar 2 s e 6 s à toa
        self.assertTrue(cota.esgotado("m-principal"))
        self.assertEqual(sum("m-principal" in u for u in chamadas), 1)
        # o próximo pedido nem tenta o modelo esgotado
        chamadas.clear()
        with mock.patch("urllib.request.urlopen", abrir):
            g.gerar("sistema", "de novo")
        self.assertFalse(any("m-principal" in u for u in chamadas))

    def test_todos_esgotados_avisa_sem_pedir(self):
        cota.esgotar("a")
        cota.esgotar("b")
        g = ia.Gemini("chave", "a", ["b"])
        with mock.patch("urllib.request.urlopen") as abrir:
            with self.assertRaises(ia.ErroIA) as erro:
                g.gerar("sistema", "oi")
        abrir.assert_not_called()
        self.assertIn("cota grátis de hoje", str(erro.exception))

    def test_limite_por_minuto_espera_o_que_o_google_pediu(self):
        respostas = [_erro(429, POR_MINUTO), _http(OK)]

        def abrir(pedido, timeout=0):
            r = respostas.pop(0)
            if isinstance(r, Exception):
                raise r
            return r
        with mock.patch("urllib.request.urlopen", abrir), mock.patch("time.sleep") as dormir:
            self.assertEqual(ia.Gemini("chave", "m", []).gerar("sistema", "oi"), "ok")
        dormir.assert_called_once_with(3.5)

    def test_sucesso_conta_na_cota(self):
        with mock.patch("urllib.request.urlopen", lambda p, timeout=0: _http(OK)):
            ia.Gemini("chave", "m", []).gerar("sistema", "oi")
        self.assertEqual(cota.resumo()["modelos"]["m"]["pedidos"], 1)


class TestPoupando(ComCotaIsolada):
    def test_extra_usa_so_o_guardado_quando_a_cota_aperta(self):
        class Falso:
            nome, assinatura = "falso", "falso:m"

            def __init__(self):
                self.n = 0

            def gerar(self, sistema, usuario, imagem=None):
                self.n += 1
                return json.dumps({"guia": "Vocês podem conversar sobre a água. Olhem a chuva juntos. Falem do rio."})
        falso = Falso()
        texto = "A água evapora com o calor do sol e vira nuvem. " * 10
        guia = ia.guia_familia(falso, texto)                     # cota livre: pede e guarda
        self.assertEqual(falso.n, 1)
        cota.esgotar("algum-modelo")
        self.assertIs(ia.poupando(None), None)
        poupado = ia.poupando(falso)
        self.assertEqual(ia.guia_familia(poupado, texto), guia)  # guardado: sai mesmo apertado
        with self.assertRaises(ia.ErroIA):                       # novo: não gasta a cota
            ia.desafios(poupado, texto)
        self.assertEqual(falso.n, 1)


class TestCacheComPedido(unittest.TestCase):
    def test_mudar_o_pedido_muda_a_chave(self):
        self.assertNotEqual(ia.tarefa_de("x_v1", "pedido A"), ia.tarefa_de("x_v1", "pedido B"))
        self.assertEqual(ia.tarefa_de("x_v1", "pedido A"), ia.tarefa_de("x_v1", "pedido A"))
        self.assertTrue(ia.tarefa_de("x_v1", "pedido A").startswith("x_v1_"))


def _todos_os_pedidos() -> list[str]:
    """Os pedidos à IA como saem para o Gemini (com o .format feito)."""
    pedidos = [ia.SISTEMA_TRANSCRICAO, ia.SISTEMA_CONCEITOS, ia.SISTEMA_DESAFIOS, ia.SISTEMA_FAMILIA,
               ia.SISTEMA_PAGINA, ia.SISTEMA_FOTO, ia._sistema_lf("lf2", 15), ia._sistema_lf("lf1", 12, False),
               atividade.SISTEMA_KIT, atividade.SISTEMA_GLOSSARIO, criacao.SISTEMA_PEDAGOGICO,
               criacao.SISTEMA_PEDIDO.format(tipo="material", faz="x", nao_faz="y")]
    return pedidos


def _campos(esquema: dict) -> set[str]:
    saida = set()
    for k, v in (esquema.get("properties") or {}).items():
        saida.add(k)
        saida |= _campos(v)
    if "items" in esquema:
        saida |= _campos(esquema["items"])
    return saida


class TestEsquemas(unittest.TestCase):
    def test_esquemas_cobrem_os_campos(self):
        """Campo que está no JSON do pedido e falta no formato fixo SOME da resposta. Este teste barra isso."""
        for pedido in _todos_os_pedidos():
            esquema = ia.esquema_de(pedido)
            self.assertIsNotNone(esquema, pedido[:60])
            parte_json = pedido[re.search(r"(?:SOMENTE|só) com JSON", pedido).start():]
            pedidos_campos = set(re.findall(r'"([a-z_]+)":', parte_json))
            faltam = pedidos_campos - _campos(esquema)
            self.assertFalse(faltam, f"{pedido[:50]}… faltam no formato: {faltam}")

    def test_cada_pedido_acha_o_seu_formato(self):
        self.assertIs(ia.esquema_de(ia._sistema_lf("lf2", 15)), ia.ESQUEMA_LF)
        self.assertIn("paragrafos", ia.esquema_de(ia.SISTEMA_TRANSCRICAO)["properties"])
        self.assertIn("gabarito", ia.esquema_de(atividade.SISTEMA_KIT)["properties"])
        self.assertIn("glossario", ia.esquema_de(atividade.SISTEMA_GLOSSARIO)["properties"])
        self.assertIsNone(ia.esquema_de(ia.SISTEMA_IMAGEM))          # descrição: texto livre
        self.assertIsNone(ia.esquema_de(criacao.SISTEMA_MATERIAL))   # blocos variados: só JSON, sem formato fixo

    def test_transcricao_pede_json(self):
        # antes só "SOMENTE com JSON" contava; a transcrição diz "só com JSON" e ia sem o modo JSON
        self.assertTrue(ia.pede_json(ia.SISTEMA_TRANSCRICAO))
        self.assertFalse(ia.pede_json(ia.SISTEMA_IMAGEM))

    def test_ordem_dos_campos_no_formato(self):
        self.assertEqual(ia.ESQUEMA_LF["propertyOrdering"], ["textos", "glossario"])
        _, corpo = ia.Gemini("k", "m", [])._corpo("generate", "m", atividade.SISTEMA_KIT, "texto", None)
        esquema = json.loads(corpo)["generationConfig"]["responseSchema"]
        self.assertEqual(esquema["propertyOrdering"][0], "gabarito")


class TestModeloPorTarefa(ComCotaIsolada):
    def test_classes(self):
        self.assertEqual(ia.classe_de(criacao.SISTEMA_MATERIAL), "forte")
        self.assertEqual(ia.classe_de(atividade.SISTEMA_KIT), "forte")
        self.assertEqual(ia.classe_de(ia._sistema_lf("lf2", 15)), "rapida")
        self.assertEqual(ia.classe_de(ia.SISTEMA_IMAGEM), "rapida")

    def test_tarefa_forte_vai_primeiro_ao_forte(self):
        usados = []

        def abrir(pedido, timeout=0):
            usados.append(re.search(r"models/([^:]+):", pedido.full_url).group(1))
            return _http(OK)
        with mock.patch.dict("os.environ", {"PRISMA_IA_MODELO_FORTE": "m-forte"}), \
                mock.patch("urllib.request.urlopen", abrir):
            g = ia.Gemini("k", "m-rapido", [])
            g.gerar(criacao.SISTEMA_PEDAGOGICO, "texto")
            g.gerar(ia._sistema_lf("lf2", 15), "{}")
        self.assertEqual(usados, ["m-forte", "m-rapido"])
        self.assertEqual(g.modelo, "m-rapido")              # o forte não vira o principal

    def test_sem_forte_tudo_no_principal(self):
        with mock.patch.dict("os.environ", {"PRISMA_IA_MODELO_FORTE": "nenhum"}):
            self.assertEqual(ia.Gemini("k", "m", []).forte, "")

    def test_raciocinio_por_tarefa_so_no_gemini_3(self):
        with mock.patch.dict(ia.PENSAR, {"rapida": "minimal", "forte": "high"}):
            g = ia.Gemini("k", "gemini-3.1-flash-lite", [])
            _, corpo = g._corpo("generate", "gemini-3.1-flash-lite", ia._sistema_lf("lf2", 15), "{}", None)
            self.assertEqual(json.loads(corpo)["generationConfig"]["thinkingConfig"], {"thinkingLevel": "minimal"})
            _, corpo = g._corpo("generate", "gemini-3.1-flash-lite", criacao.SISTEMA_PEDAGOGICO, "{}", None)
            self.assertEqual(json.loads(corpo)["generationConfig"]["thinkingConfig"], {"thinkingLevel": "high"})
            _, corpo = g._corpo("generate", "gemma-4-26b-a4b-it", ia._sistema_lf("lf2", 15), "{}", None)
            self.assertNotIn("thinkingConfig", json.loads(corpo)["generationConfig"])


if __name__ == "__main__":
    unittest.main()


class TestJuiz(ComCotaIsolada):
    def test_juiz_so_com_o_gemini_de_verdade(self):
        class Falso:
            nome = "falso"
        with mock.patch.dict("os.environ", {"GEMINI_API_KEY": "k", "PRISMA_IA": "gemini"}):
            self.assertIsNone(ia.obter_juiz(Falso()))
            self.assertIsNone(ia.obter_juiz(None))
            juiz = ia.obter_juiz(ia.Gemini("k", "gemini-3.1-flash-lite", []))
            self.assertEqual(juiz.modelos[0], ia.MODELO_JUIZ)
        with mock.patch.dict("os.environ", {"GEMINI_API_KEY": "k", "PRISMA_IA": "gemini", "PRISMA_IA_JUIZ": "nenhum"}):
            self.assertIsNone(ia.obter_juiz(ia.Gemini("k", "m", [])))

    def test_juiz_recusa_e_a_leitura_facil_tenta_de_novo(self):
        """Trecho suspeito que o juiz recusa volta para a IA uma vez; se o juiz recusar de novo, plano B."""
        original = "Anote o que você viu no copo depois de uma hora no sol"
        respostas = iter([json.dumps({"textos": [{"i": 0, "texto": "Os rios levam a chuva até o mar azul."}]}),
                          json.dumps({"textos": [{"i": 0, "texto": "Escreva o que aconteceu com o copo no sol."}]})])

        class Escritor(ia.Gemini):
            def gerar(self, sistema, usuario, imagem=None):
                return next(respostas)

        class Juiz:
            assinatura = "juiz"

            def __init__(self):
                self.vistos = []

            def gerar(self, sistema, usuario, imagem=None):
                pares = json.loads(usuario)["pares"]
                self.vistos += [p["novo"] for p in pares]
                return json.dumps({"vereditos": [{"i": p["i"], "problema": "trocado", "motivo": "outro assunto"}
                                                 for p in pares if "rios" in p["novo"]]})
        juiz = Juiz()
        with mock.patch.object(ia, "obter_juiz", lambda p=None: juiz):
            textos, _, avisos = ia.leitura_facil(Escritor("k", "m", []), [original], "lf2", 15)
        self.assertEqual(textos, ["Escreva o que aconteceu com o copo no sol."])
        self.assertEqual(juiz.vistos, ["Os rios levam a chuva até o mar azul."])   # só o suspeito foi ao juiz
        self.assertEqual(avisos, [])
