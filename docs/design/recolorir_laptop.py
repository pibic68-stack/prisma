"""Recolore o laptop da animação "computador" (azul -> grafite e cinza) e desenha teclas visíveis.
A caneca continua azul. Roda sobre o arquivo ORIGINAL (azul), que está no main:

    git show main:web/assets/anim/computador.js > /tmp/computador-azul.js
    python docs/design/recolorir_laptop.py /tmp/computador-azul.js web/assets/anim/computador.js /tmp

O index.html passou a pedir data-res="192" para o computador (com 128 as teclas viravam borrão)."""
import base64, io, json, sys
from PIL import Image, ImageDraw

orig, saida, previa = sys.argv[1:4]
s = open(orig, encoding="utf8").read()
pref = s[: s.index("= {") + 2]
j = json.loads(s[s.index("= {") + 2 :].rstrip().rstrip(";"))

GRAFITE = (58, 63, 92)      # #3A3F5C  tampa e sombra
TINTA = (30, 34, 53)        # #1E2235  vão do teclado
CINZA = (138, 143, 168)     # #8A8FA8  base (alumínio) e teclas
CLARO = (217, 212, 199)     # #D9D4C7  brilho
TROCA = {
    (31, 79, 134): GRAFITE,
    (31, 111, 178): CINZA,
    (62, 155, 234): CLARO,
    (87, 179, 249): CLARO,
}


def recolorir(im):
    px = im.load()
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            r, g, b, a = px[x, y]
            if (r, g, b) in TROCA:
                px[x, y] = TROCA[(r, g, b)] + (a,)
    return im


def ponto(o, A, D, s, t):
    return (o[0] + A[0] * s + D[0] * t, o[1] + A[1] * s + D[1] * t)


def teclado(im):
    d = ImageDraw.Draw(im)
    o, A, D = (64, 157), (42, -22), (48, 26)   # canto esquerdo, eixo das fileiras, eixo da profundidade
    quad = lambda s0, s1, t0, t1: [ponto(o, A, D, s0, t0), ponto(o, A, D, s1, t0), ponto(o, A, D, s1, t1), ponto(o, A, D, s0, t1)]
    d.polygon(quad(-0.04, 1.04, -0.04, 1.04), fill=TINTA + (255,))
    COL, LIN, GAP = 4, 4, 0.30
    for li in range(LIN):
        t0 = li / LIN + GAP / LIN / 2
        t1 = (li + 1) / LIN - GAP / LIN / 2
        if li == LIN - 1:   # fileira da frente: barra de espaço no meio
            partes = [(0, 1), (1, 3), (3, 4)]
        else:
            partes = [(c, c + 1) for c in range(COL)]
        for c0, c1 in partes:
            s0 = c0 / COL + GAP / COL / 2
            s1 = c1 / COL - GAP / COL / 2
            d.polygon(quad(s0, s1, t0, t1), fill=CINZA + (255,))
    return im


for a in j["assets"]:
    cab, dados = a["p"].split(",", 1)
    im = Image.open(io.BytesIO(base64.b64decode(dados))).convert("RGBA")
    if a["id"] in ("image_3", "image_4"):   # só o laptop; a caneca continua azul
        im = recolorir(im)
    if a["id"] == "image_4":
        im = teclado(im)
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True)
    a["p"] = cab + "," + base64.b64encode(buf.getvalue()).decode()
    z = max(1, 300 // max(im.size))
    im.resize((im.size[0] * z, im.size[1] * z), Image.NEAREST).save(f"{previa}/novo_{a['id']}.png")

open(saida, "w", encoding="utf8").write(pref + json.dumps(j, separators=(",", ":"), ensure_ascii=False) + ";\n")
