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
