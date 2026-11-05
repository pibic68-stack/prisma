"""Gera as camadas animadas da cena da página inicial a partir de web/assets/img/escola.jpg.

    python docs/design/gerar_cena.py            (gera em web/assets/img/cena/ e web/css/cena-ciclo.css)
    python docs/design/gerar_cena.py --previa   (também salva máscaras de conferência em docs/design/previa/)

A imagem original não muda (outras páginas usam). Camadas, de trás para a frente:
  céu (faixa de 6 px repetida) · estrelas · sol · lua · nuvens · frente (tudo o que não é céu)
  · plantas que balançam · janelas acesas (só à noite).
Nada aqui é desenhado à mão depois: mudou a regra, rode de novo.
"""
import json
import math
import random
import sys
from collections import Counter, deque
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parents[2]
ORIGEM = RAIZ / "web/assets/img/escola.jpg"
SAIDA = RAIZ / "web/assets/img/cena"
CSS = RAIZ / "web/css/cena-ciclo.css"
PREVIA = RAIZ / "docs/design/previa"

im = Image.open(ORIGEM).convert("RGB")
W, H = im.size
px = im.load()


def e_ceu(c):
    r, g, b = c
    return b > 190 and b - r > 75 and g > 120


# ---------- 1. céu: as manchas azuis grandes acima do horizonte (janelas, lago e vãos de folha não contam) ----------
def componentes(dentro, x0=0, y0=0, x1=W, y1=H):
    """Separa em manchas os pixels onde dentro(x, y) é verdadeiro (vizinhos de lado, sem diagonal)."""
    visto = set()
    for y in range(y0, y1):
        for x in range(x0, x1):
            if (x, y) in visto or not dentro(x, y):
                continue
            mancha, fila = [], deque([(x, y)])
            visto.add((x, y))
            while fila:
                cx, cy = fila.popleft()
                mancha.append((cx, cy))
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if x0 <= nx < x1 and y0 <= ny < y1 and (nx, ny) not in visto and dentro(nx, ny):
                        visto.add((nx, ny))
                        fila.append((nx, ny))
            yield mancha


ESCOLA = (680, 380, 1160, 600)
ceu = [[False] * W for _ in range(H)]
def ceu_ou_horizonte(x, y):
    """Perto do horizonte o céu é pontilhado de azul bem claro: conta também."""
    r, g, b = px[x, y]
    return e_ceu((r, g, b)) or (y > 380 and b > 215 and b >= g >= r and b - r > 25)


for mancha in componentes(ceu_ou_horizonte):
    toca_topo = any(y == 0 for _, y in mancha)
    ys = [y for _, y in mancha]
    xs = [x for x, _ in mancha]
    na_escola = ESCOLA[0] <= min(xs) and max(xs) <= ESCOLA[2] and ESCOLA[1] <= min(ys) and max(ys) <= ESCOLA[3]
    if toca_topo or (len(mancha) >= 120 and sum(ys) / len(ys) < 545 and not na_escola):
        for x, y in mancha:
            ceu[y][x] = True

# a borda do JPEG em volta das folhas, da montanha e do halo é um azul claro "quase céu": se ficasse na frente,
# à noite e no pôr do sol apareceria um contorno azul de dia. Duas passadas: o que é azulado e encosta no céu vira céu.
def azulado(c):
    r, g, b = c
    return b > 150 and b > r + 15   # azul ou ciano claro (as folhas e o ipê têm pouco azul)


for _ in range(2):
    novos = [(x, y) for y in range(1, H - 1) for x in range(1, W - 1)
             if not ceu[y][x] and azulado(px[x, y])
             and (ceu[y - 1][x] or ceu[y + 1][x] or ceu[y][x - 1] or ceu[y][x + 1])]
    for x, y in novos:
        ceu[y][x] = True

# entre as folhas das palmeiras da direita há pedacinhos de céu presos (não encostam no céu grande)
for y in range(380, 545):
    for x in range(1140, W):
        c = px[x, y]
        claro = y < 500 and min(c) > 165 and c[2] > 150   # fiapo claro do céu entre as folhas
        if not ceu[y][x] and (e_ceu(c) or azulado(c) or claro):
            ceu[y][x] = True

# ---------- 2. sol e nuvens que vão andar ----------
SOL_C, SOL_R = (1068, 112), 80


def no_sol(x, y):  # dentro do círculo e antes do contorno do ipê (diagonal x + y = 1268)
    d2 = (x - SOL_C[0]) ** 2 + (y - SOL_C[1]) ** 2
    if d2 <= SOL_R ** 2 and (x + y < 1268 or y < 150):
        return True
    # anel do halo pontilhado (até 94 px): só os pixels claros ou azulados, nunca o amarelo forte do ipê
    r, g, b = px[x, y]
    return d2 <= 94 ** 2 and (x + y < 1290 or y < 150) and b > 140


