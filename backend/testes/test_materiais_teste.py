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
        if "como ajudar em casa" in sistema:
            return json.dumps({"guia": "Hoje a turma estudou este assunto. Conversem em casa sobre ele."})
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
            paginas = list(leitor_pdf._ler_pymupdf(arq))          # uma leitura só (o PDF grande leva segundos)
            # letras de tabela (04/11) saem das letras soltas e vão para a tabela: contam também
            a = sum(sum(1 for c in p.cars if c.c.strip())
                    + sum(len(re.sub(r"\s|⟦[_^]\{|\}⟧", "", c)) for f in p.imagens if f.ext == "tabela"
                          for lin in __import__("json").loads(f.dados.decode()) for c in lin)
                    for p in paginas)
            # letras que ficam DENTRO de uma figura (nomes das notas embaixo da pauta, rótulos de gráfico) estão na
            # imagem, não perdidas: não contam (07/12)
            figs = [[(f.x0, f.y0, f.x1, f.y1) for f in p.imagens] for p in paginas]
            b = sum(1 for k, p in enumerate(leitor_pdf._ler_pdfminer(arq)) for c in p.cars if c.c.strip()
                    and not any(x0 <= c.cx <= x1 and y0 <= c.meio <= y1 for x0, y0, x1, y1 in (figs[k] if k < len(figs) else [])))
            if b and a < 0.88 * b:              # rótulos de gráfico podem ir para a imagem; enunciado, nunca
                perdas.append(f"{arq.name}: {a} letras no PyMuPDF, {b} no pdfminer")
        self.assertEqual(perdas, [], "\n".join(perdas))

    def test_figura_nao_pega_a_pagina_inteira(self):
        from adaptador import leitor_pdf
        grandes = []
        for arq in sorted(MATERIAIS.rglob("*.pdf")):
            for n, p in enumerate(leitor_pdf._ler_pymupdf(arq), 1):
                tem_texto = sum(1 for c in p.cars if c.c.strip()) > 100
                letras = [c for c in p.cars if c.c.strip()]
                for f in p.imagens:
                    if tem_texto and f.ext != "pauta" and (f.x1 - f.x0) * (f.y1 - f.y0) > 0.45 * p.largura * p.altura:
                        # o defeito é o recorte ENGOLIR o texto da página; ilustração grande ao lado do texto
                        # (capa de slide com o desenho em meia página) não é defeito (07/12)
                        dentro = sum(1 for c in letras if f.x0 <= c.x0 <= f.x1 and f.y0 <= c.base <= f.y1)
                        if dentro > 0.3 * len(letras):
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
        # 04/11: a tabela é tabela de verdade, célula por célula, com o índice da fórmula
        self.assertIn("Lei\tIdeia central\tFórmula", t)
        self.assertIn("2ª\tForça causa aceleração\tF⟦_{R}⟧ = m·a", t)

    def test_circuito_vira_imagem_e_tabela_continua_texto(self):
        from adaptador import leitor_pdf
        fis = leitor_pdf._ler_pymupdf(next(MATERIAIS.rglob("fisica_3em_lista.pdf")))
        self.assertTrue([f for f in fis[0].imagens if f.ext != "pauta"], "o circuito da questão 03 sumiu")
        newton = leitor_pdf._ler_pymupdf(next(MATERIAIS.rglob("teoria_fisica_leis_de_newton.pdf")))
        self.assertEqual([f for f in newton[1].imagens if f.ext not in ("pauta", "tabela")], [], "a tabela das leis virou imagem")
        self.assertEqual(len([f for f in newton[1].imagens if f.ext == "tabela"]), 1)
        sol = leitor_pdf._ler_pymupdf(next(MATERIAIS.rglob("quimica_2em_lista.pdf")))
        self.assertTrue([f for f in sol[0].imagens if f.ext != "pauta"], "o gráfico de solubilidade sumiu")

    def test_colunas_nao_grudam_e_verdadeiro_ou_falso_separado(self):
        t = self._texto("fisica_3em_lista.pdf")
        self.assertNotIn("220,00 05", t)
        self.assertNotIn("sul. (", t)

    def test_numero_em_selo_inclinado_aparece(self):
        t = self._texto("historia_6ano_lista.pdf")
        self.assertRegex(t, r"01\)? Para estudar o passado")       # 07/12: a PRISMA escreve "01)"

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


