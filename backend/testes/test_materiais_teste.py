"""Rede de segurança: TODO material de materiais-teste/ passa pelo PRISMA inteiro, com TODAS as necessidades
ligadas e uma IA de mentira, e cada versão precisa sair. Se um dia uma mudança quebrar um PDF de teste,
este teste falha antes de o problema chegar a um professor.

Por que existe (02/11): as listas de física e química quebravam no braille (H₂O, m/s²) e o erro derrubava o
material inteiro. Nenhum teste rodava os materiais reais com todas as versões ligadas.
"""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptador import cache, contas, pipeline  # noqa: E402

MATERIAIS = Path(__file__).resolve().parents[2] / "materiais-teste"
EXTENSOES = {".pdf", ".txt", ".md", ".pptx"}


class IAdeMentira:
    """Responde no formato certo de cada tarefa, na hora, sem internet."""
    nome, modelo, assinatura = "teste", "teste", "teste:materiais"

    def para(self, tarefa):
        return self

    def gerar(self, sistema, usuario, imagem=None):
        if "conceitos-chave que um estudante" in sistema:
            return json.dumps({"conceitos": ["força", "energia", "água"]})
        if "diferencie" in sistema.lower():
            return json.dumps({"desafios": [{"titulo": "Investigue", "proposta": "Faça um teste simples."}]})
        if "escaneadas" in sistema:
            return json.dumps({"blocos": [{"tipo": "paragrafo", "texto": "1. Texto lido da página escaneada."}]})
        if imagem:
            return "Figura com os rótulos da questão."
        pedido = json.loads(usuario)
        manter = pedido.get("manter") or [[] for _ in pedido["textos"]]
        textos = []
        for k, t in enumerate(pedido["textos"]):
            primeira = (re.findall(r"[^.!?]+[.!?]?", t) or [t])[0].strip()
            textos.append({"i": k, "texto": " ".join([primeira] + list(manter[k]))})
        return json.dumps({"textos": textos, "glossario": [{"termo": "força", "significado": "empurrão ou puxão"}]})


class TestTodosOsMateriais(unittest.TestCase):
    def test_cada_material_gera_todas_as_versoes(self):
        arquivos = sorted(a for a in MATERIAIS.rglob("*") if a.suffix.lower() in EXTENSOES)
        self.assertGreater(len(arquivos), 30)
        perfil = {"necessidades": sorted(contas.NECESSIDADES), "preferencias": sorted(contas.PREFERENCIAS)}
        problemas = []
        with tempfile.TemporaryDirectory() as d, mock.patch.object(cache, "PASTA", Path(d) / "cache"):
            for arq in arquivos:
                with self.subTest(arquivo=arq.name):
                    try:
                        r = pipeline.adaptar(arq, perfil, Path(d) / "saida", IAdeMentira(), nome_pasta=arq.stem)
                    except Exception as erro:          # noqa: BLE001
                        problemas.append(f"{arq.name}: {type(erro).__name__}: {erro}")
                        continue
                    ruins = {k: v.get("motivo") for k, v in r["versoes"].items() if v["status"] != "gerada"}
                    if ruins:
                        problemas.append(f"{arq.name}: {ruins}")
                    for nome in ("universal", "combinada", "lf2", "ampliada", "audio", "braille"):
                        if nome not in r["versoes"]:
                            problemas.append(f"{arq.name}: faltou a versão {nome}")
        self.assertEqual(problemas, [], "\n".join(problemas))


class TestLeitorDePdfDeVerdade(unittest.TestCase):
    """02/11: com o PyMuPDF de verdade, as caixas tracejadas das questões viravam "figura" e o texto das questões
    virava imagem (história 6º ano: 94 letras em vez de 3.212). O pdfminer não tinha o problema e os testes
    passavam com ele. Agora cada lista precisa manter o texto também no PyMuPDF."""

    def setUp(self):
        try:
            import pymupdf  # noqa: F401
        except ImportError:
            self.skipTest("PyMuPDF não instalado aqui")

    def test_texto_das_questoes_continua_texto(self):
        from adaptador import leitor_pdf
        perdas = []
        for arq in sorted(MATERIAIS.rglob("*.pdf")):
            a = sum(1 for p in leitor_pdf._ler_pymupdf(arq) for c in p.cars if c.c.strip())
            b = sum(1 for p in leitor_pdf._ler_pdfminer(arq) for c in p.cars if c.c.strip())
            if b and a < 0.88 * b:              # rótulos de gráfico podem ir para a imagem; enunciado, nunca
                perdas.append(f"{arq.name}: {a} letras no PyMuPDF, {b} no pdfminer")
        self.assertEqual(perdas, [], "\n".join(perdas))

    def test_figura_nao_pega_a_pagina_inteira(self):
        from adaptador import leitor_pdf
        grandes = []
        for arq in sorted(MATERIAIS.rglob("*.pdf")):
            for n, p in enumerate(leitor_pdf._ler_pymupdf(arq), 1):
                tem_texto = sum(1 for c in p.cars if c.c.strip()) > 100
                for f in p.imagens:
                    if tem_texto and f.ext != "pauta" and (f.x1 - f.x0) * (f.y1 - f.y0) > 0.45 * p.largura * p.altura:
                        grandes.append(f"{arq.name} pág. {n}")
        self.assertEqual(grandes, [], "\n".join(grandes))


