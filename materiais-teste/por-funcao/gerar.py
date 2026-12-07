"""Gera os materiais de teste por função (06/12). Todos escritos pelo time, sem dados reais: podem ir para a IA grátis.

    python materiais-teste/por-funcao/gerar.py

Cada PDF testa uma função da PRISMA. O LEIA-ME.md desta pasta diz o que conferir em cada um.
"""
from __future__ import annotations

import io
from pathlib import Path

import fitz

AQUI = Path(__file__).resolve().parent
CSS = """body { font-family: sans-serif; font-size: 12pt; line-height: 1.45; color: #111; }
h1 { font-size: 18pt; } h2 { font-size: 14pt; margin-top: 10pt; } p { margin: 0 0 6pt 0; }
.alt { margin-left: 16pt; } .mini { font-size: 7pt; } .claro { color: #BBBBBB; } .caps { font-weight: bold; }"""


def pdf(nome: str, corpo: str, figuras: dict[str, bytes] | None = None, colunas: int = 1) -> None:
    arquivos = fitz.Archive()
    for n, dados in (figuras or {}).items():
        arquivos.add(dados, n)
    historia = fitz.Story(corpo, user_css=CSS, archive=arquivos)
    buf = io.BytesIO()
    escritor = fitz.DocumentWriter(buf)
    pagina = fitz.paper_rect("a4")
    if colunas == 2:
        areas = [fitz.Rect(40, 50, 290, 790), fitz.Rect(305, 50, 555, 790)]
    else:
        areas = [pagina + (50, 50, -50, -50)]
    mais = True
    while mais:
        disp = escritor.begin_page(pagina)
        for area in areas:
            if mais:
                mais, _ = historia.place(area)
                historia.draw(disp)
        escritor.end_page()
    escritor.close()
    (AQUI / nome).write_bytes(buf.getvalue())


def png_cores() -> bytes:
    """Gráfico de pizza em que SÓ a cor diz o que é cada fatia (para o simulador de daltonismo e o raio-x)."""
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="400" height="260"><rect width="400" height="260" fill="#fff"/>'
           '<path d="M130,130 L130,20 A110,110 0 0,1 225,185 Z" fill="#D62728"/>'
           '<path d="M130,130 L225,185 A110,110 0 0,1 30,175 Z" fill="#2CA02C"/>'
           '<path d="M130,130 L30,175 A110,110 0 0,1 130,20 Z" fill="#FF7F0E"/>'
           '<rect x="270" y="60" width="20" height="20" fill="#D62728"/><rect x="270" y="110" width="20" height="20" fill="#2CA02C"/>'
           '<rect x="270" y="160" width="20" height="20" fill="#FF7F0E"/></svg>')
    return fitz.open("svg", svg.encode()).load_page(0).get_pixmap(dpi=110).tobytes("png")


