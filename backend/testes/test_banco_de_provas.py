"""G4 e G8 (06/12): a conferência da Leitura Fácil pega os erros do teste real e não recusa respostas boas."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptador import ia  # noqa: E402
from adaptador.leitor_pdf import proteger  # noqa: E402

BANCO = json.loads((Path(__file__).parent / "banco_de_provas.json").read_text(encoding="utf-8"))["casos"]


def conferir(caso, resposta):
    original = proteger(caso["original"])[0]
    novo = ia.tirar_marcas_inventadas(original, resposta)
    viz = [caso["vizinho"]] if caso.get("vizinho") else None
    return ia.problema_lf(original, novo, 15, caso["nivel"], None, viz)


class TestBancoDeProvas(unittest.TestCase):
    def test_respostas_boas_passam(self):
        for caso in BANCO:
            with self.subTest(caso=caso["original"][:40]):
                self.assertEqual(conferir(caso, caso["boa"]), "")

    def test_respostas_ruins_sao_pegas(self):
        for caso in BANCO:
            # sem resposta ruim lida, ou erro que a conferência ainda não pega ("pendente", com o motivo)
            if caso["motivo"] == "marcador" or not caso.get("ruim") or caso.get("pendente"):
                continue
            with self.subTest(caso=caso["original"][:40]):
                self.assertNotEqual(conferir(caso, caso["ruim"]), "")

    def test_pendentes_tem_motivo_e_resposta_ruim(self):
        """Pendente = erro real que a conferência ainda não pega. Quando a correção entrar, tire o "pendente"."""
        for caso in BANCO:
            if caso.get("pendente"):
                with self.subTest(caso=caso["original"][:40]):
                    self.assertTrue(caso.get("ruim"))
                    self.assertIn("conferência ainda não pega", caso["pendente"])

    def test_g10_certa_no_lugar_de_correta_nao_e_resposta(self):
        """Alarme falso do banco de 06/12: o original já pedia a "alternativa correta"."""
        original = "3. Leia o texto e indique a alternativa correta sobre o ciclo da água e a condensação."
        novo = "3. Leia o texto. Indique a alternativa certa sobre o ciclo da água e a condensação."
        self.assertEqual(ia.problema_lf(original, novo, 15, "lf2"), "")
        for novo in ("3. Leia o texto. Marque a opção certa sobre o ciclo da água e a condensação.",
                     "3-) Leia o texto. Escolha a resposta certa sobre o ciclo da água e a condensação."):
            self.assertEqual(ia.problema_lf(original, novo, 15, "lf2"), "")
        self.assertNotEqual(ia.problema_lf(original, "3. A resposta é a letra c.", 15, "lf2"), "")
        self.assertNotEqual(ia.problema_lf("4. Sobre o ciclo da água, marque a opção:", "4. A alternativa certa é a b.", 15, "lf2"), "")

    def test_g9_marca_de_dois_digitos_e_parenteses(self):
        for original in ("(a) servos, nobreza e clero.", "06 Sobre as camadas da Terra, marque V ou F:"):
            with self.subTest(original=original):
                self.assertIsNotNone(ia.MARCA_INICIO.match(original))
        self.assertEqual(ia.problema_lf("(a) servos, nobreza e clero.", "a) Servos, nobreza e clero.", 15, "lf2"), "")
        self.assertNotEqual(ia.problema_lf("( ) A crosta é a camada mais espessa.", "(V) A crosta é a mais grossa.", 15, "lf2"), "")

    def test_g12_leitura_facil_pede_formato_fixo_pelo_generate(self):
        g = ia.Gemini("chave-de-mentira")
        sistema = ia._sistema_lf("lf2", 15, com_formula=False)
        _, corpo = g._corpo("generate", "modelo", sistema, "{}", None)
        config = json.loads(corpo)["generationConfig"]
        self.assertEqual(config["responseMimeType"], "application/json")
        self.assertEqual(config["responseSchema"]["required"], ["textos"])
        _, corpo = g._corpo("generate", "modelo", "Responda SOMENTE com JSON: {\"conceitos\": []}", "{}", None)
        self.assertNotIn("responseSchema", json.loads(corpo)["generationConfig"])

    def test_marcador_inventado_e_apagado(self):
        caso = next(c for c in BANCO if c["motivo"] == "marcador")
        self.assertNotIn("[M1]", ia.tirar_marcas_inventadas(caso["original"], caso["ruim"]))
        self.assertEqual(conferir(caso, caso["ruim"]), "")

    def test_alternativa_curta_nao_vai_para_a_ia(self):
        class Falso:
            nome = modelo = assinatura = "falso"
            chamadas = []
            def para(self, t): return self
            def gerar(self, s, u, i=None): self.chamadas.append(u); raise AssertionError("não devia chamar")
        prov = Falso()
        textos, _, _ = ia.leitura_facil(prov, ["a) O sol aquece a água do mar."], "lf2", 15)
        self.assertEqual(textos, ["a) O sol aquece a água do mar."])
        self.assertEqual(prov.chamadas, [])

    def test_pedido_diz_que_nao_responde_e_sem_formula_sem_marcador(self):
        sistema = ia._sistema_lf("lf2", 15, com_formula=False, contexto="Geografia; 7º ano; lista de exercícios")
        self.assertIn("NUNCA responda", sistema)
        self.assertIn("não escreva marcadores", sistema)
        self.assertIn("Material: Geografia", sistema)


if __name__ == "__main__":
    unittest.main()


class TestSuspeitasParaOJuiz(unittest.TestCase):
    """10/12: o que as regras não pegam vira SUSPEITO e o juiz (outro modelo grátis) decide."""

    def test_pendentes_viram_suspeitos(self):
        for caso in BANCO:
            if caso.get("pendente"):
                with self.subTest(caso=caso["original"][:40]):
                    self.assertTrue(ia.suspeita_lf(proteger(caso["original"])[0], proteger(caso["ruim"])[0]))

    def test_poucas_boas_viram_suspeitas(self):
        suspeitas = [c for c in BANCO if ia.suspeita_lf(proteger(c["original"])[0], proteger(c["boa"])[0])]
        self.assertLessEqual(len(suspeitas), 4)          # o juiz custa pouco: quase nada de bom vai para ele


# 10/12: o Gemini de mentira destes testes não pode gravar no contador da cota de verdade (dados/cota-ia.json)
_COTA_TMP = None


def setUpModule():
    global _COTA_TMP
    import tempfile as _tf
    from adaptador import cota as _cota
    _COTA_TMP = (_tf.TemporaryDirectory(), _cota.ARQUIVO)
    _cota.ARQUIVO = Path(_COTA_TMP[0].name) / "cota-ia.json"


def tearDownModule():
    from adaptador import cota as _cota
    _cota.ARQUIVO = _COTA_TMP[1]
    _COTA_TMP[0].cleanup()
