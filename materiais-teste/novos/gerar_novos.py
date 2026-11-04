"""Gera os materiais de teste da rodada de 04/11 (todos escritos pelo time, sem direito autoral de terceiros).

    python gerar_novos.py        (precisa de pdflatex e python-pptx)

- matematica_7ano_fracoes.pdf: LaTeX de verdade (frações empilhadas, equações, tabela com linhas, figura TikZ
  colorida, questões com itens), para testar fórmulas, tabela, cor e cartões de questão.
- ciencias_6ano_slides.pptx: slides com título, tópicos, tabela e texto colorido.
"""
import shutil
import subprocess
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent

TEX = r"""\documentclass[12pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage{amsmath}\usepackage{xcolor}\usepackage{tikz}\usepackage[margin=2cm]{geometry}
\setlength{\parindent}{0pt}\setlength{\parskip}{6pt}
\begin{document}
{\large Matemática · 7º ano · EF}\par
{\LARGE\bfseries Frações e equações}\par\medskip
\section*{Frações equivalentes}
Duas frações são equivalentes quando representam a mesma parte do inteiro. Multiplicamos o numerador e o
denominador pelo mesmo número:
\[ \frac{1}{2} = \frac{2}{4} = \frac{4}{8} \]
Exemplo: uma pizza dividida em 8 fatias. Comer 4 fatias é o mesmo que comer metade, pois $\frac{4}{8} = \frac{1}{2}$.

Atenção: para somar frações com denominadores diferentes, primeiro deixe os denominadores iguais.
\[ \frac{1}{2} + \frac{1}{4} = \frac{2}{4} + \frac{1}{4} = \frac{3}{4} \]

\begin{center}
\begin{tikzpicture}
\fill[red!70] (0,0) -- (90:1.6) arc (90:270:1.6) -- cycle;
\fill[blue!60] (0,0) -- (270:1.6) arc (270:360:1.6) -- cycle;
\fill[gray!25] (0,0) -- (0:1.6) arc (0:90:1.6) -- cycle;
\draw[thick] (0,0) circle (1.6);
\node at (4,0.6) {\textcolor{red!70!black}{metade}};
\node at (4,-0.2) {\textcolor{blue!60!black}{um quarto}};
\end{tikzpicture}
\end{center}

\section*{Equações do 1º grau}
Uma equação é uma igualdade com um valor desconhecido. Para resolver $2x + 6 = 14$, tiramos 6 dos dois lados e
dividimos por 2: $x = 4$.

\begin{center}
\begin{tabular}{|l|l|l|}\hline
\textbf{Equação} & \textbf{Primeiro passo} & \textbf{Resposta} \\ \hline
$x + 5 = 9$ & tirar 5 dos dois lados & $x = 4$ \\ \hline
$3x = 12$ & dividir os dois lados por 3 & $x = 4$ \\ \hline
$2x - 1 = 7$ & somar 1 aos dois lados & $x = 4$ \\ \hline
\end{tabular}
\end{center}

\section*{Exercícios}
01) Qual fração é equivalente a $\frac{3}{5}$?

A) $\frac{6}{10}$\quad B) $\frac{5}{3}$\quad C) $\frac{3}{10}$\quad D) $\frac{9}{25}$

02) Resolva as equações:

a) $x + 7 = 15$

b) $4x = 20$

c) $\frac{x}{3} = 5$

03) Marque V ou F:

(\quad) $\frac{2}{3} = \frac{4}{6}$

(\quad) $\frac{1}{2} + \frac{1}{2} = \frac{2}{4}$

04) Explique, com suas palavras, por que $\frac{1}{2}$ e $\frac{50}{100}$ representam a mesma quantidade.

\vspace{1cm}\rule{\linewidth}{0.4pt}\\[0.8cm]\rule{\linewidth}{0.4pt}
\end{document}
"""


def pdf() -> None:
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "m.tex").write_text(TEX, encoding="utf-8")
        for _ in range(2):
            subprocess.run(["pdflatex", "-interaction=nonstopmode", "m.tex"], cwd=d, check=True,
                           stdout=subprocess.DEVNULL)
        shutil.copy(Path(d) / "m.pdf", AQUI / "matematica_7ano_fracoes.pdf")


def slides() -> None:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt
    p = Presentation()
    s = p.slides.add_slide(p.slide_layouts[0])
    s.shapes.title.text = "Os estados físicos da água"
    s.placeholders[1].text = "Ciências · 6º ano"
    s = p.slides.add_slide(p.slide_layouts[1])
    s.shapes.title.text = "Três estados"
    corpo = s.placeholders[1].text_frame
    corpo.text = "Sólido: o gelo tem forma própria."
    for t in ("Líquido: a água toma a forma do copo.", "Gasoso: o vapor se espalha pelo ar."):
        corpo.add_paragraph().text = t
    s = p.slides.add_slide(p.slide_layouts[5])
    s.shapes.title.text = "Mudanças de estado"
    tabela = s.shapes.add_table(4, 3, Inches(0.6), Inches(1.8), Inches(8.8), Inches(2.4)).table
    for i, linha in enumerate([("Mudança", "De", "Para"), ("Fusão", "sólido", "líquido"),
                               ("Evaporação", "líquido", "gasoso"), ("Condensação", "gasoso", "líquido")]):
        for j, valor in enumerate(linha):
            tabela.cell(i, j).text = valor
    s = p.slides.add_slide(p.slide_layouts[1])
    s.shapes.title.text = "Atenção"
    tf = s.placeholders[1].text_frame
    tf.text = "Na figura do livro, as setas "
    r = tf.paragraphs[0].add_run()
    r.text = "vermelhas"
    r.font.color.rgb = RGBColor(0xD0, 0x20, 0x20)
    tf.paragraphs[0].add_run().text = " mostram o calor entrando."
    for par in tf.paragraphs:
        for run in par.runs:
            run.font.size = Pt(24)
    p.save(AQUI / "ciencias_6ano_slides.pptx")


if __name__ == "__main__":
    pdf()
    slides()
    print("ok")