def main() -> None:
    # 1. gabarito no fim + exemplo resolvido no meio (a "Resolução" do exemplo NÃO pode sumir)
    pdf("1-lista-com-gabarito.pdf", """<h1>Lista de frações (6º ano)</h1>
<h2>Exemplo resolvido</h2><p>Quanto é a metade de 10 balas?</p>
<p>Resolução: a metade de 10 é 5, porque 10 dividido por 2 dá 5.</p>
<h2>Exercícios</h2>
<p>1) Quanto é a metade de 8 laranjas da cesta?</p><p class="alt">a) 2</p><p class="alt">b) 4</p><p class="alt">c) 6</p>
<p>2) Explique com suas palavras o que é uma fração de uma pizza.</p>
<p>3) Quanto é um terço de 9 balas do pacote?</p><p class="alt">a) 3</p><p class="alt">b) 6</p><p class="alt">c) 9</p>
<p>4) Uma pizza tem 8 pedaços. João comeu 2 pedaços. Que fração da pizza ele comeu?</p>
<p class="alt">a) 2/8</p><p class="alt">b) 6/8</p><p class="alt">c) 8/2</p>
<h2>Gabarito</h2><p>1) b 2) Uma parte de um inteiro dividido em partes iguais 3) a 4) a</p>""")

    # 2. "Resposta:" logo depois de cada questão + "Justifique suas respostas" (que NÃO é gabarito)
    pdf("2-lista-resposta-inline.pdf", """<h1>Ciclo da água: revisão (5º ano)</h1>
<p>Leia com atenção. Justifique suas respostas com uma frase.</p>
<p>1) O que acontece com a água do rio quando o sol esquenta?</p><p>Resposta: ela evapora e vira vapor.</p>
<p>2) Onde o vapor de água forma as nuvens?</p><p class="alt">a) no alto do céu, onde é mais frio</p>
<p class="alt">b) dentro da terra</p><p>Resposta: a</p>
<p>3) Dê um exemplo de chuva no seu dia a dia e diga de onde veio a água.</p>""")

    # 3. só questões, sem gabarito: a IA propõe o gabarito no kit de estudo e o professor confere
    pdf("3-lista-sem-gabarito.pdf", """<h1>Seres vivos e ambiente (7º ano)</h1>
<h2>Para começar</h2><p>Todo ser vivo precisa de água, alimento e abrigo. Uma cadeia alimentar mostra quem come quem.
A planta faz o próprio alimento com a luz do sol. O coelho come a planta. A raposa come o coelho.</p>
<h2>Exercícios</h2>
<p>1) Na cadeia alimentar do texto, quem faz o próprio alimento?</p>
<p class="alt">a) o coelho</p><p class="alt">b) a planta</p><p class="alt">c) a raposa</p>
<p>2) O que aconteceria com as raposas se os coelhos sumissem? Explique.</p>
<p>3) Qual destes é um abrigo?</p><p class="alt">a) a toca</p><p class="alt">b) a luz</p><p class="alt">c) a chuva</p>""")

    # 4. barreiras de propósito: letra miúda, texto claro, maiúsculas, duas colunas e figura só de cor
    pdf("4-material-com-barreiras.pdf", """<h1>AS FRAÇÕES NO DIA A DIA</h1>
<p class="caps">ATENÇÃO: LEIA TUDO ANTES DE COMEÇAR A ATIVIDADE PORQUE ISSO É MUITO IMPORTANTE PARA VOCÊ.</p>
<p>Fração é uma parte de um inteiro. Quando dividimos uma pizza em partes iguais, cada pedaço é uma fração da pizza
inteira, e podemos escrever isso com dois números separados por um traço que chamamos de traço de fração.</p>
<p class="mini">Observação: o numerador diz quantas partes pegamos e o denominador diz em quantas partes o inteiro foi dividido.</p>
<p class="claro">Este parágrafo está numa cor muito clara e quase não dá para ler no papel branco.</p>
<p><img src="pizza.png" width="300"/></p>
<p>Veja o gráfico: a parte vermelha é de quem gosta de pizza, a verde é de quem gosta de lasanha e a laranja é de quem
gosta de sopa.</p>
<p>1) Qual comida a turma mais escolheu? Use a cor do gráfico para responder.</p>
<p>2) Escreva uma fração que represente a parte verde.</p>""", {"pizza.png": png_cores()}, colunas=2)
    # 5. duas colunas gravadas na ordem errada: o arquivo guarda a coluna da DIREITA primeiro (acontece em PDF de
    #    editor de apostila). Quem usa leitor de tela ouve o fim antes do começo; a PRISMA lê pela posição na página.
    doc = fitz.open()
    pag = doc.new_page()
    pag.insert_text((60, 70), "O sistema solar", fontsize=18)
    direita = ("Parte 2. Os planetas gigantes ficam longe do Sol. Júpiter é o maior planeta. "
               "Saturno tem anéis feitos de gelo e pedra. Urano e Netuno são muito frios.")
    esquerda = ("Parte 1. O Sol é uma estrela. Oito planetas giram em volta dele. "
                "Mercúrio é o mais perto do Sol. A Terra é o terceiro planeta.")
    pag.insert_textbox(fitz.Rect(310, 100, 550, 400), direita, fontsize=12)   # gravada primeiro
    pag.insert_textbox(fitz.Rect(60, 100, 290, 400), esquerda, fontsize=12)
    doc.save(AQUI / "5-ordem-trocada.pdf")
    # 6. completar lacunas (07/12): o espaço é um TRAÇO DESENHADO, não texto. Antes da blindagem a lacuna sumia
    #    ("era o , considerado"); agora vira "______", campo na tela e "(lacuna)" no Ouvir.
    doc = fitz.open()
    pag = doc.new_page()
    pag.insert_text((60, 70), "Complete as frases: estados físicos da água (5º ano)", fontsize=16)
    frases = [("1) A água passa do estado líquido para o gasoso na ", " ."),
              ("2) O gelo é a água no estado ", " ."),
              ("3) Quando o vapor esfria e vira gotas, acontece a ", " ."),
              ("4) A água que cai das nuvens se chama ", " .")]
    y = 120
    for antes, depois in frases:
        pag.insert_text((60, y), antes, fontsize=12)
        x = 60 + fitz.get_text_length(antes, fontsize=12) + 4
        pag.draw_line((x, y + 2), (x + 90, y + 2), width=0.8)
        pag.insert_text((x + 94, y), depois.strip(), fontsize=12)
        y += 34
    pag.insert_text((60, y + 10), "Palavras: evaporação, sólido, condensação, chuva.", fontsize=12)
    doc.save(AQUI / "6-completar-lacunas.pdf")
    # 7. gabarito em ARQUIVO À PARTE (07/12): envie os dois juntos (o nome liga um ao outro) ou o gabarito depois.
    pdf("7-lista-gabarito-separado.pdf", """<h1>Lista de energia (9º ano)</h1>
<p>01) Uma lâmpada transforma energia elétrica principalmente em:</p>
<p class="alt">a) energia sonora</p><p class="alt">b) luz e calor</p><p class="alt">c) energia química</p>
<p>02) Um corpo de 2 kg sobe 3 m. Considere g = 10 m/s². Qual é o aumento da energia potencial?</p>
<p class="alt">a) 6 J</p><p class="alt">b) 30 J</p><p class="alt">c) 60 J</p>
<p>03) Verdadeiro ou falso: a energia pode ser criada do nada.</p>
<p>04) Explique, com suas palavras, o que é energia cinética.</p>""")
    pdf("7-lista-gabarito-separado-gabarito.pdf", """<h1>Gabarito: lista de energia (9º ano)</h1>
<p>01) b</p>
<p>02) c. Conta: Ep = m · g · h = 2 · 10 · 3 = 60 J.</p>
<p>03) F</p>
<p>04) Energia que o corpo tem por estar em movimento; depende da massa e da velocidade.</p>""")
    print("Materiais gerados em", AQUI)


if __name__ == "__main__":
    main()
