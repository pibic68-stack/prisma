"""Sites de fachada (05/11): o raio-x dá a cada página a nota esperada em web/teste-plataforma/fachadas/fachadas.json.

As páginas de nota alta e baixa conferem que o raio-x separa o bom do ruim. As "armadilhas" registram onde ele erra
hoje (falso positivo e falso negativo). Se você melhorar o raio-x e uma armadilha mudar de nota, ótimo: atualize a
faixa no fachadas.json.

Para ver a tabela de notas: python testes/test_fachadas.py --tabela (dentro de backend/).
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptador import raiox  # noqa: E402

PASTA = Path(__file__).resolve().parents[2] / "web" / "teste-plataforma" / "fachadas"


def _lista() -> list[dict]:
    return json.loads((PASTA / "fachadas.json").read_text(encoding="utf-8"))["paginas"]


def _nota(arquivo: str) -> dict:
    return raiox.analisar_html((PASTA / arquivo).read_text(encoding="utf-8"), f"fachada: {arquivo}")


class TestFachadas(unittest.TestCase):
    def test_toda_pagina_esta_na_lista(self):
        no_disco = {p.name for p in PASTA.glob("*.html")} - {"index.html"}
        self.assertEqual(no_disco, {p["arquivo"] for p in _lista()})

    def test_nota_de_cada_pagina(self):
        for p in _lista():
            with self.subTest(p["arquivo"]):
                r = _nota(p["arquivo"])
                falhas = [i["titulo"] for i in r["itens"] if not i["ok"] and not i["nao_se_aplica"]]
                self.assertTrue(p["raiox_min"] <= r["nota"] <= p["raiox_max"],
                                f'{p["arquivo"]}: nota {r["nota"]}, esperada {p["raiox_min"]} a {p["raiox_max"]}. Falhas: {falhas}')

    def test_alta_ganha_selo_e_baixa_nao(self):
        for p in _lista():
            with self.subTest(p["arquivo"]):
                if p["grupo"] == "alta":
                    self.assertTrue(_nota(p["arquivo"])["selo"])
                elif p["grupo"] == "baixa":
                    self.assertFalse(_nota(p["arquivo"])["selo"])

    def test_paginas_sao_ficticias(self):
        for p in PASTA.glob("*.html"):
            with self.subTest(p.name):
                self.assertIn("fictíci", p.read_text(encoding="utf-8"))


if __name__ == "__main__":
    if "--tabela" in sys.argv:
        sys.stdout.reconfigure(encoding="utf-8")
        print(f'{"página":<28} {"grupo":<10} {"justa":<6} {"raio-x":>6}  esperado')
        for p in _lista():
            r = _nota(p["arquivo"])
            print(f'{p["arquivo"]:<28} {p["grupo"]:<10} {p["justa"]:<6} {r["nota"]:>6}  {p["raiox_min"]} a {p["raiox_max"]}')
    else:
        unittest.main()