@unittest.skipIf(__import__("importlib").util.find_spec("pymupdf") is None, "PyMuPDF não instalado aqui")
class TestLeituraDe0411(unittest.TestCase):
    """04/11, conferido olhando a versão gerada de cada um destes PDFs."""

    def _doc(self, nome):
        from adaptador import leitores
        with tempfile.TemporaryDirectory() as d:
            return leitores.ler(next(MATERIAIS.rglob(nome)), Path(d))

    def test_faixa_do_cabecalho_vira_rotulo_e_titulo_certo(self):
        d = self._doc("teoria_fisica_leis_de_newton.pdf")
        self.assertEqual((d.titulo, d.rotulo), ("As três Leis de Newton", "Física 1ª série – EM"))
        self.assertEqual(d.cores, [])                     # a cor da faixa não vira legenda
        d = self._doc("teoria_geografia_biomas.pdf")
        self.assertEqual(d.titulo, "Os biomas brasileiros")
        d = self._doc("historia_8ano_lista.pdf")
        self.assertEqual((d.titulo, d.rotulo), ("Revoluções e Independências", "História — 8º ano – EF"))

    def test_ligadura_dentro_da_letra_e_subtitulo(self):
        d = self._doc("teoria_fisica_leis_de_newton.pdf")
        texto = "\n".join(b.texto for b in d.blocos)
        self.assertIn("Filosofia Natural", texto)          # não "Filosofai"
        self.assertIn(("titulo", "Peso"), [(b.tipo, b.texto) for b in d.blocos])
        self.assertIn("P⟦_{x}⟧ = m·g·sen θ", texto)        # índice da legenda pequena no lugar certo
        self.assertIn(("titulo", "Plano inclinado sem atrito"), [(b.tipo, b.texto) for b in d.blocos])

    def test_numero_colorido_da_questao_nao_ganha_simbolo(self):
        d = self._doc("historia_8ano_lista.pdf")
        self.assertTrue(any(b.texto.startswith("01) O Iluminismo") for b in d.blocos))

    def test_latex_com_acento_solto(self):
        # PDF de LaTeX sem fontenc T1: "Fra¸c˜oes" e "s˜ao" (o til virava seta de vetor)
        d = self._doc("matematica_7ano_fracoes.pdf")
        texto = d.titulo + "\n" + "\n".join(b.texto + " ".join(b.itens) for b in d.blocos)
        self.assertEqual(d.titulo, "Frações e equações")
        self.assertEqual(d.rotulo, "Matemática · 7º ano · EF")
        self.assertIn("Duas frações são equivalentes", texto)
        self.assertNotIn("vec", texto)
        self.assertNotRegex(texto, "[¸˜´]")

    def test_atencao_e_equacao_em_blocos_proprios(self):
        d = self._doc("matematica_7ano_fracoes.pdf")
        paragrafos = [b.texto for b in d.blocos if b.tipo == "paragrafo"]
        self.assertTrue(any(p.startswith("Atenção:") for p in paragrafos))
        self.assertIn("⟦\\frac{1}{2}⟧ = ⟦\\frac{2}{4}⟧ = ⟦\\frac{4}{8}⟧", paragrafos)
        self.assertIn("tabela", [b.tipo for b in d.blocos])

    def test_slides_capa_e_tabela(self):
        d = self._doc("ciencias_6ano_slides.pptx")
        self.assertEqual((d.titulo, d.rotulo), ("Os estados físicos da água", "Ciências · 6º ano"))
        self.assertIn("Fusão\tsólido\tlíquido", next(b for b in d.blocos if b.tipo == "tabela").itens)

    def test_associe_e_linha_do_tempo_nao_viram_tabela(self):
        for nome in ("historia_8ano_lista.pdf", "historia_9ano_lista.pdf", "geografia_8ano_lista.pdf"):
            self.assertNotIn("tabela", [b.tipo for b in self._doc(nome).blocos], nome)


