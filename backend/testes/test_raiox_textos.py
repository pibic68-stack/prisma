"""R1 a R3 (06/12, frente Para fora): os textos do raio-x seguem o Manual e dizem o que ele confere de verdade."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptador import raiox  # noqa: E402

PAGINA = """<html><head><title>Aula</title><style>body{color:#333;background:#fff}</style></head><body>
<h1>Ciclo da água</h1><h3>Evaporação</h3><img src="a.png"><img src="b.png" alt="Nuvem sobre o mar">
<a href="x">clique aqui</a><button></button><p>Texto curto da aula.</p></body></html>"""


class TestTextosDoRaioX(unittest.TestCase):
    def setUp(self):
        self.r = raiox.analisar_html(PAGINA, "teste")
        self.textos = [i["detalhe"] for i in self.r["itens"]] + list(self.r["nao_conferido"])

    def test_r3_plural_sem_parenteses(self):
        for t in self.textos:
            with self.subTest(texto=t[:50]):
                self.assertIsNone(re.search(r"\((?:s|ns|es|ões)\)", t))
        imagens = next(i for i in self.r["itens"] if i["titulo"].startswith("Imagens"))
        self.assertIn("1 de 2 imagens sem descrição", imagens["detalhe"])
        self.assertEqual(raiox._n(1, "botão", "botões"), "1 botão")
        self.assertEqual(raiox._n(3, "botão", "botões"), "3 botões")

    def test_r1_contraste_em_parte(self):
        contraste = next(t for t in self.r["nao_conferido"] if t.startswith("Contraste"))
        self.assertIn("só quando", contraste)

    def test_r2_titulos_sem_exigir_um_h1_so(self):
        titulos = next(i for i in self.r["itens"] if i["titulo"].startswith("Títulos"))
        self.assertNotIn("Use um h1", titulos["como_corrigir"])
        self.assertIn("1 pulo de nível", titulos["detalhe"])


if __name__ == "__main__":
    unittest.main()
