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


class TestQuestaoNaoETitulo(unittest.TestCase):
    def test_enunciado_em_letra_maior_vira_paragrafo(self):
        try:
            import fitz  # noqa: F401
        except ImportError:
            self.skipTest("sem PyMuPDF")
        with tempfile.TemporaryDirectory() as d:
            doc = leitores.ler(LISTAS / "geografia/geografia_1em_lista.pdf", Path(d))
        titulos = [b.texto for b in doc.blocos if b.tipo == "titulo"]
        self.assertFalse([t for t in titulos if t.startswith(("01.", "02."))], titulos)

    def test_secao_numerada_curta_continua_titulo(self):
        from adaptador.modelo import Bloco
        b = leitores._questao_nao_e_titulo([Bloco("titulo", "3. A camada de ozônio e a radiação", nivel=2)])
        self.assertEqual(b[0].tipo, "titulo")


DO_TIME = Path(__file__).resolve().parents[2] / "materiais-teste" / "do-time"


def _ler(nome):
    import fitz  # noqa: F401
    with tempfile.TemporaryDirectory() as d:
        doc = leitores.ler(DO_TIME / nome, Path(d))
    return doc, " ".join((b.texto or " ".join(b.itens)) for b in doc.blocos)


@unittest.skipUnless((DO_TIME / "ita-matematica-2024.pdf").exists(), "provas do ITA ficam fora do Git (do-time/)")
class TestProvasDoITA(unittest.TestCase):
    """06/12: provas públicas do ITA mandadas pelo Gabriel (materiais-teste/do-time/, fora do Git)."""

    def test_convencoes_viram_lista_com_a_barra_do_segmento(self):
        doc, _ = _ler("ita-matematica-2024.pdf")
        listas = [b for b in doc.blocos if b.tipo == "lista" and any("denota" in i for i in b.itens)]
        self.assertTrue(listas)
        self.assertGreaterEqual(len(listas[0].itens), 9)
        self.assertTrue(any("\\bar{AB}" in i and "segmento" in i for i in listas[0].itens))

    def test_lista_em_colunas_na_ordem_do_autor(self):
        doc, _ = _ler("ita-matematica-2024.pdf")
        pontes = next(b for b in doc.blocos if b.tipo == "lista" and any("ponte" in i for i in b.itens))
        self.assertEqual([i[:22] for i in pontes.itens][:3], ["uma ponte liga A e B;", "uma ponte liga A e C;",
                                                               "uma ponte liga B e C;"][:3])

    def test_fisica_acento_justificado_e_indice_perto_da_figura(self):
        _, texto = _ler("ita-fisica-2021.pdf")
        self.assertNotRegex(texto, "[ˆ´˜¸]")
        self.assertIn("frequência", texto)
        self.assertIn("\\vec{v}⟧⟦_{A}⟧", texto)
        self.assertIn("î", texto)

    def test_quimica_seta_de_equilibrio_e_estrutura_como_figura(self):
        doc, texto = _ler("ita-quimica-2019.pdf")
        self.assertIn("2A(g) ⇌ B(g)", texto)
        self.assertNotRegex(texto, "[-]")
        self.assertNotIn("H⟦_{2}⟧C O C R", texto)
        self.assertTrue(any(b.tipo == "imagem" for b in doc.blocos))


@unittest.skipUnless((DO_TIME / "desenho-tecnico.pdf").exists(), "lista de desenho técnico fica fora do Git")
class TestDesenhoTecnico(unittest.TestCase):
    def test_quadro_de_fotos_nao_repete_e_questoes_viram_paragrafo(self):
        doc, _ = _ler("desenho-tecnico.pdf")
        imagens = [b for b in doc.blocos if b.tipo == "imagem"]
        self.assertLessEqual(len(imagens), 9)          # eram 20: foto por foto E o quadro
        enunciados = [b.texto[:2] for b in doc.blocos if b.tipo == "paragrafo"]
        self.assertEqual(enunciados[:4], ["1)", "2)", "3)", "4)"])


class TestIndiceNoA(unittest.TestCase):
    def test_a_com_indice_entra_na_conta(self):
        """06/12 (ITA 2024): "a₁ = b₁ = 4" desenhava "_{1}" cru, porque o "a" era lido como artigo."""
        from adaptador import tipografia, leitor_pdf
        a, f = leitor_pdf.ABRE, leitor_pdf.FECHA
        html = tipografia.realcar(f"a{a}_{{1}}{f} = b{a}_{{1}}{f} = 4 e a casa")
        self.assertIn('aria-label="a índice 1 igual a b índice 1 igual a 4"', html)
        self.assertNotIn("_{", html)
