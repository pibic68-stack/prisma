"""Gera docs/pilotos/guia-do-professor.pdf a partir da página web/guia-professor.html (a fonte única do guia).

Uso:  python docs/pilotos/gerar_guia_pdf.py
Precisa do Playwright com o Chromium (pip install playwright; python -m playwright install chromium).
Não edite o PDF à mão: mude a página e rode este arquivo de novo. As imagens ficam em web/assets/guia/.
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[2]
PAGINA = RAIZ / "web" / "guia-professor.html"
SAIDA = Path(__file__).resolve().parent / "guia-do-professor.pdf"

with sync_playwright() as p:
    navegador = p.chromium.launch()
    pagina = navegador.new_page()
    pagina.goto(PAGINA.as_uri())
    pagina.wait_for_load_state("networkidle")
    pagina.pdf(path=str(SAIDA), format="A4", print_background=True,
               margin={"top": "14mm", "bottom": "14mm", "left": "14mm", "right": "14mm"})
    navegador.close()
print("PDF gerado:", SAIDA)
