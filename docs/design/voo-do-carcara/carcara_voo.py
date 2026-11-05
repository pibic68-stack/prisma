"""Carcará da página inicial: separa o galho do pássaro (web/assets/img/carcara.png) e desenha os quadros do voo.

Saídas (em ./quadros/, ao lado deste arquivo; não vão para o Git):
  galho.png            o galho sozinho (o lugar das garras é remendado com a textura do próprio galho)
  carcara-pousado.png  o pássaro sem o galho (mesmo tamanho: um por cima do outro = a imagem original)
  carcara-voo.png      4 quadros lado a lado: asas em cima, no meio, embaixo, planando
Guardado em 05/11: o voo saiu do site por enquanto. Rode este arquivo para gerar os quadros em ./quadros/.
"""
from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parents[3]
ORIGEM = RAIZ / "web/assets/img/carcara.png"

# cores tiradas do próprio sprite
PRETO = (29, 21, 24)
ESCURO = (46, 29, 22)
MARROM = (64, 45, 34)
MEDIO = (106, 80, 61)
CLARO = (164, 131, 93)
CREME = (206, 198, 182)
CREME2 = (187, 163, 128)
ROSTO = (196, 98, 52)
BICO = (176, 182, 176)


def topo_galho(x):
    pts = [(0, 61), (10, 63), (25, 67), (40, 72), (55, 76), (70, 82), (78, 85)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return 85


def e_galho(x, y):
    return y >= topo_galho(x) or (x < 22 and y >= 46) or (x >= 55 and y >= 71)


GARRAS = (29, 58, 45, 81)  # caixa das pernas e garras, que ficam com o pássaro


def separar(saida):
    im = Image.open(ORIGEM).convert("RGBA")
    W, H = im.size
    p = im.load()
    galho = Image.new("RGBA", (W, H))
    passaro = Image.new("RGBA", (W, H))
    g, b = galho.load(), passaro.load()
    gx0, gy0, gx1, gy1 = GARRAS
    for y in range(H):
        for x in range(W):
            c = p[x, y]
            if c[3] == 0:
                continue
            nas_garras = gx0 <= x < gx1 and gy0 <= y < gy1
            if e_galho(x, y) and not nas_garras:
                g[x, y] = c
            elif nas_garras and e_galho(x, y) and c[:3] in ((205, 188, 154), (187, 163, 128), (29, 21, 24), (23, 17, 19), (31, 23, 25)):
                b[x, y] = c  # garra clara/preta por cima do galho
            elif not e_galho(x, y):
                b[x, y] = c
    # remenda o galho onde as garras estavam: copia a textura 16 px à direita, seguindo a inclinação
    for y in range(gy0, gy1):
        for x in range(gx0, gx1):
            if e_galho(x, y) and p[x, y][3]:
                fonte = p[min(W - 1, x + 16), min(H - 1, y + 5)]
                g[x, y] = fonte if fonte[3] else p[x, y]
    galho.save(saida / "galho.png", optimize=True)
    passaro.save(saida / "carcara-pousado.png", optimize=True)


# ---------- voo: desenhado em grade de 56 x 34 e ampliado 1,4x na hora de rasterizar ----------
S = 1.4
QW, QH = round(60 * S), round(40 * S)


def esc(pts, dx=0, dy=0):
    return [((x + dx) * S, (y + dy) * S) for x, y in pts]


ASAS = {
    # asa de perto (contorno), ponta clara (a "janela" branca das primárias do carcará), asa de longe
    "cima": ([(21, 15), (25, 9), (28, 3), (31, 0), (34, 1), (37, 0), (40, 1), (43, 3), (41, 7), (37, 12), (35, 15)],
             [(28, 3), (31, 0), (34, 1), (37, 0), (40, 1), (43, 3), (41, 6), (30, 6)],
             [(29, 13), (33, 6), (38, 2), (44, 1), (46, 4), (40, 10), (36, 13)]),
    "meio": ([(21, 14), (28, 11), (37, 9), (46, 8), (52, 8), (53, 11), (47, 14), (38, 16), (30, 18)],
             [(45, 8), (52, 8), (53, 11), (47, 13)],
             [(30, 12), (38, 8), (47, 5), (52, 5), (50, 8), (40, 11)]),
    "baixo": ([(21, 16), (35, 16), (36, 20), (34, 26), (32, 32), (30, 35), (27, 34), (25, 35), (23, 31), (22, 23)],
              [(24, 28), (34, 28), (32, 32), (30, 35), (27, 34), (25, 35), (23, 31)],
              [(31, 15), (38, 14), (41, 18), (37, 20)]),
    "plano": ([(21, 14), (27, 10), (35, 7), (44, 5), (51, 3), (55, 4), (53, 8), (45, 11), (37, 14), (31, 17)],
              [(45, 5), (51, 3), (55, 4), (53, 8), (47, 9)],
              [(31, 12), (39, 7), (48, 3), (53, 2), (51, 5), (42, 9)]),
}


def manchas(q, cor, sobre):
    """Pinta pontinhos de outra cor por cima de uma cor (textura de pena), sem sair do desenho."""
    p = q.load()
    for y in range(q.size[1]):
        for x in range(q.size[0]):
            if p[x, y][:3] == sobre and (x * 3 + y * 5) % 7 == 0:
                p[x, y] = cor + (255,)


def quadro(nome):
    q = Image.new("RGBA", (QW, QH))
    d = ImageDraw.Draw(q)
    perto, ponta, longe = ASAS[nome]
    dy = 3  # espaço para a asa de cima
    E = lambda pts: esc(pts, 0, dy)
    d.polygon(E(longe), fill=PRETO + (255,))
    # cauda em leque: clara, barrada, com a faixa preta na ponta
    d.polygon(E([(37, 14), (49, 12), (55, 13), (56, 17), (55, 21), (49, 22), (37, 19)]), fill=CREME2 + (255,), outline=PRETO + (255,))
    for bx in (42, 45, 48):
        d.line(E([(bx, 13), (bx, 21)]), fill=CLARO + (255,), width=1)
    d.polygon(E([(52, 12.5), (55, 13), (56, 17), (55, 21), (52, 21.5)]), fill=PRETO + (255,))
    # corpo
    d.polygon(E([(15, 13), (21, 10), (30, 10), (39, 13), (40, 18), (33, 21), (22, 21), (16, 18)]), fill=MARROM + (255,), outline=PRETO + (255,))
    # pescoço e peito claros, barrados
    d.polygon(E([(12, 11), (19, 10), (23, 13), (24, 19), (18, 21), (13, 17)]), fill=CREME + (255,))
    for bx in (17, 20, 23):
        d.line(E([(bx, 16), (bx, 20)]), fill=CLARO + (255,), width=1)
    # cabeça: boné preto, rosto laranja, bico curto e curvo
    d.ellipse(E([(7, 6), (17, 15)]), fill=CREME + (255,), outline=PRETO + (255,))
    d.polygon(E([(7.5, 9), (10, 6), (15, 5.5), (17.5, 8), (17, 10), (10, 9.5)]), fill=PRETO + (255,))
    d.rectangle(E([(8.5, 10), (11, 12)]), fill=ROSTO + (255,))
    d.polygon(E([(8, 10.5), (5, 11), (3.5, 12.5), (4, 14), (5.5, 13), (8, 13)]), fill=BICO + (255,))
    d.polygon(E([(3.5, 12.5), (4, 14), (5, 13.2)]), fill=PRETO + (255,))
    # asa de perto
    d.polygon(E(perto), fill=ESCURO + (255,), outline=PRETO + (255,))
    d.polygon(E(ponta), fill=CREME + (255,), outline=PRETO + (255,))
    manchas(q, MARROM, ESCURO)
    manchas(q, CLARO, CREME)
    # pontas dos "dedos" escuras
    dedos = {"cima": [(31, 0), (34, 1), (37, 0), (40, 1)], "baixo": [(30, 35), (27, 34), (25, 35)],
             "meio": [(52, 8), (53, 11)], "plano": [(51, 3), (55, 4), (53, 8)]}[nome]
    d.line(E(dedos), fill=PRETO + (255,), width=2)
    return q


def gerar_carcara(saida):
    separar(saida)
    ordem = ["cima", "meio", "baixo", "plano"]
    folha = Image.new("RGBA", (QW * len(ordem), QH))
    for i, n in enumerate(ordem):
        folha.alpha_composite(quadro(n), (i * QW, 0))
    folha.save(saida / "carcara-voo.png", optimize=True)
    return QW, QH


if __name__ == "__main__":
    import sys
    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "quadros"
    destino.mkdir(parents=True, exist_ok=True)
    print(gerar_carcara(destino))