NUVENS = {"nuvem-1": (62, 72, 298, 132), "nuvem-2": (843, 42, 1128, 103)}


def e_nuvem(c):
    r, g, b = c
    return r > 150 and b > 215 and b >= r - 10


def na_nuvem(x, y):
    for (x0, y0, x1, y1) in NUVENS.values():
        if x0 <= x < x1 and y0 <= y < y1:
            return True
    return False


# ---------- 3. plantas que balançam (caixa, pivô na base, regra da máscara) ----------
def folha_clara(c):  # palmeira contra a montanha: folha verde viva
    r, g, b = c
    return g > 110 and g > r + 35 and g > b + 25


def nao_e_grama_nem_caminho(c):
    r, g, b = c
    grama = (r - 112) ** 2 + (g - 184) ** 2 + (b - 108) ** 2 < 38 ** 2
    areia = r > 180 and g > 140 and b < 175 and r - b > 50 and abs(r - g) < 70
    return not grama and not areia


PLANTAS = [
    # nome, caixa (x0, y0, x1, y1), pivô (x, y), regra
    ("palmeira-1", (1158, 383, 1264, 482), (1210, 482), "ceu"),
    ("palmeira-2", (1299, 403, 1376, 492), (1336, 492), "ceu"),
    ("palmeira-3", (596, 396, 692, 472), (650, 472), "folha"),
    ("tulipas-1", (228, 712, 330, 768), (282, 768), "chao"),
    ("tulipas-2", (330, 700, 432, 768), (380, 768), "chao"),
    ("tulipas-3", (432, 720, 512, 768), (470, 768), "chao"),
    ("margaridas", (512, 700, 620, 768), (565, 768), "chao"),
]


def mascara_planta(regra, x, y):
    c = px[x, y]
    if regra == "ceu":
        return not ceu[y][x] and c[2] <= 150   # folha tem pouco azul; o resto é franja do céu
    if regra == "folha":
        return folha_clara(c)
    return nao_e_grama_nem_caminho(c)


# ---------- 4. frente: tudo que não é céu, sem nuvens que andam, sem sol ----------
frente = Image.new("RGBA", (W, H))
fp = frente.load()
buraco = set()  # pixels das plantas recortadas: a frente é "remendada" por baixo
plantas_info = []
for nome, (x0, y0, x1, y1), piv, regra in PLANTAS:
    spr = Image.new("RGBA", (x1 - x0, y1 - y0))
    sp = spr.load()
    for y in range(y0, y1):
        for x in range(x0, x1):
            if mascara_planta(regra, x, y):
                sp[x - x0, y - y0] = px[x, y] + (255,)
                buraco.add((x, y))
    plantas_info.append((nome, (x0, y0, x1, y1), piv, spr))

for y in range(H):
    for x in range(W):
        if ceu[y][x] or no_sol(x, y) or (na_nuvem(x, y) and (e_nuvem(px[x, y]) or e_ceu(px[x, y]))):
            continue
        fp[x, y] = px[x, y] + (255,)

# remendo: cada pixel recortado recebe o vizinho mais próximo de fora (inclusive "transparente", quando é céu)
pend = set(buraco)
for x, y in pend:
    fp[x, y] = (0, 0, 0, 0)
while pend:
    feitos = {}
    for x, y in pend:
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in pend:
                feitos[(x, y)] = fp[nx, ny]
                break
    if not feitos:
        break
    for (x, y), c in feitos.items():
        fp[x, y] = c
    pend -= set(feitos)

# copas contra o céu (palmeiras da direita): atrás delas só há céu; a caixa inteira fica transparente na frente
for nome, (x0, y0, x1, y1), piv, regra in PLANTAS:
    if regra == "ceu":
        for y in range(y0, y1):
            for x in range(x0, x1):
                fp[x, y] = (0, 0, 0, 0)

# ---------- 5. céu: para cada linha, o padrão de 6 px mais comum (mantém o pontilhado) ----------
P = 6
faixa = Image.new("RGB", (P, H))
fx = faixa.load()
ultimo = None
for y in range(H):
    cols = [Counter() for _ in range(P)]
    for x in range(W):
        if ceu[y][x] and not na_nuvem(x, y):
            cols[x % P][px[x, y]] += 1
    if all(cols):
        ultimo = [c.most_common(1)[0][0] for c in cols]
    for i in range(P):
        fx[i, y] = ultimo[i] if ultimo else (87, 179, 249)

# ---------- 6. nuvens soltas (3 tons, sem ruído do JPEG) ----------
TONS = [(255, 255, 255), (230, 242, 252), (200, 226, 248)]