class TestTipografia(unittest.TestCase):
    """04/11: fórmulas com cara de LaTeX, questões em cartão e caixas. Na dúvida, não mexe."""

    def test_conta_vira_mathml_com_fracao(self):
        from adaptador import tipografia
        h = tipografia.realcar("Qual sua aceleração? a = F/m = 12/4 = 3 m/s².")
        self.assertIn("<mfrac><mi>F</mi><mi>m</mi></mfrac>", h)
        self.assertIn("<mtext>m/s²</mtext>", h)             # unidade em pé, sem virar fração
        self.assertIn('aria-label="a igual a F sobre m', h)

    def test_texto_sem_conta_fica_igual(self):
        from adaptador import tipografia, leitor_pdf
        for t in ["Em 1687, Isaac Newton publicou os Princípios.", "Marque V ou F e justifique.",
                  "2H₂ + O₂ → 2H₂O", "A 3ª Lei vale para todos.", "Ele foi e voltou."]:
            self.assertEqual(tipografia.realcar(t), leitor_pdf.para_html(t), t)

    def test_conectivo_separa_duas_contas(self):
        from adaptador import tipografia
        h = tipografia.realcar("Decompondo: P⟦_{x}⟧ = m·g·sen θ e P⟦_{y}⟧ = m·g·cos θ (normal).")
        self.assertEqual(h.count("<math"), 2)
        self.assertIn("</math> e <math", h)

    def test_questao_alternativa_e_caixa(self):
        from adaptador import tipografia
        self.assertEqual(tipografia.numero_de_questao("01) Nesta versão da fábula"), ("01", "Nesta versão da fábula"))
        self.assertIsNone(tipografia.numero_de_questao("1789 foi o ano da revolução"))
        self.assertIsNone(tipografia.numero_de_questao("2ª Lei — Princípio"))
        self.assertEqual(tipografia.alternativa("B) 0,12 N"), ("B", "0,12 N"))
        self.assertEqual(tipografia.caixa("Atenção: ação e reação")[:2], ("atencao", "Atenção"))
        self.assertIsNone(tipografia.caixa("O peso é a força: P = m · g."))

    def test_alternativas_na_mesma_linha(self):
        from adaptador import tipografia
        self.assertEqual([l for l, _ in tipografia.alternativas_na_linha("A) 6/10 B) 5/3 C) 3/10 D) 9/25")],
                         ["A", "B", "C", "D"])
        self.assertEqual(tipografia.alternativas_na_linha("A) só uma alternativa"), [])

    def test_versao_tem_cartao_de_questao_e_tabela(self):
        from adaptador import renderizador
        from adaptador.modelo import Bloco, Documento
        doc = Documento("Lista", [Bloco("paragrafo", "01) Quanto é 2 + 2?"), Bloco("paragrafo", "A) 3"),
                                  Bloco("paragrafo", "B) 4"), Bloco("paragrafo", "02) Explique a soma."),
                                  Bloco("tabela", itens=["Lei\tFórmula", "2ª\tF = m·a"], nivel=1)], rotulo="FÍSICA · 1ª SÉRIE")
        h = renderizador.para_html(doc)
        self.assertIn('<article class="questao"', h)
        self.assertIn('<ol class="alternativas curtas"', h)
        self.assertIn('<th scope="col">Lei</th>', h)
        self.assertIn('<p class="rotulo">Física · 1ª série</p>', h)   # sem tudo em maiúsculas (P2)
        self.assertEqual(h.count('<article class="questao"'), h.count("</article>"))



