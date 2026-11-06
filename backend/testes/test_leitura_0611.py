"""Testes das correções de 06/11 (prints do time com as provas do ITA, a revisão bibliográfica e o Aprestamento):
fontes do LaTeX sem tabela de letras, palavras quebradas, símbolos, títulos em maiúsculas, questões, itens a) a i),
fórmulas da IA em LaTeX, mensagens para o professor e o link público."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptador import ia, leitor_pdf, leitores, pipeline, renderizador, tipografia, tunel  # noqa: E402
from adaptador.modelo import Bloco  # noqa: E402


class TestFontesTeX(unittest.TestCase):
    def test_familia_pelo_nome_da_fonte(self):
        self.assertEqual(leitor_pdf.familia_tex("ABCDEF+CMMI10"), "oml")
        self.assertEqual(leitor_pdf.familia_tex("ComputerModernSans-MathItalic"), "oml")
        self.assertEqual(leitor_pdf.familia_tex("CMSY10"), "oms")
        self.assertEqual(leitor_pdf.familia_tex("CMEX10"), "omx")
        self.assertEqual(leitor_pdf.familia_tex("MSBM10"), "msbm")
        self.assertEqual(leitor_pdf.familia_tex("Arial"), "")

    def test_so_traduz_quando_a_fonte_foi_lida_errado(self):
        self.assertTrue(leitor_pdf.fonte_tex_sem_unicode("oml", {"x", ";"}))     # ";" numa fonte de letras: errado
        self.assertFalse(leitor_pdf.fonte_tex_sem_unicode("oml", {"x", "y", "α"}))
        self.assertTrue(leitor_pdf.fonte_tex_sem_unicode("oms", {"a"}))          # letra numa fonte de símbolos

    def test_letras_gregas_e_conjuntos(self):
        self.assertEqual(leitor_pdf.traduzir_tex("R", "msbm"), "ℝ")
        self.assertEqual(leitor_pdf.traduzir_tex(" ", "omx"), "(")
        self.assertEqual(leitor_pdf.traduzir_tex("¸", "oml"), "α")              # o α lido pela tabela T1 vinha "¸"
        self.assertEqual(leitor_pdf.traduzir_tex(";", "oml"), ",")


class TestTextoLimpo(unittest.TestCase):
    def test_palavra_quebrada_no_fim_da_linha(self):
        self.assertEqual(leitores.juntar_palavra_quebrada("conden- sação da água"), "condensação da água")
        self.assertIn("guarda-chuva", leitores.juntar_palavra_quebrada("guarda-chuva"))

    def test_simbolos(self):
        self.assertEqual(leitores.arrumar_simbolos("ângulo de 30⟦^{◦}⟧"), "ângulo de 30°")
        self.assertIn("…", leitores.arrumar_simbolos("a, b, . . . , z"))
        self.assertEqual(leitores.arrumar_simbolos("vale 3, 14 × 2"), "vale 3,14 × 2")

    def test_titulo_sem_maiusculas(self):
        self.assertEqual(leitores.sem_caixa_alta("MATEMÁTICA"), "Matemática")
        self.assertEqual(leitores.sem_caixa_alta("APRESTAMENTO CAMPO BÁSICO - 2026"), "Aprestamento campo básico - 2026")
        self.assertEqual(leitores.sem_caixa_alta("INSTITUTO TECNOLÓGICO DE AERONÁUTICA"),
                         "Instituto Tecnológico de Aeronáutica")
        self.assertEqual(leitores.sem_caixa_alta("Física"), "Física")           # já está certo: não mexe


class TestQuestoes(unittest.TestCase):
    def test_numero_de_questao(self):
        self.assertEqual(tipografia.numero_de_questao("Questão 3. Considere uma barra homogênea")[0], "3")
        self.assertEqual(tipografia.numero_de_questao("01) Calcule o valor de x na figura")[0], "01")
        self.assertIsNone(tipografia.numero_de_questao("1789 foi o ano da Inconfidência Mineira"))

    def test_itens_de_a_ate_i_ficam_iguais(self):
        blocos = [Bloco("paragrafo", texto=f"{c}) item {c} da questão") for c in "abcdefghi"]
        juntos = renderizador._juntar_sequencias(blocos)
        self.assertEqual(len(juntos), 1)
        self.assertEqual(juntos[0].tipo, "lista")
        alternativas = [Bloco("paragrafo", texto=f"{c}) {c}") for c in "abcde"]
        self.assertEqual(len(renderizador._juntar_sequencias(alternativas)), 5)   # múltipla escolha: cartões


class TestFormulas(unittest.TestCase):
    def test_latex_da_ia_vira_marcacao(self):
        m = ia.latex_para_marcacao(r"Calcule $\frac{\alpha + \beta}{2}$ e $x^2$, em $\mathbb{R}$.")
        self.assertIn("⟦\\frac{α + β}{2}⟧", m)
        self.assertIn("x^{2}", m)
        self.assertIn("ℝ", m)

    def test_matriz(self):
        m = ia.latex_para_marcacao(r"$A = \begin{pmatrix} 1 & b \\ b & 1 \end{pmatrix}$")
        self.assertIn("\\mat{", m)
        self.assertIn("<mtable", leitor_pdf.para_html(m))
        self.assertIn("matriz com 2 linhas", leitor_pdf.para_fala(m))

    def test_espaco_reservado_de_slide(self):
        self.assertTrue(ia.ESPACO_RESERVADO.search("[INSERIR IMAGEM: minério cassiterita]"))
        self.assertFalse(ia.ESPACO_RESERVADO.search("Observe a imagem abaixo."))

    def test_formula_legivel_para_o_professor(self):
        self.assertEqual(leitor_pdf.para_leitura("x⟦^{4}⟧ + a⟦_{1}⟧"), "x⁴ + a₁")
        self.assertEqual(leitor_pdf.para_leitura("⟦\\frac{α + β}{2}⟧"), "(α + β)/2")
        self.assertEqual(leitor_pdf.para_leitura("⟦\\sqrt{2}⟧"), "√2")
        self.assertEqual(leitor_pdf.para_leitura("10⟦^{-19}⟧ C"), "10⁻¹⁹ C")
        self.assertEqual(leitor_pdf.para_leitura("sem fórmula"), "sem fórmula")


class TestMensagens(unittest.TestCase):
    def test_plural_e_formula(self):
        m = pipeline.mensagem_legivel
        self.assertEqual(m("P1.2: 1 imagem(ns) colorida(s)."), "P1.2: 1 imagem colorida.")
        self.assertEqual(m("P1.2: 4 imagem(ns) colorida(s)."), "P1.2: 4 imagens coloridas.")
        self.assertEqual(m("P6.2: 3 instrução(ões) viraram passos"), "P6.2: 3 instruções viraram passos")
        self.assertEqual(m("Exemplo: x⟦^{2}⟧"), "Exemplo: x²")

    def test_aviso_da_leitura_facil_nao_fala_de_falha(self):
        class Falso:
            nome, modelo = "falso", "falso"
            def gerar(self, *a, **k):
                return "isto não é json"
        longo = ("A precipitação ocorre quando as gotículas presentes nas nuvens se aglutinam, tornam-se pesadas, "
                 "e caem sob a forma de chuva, granizo ou neve, dependendo da temperatura da atmosfera.")
        _, _, avisos = ia.leitura_facil(Falso(), [longo], "lf2", 15)
        self.assertEqual(len(avisos), 1)
        self.assertNotIn("não conseguiu", avisos[0])
        self.assertNotIn("…\" (", avisos[0])                                       # sem motivo técnico no fim


class TestTunel(unittest.TestCase):
    def test_prisma_ocupada_nao_troca_o_link(self):
        t = mock.Mock()
        t.proc.poll.return_value = None
        with mock.patch.object(tunel, "responde", return_value=False):
            self.assertIn("ocupada", tunel.motivo_da_falha(t))

    def test_internet_fora_nao_troca_o_link(self):
        t = mock.Mock()
        t.proc.poll.return_value = None
        with mock.patch.object(tunel, "responde", return_value=True), \
                mock.patch.object(tunel, "internet_ok", return_value=False):
            self.assertIn("internet", tunel.motivo_da_falha(t))

    def test_tunel_caido_troca(self):
        t = mock.Mock()
        t.proc.poll.return_value = 1                                               # o cloudflared fechou
        self.assertIsNone(tunel.motivo_da_falha(t))


if __name__ == "__main__":
    unittest.main()