@unittest.skipIf(__import__("importlib").util.find_spec("pymupdf") is None, "PyMuPDF não instalado aqui")
class TestOrdemDeLeitura(unittest.TestCase):
    """02/11, conferido olhando a versão gerada: duas colunas, sublinhado, ligadura "fi", tabela e número de página."""

    def _texto(self, nome):
        from adaptador import leitores
        arq = next(MATERIAIS.rglob(nome))
        with tempfile.TemporaryDirectory() as d:
            doc = leitores.ler(arq, Path(d))
        return "\n".join(b.texto or " | ".join(b.itens or []) for b in doc.blocos)

    def test_duas_colunas_esquerda_inteira_antes_da_direita(self):
        t = self._texto("fisica_3em_lista.pdf")
        self.assertLess(t.index("R$ 220,00"), t.index("Sobre magnetismo"))        # a 04 (esquerda) antes da 05
        self.assertIn("Duas cargas puntiformes de 2 μC estão separadas por 30 cm no vácuo", t)

    def test_sublinhado_nao_e_fracao_e_ligadura_inteira(self):
        t = self._texto("fisica_3em_lista.pdf")
        self.assertNotIn("frac{não}", t)
        self.assertIn("pode não arrancar", t)
        self.assertIn("fica ligado", t)
        self.assertIn("geográfico", t)

    def test_numero_de_pagina_some(self):
        t = self._texto("fisica_3em_lista.pdf")
        self.assertNotIn("1 / 1", t)

    def test_tabela_nao_vira_fracao(self):
        t = self._texto("teoria_fisica_leis_de_newton.pdf")
        self.assertNotIn("frac{Fórmula}", t)
        self.assertIn("Lei Ideia central Fórmula", t)

    def test_circuito_vira_imagem_e_tabela_continua_texto(self):
        from adaptador import leitor_pdf
        fis = leitor_pdf._ler_pymupdf(next(MATERIAIS.rglob("fisica_3em_lista.pdf")))
        self.assertTrue([f for f in fis[0].imagens if f.ext != "pauta"], "o circuito da questão 03 sumiu")
        newton = leitor_pdf._ler_pymupdf(next(MATERIAIS.rglob("teoria_fisica_leis_de_newton.pdf")))
        self.assertEqual([f for f in newton[1].imagens if f.ext != "pauta"], [], "a tabela das leis virou imagem")
        sol = leitor_pdf._ler_pymupdf(next(MATERIAIS.rglob("quimica_2em_lista.pdf")))
        self.assertTrue([f for f in sol[0].imagens if f.ext != "pauta"], "o gráfico de solubilidade sumiu")

    def test_colunas_nao_grudam_e_verdadeiro_ou_falso_separado(self):
        t = self._texto("fisica_3em_lista.pdf")
        self.assertNotIn("220,00 05", t)
        self.assertNotIn("sul. (", t)

    def test_numero_em_selo_inclinado_aparece(self):
        t = self._texto("historia_6ano_lista.pdf")
        self.assertIn("01 Para estudar o passado", t)

    def test_caixas_de_questao_em_duas_colunas_nao_viram_tabela(self):
        t = self._texto("geografia_2em_lista.pdf")
        self.assertLess(t.index("A população urbana superou"), t.index("Cite dois fatores"))

    def test_associe_nao_mistura_com_a_questao_seguinte(self):
        t = self._texto("portugues_7ano_lista.pdf")
        self.assertLess(t.index("Uma segunda-feira chuvosa"), t.index("O narrador do texto é"))
        t = self._texto("historia_1em_lista.pdf")
        self.assertLess(t.index("Governo de reis"), t.index("Senado forte"))
        self.assertLess(t.index("Senado forte"), t.index("Cite dois fatores"))

    def test_associe_le_a_lista_da_esquerda_e_depois_a_da_direita(self):
        t = self._texto("portugues_9ano_lista.pdf")
        self.assertLess(t.index("(4) Conclusão"), t.index("Economizou água"))


class TestPauta(unittest.TestCase):
    def test_linhas_de_resposta_em_imagem_viram_resposta(self):
        import io
        from PIL import Image, ImageDraw
        from adaptador import leitor_pdf
        im = Image.new("RGBA", (600, 90), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for y in (20, 50, 80):
            d.line((0, y, 599, y), fill=(160, 180, 220, 255), width=2)
        buf = io.BytesIO()
        im.save(buf, "PNG")
        self.assertEqual(leitor_pdf._linhas_de_pauta(buf.getvalue()), 3)
        # um gráfico (traço que sobe) não é pauta
        g = Image.new("RGB", (600, 200), "white")
        ImageDraw.Draw(g).line((0, 199, 599, 0), fill="black", width=3)
        buf = io.BytesIO()
        g.save(buf, "PNG")
        self.assertEqual(leitor_pdf._linhas_de_pauta(buf.getvalue()), 0)


if __name__ == "__main__":
    unittest.main()