@unittest.skipIf(__import__("importlib").util.find_spec("pymupdf") is None, "PyMuPDF não instalado aqui")
class TestSlidesExportadosComoImagem(unittest.TestCase):
    """05/11 (seminário do Gabriel): cada slide é uma imagem de fundo com "[INSERIR IMAGEM: …]" escrito, e a foto
    do minério colada por cima. A versão mostrava só a descrição da figura, sem a foto."""

    def _pdf(self, pasta: Path) -> Path:
        import io
        import pymupdf
        from PIL import Image, ImageDraw
        fundo = Image.new("RGB", (1100, 620), "#FBF7EE")
        ImageDraw.Draw(fundo).text((60, 60), "Estanho: classificacao", fill="black")
        ImageDraw.Draw(fundo).text((760, 200), "[INSERIR IMAGEM: Minerio]", fill="gray")
        foto = Image.new("RGB", (400, 300), "#5A4632")
        ImageDraw.Draw(foto).ellipse((80, 60, 320, 240), fill="#9C8A70")
        b1, b2 = io.BytesIO(), io.BytesIO()
        fundo.save(b1, "PNG"); foto.save(b2, "PNG")
        pdf = pymupdf.open()
        pg = pdf.new_page(width=720, height=405)
        pg.insert_image(pymupdf.Rect(0, 0, 720, 405), stream=b1.getvalue())
        pg.insert_image(pymupdf.Rect(500, 100, 680, 230), stream=b2.getvalue())
        arq = pasta / "slides.pdf"
        pdf.save(arq)
        return arq

    def test_foto_do_slide_entra_na_versao_com_a_descricao(self):
        from adaptador import cache, leitores
        lidas = []

        class IA(IAdeMentira):
            def gerar(self, sistema, usuario, imagem=None):
                if "escaneadas" in sistema:
                    from PIL import Image
                    import io
                    lidas.append(Image.open(io.BytesIO(imagem[0])).getpixel((int(590 * 150 / 72), int(165 * 150 / 72))))
                    return json.dumps({"blocos": [{"tipo": "titulo", "texto": "Estanho: classificação"},
                                                  {"tipo": "figura", "texto": "Foto de um minério escuro.",
                                                   "caixa": [690, 240, 950, 570]}]})
                return super().gerar(sistema, usuario, imagem)
        with tempfile.TemporaryDirectory() as d, mock.patch.object(cache, "PASTA", Path(d) / "cache"):
            doc = leitores.ler(self._pdf(Path(d)), Path(d) / "trab", ia=IA())
            imagens = [b for b in doc.blocos if b.tipo == "imagem"]
            self.assertEqual(len(imagens), 1, doc.blocos)
            self.assertEqual((imagens[0].alt, imagens[0].origem_alt), ("Foto de um minério escuro.", "ia"))
            self.assertFalse(any(b.tipo == "quadro" for b in doc.blocos))
            self.assertTrue((Path(d) / "trab" / imagens[0].arquivo).exists())
        # a IA leu a página COMO O ALUNO VÊ: no lugar da foto, a cor da foto (e não o fundo creme)
        self.assertNotEqual(lidas[0][:3], (0xFB, 0xF7, 0xEE))


class TestProfessorMudaATextoDaIA(unittest.TestCase):
    """05/11: o professor não fica só aceitando. Pedido para a IA e trecho reescrito à mão."""

    def test_pedido_e_trecho_do_professor(self):
        from adaptador import cache, pipeline
        sistemas = []

        class IA(IAdeMentira):
            def gerar(self, sistema, usuario, imagem=None):
                sistemas.append(sistema)
                return super().gerar(sistema, usuario, imagem)
        with tempfile.TemporaryDirectory() as d, mock.patch.object(cache, "PASTA", Path(d) / "cache"):
            aula = Path(d) / "aula.txt"
            aula.write_text("# Ciclo\n\nO sol aquece a água do mar, que evapora e sobe para o céu formando nuvens.\n\n"
                            "Depois a água cai como chuva sobre a terra e volta para os rios e mares.\n", encoding="utf-8")
            perfil = {"necessidades": ["leitura_facil"], "pedido_ia": "use exemplos de cozinha"}
            r = pipeline.adaptar(aula, perfil, Path(d) / "saida", IA())
            self.assertTrue(any("PEDIDO DO PROFESSOR" in s and "cozinha" in s for s in sistemas))
            trechos = json.loads((Path(r["pasta"]) / "revisao.json").read_text(encoding="utf-8"))["trechos"]["lf2"]
            self.assertTrue(trechos and all({"original", "adaptado"} <= set(t) for t in trechos))
            perfil["trechos_professor"] = {"lf2": {trechos[0]["original"]: "A água esquenta. Ela vira vapor."}}
            r = pipeline.adaptar(aula, perfil, Path(d) / "saida", IA())
            html = (Path(r["pasta"]) / "lf2.html").read_text(encoding="utf-8")
            self.assertIn("A água esquenta.", html)
            novos = json.loads((Path(r["pasta"]) / "revisao.json").read_text(encoding="utf-8"))["trechos"]["lf2"]
            self.assertTrue(novos[0]["professor"])