def tom(c):
    return min(TONS, key=lambda t: sum((a - b) ** 2 for a, b in zip(c, t)))


nuvens_info = {}
for nome, (x0, y0, x1, y1) in NUVENS.items():
    spr = Image.new("RGBA", (x1 - x0, y1 - y0))
    sp = spr.load()
    for y in range(y0, y1):
        for x in range(x0, x1):
            c = px[x, y]
            if e_nuvem(c) and not (nome == "nuvem-2" and no_sol(x, y) and c[2] < 235):
                sp[x - x0, y - y0] = tom(c) + (255,)
    # o pontilhado do céu (e o halo do sol) também é claro: fica só a nuvem, que é uma mancha grande
    sp = spr.load()
    for mancha in componentes(lambda x, y: sp[x, y][3] > 0, 0, 0, spr.size[0], spr.size[1]):
        if len(mancha) < 60:
            for x, y in mancha:
                sp[x, y] = (0, 0, 0, 0)
    bb = spr.getbbox()
    spr = spr.crop(bb)
    nuvens_info[nome] = (spr, (x0 + bb[0], y0 + bb[1]))

# ---------- 7. sol: o quarto de baixo à esquerda está limpo; espelha para os outros três ----------
cx, cy = SOL_C
R = 79
sol = Image.new("RGBA", (2 * R, 2 * R))
so = sol.load()
for dy in range(R):
    for dx in range(R):
        x, y = cx - 1 - dx, cy + dy
        c = px[x, y]
        a = 0 if (e_ceu(c) or c[2] > c[1] or c[1] > c[0] + 8) else 255   # azulado/esverdeado (o céu de dia no halo) não entra; o sol é sempre r >= g
        if dx * dx + dy * dy > (R - 8) ** 2 and min(c) > 205:
            a = 0   # pontinhos brancos da borda do halo (eram o pontilhado com o céu de dia)
        if dx * dx + dy * dy > (R - 1) ** 2:
            a = 0
        for sx, sy in ((R - 1 - dx, R + dy), (R + dx, R + dy), (R - 1 - dx, R - 1 - dy), (R + dx, R - 1 - dy)):
            so[sx, sy] = c + (a,)

