"""Regressões achadas em 06/12 (vitrine de testes da coordenação)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptador import leitores  # noqa: E402

LISTAS = Path(__file__).resolve().parents[2] / "materiais-teste" / "listas"


class TestLigaduraDeUmCaractere(unittest.TestCase):
    def test_fi_vira_letras(self):
        try:
            import fitz  # noqa: F401
        except ImportError:
            self.skipTest("sem PyMuPDF")
        for arq in ("geografia/geografia_1em_lista.pdf", "portugues/portugues_9ano_lista.pdf"):
            with tempfile.TemporaryDirectory() as d:
                doc = leitores.ler(LISTAS / arq, Path(d))
            texto = " ".join(str(getattr(b, "texto", "")) for b in doc.blocos)
            self.assertNotRegex(texto, "[ﬀ-ﬆ]", arq)


if __name__ == "__main__":
    unittest.main()
