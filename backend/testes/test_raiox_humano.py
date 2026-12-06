"""06/12: as dicas do raio-x funcionam para uma pessoa que as segue ao pé da letra?"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from adaptador import raiox  # noqa: E402
from humano_raiox import corrigir  # noqa: E402

FACHADAS = Path(__file__).resolve().parents[2] / "web" / "teste-plataforma" / "fachadas"
SEGUIVEIS = {"Imagens com texto alternativo", "Links que dizem para onde vão", "Zoom liberado",
             "Som e vídeo sem tocar sozinhos", "Letra de tamanho legível", "Sem frases inteiras em maiúsculas",
             "Contraste entre texto e fundo", "Conteúdo em texto, não só em imagem", "Texto alinhado à esquerda, sem justificar",
             "Sem abreviações", 'Atalho "pular para o conteúdo"', "Idioma da página declarado", "Título da página",
             "Títulos em ordem (h1 e sem pular nível)", "Campos de formulário com rótulo", "Botões com nome",
             "Frases curtas (até 20 palavras)", "Vídeos com legenda", "Quadros embutidos (iframe) com título"}


class TestDicasQueUmaPessoaSegue(unittest.TestCase):
    def test_cada_dica_diz_onde_mexer(self):
        """Item reprovado que depende de lugar (estilo, imagem, link, mídia) traz o exemplo de onde está."""
        precisa_lugar = {"Imagens com texto alternativo", "Links que dizem para onde vão", "Zoom liberado",
                         "Som e vídeo sem tocar sozinhos", "Letra de tamanho legível", "Contraste entre texto e fundo",
                         "Conteúdo em texto, não só em imagem", "Campos de formulário com rótulo", "Botões com nome",
                         "Sem frases inteiras em maiúsculas"}
        for pg in json.loads((FACHADAS / "fachadas.json").read_text(encoding="utf-8"))["paginas"]:
            r = raiox.analisar_html((FACHADAS / pg["arquivo"]).read_text(encoding="utf-8"))
            for i in r["itens"]:
                if not i["ok"] and not i.get("nao_se_aplica") and i["titulo"] in precisa_lugar:
                    with self.subTest(pagina=pg["arquivo"], item=i["titulo"]):
                        self.assertTrue(i["exemplos"], "dica sem lugar: a pessoa não sabe onde mexer")
                        self.assertNotRegex(i["detalhe"], r"\d\.\d", "número com ponto: escreva com vírgula")

    def test_quem_segue_as_dicas_melhora_ate_o_selo(self):
        """Páginas ruins e armadilhas: uma rodada seguindo as dicas leva ao selo (nota 80 ou mais)."""
        for nome in ("armadilha-maquiada.html", "lista-em-imagem.html", "editora-horizonte.html", "portal-colegio-antigo.html",
                     "ead-turbo.html", "armadilha-injusta.html", "blog-professora-lia.html"):
            with self.subTest(pagina=nome):
                html = (FACHADAS / nome).read_text(encoding="utf-8")
                antes = raiox.analisar_html(html)
                novo, sem_jeito = corrigir(html, antes)
                depois = raiox.analisar_html(novo)
                presos = [i["titulo"] for i in depois["itens"] if not i["ok"] and not i.get("nao_se_aplica")
                          and i["titulo"] in SEGUIVEIS]
                self.assertEqual(presos, [], f"seguiu a dica e o item continuou reprovado (sem jeito: {sem_jeito})")
                self.assertGreater(depois["nota"], antes["nota"])
                self.assertGreaterEqual(depois["nota"], 80, f"{antes['nota']} → {depois['nota']}")


if __name__ == "__main__":
    unittest.main()