# ---------- 8. lua (desenhada aqui, no mesmo estilo) ----------
LR = 30
lua = Image.new("RGBA", (2 * LR + 12, 2 * LR + 12))
lu = lua.load()
O = LR + 6
random.seed(3301)
crateras = [(-10, -8, 7), (9, 6, 5), (-4, 12, 4), (12, -12, 3)]
for y in range(lua.size[1]):
    for x in range(lua.size[0]):
        dx, dy = x - O, y - O
        d = math.hypot(dx, dy)
        if d <= LR:
            c = (244, 240, 222)
            if dx + dy > LR * 0.55:
                c = (220, 214, 192)  # sombra embaixo à direita
            for kx, ky, kr in crateras:
                if math.hypot(dx - kx, dy - ky) <= kr:
                    c = (206, 200, 176)
            lu[x, y] = c + (255,)
        elif d <= LR + 5 and (x // 2 + y // 2) % 2 == 0:
            lu[x, y] = (244, 240, 222, 120)  # halo pontilhado, como o do sol

# ---------- 9. estrelas (paradas; só aparecem e somem devagar) ----------
estrelas = Image.new("RGBA", (W, 460))
es = estrelas.load()
random.seed(68)
for _ in range(90):
    x, y = random.randrange(4, W - 4), random.randrange(4, 450)
    c = random.choice([(255, 255, 255), (255, 244, 200), (220, 232, 255)])
    es[x, y] = c + (255,)
    if random.random() < 0.18:  # algumas em cruz
        for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            es[x + ax, y + ay] = c + (170,)

# ---------- 10. janelas acesas: o "céu" preso dentro da escola é vidro ----------
janelas = Image.new("RGBA", (W, H))
ja = janelas.load()
for y in range(395, 565):
    for x in range(690, 1150):
        if e_ceu(px[x, y]) and not ceu[y][x]:
            ja[x, y] = (255, 214, 120, 255) if (x + y) % 7 else (255, 236, 170, 255)
jbox = janelas.getbbox()
janelas = janelas.crop(jbox)


# ---------- salvar ----------
SAIDA.mkdir(parents=True, exist_ok=True)
ceu_img = Image.new("RGB", (W, H))
for x0 in range(0, W, P):
    ceu_img.paste(faixa, (x0, 0))
ceu_img.save(SAIDA / "ceu.png", optimize=True)
frente.save(SAIDA / "frente.webp", quality=90, alpha_quality=100, method=6)
sol.quantize(24, method=Image.Quantize.FASTOCTREE).convert("RGBA").save(SAIDA / "sol.png", optimize=True)
lua.save(SAIDA / "lua.png", optimize=True)
estrelas.save(SAIDA / "estrelas.png", optimize=True)
janelas.save(SAIDA / "janelas.png", optimize=True)
for nome, (spr, _) in nuvens_info.items():
    spr.save(SAIDA / f"{nome}.png", optimize=True)
for nome, _, _, spr in plantas_info:
    spr.save(SAIDA / f"{nome}.png", optimize=True)


# ---------- CSS gerado: posições (em % do palco) e o ciclo do dia ----------
def caixa(x, y, w, h):
    return f"left:{x / W * 100:.3f}%;top:{y / H * 100:.3f}%;width:{w / W * 100:.3f}%;"


linhas = [
    "/* GERADO por docs/design/gerar_cena.py. Não edite à mão: mude o gerador e rode de novo. */",
    "",
]
for nome, (x0, y0, x1, y1), (pxv, pyv), spr in plantas_info:
    w, h = x1 - x0, y1 - y0
    linhas.append(f".cena .{nome} {{ {caixa(x0, y0, w, h)} transform-origin: {(pxv - x0) / w * 100:.1f}% {(pyv - y0) / h * 100:.1f}%; }}")
for nome, (spr, (x0, y0)) in nuvens_info.items():
    bx0, by0 = x0 + 0, y0 + 0
    w, h = spr.size
    linhas.append(f".cena .{nome} {{ top:{by0 / H * 100:.3f}%; width:{w / W * 100:.3f}%; }}")
    linhas.append(f".nuvem-trilha--{nome[-1]} {{ --nx:{bx0 / W * 100:.3f}; --nw:{w / W * 100:.3f}; }}")
linhas.append(f".cena .janelas {{ {caixa(jbox[0], jbox[1], jbox[2] - jbox[0], jbox[3] - jbox[1])} }}")
linhas.append(f".cena .estrelas {{ {caixa(0, 0, W, 460)} }}")

# caminho do sol e da lua ao longo do ciclo (0 a 100%), em px da imagem original
SW, LW = sol.size[0], lua.size[0]
linhas.append(f".cena .sol {{ width:{SW / W * 100:.3f}%; transform: translate({(SOL_C[0] - SW / 2) / SW * 100:.2f}%, {(SOL_C[1] - SW / 2) / SW * 100:.2f}%); }}")
linhas.append(f".cena .lua {{ width:{LW / W * 100:.3f}%; }}")


def arco(a, b, alto, t):  # de a até b, subindo "alto" px no meio (parábola)
    x = a[0] + (b[0] - a[0]) * t
    y = a[1] + (b[1] - a[1]) * t - alto * 4 * t * (1 - t)
    return x, y


def quadro(p, x, y, lado):
    return f"  {p:.1f}% {{ transform: translate({(x - lado / 2) / lado * 100:.2f}%, {(y - lado / 2) / lado * 100:.2f}%); }}"


# sol: tarde (0%) → se põe atrás da montanha (26%) · escondido · nasce à esquerda (78%) → volta (100%)
k = ["@keyframes cena-sol {"]
for i in range(0, 27, 2):
    t = i / 26
    x, y = SOL_C[0] + (1032 - SOL_C[0]) * t, SOL_C[1] + (430 - SOL_C[1]) * (t ** 1.35)
    k.append(quadro(i, x, y, SW))
k.append(quadro(77.9, 1032, 430, SW))
for i in range(78, 101, 2):
    t = (i - 78) / 22
    x, y = arco((120, 470), SOL_C, 330, t)
    k.append(quadro(i, x, y, SW))
k.append("}")
# lua: nasce à esquerda (36%), passa por cima e se põe à direita (74%)
k.append("@keyframes cena-lua {")
k.append(quadro(0, 160, 470, LW))
for i in range(36, 75, 2):
    t = (i - 36) / 38
    x, y = arco((160, 470), (1060, 430), 420, t)
    k.append(quadro(i, x, y, LW))
k.append(quadro(100, 1060, 430, LW))
k.append("}")
linhas += k
CSS.write_text("\n".join(linhas) + "\n", encoding="utf8")

if "--previa" in sys.argv:
    PREVIA.mkdir(parents=True, exist_ok=True)
    m = Image.new("L", (W, H))
    for y in range(H):
        for x in range(W):
            if ceu[y][x]:
                m.putpixel((x, y), 255)
    m.save(PREVIA / "ceu-mascara.png")
    fundo = Image.new("RGBA", (W, H), (255, 0, 255, 255))
    fundo.alpha_composite(frente)
    fundo.convert("RGB").save(PREVIA / "frente-sobre-magenta.png")
print("ok:", sorted(p.name for p in SAIDA.iterdir()))
