"""Leitor de PDF que entende matemática e cor.

Por que existe: o texto "puro" de um PDF perde a posição das letras. Um expoente vira "x2", uma fração
empilhada vira "3 2 3 1", a raiz perde a barra e o vetor F⃗ vira "F˜". Aqui o leitor olha cada letra,
o tamanho e a altura dela na linha e os traços desenhados na página (barra de fração, barra da raiz),
e remonta a expressão numa marcação curta, entre ⟦ ⟧, que o resto da plataforma entende:

    x⟦^{2}⟧            expoente             (vira <sup>)
    a⟦_{1}⟧            índice               (vira <sub>)
    ⟦\\frac{3}{2}⟧      fração               (vira MathML <mfrac>)
    ⟦\\sqrt{x^{2}+y^{2}}⟧ raiz              (vira MathML <msqrt>)
    ⟦\\vec{F}⟧          vetor                (vira MathML <mover>)

O leitor também anota o texto colorido (critério P1: cor nunca sozinha) e as imagens coloridas.

Funciona com PyMuPDF (o que o time instala) e, se ele não existir, com pdfminer.six. As duas bibliotecas
são traduzidas para o mesmo formato (`Pagina`, `Car`, `Barra`), e o resto do código não sabe qual foi usada.
Coordenadas sempre com a origem no canto de cima, à esquerda, em pontos.
"""
from __future__ import annotations

import io
import json
import re
import statistics
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

ABRE, FECHA = "⟦", "⟧"


# ---------------------------------------------------------------- formato comum

@dataclass
class Car:
    c: str
    x0: float
    x1: float
    base: float          # altura da linha de base (y cresce para baixo)
    tam: float           # tamanho da letra em pontos
    fonte: str = ""
    cor: tuple = (0, 0, 0)
    negrito: bool = False
    usado: bool = False
    papel: str = ""      # "" | "sup" | "sub"
    ancora: float | None = None   # limite de ∫/∑: fica logo depois do operador, mesmo que comece mais à esquerda

    @property
    def topo(self) -> float:
        return self.base - 0.72 * self.tam

    @property
    def fundo(self) -> float:
        return self.base + 0.22 * self.tam

    @property
    def cx(self) -> float:
        return (self.x0 + self.x1) / 2

    @property
    def meio(self) -> float:
        return self.base - 0.3 * self.tam


@dataclass
class Barra:
    """Traço horizontal fino (barra de fração ou da raiz)."""
    x0: float
    x1: float
    y: float


@dataclass
class Figura:
    x0: float
    y0: float
    x1: float
    y1: float
    dados: bytes
    ext: str


@dataclass
class Pagina:
    largura: float
    altura: float
    cars: list[Car] = field(default_factory=list)
    barras: list[Barra] = field(default_factory=list)
    imagens: list[Figura] = field(default_factory=list)
    desenhos_cor: list[tuple] = field(default_factory=list)   # (cor RGB, (x0, y0, x1, y1)) de formas preenchidas
    zonas: list[tuple] = field(default_factory=list)   # ordem de leitura: (x0, y0, x1, y1) de cada coluna/faixa
    verticais: list[tuple] = field(default_factory=list)   # traços verticais finos (x, y0, y1): bordas de tabela
    caixas: list[tuple] = field(default_factory=list)      # caixas largas desenhadas (cartão de cada questão)


@dataclass
class Linha:
    texto: str
    tam: float
    negrito: bool
    x0: float
    x1: float
    topo: float
    fundo: float
    pagina: int
    cores: list[str] = field(default_factory=list)   # nomes das cores de texto colorido nesta linha
    zona: int = 0                                    # em que pedaço da ordem de leitura está (colunas)


# ---------------------------------------------------------------- glifos de fontes TeX e afins

# fontes de matemática do TeX gravam alguns símbolos sem Unicode: "(cid:90)" etc.
CID_CMEX = {80: "∑", 88: "∑", 81: "∏", 89: "∏", 82: "∫", 90: "∫", 72: "∮", 73: "∮",
            112: "√", 113: "√", 114: "√", 115: "√", 116: "√"}
CID_CMSY = {0: "−", 1: "·", 2: "×", 3: "∗", 4: "÷", 6: "±", 20: "≤", 21: "≥", 33: "→", 49: "∞",
            50: "∈", 112: "√", 114: "∇", 115: "∫", 106: "|", 107: "‖"}
CID_CMMI = {126: "⃗"}   # acento de vetor do \vec
LETRA_CMSY = {"p": "√", "x": "§"}
ACENTO_VETOR = {"⃗", "⃑", "→", "⃗", "˜", "~", "⇀", "⟶"}
ACENTO_CHAPEU = {"^", "ˆ", "̂"}
ACENTO_BARRA = {"¯", "‾", "̄", "̅"}
OPERADOR_GRANDE = {"∫", "∮", "∑", "∏", "∬", "∭"}


# ---- fontes de matemática do TeX gravadas sem Unicode (06/11, provas do ITA) ----
# As fontes do LaTeX (cmmi, cmsy, cmex e as variantes "ComputerModernSans-Math…") guardam a vírgula, o ponto,
# a barra e as letras gregas em posições próprias. Sem tabela de Unicode no PDF, o PyMuPDF lê cada posição como
# se fosse texto comum (codificação T1): "(r, 0)" vira "(r; 0)", α vira "¸", π/2 vira "ı=2", ∑ vira "X".
# Aqui a posição original é recuperada e traduzida pela tabela certa de cada fonte (OML, OMS, OMX).
_T1_BAIXO = "`´ˆ˜¨˝˚ˇ˘¯˙¸˛‚‹›“”„«»–—‌‰ıȷﬀﬁﬂﬃﬄ"          # posições 0 a 31 como o PyMuPDF as lê
_POSICAO_T1 = {ch: i for i, ch in enumerate(_T1_BAIXO)} | {"␣": 0x20, "’": 0x27, "‘": 0x60}
_OML = ("ΓΔΘΛΞΠΣΥΦΨΩαβγδϵζηθικλμνξπρστυϕχψωεϑϖϱςφ↼↽⇀⇁\0\0▷◁0123456789.,</>⋆∂"
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ♭♮♯⌣⌢ℓabcdefghijklmnopqrstuvwxyzıȷ℘⃗\0")
_OMS = ("−·×∗÷⋄±∓⊕⊖⊗⊘⊙◯∘•≍≡⊆⊇≤≥⪯⪰∼≈⊂⊃≪≫≺≻←→↑↓↔↗↘≃⇐⇒⇑⇓⇔↖↙∝′∞∈∋△▽̸\0∀∃¬∅ℜℑ⊤⊥"
        "ℵABCDEFGHIJKLMNOPQRSTUVWXYZ∪∩⊎∧∨⊢⊣⌊⌋⌈⌉{}⟨⟩|‖↕⇕\\≀√⨿∇∫⊔⊓⊑⊒§†‡¶♣♢♡♠")
# cmex: delimitadores grandes viram o delimitador comum; pedaços de delimitador montado (meio e fim) somem
_OMX = ("()[]⌊⌋⌈⌉{}⟨⟩|‖/\\()()[]⌊⌋⌈⌉{}⟨⟩/\\()[]⌊⌋⌈⌉{}⟨⟩/\\/\\"
        "()[]\0\0\0\0{}\0\0\0\0\0\0\0\0\0\0⟨⟩⊔⊔∮∮⊙⊙⊕⊕⊗⊗∑∏∫∪∩⊎∧∨∑∏∫∪∩⊎∧∨∐∐^^^~~~[]⌊⌋⌈⌉{}√√√√√\0\0‖↑↓\0\0\0\0⇑⇓")
_DUPLO = {"C": "ℂ", "N": "ℕ", "P": "ℙ", "Q": "ℚ", "R": "ℝ", "Z": "ℤ", "H": "ℍ"}   # msbm: ℝ, ℕ…


def familia_tex(fonte: str) -> str:
    """'oml' (letras de matemática), 'oms' (símbolos), 'omx' (delimitadores grandes), 'msbm' (ℝ, ℕ) ou ''."""
    # Cada distribuição do TeX dá outro nome à mesma família (07/12: a Latin Modern "LMMathExtension10" fazia o ∫
    # sair como "Z" e o áudio ler "Z índice Vf"). Reconhece pelo PAPEL: extensão, símbolos, itálico matemático.
    f = re.sub(r"[^a-z]", "", fonte.lower())
    if "msbm" in f:
        return "msbm"
    if re.search(r"cmmi|mathi(talic)?|txmi|pxmi|cmbmi|eurm", f) or "-mathi" in fonte.lower():
        return "oml"
    if re.search(r"cmsy|cmbsy|maths(ymbols?)?|txsy|pxsy|eusm", f) or "-maths" in fonte.lower():
        return "oms"
    if re.search(r"cmex|mathe(xtension)?|txex|pxex|esint|cmexb", f) or "-mathe" in fonte.lower():
        return "omx"
    return ""


def _posicao(c: str) -> int | None:
    if c in _POSICAO_T1:
        return _POSICAO_T1[c]
    if len(c) == 1 and 0x21 <= ord(c) < 0x7F:
        return ord(c)
    return None


def fonte_tex_sem_unicode(familia: str, letras: set[str]) -> bool:
    """A fonte foi lida pela tabela errada? Decide pelas letras que ela mostrou no documento inteiro: numa fonte
    de letras de matemática bem lida não aparece ":" nem ";" nem "¸"; numa de símbolos não aparece letra minúscula."""
    if familia == "oml":
        return bool(letras & (set(_T1_BAIXO) | set(":;=!\"#$%&?@[\\]^_{|}~")))
    if familia == "oms":
        return bool(letras & (set(_T1_BAIXO) | set("abcdefghijklmnopqrstuvwxyz0123456789!\"#$%&'()*,.:;<=>?@[]^_`{}~")))
    if familia == "omx":
        return bool(letras & (set(_T1_BAIXO) | {chr(i) for i in range(0x21, 0x7F)}))
    return familia == "msbm"


def traduzir_tex(c: str, familia: str) -> str:
    """Letra lida pela tabela errada → letra certa. '' = pedaço de desenho que não é texto."""
    if familia == "msbm":
        return _DUPLO.get(c, c)
    if familia == "omx" and c == " ":          # posição 0x20 do cmex é o "(" grande (o PyMuPDF lê espaço)
        return "("
    pos = _posicao(c)
    if pos is None:
        return c
    tabela = {"oml": _OML, "oms": _OMS, "omx": _OMX}[familia]
    novo = tabela[pos] if pos < len(tabela) else c
    return "" if novo == "\0" else novo


def _juntar_delimitador_montado(cars: list, fontes_tex: set) -> None:
    """Barra ou parêntese alto do LaTeX é montado com pedaços empilhados ("|" em cima de "|"): fica um só,
    na altura do meio. Sem isso, |log₁/₂ |x|| virava "| | | | | | log…" (06/11)."""
    pilhas: dict[tuple, list] = {}
    sem_par: list = []
    for c in cars:
        if c.fonte in fontes_tex and familia_tex(c.fonte) == "omx" and c.c in "|‖()[]{}⌊⌋⌈⌉⟨⟩":
            pilhas.setdefault((c.c, round(c.x0)), []).append(c)
    # só barra vertical é montada com pedaços; e só pedaços que se encostam (o "(" do numerador e o do
    # denominador, um em cima do outro, são dois parênteses)
    separadas = []
    for (ch, _), grupo in pilhas.items():
        grupo.sort(key=lambda c: c.base)
        if ch not in "|‖":
            separadas.extend([c] for c in grupo)
            continue
        atual = [grupo[0]]
        for c in grupo[1:]:
            if c.base - atual[-1].base <= 1.3 * c.tam:
                atual.append(c)
            else:
                separadas.append(atual)
                atual = [c]
        separadas.append(atual)
    for grupo in separadas:
        grupo.sort(key=lambda c: c.base)
        fica = grupo[len(grupo) // 2]
        ids = {id(c) for c in grupo}
        topo, fundo = grupo[0].topo, grupo[-1].fundo
        if len(grupo) >= 2:
            cars[:] = [c for c in cars if id(c) not in ids or c is fica]
        # o delimitador alto vai para a linha do texto que ele cerca: a linha de base (do texto comum) mais perto
        # do meio dele, entre as letras vizinhas na mesma altura
        if len(grupo) >= 2:
            meio = (topo + fundo) / 2
            vizinhas = [c for c in cars if c.c.strip() and familia_tex(c.fonte) != "omx" and topo - 2 <= c.base <= fundo + 2
                        and abs(c.cx - fica.cx) < 8 * fica.tam]
            alvo = lambda c: abs(c.meio - meio)
        else:
            # símbolo grande sozinho ([, ( de matriz): o ponto de origem fica no TOPO e o desenho desce dali
            # (medido: colchete com origem em 57 numa linha de base 74). Vale a linha da letra logo do lado de
            # fora ("tan" antes do "(", a vírgula depois do ")"); sem vizinha do lado, a linha logo abaixo.
            o = fica.base
            fica.origem = o
            vizinhas = [c for c in cars if c.c.strip() and familia_tex(c.fonte) != "omx" and o - 0.2 * fica.tam <= c.base <= o + 3 * fica.tam
                        and abs(c.cx - fica.cx) < 8 * fica.tam]
            fora = [c for c in vizinhas if (c.x1 <= fica.x0 + 1 and fica.x0 - c.x1 < 1.2 * fica.tam) if fica.c in "([{⟨⌊⌈"] +                    [c for c in vizinhas if (c.x0 >= fica.x1 - 1 and c.x0 - fica.x1 < 1.2 * fica.tam) if fica.c in ")]}⟩⌋⌉"]
            if fora:
                vizinhas = fora
                alvo = (lambda c: fica.x0 - c.x1) if fica.c in "([{⟨⌊⌈" else (lambda c: c.x0 - fica.x1)
            else:
                alvo = lambda c: abs(c.base - (o + 1.3 * fica.tam))
            if fica.c in ")]}⟩⌋⌉":
                sem_par.append(fica)       # quem fecha vai para a linha de quem abriu (mais confiável que o vizinho)
        if vizinhas:
            perto = min(vizinhas, key=alvo)
            fica.base = perto.base
            fica.tam = min(fica.tam, perto.tam)
    # ")" fica na linha do "(" que abriu, com a mesma origem (o do denominador não vai para a linha do ponto final)
    pares = {")": "(", "]": "[", "}": "{", "⟩": "⟨", "⌋": "⌊", "⌉": "⌈"}
    for f in sem_par:
        abertos = [c for c in cars if c.c == pares[f.c] and c.x1 <= f.x0 and abs(getattr(c, "origem", c.base) - f.origem) < 1.5
                   and f.x0 - c.x1 < 30 * f.tam]
        if abertos:
            a = max(abertos, key=lambda c: c.x1)
            f.base, f.tam = a.base, a.tam


# Fontes do Word e do MathType gravam símbolos na área particular do Unicode (U+F0xx): sem tradução, a seta de
# equilíbrio da química sumia ("2A(g)  B(g)", ITA 2019) e a letra grega da fonte Symbol virava "a" (06/12).
_SYMBOL = dict(zip("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
                   "αβχδεφγηιϕκλμνοπθρστυϖωξψζΑΒΧΔΕΦΓΗΙϑΚΛΜΝΟΠΘΡΣΤΥςΩΞΨΖ"))
_SYMBOL.update({chr(k): v for k, v in {0xA3: "≤", 0xB3: "≥", 0xB9: "≠", 0xBB: "≈", 0xB4: "×", 0xB8: "÷", 0xB1: "±",
                0xB0: "°", 0xAE: "→", 0xAC: "←", 0xAB: "↔", 0xDE: "⇒", 0xDB: "⇔", 0xD6: "√", 0xE5: "∑", 0xF2: "∫",
                0xA5: "∞", 0xB6: "∂", 0xCE: "∈", 0xC7: "∩", 0xC8: "∪", 0xD7: "·", 0x2D: "−", 0xA2: "′", 0xBA: "≡",
                0xAD: "↑", 0xAF: "↓", 0xD0: "∠", 0xA0: "€"}.items()})
_MT_EXTRA = {0x83: "⇌", 0x84: "⇌", 0x80: "→", 0x81: "←"}


def _area_particular(c: str, f: str) -> str | None:
    if len(c) != 1 or not 0xF020 <= ord(c) <= 0xF0FF:
        return None
    codigo = ord(c) - 0xF000
    if codigo == 0x20:
        return " "
    if "extra" in f:                              # MT Extra, Euclid Extra (MathType)
        return _MT_EXTRA.get(codigo)
    if "symbol" in f:
        letra = chr(codigo)
        return _SYMBOL.get(letra, letra if 0x20 < codigo < 0x7F else None)
    if "wingdings" in f:
        return {0xFC: "✓", 0xFB: "✗", 0x6C: "●", 0x6E: "■", 0xA8: "◻"}.get(codigo)
    return None                                   # outra fonte: segue como antes (não apaga nada)


def _limpar_glifo(c: str, fonte: str) -> str:
    f = fonte.lower()
    pua = _area_particular(c, f)
    if pua is not None:
        return pua
    if len(c) == 1 and (0xFE00 <= ord(c) <= 0xFE0F or unicodedata.category(c) == "Cf"):
        return ""          # seletor de variação e marcas invisíveis (o "︁" que vem junto do ∫ do LaTeX)
    if len(c) == 1 and 0x1D400 <= ord(c) <= 0x1D7FF:      # 𝑥, 𝐅, 𝜌: letras "matemáticas" do Word e do Chrome
        return unicodedata.normalize("NFKC", c)
    m = re.fullmatch(r"\(cid:(\d+)\)", c)
    if m:
        n = int(m.group(1))
        fam = familia_tex(f)
        if fam == "omx":
            return CID_CMEX.get(n, "")
        if fam == "oms":
            return CID_CMSY.get(n, "")
        if fam == "oml":
            return CID_CMMI.get(n, "")
        return ""
    if familia_tex(f) == "omx" and len(c) == 1 and ord(c) in CID_CMEX:
        return CID_CMEX[ord(c)]
    if familia_tex(f) == "oms" and c in LETRA_CMSY:
        return LETRA_CMSY[c]
    if len(c) == 1 and ord(c) < 32:
        return CID_CMSY.get(ord(c), "") if familia_tex(f) == "oms" else ""
    return "" if c == "�" else c


# ---------------------------------------------------------------- leitura (duas bibliotecas)

def ler_paginas(caminho: Path) -> list[Pagina]:
    """PyMuPDF primeiro (mais completo). Se ele não estiver instalado OU tropeçar neste arquivo, tenta o pdfminer:
    um PDF só é dado como ilegível se os dois leitores falharem."""
    erro_pymupdf = None
    try:
        import pymupdf  # noqa: F401
        return _ler_pymupdf(caminho)
    except ImportError:
        pass
    except Exception as erro:                # arquivo estranho para o PyMuPDF: o outro leitor ainda pode ler
        erro_pymupdf = erro
        from . import diario_erros
        diario_erros.registrar(f"PyMuPDF não leu {Path(caminho).name}; tentando o pdfminer", erro)
    try:
        import pdfminer  # noqa: F401
    except ImportError as erro:
        if erro_pymupdf is not None:
            raise erro_pymupdf
        raise RuntimeError("Para ler PDF instale: pip install pymupdf") from erro
    return _ler_pdfminer(caminho)


def _rgb_int(n: int) -> tuple:
    return ((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255


def _rgb_tupla(cor) -> tuple:
    """Cor do pdfminer (cinza, RGB ou CMYK, 0 a 1) para RGB."""
    if cor is None:
        return (0, 0, 0)
    if isinstance(cor, (int, float)):
        return (float(cor),) * 3
    cor = tuple(float(x) for x in cor if isinstance(x, (int, float)))
    if len(cor) == 1:
        return cor * 3
    if len(cor) == 3:
        return cor
    if len(cor) == 4:
        c, m, y, k = cor
        return ((1 - c) * (1 - k), (1 - m) * (1 - k), (1 - y) * (1 - k))
    return (0, 0, 0)


def _quase_lisa(dados: bytes, so_branca: bool = False) -> bool:
    """A imagem é praticamente de uma cor só? Com `so_branca`, só conta se essa cor for o branco do papel
    (imagem invisível na página: não há o que descrever)."""
    try:
        import io
        from PIL import Image, ImageStat
        with Image.open(io.BytesIO(dados)) as im:
            im = im.convert("L")
            im.thumbnail((200, 200))
            st = ImageStat.Stat(im)
            return max(st.stddev) < 4 and (not so_branca or st.mean[0] > 240)
    except Exception:
        return False


def _linhas_de_pauta(dados: bytes) -> int:
    """A imagem é só pauta (linhas horizontais para escrever a resposta)? Devolve quantas linhas; 0 se não for.
    Muitos editores salvam a pauta como imagem transparente: sem isto ela virava "imagem para descrever"."""
    try:
        import io
        from PIL import Image
        with Image.open(io.BytesIO(dados)) as im:
            im = im.convert("RGBA")
            fundo = Image.new("RGBA", im.size, (255, 255, 255, 255))
            cinza = Image.alpha_composite(fundo, im).convert("L")
        w, h = cinza.size
        if w < 3 * h // 2 or w < 60:
            return 0                                   # pauta é larga e baixa
        px = cinza.load()
        linhas, dentro = 0, False
        for y in range(h):
            valores = [px[x, y] for x in range(0, w, max(1, w // 120))]
            media = sum(valores) / len(valores)
            if max(valores) - min(valores) > 40:
                return 0                               # a linha muda ao longo da largura: desenho, letra ou foto
            if media < 235:                            # linha que atravessa a imagem
                if not dentro:
                    linhas += 1
                dentro = True
            else:                                      # papel em branco entre as linhas
                dentro = False
        return linhas if 1 <= linhas <= 30 else 0
    except Exception:
        return 0


def _desfazer_ligaduras(caixas: list[list[float]], letras: list[str] | None = None) -> list[list[float]]:
    """Ligadura ("fi", "fl", "ffi" num desenho só): o PyMuPDF dá a largura toda para a 1ª letra e largura zero
    para as outras. Sem dividir, o "i" ia para depois do "c" e "fica" virava "fci a" (02/11). Aqui a largura
    do desenho é repartida igualmente entre as letras da ligadura, na ordem."""
    k = 0
    while k < len(caixas):
        fim = k + 1
        # a letra sem largura fica no fim do desenho ou DENTRO dele (fonte Type3 do LaTeX: "fi" com o "i" em
        # x1 - 2, e "Filosofia" virava "Filosofai", 04/11)
        while (fim < len(caixas)
               and (caixas[fim][2] - caixas[fim][0] < 0.05
                    # ou a letra inteira DENTRO da caixa da anterior ("fi" do Type3 com o PyMuPDF 2.0: o "i" vai de
                    # 399,4 a 402 dentro do "f" de 393 a 402, e o "a" começava junto e passava na frente; 06/11)
                    or (letras and letras[fim].isalpha() and letras[k].isalpha()
                        and caixas[fim][0] > caixas[k][0] + 0.3 and caixas[fim][2] <= caixas[k][2] + 0.05))
               and caixas[k][0] < caixas[fim][0] < caixas[k][2] + 0.6
               and not (letras and unicodedata.combining(letras[fim][:1] or " "))):   # acento (vetor) não é ligadura
            fim += 1
        if fim > k + 1:
            x0, x1 = caixas[k][0], caixas[k][2]
            passo = (x1 - x0) / (fim - k)
            for j in range(k, fim):
                caixas[j][0], caixas[j][2] = x0 + passo * (j - k), x0 + passo * (j - k + 1)
        k = fim
    return caixas


LARGURA_ALVO_PX = 900      # figura recortada chega à largura da coluna (cerca de 700 px) com folga para a tela grande
ALTURA_MAX_PX = 1400
DPI_MIN, DPI_MAX = 150, 400


def dpi_do_recorte(clip, imagens: list | None = None) -> int:
    """Resolução para fotografar um pedaço da página (figura desenhada, quadro de fotos, foto com rótulos).

    Antes era sempre 150 dpi: um desenho técnico de 120 pt saía com 250 pixels e aparecia pequeno e borrado na versão
    (07/12). Agora o recorte busca ~900 pixels de largura (a coluna inteira), sem passar de 1400 de altura nem de 400
    dpi. Desenho vetorial não perde nitidez; FOTO dentro do recorte não é esticada além da resolução que ela tem
    (`imagens` = [(caixa em pt, largura em pixels)] das fotos que caem no recorte)."""
    w, h = max(1.0, clip.x1 - clip.x0), max(1.0, clip.y1 - clip.y0)
    dpi = min(LARGURA_ALVO_PX * 72 / w, ALTURA_MAX_PX * 72 / h, DPI_MAX)
    resolucoes = [px * 72 / max(1.0, c[2] - c[0]) for c, px in (imagens or [])
                  if min(c[2], clip.x1) - max(c[0], clip.x0) > 0.5 * (c[2] - c[0])
                  and min(c[3], clip.y1) - max(c[1], clip.y0) > 0.5 * (c[3] - c[1])]
    if resolucoes:
        dpi = min(dpi, max(resolucoes))                 # a foto mais nítida do recorte manda
    return int(max(DPI_MIN, dpi))


def _imagens_da_pagina(page) -> list:
    """[(caixa, largura em pixels)] das fotos da página, para `dpi_do_recorte`."""
    try:
        return [(tuple(i["bbox"]), i["width"]) for i in page.get_image_info() if i.get("width")]
    except Exception:
        return []


def _ler_pymupdf(caminho: Path) -> list[Pagina]:
    import pymupdf as fitz
    paginas = []
    with fitz.open(caminho) as pdf:
        textos = [page.get_text("rawdict") for page in pdf]
        # fontes de matemática do TeX lidas pela tabela errada (decidido olhando o documento inteiro)
        letras_por_fonte: dict[str, set] = {}
        for dados in textos:
            for b in dados["blocks"]:
                for linha in b.get("lines", []):
                    for s in linha["spans"]:
                        if familia_tex(s["font"]):
                            letras_por_fonte.setdefault(s["font"], set()).update(ch["c"] for ch in s["chars"])
        trocar = {f: familia_tex(f) for f, letras in letras_por_fonte.items()
                  if fonte_tex_sem_unicode(familia_tex(f), letras)}
        for page, dados in zip(pdf, textos):
            pg = Pagina(page.rect.width, page.rect.height)
            for b in dados["blocks"]:
                if b.get("type") != 0:
                    continue
                for linha in b["lines"]:
                    # texto girado de lado (eixo de gráfico, carimbo): fora. Inclinação pequena (o "01" num selo
                    # inclinado 6°, 02/11) é só enfeite: o texto entra.
                    if abs(linha.get("dir", (1, 0))[1]) > 0.2:
                        continue
                    for s in linha["spans"]:
                        negrito = bool(s["flags"] & 16) or "bold" in s["font"].lower()
                        caixas = _desfazer_ligaduras([list(ch["bbox"]) for ch in s["chars"]], [ch["c"] for ch in s["chars"]])
                        inclinada = abs(linha.get("dir", (1, 0))[1]) > 0.02
                        base_reta = s["chars"][0]["origin"][1] if s["chars"] else 0
                        familia = trocar.get(s["font"], "")
                        for k, (ch, (x0, _, x1, _)) in enumerate(zip(s["chars"], caixas)):
                            c = traduzir_tex(ch["c"], familia) if familia else ch["c"]
                            # PDF do Google Docs usa o "espaço de largura zero" COM largura no lugar do espaço:
                            # sem isto, "Padrão de saco de gelo" saía "Padrãodesacodegelo" (06/11)
                            if c in "​    " and x1 - x0 > 0.1 * s["size"]:
                                c = " "
                            c = _limpar_glifo(c, s["font"]) if c else ""
                            # ligadura como um caractere só ("topográﬁca"): vira as letras, senão o braille e a
                            # busca recebiam o "ﬁ" cru (06/12)
                            if c and "\ufb00" <= c[0] <= "\ufb06":
                                c = unicodedata.normalize("NFKC", c)
                            if not c:
                                continue
                            # espaço que o PyMuPDF inventa entre o cedilha e o til do LaTeX ("distribuiç ão"):
                            # a letra seguinte começa ANTES do fim do espaço, por cima dele (06/11)
                            if (c == " " and any(prox["bbox"][0] < x1 - 0.3 for prox in s["chars"][k + 1:k + 3])
                                    and any(v["c"] in ACENTO_SOLTO for v in s["chars"][max(0, k - 1):k + 2])):
                                continue
                            # linha um pouco inclinada: todas as letras na mesma base (senão "01" virava "0 1")
                            base = base_reta if inclinada else ch["origin"][1]
                            pg.cars.append(Car(c, x0, x1, base, s["size"], s["font"],
                                               _rgb_int(s["color"]), negrito))
            _juntar_delimitador_montado(pg.cars, set(trocar))
            # tabelas desenhadas (com linhas): cada célula vira texto, e a tabela vira tabela de verdade nas versões
            # (o leitor de tela anda linha e coluna). Antes, "Lei | Ideia central | Fórmula" virava um parágrafo
            # misturado (04/11). O texto da célula sai do nosso leitor (espaços, índices, ligaduras), não do PyMuPDF.
            try:
                tabelas = page.find_tables().tables
            except Exception:
                tabelas = []
            lidas: list[tuple] = []
            for t in tabelas:
                if t.row_count < 2 or t.col_count < 2:
                    continue
                linhas = []
                for row in t.rows:
                    celulas = []
                    for cel in row.cells:
                        if cel is None:
                            celulas.append("")
                            continue
                        cx0, cy0, cx1, cy1 = cel
                        dentro = [c for c in pg.cars if cx0 - 1 <= c.cx <= cx1 + 1 and cy0 - 1 <= c.meio <= cy1 + 1]
                        celulas.append(_texto_de_celula(dentro))
                    linhas.append(celulas)
                # linha sem a 1ª célula é continuação da de cima ("Norte e parte do Centro-" / "Oeste e Maranhão")
                juntas: list[list[str]] = []
                for lin in linhas:
                    if juntas and len(juntas) > 1 and not lin[0] and any(lin[1:]):
                        juntas[-1] = [_juntar_celula(a, b) for a, b in zip(juntas[-1], lin)]
                    else:
                        juntas.append(lin)
                linhas = juntas
                if sum(1 for lin in linhas for c in lin if c) < 4:
                    continue
                # linha do tempo e faixa de "Nome: ___ Nº" são desenho e cabeçalho, não tabela
                todas = [c for lin in linhas for c in lin]
                if sum(1 for c in todas if not c) > 0.4 * len(todas) or any(
                        re.match(r"(nome|turma|data|n\.?º)\s*:", c, re.I) for c in todas):
                    continue
                # "Convenções" das provas (símbolo | ": denota…") é lista de definições, não tabela: lida como texto,
                # a barra de AB (segmento) é conferida e cada convenção vira um item (06/12, ITA 2024)
                if sum(1 for lin in linhas if len(lin) >= 2 and lin[-1].lstrip().startswith(":")) >= 0.7 * len(linhas):
                    continue
                # duas caixas lado a lado de "Associe" ou "V ou F" não são tabela: o "( )" é para o aluno marcar
                if sum(1 for lin in linhas for c in lin if re.search(r"\(\s*[VFvf]?\s*\)", c)) >= 2:
                    continue
                x0, y0, x1, y1 = t.bbox
                pg.cars = [c for c in pg.cars if not (x0 - 1 <= c.cx <= x1 + 1 and y0 - 1 <= c.meio <= y1 + 1)]
                pg.imagens.append(Figura(x0, y0, x1, y1, json.dumps(linhas, ensure_ascii=False).encode(), "tabela"))
                # a grade inteira (as células passam um pouco da caixa do texto)
                cels = [c for c in t.cells if c]
                lidas.append((min([x0] + [c[0] for c in cels]) - 3, min([y0] + [c[1] for c in cels]) - 3,
                              max([x1] + [c[2] for c in cels]) + 3, max([y1] + [c[3] for c in cels]) + 3))
            # imagens, na ordem e no lugar em que aparecem
            vistas = set()
            for b in page.get_text("dict")["blocks"]:
                if b.get("type") == 1 and b.get("image"):
                    x0, y0, x1, y1 = b["bbox"]
                    chave = tuple(round(v) for v in b["bbox"])
                    if chave in vistas or (x1 - x0) < 8 or (y1 - y0) < 8:
                        continue                       # a mesma imagem duas vezes (imagem + máscara) ou um pontinho
                    vistas.add(chave)
                    if (x1 - x0) * (y1 - y0) > 0.6 * pg.largura * pg.altura and sum(
                            1 for c in pg.cars if x0 <= c.cx <= x1 and y0 <= c.meio <= y1 and c.c.strip()) > 150:
                        continue                       # fundo da página (papel pautado, marca-d'água) com texto por cima
                    dados, ext = b["image"], b.get("ext", "png")
                    if b.get("mask"):
                        # imagem com transparência: a máscara vem separada; sem ela o fundo saía PRETO (06/11)
                        junta = _com_fundo_branco(dados, b["mask"])
                        if junta:
                            dados, ext = junta, "png"
                    # rótulos escritos como texto em volta/em cima da figura ("D2", "feixe incidente"): a figura vai
                    # como o aluno a vê, com os rótulos, e eles saem do texto corrido (06/11)
                    rotulos = _rotulos_da_figura(pg.cars, x0, y0, x1, y1, so_dentro=True)   # foto: só o que está por cima
                    if rotulos:
                        rx0 = min([x0] + [c.x0 for c in rotulos]) - 2
                        ry0 = min([y0] + [c.topo for c in rotulos]) - 2
                        rx1 = max([x1] + [c.x1 for c in rotulos]) + 2
                        ry1 = max([y1] + [c.fundo for c in rotulos]) + 2
                        try:
                            clip = fitz.Rect(rx0, ry0, rx1, ry1) & page.rect
                            dados, ext = page.get_pixmap(clip=clip, dpi=dpi_do_recorte(clip, _imagens_da_pagina(page))).tobytes("png"), "png"
                            ids = {id(c) for c in rotulos}
                            pg.cars = [c for c in pg.cars if id(c) not in ids]
                            x0, y0, x1, y1 = clip.x0, clip.y0, clip.x1, clip.y1
                        except Exception:
                            pass
                    dados, ext = _tamanho_razoavel(dados, ext)
                    if _quase_lisa(dados):
                        # imagem lisa (toda preta): o desenho está na transparência, que o PyMuPDF não manda junto.
                        # Fotografa o pedaço da página como o aluno o vê; se continuar liso, é só espaço vazio.
                        try:
                            clip = fitz.Rect(x0, y0, x1, y1) & page.rect
                            foto = page.get_pixmap(clip=clip, dpi=dpi_do_recorte(clip, _imagens_da_pagina(page))).tobytes("png")
                        except Exception:
                            continue
                        if _quase_lisa(foto, so_branca=True):
                            continue
                        dados, ext = foto, "png"
                    pauta = _linhas_de_pauta(dados)
                    if pauta:                          # espaço para escrever: vira o bloco "resposta", não imagem
                        dados, ext = str(pauta).encode(), "pauta"
                    pg.imagens.append(Figura(x0, y0, x1, y1, dados, ext))
            # traços horizontais finos (fração, raiz) e formas coloridas
            for d in page.get_drawings():
                for item in d.get("items", []):
                    if item[0] == "l":
                        p1, p2 = item[1], item[2]
                        if abs(p1.y - p2.y) < 0.8 and abs(p2.x - p1.x) > 2:
                            pg.barras.append(Barra(min(p1.x, p2.x), max(p1.x, p2.x), (p1.y + p2.y) / 2))
                        elif abs(p1.x - p2.x) < 0.8 and abs(p2.y - p1.y) > 6:
                            pg.verticais.append(((p1.x + p2.x) / 2, min(p1.y, p2.y), max(p1.y, p2.y)))
                    elif item[0] == "re":
                        r = item[1]
                        if r.height < 1.6 and r.width > 2:
                            pg.barras.append(Barra(r.x0, r.x1, (r.y0 + r.y1) / 2))
                        elif r.width < 1.6 and r.height > 6:
                            pg.verticais.append(((r.x0 + r.x1) / 2, r.y0, r.y1))
                r = d.get("rect")
                if r is not None and r.width > 0.5 * pg.largura and 20 < r.height < 0.9 * pg.altura:
                    pg.caixas.append((r.x0, r.y0, r.x1, r.y1))
                cor = d.get("fill") or d.get("color")
                if cor and r is not None and r.width * r.height > 30:
                    pg.desenhos_cor.append((tuple(cor[:3]) if len(cor) >= 3 else (cor[0],) * 3, (r.x0, r.y0, r.x1, r.y1)))
            # figuras desenhadas no próprio PDF (gráfico, plano inclinado, circuito): viram imagem para ganhar
            # descrição (P4). Sem isso, a figura de uma questão sumia das versões.
            try:
                # (o 5º número é quantas linhas o caminho tem: um retângulo de "vista frontal" é UM caminho com 4
                # linhas, e a figura com 2 caminhos era descartada por ter "traço de menos"; 06/11)
                tracos = [(d["rect"].x0, d["rect"].y0, d["rect"].x1, d["rect"].y1, max(1, len(d.get("items", []))))
                          for d in page.get_drawings() if d.get("rect") is not None]
                # a grade de uma tabela já lida não é figura
                tracos = [t for t in tracos if not any(a - 8 <= t[0] and t[2] <= c + 8 and b - 8 <= t[1] and t[3] <= e + 8
                                                       for a, b, c, e in lidas)]
                fotos_soltas = list(pg.imagens)            # as fotos de verdade, lidas antes dos desenhos
                for (x0, y0, x1, y1) in regioes_de_desenho(tracos, pg.cars, pg.largura, pg.altura):
                    # rótulos curtos logo fora da caixa do desenho ("D2" em cima, "incidente S1 C1 E" embaixo) vão
                    # junto na figura (06/11: ficavam soltos no texto como "D2 incidente C1 S1 E")
                    # foto colada ao desenho (a clave de sol, em imagem, ao lado da pauta desenhada) faz parte dele (07/12)
                    for f in fotos_soltas:
                        sobe = min(y1, f.y1) - max(y0, f.y0)
                        if sobe >= 0.5 * (f.y1 - f.y0) and (0 <= x0 - f.x1 <= 15 or 0 <= f.x0 - x1 <= 15 or (f.x0 < x1 and f.x1 > x0)):
                            x0, y0, x1, y1 = min(x0, f.x0), min(y0, f.y0), max(x1, f.x1), max(y1, f.y1)
                    rot = _rotulos_da_figura(pg.cars, x0, y0, x1, y1)
                    if rot:
                        x0, y0 = min([x0] + [c.x0 for c in rot]), min([y0] + [c.topo for c in rot])
                        x1, y1 = max([x1] + [c.x1 for c in rot]), max([y1] + [c.fundo for c in rot])
                    clip = fitz.Rect(x0 - 4, y0 - 4, x1 + 4, y1 + 4) & page.rect
                    cortadas = _linhas_que_atravessam(pg.cars, x0 - 2, y0 - 2, x1 + 2, y1 + 2)
                    dpi = dpi_do_recorte(clip, _imagens_da_pagina(page))
                    png = page.get_pixmap(clip=clip, dpi=dpi).tobytes("png")
                    if cortadas:
                        png = _aparar_sobras(_apagar_letras(png, clip, cortadas, dpi / 72), folga=round(22 * dpi / 150))
                    # o quadro com várias fotos dentro (a grade de desenhos técnicos) já É a figura: as fotos de dentro
                    # saem, senão a versão mostrava foto por foto E o quadro, fora de ordem e repetido (06/12)
                    dentro = [f for f in fotos_soltas if _fracao_dentro((f.x0, f.y0, f.x1, f.y1), (clip.x0, clip.y0, clip.x1, clip.y1)) >= 0.85]
                    if dentro:
                        pg.imagens = [f for f in pg.imagens if all(f is not d for d in dentro)]
                    pg.imagens.append(Figura(clip.x0, clip.y0, clip.x1, clip.y1, png, "png"))
                    # os rótulos de dentro da figura (eixos, "30°", "2 kg") vão junto na imagem, não no texto.
                    # Um título que só passa por cima da caixa da figura ("Plano inclinado sem atrito", com o
                    # triângulo começando no meio dele) continua texto inteiro e é apagado da imagem (04/11).
                    # índice, expoente e chapéu colados numa linha do enunciado que atravessa a figura (o "A" de
                    # v_A, o ˆ de î) ficam no texto com a linha (06/12, ITA 2021: sumiam)
                    linha_car = [c for c in pg.cars if id(c) in cortadas and c.c.strip()]
                    cortadas = set(cortadas) | {id(c) for c in pg.cars if c.c.strip() and id(c) not in cortadas and any(
                        abs(o.base - c.base) < 1.2 * o.tam and (abs(o.x1 - c.x0) < 0.5 * o.tam or abs(c.x1 - o.x0) < 0.5 * o.tam
                                                                or _sobrepoe(o.x0, o.x1, c.x0, c.x1) > 0) and c.tam <= o.tam
                        for o in linha_car)}
                    pg.cars = [c for c in pg.cars if id(c) in cortadas
                               or not (x0 - 2 <= c.cx <= x1 + 2 and y0 - 2 <= c.meio <= y1 + 2)]
            except Exception:                    # figura estranha: segue sem ela (o professor é avisado pela cor/P4)
                pass
            paginas.append(pg)
    return paginas


def _fracao_dentro(a: tuple, b: tuple) -> float:
    """Quanto da caixa `a` está dentro da caixa `b` (0 a 1)."""
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    area = max(1e-6, (a[2] - a[0]) * (a[3] - a[1]))
    return max(0.0, x1 - x0) * max(0.0, y1 - y0) / area


def _juntar_celula(a: str, b: str) -> str:
    if not b:
        return a
    if not a:
        return b
    if a.endswith("-") and b[:1].isupper():
        return a + b                                   # "Centro-" + "Oeste"
    if re.search(r"\w[-\u00ad]$", a) and b[:1].islower():
        return a[:-1] + b                              # palavra quebrada
    return a + " " + b


def _texto_de_celula(cars: list) -> str:
    """Texto de uma célula de tabela: linhas juntas, com índices e expoentes (F⟦_{R}⟧)."""
    _compor_acentos(cars)
    cars = [c for c in cars if c.c]
    letras = [c for c in cars if c.c.strip()]
    if not letras:
        return ""
    corpo = statistics.median(c.tam for c in letras)
    texto = " ".join(t for t, _ in _montar_linhas(cars, corpo))
    texto = re.sub(r"(\w)- (?=[A-ZÀ-Ú])", r"\1-", texto)                 # "Centro-\nOeste" → "Centro-Oeste"
    texto = re.sub(r"(\w)[-\u00ad] (?=[a-zà-ú])", r"\1", texto)          # palavra quebrada na célula
    return re.sub(r"\s+", " ", texto).strip()


def _linhas_que_atravessam(cars: list, x0: float, y0: float, x1: float, y1: float) -> dict:
    """Letras de dentro da figura que pertencem a uma linha comprida que continua do lado de fora.
    Devolve {id(letra): letra}. Rótulo curto ("30°", "R₁ = 6 Ω") não entra: esse vai junto na imagem."""
    linhas: dict[int, list] = {}
    for c in cars:
        if y0 <= c.meio <= y1 and c.c.strip():
            linhas.setdefault(round(c.base / 2), []).append(c)
    saida = {}
    for g in linhas.values():
        # pedaços da linha (a outra coluna, na mesma altura, é outro pedaço e não conta)
        g.sort(key=lambda c: c.x0)
        pedacos, atual = [], [g[0]]
        for a, b in zip(g, g[1:]):
            if b.x0 - a.x1 > 1.5 * max(b.tam, 4):
                pedacos.append(atual)
                atual = []
            atual.append(b)
        pedacos.append(atual)
        for p in pedacos:
            dentro = [c for c in p if x0 <= c.cx <= x1]
            fora = [c for c in p if not (x0 <= c.cx <= x1)]
            if dentro and len(fora) >= 4 and len(p) > 14:
                saida.update({id(c): c for c in dentro})
    return saida


def _apagar_letras(png: bytes, clip, letras: dict, escala: float) -> bytes:
    """Cobre as letras indicadas com a cor do PAPEL (a cor mais comum da imagem), para a imagem não repetir o texto.
    Antes usava o pixel ao lado, e quando ele era de outra letra pintava de preto: os "borrões" da figura (06/11)."""
    import io
    from PIL import Image, ImageDraw
    im = Image.open(io.BytesIO(png)).convert("RGB")
    pequena = im.resize((max(1, im.width // 8), max(1, im.height // 8)))
    papel = max(pequena.getcolors(pequena.width * pequena.height) or [(1, (255, 255, 255))])[1]
    if sum(papel) < 3 * 160:                     # papel escuro é improvável: na dúvida, branco
        papel = (255, 255, 255)
    desenho = ImageDraw.Draw(im)
    for c in letras.values():
        a = ((c.x0 - clip.x0) * escala - 2, (c.base - c.tam - clip.y0) * escala - 2,
             (c.x1 - clip.x0) * escala + 2, (c.base + 0.3 * c.tam - clip.y0) * escala + 2)
        desenho.rectangle(a, fill=papel)
    saida = io.BytesIO()
    im.save(saida, "PNG")
    return saida.getvalue()


def _aparar_sobras(png: bytes, folga: int = 22) -> bytes:
    """Depois de apagar o texto que passava pela figura, sobram pontinhos de letra na borda. Corta as faixas de
    pixels que ficam separadas do desenho por um espaço em branco (a figura em si é o pedaço mais largo)."""
    import io
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(png)).convert("RGB")
        tinta = im.convert("L").point(lambda v: 255 if v < 200 else 0)
        def faixa(contagem):
            pedacos, atual, branco = [], None, 0
            for k, v in enumerate(contagem):
                if v:
                    if atual is None:
                        atual = [k, k]
                    elif branco >= folga:
                        pedacos.append(atual)
                        atual = [k, k]
                    atual[1] = k
                    branco = 0
                else:
                    branco += 1
            if atual:
                pedacos.append(atual)
            if not pedacos:
                return 0, len(contagem)
            maior = max(pedacos, key=lambda p: (p[1] - p[0], sum(contagem[p[0]:p[1] + 1])))
            return max(0, maior[0] - 6), min(len(contagem), maior[1] + 7)
        px = tinta.load()
        colunas = [sum(1 for y in range(0, tinta.height, 2) if px[x, y]) for x in range(tinta.width)]
        a, b = faixa(colunas)
        if b - a < 0.4 * im.width:
            return png                               # o "maior pedaço" é pequeno demais: melhor não mexer
        im = im.crop((a, 0, b, im.height))
        saida = io.BytesIO()
        im.save(saida, "PNG", optimize=True)
        return saida.getvalue()
    except Exception:
        return png


def _com_fundo_branco(dados: bytes, mascara: bytes) -> bytes | None:
    """Junta a imagem e a máscara de transparência do PDF sobre papel branco."""
    import io
    try:
        from PIL import Image
        base = Image.open(io.BytesIO(dados))
        alfa = Image.open(io.BytesIO(mascara)).convert("L")
        if alfa.size != base.size:
            alfa = alfa.resize(base.size)
        branco = Image.new("RGB", base.size, (255, 255, 255))
        branco.paste(base.convert("RGB"), mask=alfa)
        saida = io.BytesIO()
        branco.save(saida, "PNG", optimize=True)
        return saida.getvalue()
    except Exception:
        return None


def _tamanho_razoavel(dados: bytes, ext: str, maximo: int = 1800) -> tuple[bytes, str]:
    """Foto enorme (6432 x 4923 numa prova de Física) deixa a versão pesada para abrir no celular: reduz para no
    máximo 1800 pixels no lado maior, sem perder o que se vê na tela."""
    import io
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(dados))
        if max(im.size) <= maximo:
            return dados, ext
        im.thumbnail((maximo, maximo))
        saida = io.BytesIO()
        if ext in ("jpg", "jpeg") or im.mode == "CMYK":
            im.convert("RGB").save(saida, "JPEG", quality=88)
            return saida.getvalue(), "jpeg"
        im.save(saida, "PNG", optimize=True)
        return saida.getvalue(), "png"
    except Exception:
        return dados, ext


def _rotulos_da_figura(cars: list, x0: float, y0: float, x1: float, y1: float, so_dentro: bool = False) -> list:
    """Letras de rótulos curtos dentro da figura ou colados na borda dela ("D2", "S1", "feixe incidente"),
    que o PDF escreveu como texto por cima da imagem. Linha de texto comprida (o enunciado ao lado) não conta."""
    margem = 0 if so_dentro else 20
    # título curto em cima da figura ("Vista superior", 25 pt acima) vale até 28 pt, se estiver sobre ela
    perto = [c for c in cars if c.c.strip() and ((x0 - margem <= c.cx <= x1 + margem and y0 - margem <= c.meio <= y1 + margem)
                                                 or (not so_dentro and x0 <= c.cx <= x1 and y0 - 28 <= c.meio < y0))]
    if not perto:
        return []
    longas = _linhas_que_atravessam(cars, x0 - margem, y0 - margem, x1 + margem, y1 + margem)
    rotulos = [c for c in perto if id(c) not in longas]
    # índice, expoente e chapéu de uma fórmula do enunciado ao lado (o "A" de v_A, o ˆ de î) não são rótulo:
    # ficam colados (até meia letra) numa letra de linha comprida. Antes sumiam do texto (06/12, ITA 2021)
    linhas_de_fora = {}            # base da linha -> ela começa ou termina fora da figura (é enunciado)
    for o in cars:
        if o.c.strip():
            b = round(o.base)
            ini, fim = linhas_de_fora.get(b, (o.x0, o.x1))
            linhas_de_fora[b] = (min(ini, o.x0), max(fim, o.x1))

    def de_texto(o):
        ini, fim = linhas_de_fora.get(round(o.base), (o.x0, o.x1))
        return id(o) in longas or ((ini < x0 - margem - 2 * o.tam or fim > x1 + margem + 2 * o.tam) and fim - ini > 12 * o.tam)

    def colado_no_texto(c):
        return any(o is not c and de_texto(o) and abs(o.base - c.base) < 1.2 * o.tam and
                   (abs(o.x1 - c.x0) < 0.5 * o.tam or abs(c.x1 - o.x0) < 0.5 * o.tam or _sobrepoe(o.x0, o.x1, c.x0, c.x1) > 0)
                   for o in cars if o.c.strip())
    rotulos = [c for c in rotulos if not colado_no_texto(c)]
    # rótulo de verdade é pouco texto: mais de 60 letras é enunciado que passa perto da figura
    if not rotulos or len(rotulos) > 60:
        return []
    # cada pedaço é curto ("D2", "feixe incidente"); uma frase (legenda, enunciado) continua texto
    pedacos: list[list] = []
    for c in sorted(rotulos, key=lambda c: (round(c.base), c.x0)):
        if pedacos and abs(pedacos[-1][-1].base - c.base) < 1 and c.x0 - pedacos[-1][-1].x1 < 1.5 * c.tam:
            pedacos[-1].append(c)
        else:
            pedacos.append([c])
    rotulos = [c for p in pedacos if len(p) <= 18 for c in p]
    if not rotulos:
        return []
    # inclui espaços entre as letras dos rótulos
    ids = {id(c) for c in rotulos}
    return [c for c in cars if id(c) in ids or (not c.c.strip() and any(abs(c.base - r.base) < 1 and r.x0 - 8 <= c.x0 <= r.x1 + 8 for r in rotulos))]


def _tem_texto_corrido(cars: list, x0: float, y0: float, x1: float, y1: float) -> bool:
    """Dentro do retângulo há texto de verdade (enunciado, alternativas), e não só rótulos de figura?

    É texto quando: (a) uma linha passa de 25 letras e ocupa boa parte da largura; OU (b) há 3 linhas ou mais com
    um pedaço de pelo menos 3 palavras (caixa de questão em duas colunas, faixa de cabeçalho com "Nome: ___").
    Rótulos de figura são curtos ("80+", "30°", "Período I") ou poucos ("Sacerdotes e nobres")."""
    dentro = sorted((c for c in cars if x0 <= c.cx <= x1 and y0 <= c.meio <= y1), key=lambda c: (c.meio, c.x0))
    linhas: list[list] = []
    for c in dentro:                                   # agrupa por altura (tolerância de 3 pt)
        if linhas and abs(c.meio - linhas[-1][0].meio) <= 3:
            linhas[-1].append(c)
        else:
            linhas.append([c])
    com_frase = 0
    for lin in linhas:
        lin.sort(key=lambda c: c.x0)
        pedacos, atual, ant = [], [], None
        for c in lin:
            if ant is not None and c.x0 - ant.x1 > 2.5 * max(c.tam, 4):
                pedacos.append(atual)
                atual = []
            atual.append(c)
            ant = c
        pedacos.append(atual)
        tem_frase = False
        for p in pedacos:
            letras = [c for c in p if c.c.strip()]
            if not letras:
                continue
            if len(letras) >= 25 and max(c.x1 for c in letras) - min(c.x0 for c in letras) > 0.45 * (x1 - x0):
                return True
            palavras, antc, fora = 0, None, True
            for c in p:
                if not c.c.strip():
                    fora = True
                    continue
                if fora or (antc is not None and c.x0 - antc.x1 > 0.25 * max(c.tam, 4)):
                    palavras += 1
                fora, antc = False, c
            if palavras >= 3 and len(letras) >= 12:
                tem_frase = True
        com_frase += tem_frase
    return com_frase >= 3


def regioes_de_desenho(tracos: list[tuple], cars: list, largura: float, altura: float) -> list[tuple]:
    """Agrupa os traços vetoriais da página em figuras (gráfico, linha do tempo, plano inclinado, circuito).

    Fica de fora (02/11, testado com o PyMuPDF de verdade nas 34 listas):
    - bordas e fundo da página; linhas de caderno, de resposta e divisórias;
    - MOLDURAS DE TEXTO: caixa da questão, faixa do cabeçalho, quadro de "Saiba mais". Se a caixa tem uma linha de
      texto corrido dentro, ela é moldura, e não figura. Sem esta regra, as caixas tracejadas das questões se juntavam
      numa "figura" do tamanho da página e o TEXTO das questões virava imagem;
    - enfeites: desenho sem nenhuma letra que sai para fora de uma moldura (estrela e bolinhas do cabeçalho) ou que
      fica dentro do cabeçalho; figura com texto corrido dentro; figura pequena demais."""
    tamanhos = sorted(c.tam for c in cars if c.c.strip())
    corpo_pagina = tamanhos[len(tamanhos) // 2] if tamanhos else 0
    molduras, uteis, compridas = [], [], []
    for t in tracos:
        x0, y0, x1, y1 = t[:4]
        itens = t[4] if len(t) > 4 else 1
        w, h = x1 - x0, y1 - y0
        if w > 0.92 * largura or h > 0.92 * altura:
            continue                                   # borda ou fundo da página
        if w < 2.5 and h > 0.5 * altura:
            continue                                   # divisória vertical
        if h < 2.5 and w > 60:
            compridas.append([x0, y0, x1, y1, 1])      # linha comprida: pauta OU fio de um desenho (circuito)
            continue
        if w > 100 and h > 25 and _tem_texto_corrido(cars, x0, y0, x1, y1):
            molduras.append((x0, y0, x1, y1))          # caixa de texto: o texto continua sendo texto
            continue
        uteis.append([x0, y0, x1, y1, itens])
    # linha comprida que encosta em outro traço faz parte do desenho (o fio do circuito encosta no resistor);
    # linha comprida sozinha é pauta de resposta ou divisória
    curtos = list(uteis)
    for L in compridas:
        if any(t[0] <= L[2] + 3 and t[2] >= L[0] - 3 and t[1] <= L[3] + 3 and t[3] >= L[1] - 3 for t in curtos):
            uteis.append(L)
    # junta o que se toca ou está a menos de 10 pt (até não mudar mais); o 6º número conta os caminhos juntados
    uteis = [list(t[:5]) + [1] for t in uteis]
    mudou = True
    while mudou:
        mudou = False
        saida = []
        for r in uteis:
            for g in saida:
                if r[0] <= g[2] + 10 and r[2] >= g[0] - 10 and r[1] <= g[3] + 10 and r[3] >= g[1] - 10:
                    g[0], g[1], g[2], g[3] = min(g[0], r[0]), min(g[1], r[1]), max(g[2], r[2]), max(g[3], r[3])
                    g[4] += r[4]
                    g[5] += r[5]
                    mudou = True
                    break
            else:
                saida.append(list(r))
        uteis = saida

    def toca(a, m):
        return a[0] < m[2] and a[2] > m[0] and a[1] < m[3] and a[3] > m[1]

    def dentro(a, m):
        return a[0] >= m[0] - 1 and a[2] <= m[2] + 1 and a[1] >= m[1] - 1 and a[3] <= m[3] + 1

    figuras = []
    for x0, y0, x1, y1, n, caminhos in uteis:
        w, h = x1 - x0, y1 - y0
        # fórmula estrutural da química: muitos tracinhos (ligações) numa área estreita; antes ficava de fora
        # (largura < 50) e as letras da estrutura ("H2C O C R") entravam no meio do enunciado (06/12, ITA 2019)
        estreita_ok = caminhos >= 10 and w >= 25 and h >= max(40, 1.5 * w)   # 10 ligações separadas, não 1 selo
        # desenho BAIXO e largo, cheio de traços (pauta de música com as notas, reta numérica, régua, linha do tempo
        # fina) também é figura (07/12: a pauta tem ~33 pt de altura e sumia; o aluno via a clave sem as notas)
        baixa_ok = h >= 12 and w >= 150 and n >= 8
        if n < 3 or (w < 50 and not estreita_ok) or (h < 40 and not baixa_ok) or w * h > 0.5 * largura * altura:
            continue
        dentro_l = [c for c in cars if x0 <= c.cx <= x1 and y0 <= c.meio <= y1 and c.c.strip()]
        letras = len(dentro_l)
        if letras > 0.004 * w * h + 40 or _tem_texto_corrido(cars, x0, y0, x1, y1):
            continue                                   # é texto com moldura, não figura
        # TÍTULO dentro de uma caixa enfeitada ("Gabarito - Exercício 1" com uma barrinha e um selo) é caixa de
        # texto: letra maior que a do corpo, ou texto com quase nenhum traço. Sem isso o título sumia dentro de uma
        # imagem sem descrição (07/12, página 7 da partitura; o título curto não contava como "texto corrido")
        # figura BAIXA só com números ou rótulos curtos (pauta, reta numérica, régua); com palavras é quadro de texto
        # ("faraó · Nilo · hieróglifos · mumificação" virava imagem na questão de completar, 07/12)
        if h < 40:
            texto_dentro = "".join(c.c for c in sorted(dentro_l, key=lambda c: (round(c.base), c.x0)))
            if len(re.findall(r"[^\W\d_]{3,}", texto_dentro)) > 2:
                continue
        if letras >= 6 and (n <= 6 or (corpo_pagina and max(c.tam for c in dentro_l) >= 1.25 * corpo_pagina
                                        and sum(1 for c in dentro_l if c.tam >= 1.25 * corpo_pagina) >= 0.5 * letras)):
            continue
        # tabela desenhada (grade com palavras em 3 linhas ou mais): continua texto, lido linha por linha
        verticais = sum(1 for t in tracos if t[2] - t[0] < 2.5 and t[3] - t[1] > 6
                        and x0 - 1 <= t[0] and t[2] <= x1 + 1 and y0 - 1 <= t[1] and t[3] <= y1 + 1)
        if verticais >= 4:
            # linhas com palavra de verdade (3 letras ou mais); eixo de gráfico tem número e "t (s)"
            por_altura: dict[int, list] = {}
            for c in cars:
                if x0 <= c.cx <= x1 and y0 <= c.meio <= y1:
                    por_altura.setdefault(round(c.meio / 4), []).append(c)
            def celulas(g):
                """Pedaços de texto separados na mesma altura (células de uma linha da tabela)."""
                g = sorted((c for c in g if c.c.strip()), key=lambda c: c.x0)
                n = 1 if g else 0
                for a, b in zip(g, g[1:]):
                    n += b.x0 - a.x1 > 1.5 * max(b.tam, 4)
                return n

            linhas_de_tabela = sum(1 for g in por_altura.values() if celulas(g) >= 2 and
                                   re.search(r"[^\W\d_]{3,}", "".join(c.c for c in sorted(g, key=lambda c: c.x0))))
            if linhas_de_tabela >= 3:
                continue
        if y0 < 0.15 * altura and w > 0.6 * largura and h < 0.12 * altura:
            # FAIXA DO CABEÇALHO (larga, baixa, no alto da página), com ou sem letras: o texto dela continua texto
            # (07/12: antes só escapava por ter 39,75 pt, abaixo do limite de 40; a regra da pauta baixa a pegou)
            continue
        if letras == 0:
            # cartão do tamanho da página (molde do Canva ou do Word com tudo dentro) é a FOLHA, não um cabeçalho:
            # sem esta regra, todo desenho dentro do molde virava "enfeite" e sumia (07/12, pauta de música)
            perto = [m for m in molduras if toca((x0, y0, x1, y1), m)
                     and (m[2] - m[0]) * (m[3] - m[1]) < 0.5 * largura * altura]
            if any(not dentro((x0, y0, x1, y1), m) or m[1] < 0.2 * altura for m in perto):
                continue                               # enfeite do cabeçalho ou saindo da caixa
        figuras.append(_com_rotulos_da_borda(cars, x0, y0, x1, y1))
    return figuras


def _com_rotulos_da_borda(cars: list, x0: float, y0: float, x1: float, y1: float) -> tuple:
    """Rótulos curtos colados na borda do desenho ("12 V" ao lado da pilha, "R₂ = 3 Ω" depois do resistor) vão
    junto na imagem; sem isso, a imagem cortava o rótulo ao meio e o resto sobrava solto no texto."""
    for _ in range(3):
        linhas: dict[int, list] = {}
        for c in cars:
            if y0 <= c.meio <= y1 and x0 - 80 <= c.cx <= x1 + 80 and c.c.strip():
                linhas.setdefault(round(c.meio / 3), []).append(c)
        mudou = False
        for g in linhas.values():
            g.sort(key=lambda c: c.x0)
            pedacos, atual = [], [g[0]]
            for a, b in zip(g, g[1:]):
                if b.x0 - a.x1 > 1.5 * max(b.tam, 4):
                    pedacos.append(atual)
                    atual = []
                atual.append(b)
            pedacos.append(atual)
            for p in pedacos:
                px0, px1 = min(c.x0 for c in p), max(c.x1 for c in p)
                fora = px0 < x0 - 0.5 or px1 > x1 + 0.5
                encosta = px1 >= x0 - 1.5 * p[0].tam and px0 <= x1 + 1.5 * p[0].tam
                if fora and encosta and len(p) <= 14:
                    x0, x1, mudou = min(x0, px0), max(x1, px1), True
        if not mudou:
            break
    return (x0, y0, x1, y1)


def _ler_pdfminer(caminho: Path) -> list[Pagina]:
    from pdfminer.high_level import extract_pages
    from pdfminer.layout import LAParams, LTChar, LTCurve, LTFigure, LTImage, LTLine, LTRect

    paginas = []
    for page in extract_pages(str(caminho), laparams=LAParams()):
        H = page.height
        pg = Pagina(page.width, H)

        def andar(o):
            for x in getattr(o, "_objs", None) or []:
                yield x
                yield from andar(x)

        for o in andar(page):
            if isinstance(o, LTChar):
                if not o.upright:
                    continue
                c = _limpar_glifo(o.get_text(), o.fontname)
                if not c:
                    continue
                cor = getattr(o.graphicstate, "ncolor", None)
                pg.cars.append(Car(c, o.x0, o.x1, H - o.matrix[5], o.size, o.fontname, _rgb_tupla(cor),
                                   "bold" in o.fontname.lower()))
            elif isinstance(o, (LTLine, LTRect, LTCurve)):
                if o.height < 1.6 and o.width > 2:
                    pg.barras.append(Barra(o.x0, o.x1, H - (o.y0 + o.y1) / 2))
                elif o.width < 1.6 and o.height > 6:
                    pg.verticais.append(((o.x0 + o.x1) / 2, H - o.y1, H - o.y0))
                if o.width > 0.5 * page.width and 20 < o.height < 0.9 * H:
                    pg.caixas.append((o.x0, H - o.y1, o.x1, H - o.y0))
                elif getattr(o, "fill", False) and o.width * o.height > 30:
                    pg.desenhos_cor.append((_rgb_tupla(getattr(o, "non_stroking_color", None)), (o.x0, H - o.y1, o.x1, H - o.y0)))
            elif isinstance(o, LTImage):
                dados, ext = _bytes_imagem_pdfminer(o)
                if dados:
                    pg.imagens.append(Figura(o.x0, H - o.y1, o.x1, H - o.y0, dados, ext))
            elif isinstance(o, LTFigure):
                continue
        paginas.append(pg)
    return paginas


def _bytes_imagem_pdfminer(img) -> tuple[bytes, str]:
    """Imagem do pdfminer para bytes PNG/JPEG (usa Pillow quando o PDF guarda pixels crus)."""
    try:
        filtros = [str(f) for f in (img.stream.get_filters() or [])]
        bruto = img.stream.get_rawdata()
        if any("DCT" in f for f in filtros):
            return bruto, "jpeg"
        from PIL import Image
        dados = img.stream.get_data()
        w, h = img.srcsize
        cs = str(img.colorspace[0]) if img.colorspace else ""
        modo = "RGB" if "RGB" in cs else "L"
        if len(dados) < w * h * (3 if modo == "RGB" else 1):
            return b"", ""
        im = Image.frombytes(modo, (w, h), dados[: w * h * (3 if modo == "RGB" else 1)])
        saida = io.BytesIO()
        im.save(saida, "PNG")
        return saida.getvalue(), "png"
    except Exception:
        return b"", ""


# ---------------------------------------------------------------- cor (P1)

# cada cor ganha uma forma (mesma tabela da regra P1)
NOMES_COR = [
    ("vermelho", (0.85, 0.12, 0.12)), ("laranja", (0.95, 0.55, 0.1)), ("amarelo", (0.95, 0.85, 0.1)),
    ("verde", (0.15, 0.6, 0.2)), ("azul", (0.12, 0.35, 0.85)), ("roxo", (0.5, 0.2, 0.7)),
    ("rosa", (0.95, 0.45, 0.7)), ("marrom", (0.5, 0.3, 0.12)),
]


def nome_da_cor(rgb: tuple) -> str | None:
    """None para preto, branco e cinzas (cor que não carrega informação)."""
    r, g, b = (max(0.0, min(1.0, float(x))) for x in rgb[:3])
    mx, mn = max(r, g, b), min(r, g, b)
    if mx - mn < 0.18 or mx < 0.2:
        return None
    return min(NOMES_COR, key=lambda nc: sum((a - b) ** 2 for a, b in zip((r, g, b), nc[1])))[0]


def desenho_informativo(pg: Pagina) -> list[str]:
    """Cores de um desenho feito no próprio arquivo (gráfico do Word, mapa) que pode carregar informação.
    Enfeite de modelo de slide (faixa na borda, bolinha no canto) não conta: precisa de 2 formas coloridas
    ou mais, de 2 cores ou mais, na área de conteúdo da página."""
    formas = []
    for cor, (x0, y0, x1, y1) in pg.desenhos_cor:
        nome = nome_da_cor(cor)
        if not nome:
            continue
        w, h = x1 - x0, y1 - y0
        if x1 < 0.1 * pg.largura or x0 > 0.88 * pg.largura or y1 < 0.06 * pg.altura or y0 > 0.94 * pg.altura:
            continue                       # margem
        if w > 0.9 * pg.largura or h > 0.9 * pg.altura or max(w, h) > 15 * max(min(w, h), 1):
            continue                       # fundo inteiro ou faixa fina decorativa
        formas.append(nome)
    return sorted(set(formas)) if len(formas) >= 2 and len(set(formas)) >= 2 else []


def imagem_colorida(dados: bytes) -> bool:
    """Colorida de verdade (gráfico, mapa, desenho com legenda de cor)? Usa o índice de Hasler e Süsstrunk."""
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(dados)).convert("RGB")
        im.thumbnail((160, 160))
        bruto = im.tobytes()
        px = [tuple(bruto[i:i + 3]) for i in range(0, len(bruto), 3)]
    except Exception:
        return False
    if not px:
        return False
    rg = [r - g for r, g, b in px]
    yb = [(r + g) / 2 - b for r, g, b in px]
    desvio = (statistics.pstdev(rg) ** 2 + statistics.pstdev(yb) ** 2) ** 0.5
    media = (statistics.fmean(rg) ** 2 + statistics.fmean(yb) ** 2) ** 0.5
    return desvio + 0.3 * media > 25


# ---------------------------------------------------------------- matemática

def _sobrepoe(a0, a1, b0, b1) -> float:
    return max(0.0, min(a1, b1) - max(a0, b0))


def _corpo(cars: list[Car]) -> float:
    pesos = Counter(round(c.tam * 2) / 2 for c in cars if c.c.strip())
    return pesos.most_common(1)[0][0] if pesos else 11.0


ACENTO_SOLTO = {"´": "\u0301", "`": "\u0300", "˜": "\u0303", "~": "\u0303", "ˆ": "\u0302", "^": "\u0302",
                "¨": "\u0308", "¸": "\u0327", "˚": "\u030a", "ˇ": "\u030c"}


def _compor_acentos(cars: list[Car]) -> None:
    """PDF de LaTeX sem fontenc T1 (comum!) desenha o acento como letra separada por cima da letra: "Fra¸c˜oes",
    "s˜ao", "´e". Junta acento e letra numa letra só ("ç", "ã", "é"), desde que exista a letra pronta em Unicode.
    Sem esta etapa, o "~" do "são" virava seta de vetor (04/11, matemática do 7º ano)."""
    import unicodedata as ud
    for a in cars:
        if a.usado or a.c not in ACENTO_SOLTO:
            continue
        melhor, cobre = None, 0.0
        for L in cars:
            if L is a or L.usado or not L.c.isalpha() or len(L.c) != 1 or abs(L.base - a.base) > 0.35 * L.tam:
                continue
            largura = (L.x1 - L.x0) or 1
            s = _sobrepoe(L.x0, L.x1, a.x0, a.x1) / largura
            if s > cobre:
                melhor, cobre = L, s
        if not melhor or cobre < 0.5:
            # texto justificado: o PDF dá ao acento a largura dele e a letra começa onde o acento acaba
            # ("frequˆencia", ITA 2021). Vale a vogal (ou c, n) colada logo depois, na mesma linha (06/12)
            seguinte = [L for L in cars if not L.usado and len(L.c) == 1 and L.c.lower() in "aeiouıcn"
                        and abs(L.base - a.base) < 0.2 * L.tam and -0.5 <= L.x0 - a.x1 < 0.3]
            if a.c in "´`ˆ˜¸¨" and len(seguinte) == 1:
                melhor = seguinte[0]
            else:
                continue
        base = {"ı": "i", "ȷ": "j"}.get(melhor.c, melhor.c)
        junto = ud.normalize("NFC", base + ACENTO_SOLTO[a.c])
        if len(junto) == 1:                      # existe a letra pronta (ã, ç, é…); "F" com til fica para o vetor
            melhor.c = junto
            a.usado = True
            a.c = ""


def _acentos(cars: list[Car]) -> None:
    """Acento solto em cima de uma letra (vetor, chapéu, barra) vira marcação na letra.
    A altura do acento não é confiável (cada fonte guarda de um jeito); vale a letra que ele cobre na horizontal."""
    todos = ACENTO_VETOR | ACENTO_CHAPEU | ACENTO_BARRA
    for a in cars:
        if a.usado or len(a.c) != 1 or not (a.c in todos or unicodedata.combining(a.c)):
            continue
        melhor, cobre = None, 0.0
        for L in cars:
            if L is a or L.usado or not L.c.isalnum() or abs(L.base - a.base) > 0.9 * L.tam:
                continue
            largura = min(L.x1 - L.x0, a.x1 - a.x0) or 1
            s = _sobrepoe(L.x0, L.x1, a.x0, a.x1) / largura
            if s > cobre:
                melhor, cobre = L, s
        if not melhor and a.x1 - a.x0 < 0.5:
            # o PyMuPDF dá largura zero ao acento e o põe logo ANTES da letra (o "⃗" de \vec{F} do LaTeX):
            # vale a primeira letra que começa logo depois, na mesma linha
            depois = [L for L in cars if L is not a and not L.usado and L.c.isalnum()
                      and abs(L.base - a.base) < 0.35 * L.tam and -0.3 <= L.x0 - a.x0 < 0.6 * L.tam]
            if depois:
                melhor, cobre = min(depois, key=lambda L: L.x0), 1.0
        if not melhor or cobre < 0.4:
            # "~" e "^" soltos no meio do texto são só caracteres
            if len(a.c) == 1 and unicodedata.combining(a.c):
                a.usado = True
            continue
        cmd = "vec" if a.c in ACENTO_VETOR else "hat" if a.c in ACENTO_CHAPEU else "bar"
        melhor.c = f"{ABRE}\\{cmd}{{{melhor.c}}}{FECHA}"
        a.usado = True


NEGADO = {"=": "≠", "∈": "∉", "⊂": "⊄", "⊃": "⊅", "≡": "≢", "<": "≮", ">": "≯", "≤": "≰", "≥": "≱",
          "∃": "∄", "∼": "≁", "≈": "≉", "⊆": "⊈", "⊇": "⊉", "|": "∤"}


def _negacoes(cars: list[Car]) -> None:
    """O traço de negação do LaTeX (\\neq, \\notin) é um glifo solto por cima do "=": vira "≠", "∉"…
    Antes o traço sumia e "r ≠ 0" virava "r = 0", o contrário do enunciado (06/11)."""
    for a in cars:
        if a.usado or a.c not in ("̸", "⃒"):
            continue
        perto = [L for L in cars if L is not a and not L.usado and L.c in NEGADO and abs(L.base - a.base) < 0.4 * L.tam
                 and L.x0 - 0.6 * L.tam <= a.cx <= L.x1 + 0.6 * L.tam]
        if perto:
            alvo = min(perto, key=lambda L: abs(L.cx - a.cx))
            alvo.c = NEGADO[alvo.c]
        a.usado, a.c = True, ""


def _matrizes(cars: list[Car], corpo: float) -> list[Car]:
    """Parênteses grandes do LaTeX com números em 2 linhas ou mais (e sem barra de fração no meio) são uma matriz:
    vira ⟦\\mat{1 & b ¦ b & 1}⟧ (¦ separa as linhas, & as colunas), lida como tabela pelo leitor de tela. Antes,
    "A = (1 b; b 1)" saía
    "1 b A = b 1" (06/11)."""
    novos = []
    fecha_de = {"(": ")", "[": "]", "|": "|"}
    for a in [c for c in cars if not c.usado and c.c in fecha_de and familia_tex(c.fonte) == "omx" and hasattr(c, "origem")]:
        if a.usado:
            continue
        fechos = [c for c in cars if not c.usado and c is not a and c.c == fecha_de[a.c] and familia_tex(c.fonte) == "omx"
                  and abs(c.base - a.base) < 0.5 * a.tam and c.x0 > a.x1]
        if not fechos:
            continue
        f = min(fechos, key=lambda c: c.x0)
        dentro = [c for c in cars if not c.usado and c is not a and c is not f and c.c.strip()
                  and a.x1 - 0.5 <= c.cx <= f.x0 + 0.5 and abs(c.base - a.base) < 2.5 * a.tam]
        if not dentro:
            continue
        linhas: list[list[Car]] = []
        for c in sorted(dentro, key=lambda c: c.base):
            if linhas and abs(c.base - linhas[-1][0].base) < 0.45 * c.tam:
                linhas[-1].append(c)
            else:
                linhas.append([c])
        if len(linhas) < 2:
            continue
        celulas_por_linha = []
        for L in linhas:
            L.sort(key=lambda c: c.x0)
            celulas, atual = [], [L[0]]
            for c in L[1:]:
                if c.x0 - atual[-1].x1 > 0.7 * c.tam:
                    celulas.append(atual)
                    atual = []
                atual.append(c)
            celulas.append(atual)
            celulas_por_linha.append(celulas)
        if len({len(x) for x in celulas_por_linha}) != 1:
            continue
        texto = " ¦ ".join(" & ".join(_texto_de(cel, corpo) for cel in celulas) for celulas in celulas_por_linha)
        for c in dentro:
            c.usado = True
        novos.append(_token(ABRE + "\\mat{" + texto + "}" + FECHA, a.x1, f.x0, a.base, a.tam, a))
    return novos


def _operadores_grandes(cars: list[Car]) -> None:
    """∫ e ∑ grandes podem ficar com a "linha de base" fora da linha do texto; encaixa na linha da expressão ao lado.
    Se o operador já está na altura de uma linha (caso do Word), não mexe."""
    for op in cars:
        if op.c not in OPERADOR_GRANDE or op.usado:
            continue
        vizinhos = [c for c in cars if c is not op and not c.usado and c.c.strip() and c.c not in OPERADOR_GRANDE
                    and c.tam >= 0.86 * op.tam and -op.tam <= c.x0 - op.x1 <= 2.5 * op.tam]
        if any(abs(c.base - op.base) < 0.35 * op.tam for c in vizinhos):
            continue
        perto = [c for c in vizinhos if op.base - 0.6 * op.tam <= c.base <= op.base + 2.6 * op.tam
                 and c.x0 - op.x1 <= 1.2 * op.tam]
        if perto:
            op.base = min(perto, key=lambda c: (abs(c.base - op.base), c.x0)).base


def _token(texto: str, x0: float, x1: float, base: float, tam: float, modelo: Car) -> Car:
    return Car(texto, x0, x1, base, tam, modelo.fonte, (0, 0, 0), False)


def _lacunas(cars: list[Car], barras: list[Barra], usadas: set[int], corpo: float) -> list[Car]:
    """LACUNA de completar desenhada como traço ("O governante do Egito era o ______, considerado um deus vivo"):
    o traço não é letra e sumia, e a frase parecia completa. Traço na altura da linha de texto, sem letra em cima,
    com texto antes ou depois na mesma linha, vira "______" (07/12). Pauta de resposta (linha sozinha) fica de fora."""
    novos = []
    visiveis = [c for c in cars if c.c.strip()]
    for k, b in enumerate(barras):
        if k in usadas or not (1.2 * corpo <= b.x1 - b.x0 <= 300):
            continue
        # letras desta linha: base logo acima do traço (o traço fica na linha de base ou um pouco abaixo)
        linha = [c for c in visiveis if -0.15 * corpo <= b.y - c.base <= 0.45 * corpo]
        if not linha:
            continue
        # letra EM CIMA = mais da metade dela sobre o traço. Só a borda encostando ("na____", comum no Word) não é
        # sublinhado: antes a lacuna sumia quando o traço começava grudado na última letra (07/12)
        em_cima = [c for c in linha if c.c not in "._,;:" and
                   min(c.x1, b.x1) - max(c.x0, b.x0) > 0.5 * max(c.x1 - c.x0, 0.1)]
        # uma letra só na ponta e muito traço vazio depois: o traço começou dentro da letra, ainda é lacuna.
        # Sublinhado cobre a palavra inteira (2 letras ou mais) e quase não sobra traço vazio
        if len(em_cima) == 1 and (b.x1 - b.x0) - (em_cima[0].x1 - em_cima[0].x0) >= 4 * corpo:
            em_cima = []
        if em_cima:
            continue                                   # tem letra em cima: é sublinhado, não lacuna
        perto = [c for c in linha if b.x0 - 3 * corpo <= c.x1 <= b.x0 + 1 or b.x1 - 1 <= c.x0 <= b.x1 + 3 * corpo]
        if not perto:
            continue                                   # traço sozinho na linha: pauta de resposta, não lacuna
        usadas.add(k)
        base = statistics.median(c.base for c in linha)
        novos.append(_token("______", b.x0, b.x1, base, corpo, linha[0]))
    return novos


def _raizes(cars: list[Car], barras: list[Barra], usadas: set[int], corpo: float) -> list[Car]:
    novos = []
    for r in cars:
        if r.usado or r.c != "√":
            continue
        barra = None
        for k, b in enumerate(barras):
            if k in usadas:
                continue
            if abs(b.x0 - r.x1) < 0.35 * r.tam + 1.5 and r.topo - 0.8 * r.tam < b.y < r.base:
                barra = k
                break
        if barra is not None:
            b = barras[barra]
            dentro = [c for c in cars if not c.usado and c is not r and b.x0 - 0.5 <= c.cx <= b.x1 + 0.5
                      and b.y < c.base < b.y + 2.0 * max(c.tam, corpo)]
        else:
            # sem barra desenhada: o radicando é o grupo grudado logo depois do símbolo
            seguintes = sorted((c for c in cars if not c.usado and c is not r and c.x0 >= r.x1 - 1
                                and abs(c.base - r.base) < 0.6 * r.tam), key=lambda c: c.x0)
            dentro, fim = [], r.x1
            for c in seguintes:
                if c.x0 - fim > 0.25 * c.tam or c.c in " +−-=<>,;":
                    break
                dentro.append(c)
                fim = c.x1
        if not dentro:
            continue
        usadas.add(barra) if barra is not None else None
        texto = _texto_de(dentro, corpo)
        for c in dentro:
            c.usado = True
        r.usado = True
        base = statistics.median(c.base for c in dentro if not c.papel) if any(not c.papel for c in dentro) else r.base
        x1 = barras[barra].x1 if barra is not None else max(c.x1 for c in dentro)
        novos.append(_token(f"{ABRE}\\sqrt{{{texto}}}{FECHA}", r.x0, x1, base, corpo, r))
    return novos


def _fracoes(cars: list[Car], barras: list[Barra], usadas: set[int], corpo: float, largura_pagina: float,
             verticais: list[tuple] = ()) -> list[Car]:
    """Barra com algo em cima e algo embaixo, alinhados com ela, é fração. As menores primeiro (frações dentro de frações)."""
    novos: list[Car] = []

    def de_tabela(b):
        """Linha de tabela: a ponta encosta numa borda vertical (traço de fração nunca encosta)."""
        return any(min(abs(x - b.x0), abs(x - b.x1)) < 2.5 and y0 - 2.5 <= b.y <= y1 + 2.5 for x, y0, y1 in verticais)

    ordem = sorted((k for k in range(len(barras)) if k not in usadas), key=lambda k: barras[k].x1 - barras[k].x0)
    for k in ordem:
        b = barras[k]
        if b.x1 - b.x0 > 0.45 * largura_pagina or de_tabela(b):
            continue           # linha de tabela, sublinhado longo
        todos = [c for c in cars + novos if not c.usado and b.x0 - 1 <= c.cx <= b.x1 + 1]
        # medido em PDFs do Word e do LaTeX: o numerador fica com a base 0,2 a 0,6 letra acima da barra;
        # o denominador, com a base 0,7 a 1,1 letra abaixo
        cima = [c for c in todos if b.y - 0.85 * c.tam < c.base < b.y + 0.05 * c.tam]
        baixo = [c for c in todos if b.y + 0.45 * c.tam < c.base < b.y + 1.35 * c.tam]
        # fração dentro de fração (tan((α−β)/2) sobre tan((α+β)/2)): numerador e denominador ficam mais longe da
        # barra. Vale a linha mais próxima, até 2 letras de distância (06/11)
        def linha_de_texto(grupo, y):
            """A linha de cima (ou de baixo) continua para os lados da barra: é texto comum, não numerador (06/11)."""
            return any(c.c.strip() and abs(c.base - y) < 0.35 * c.tam and c not in grupo and
                       (b.x0 - 3 * c.tam < c.cx < b.x0 - 1 or b.x1 + 1 < c.cx < b.x1 + 3 * c.tam)
                       for c in cars if not c.usado)
        def descentrado(grupo):
            """Numerador de fração fica no meio da barra; letra da linha de cima, não (06/11)."""
            meio = (min(c.x0 for c in grupo) + max(c.x1 for c in grupo)) / 2
            return abs(meio - (b.x0 + b.x1) / 2) > 0.3 * grupo[0].tam
        if cima and baixo and re.fullmatch(r"[A-Z]{1,3}", "".join(c.c for c in baixo if c.c.strip())) and (
                linha_de_texto(cima, statistics.median(c.base for c in cima)) or descentrado(cima)):
            cima = []                    # "i : denota…" na linha de cima e AB com traço embaixo: é segmento
        # SEGMENTO com barra em cima (AB com traço): nada logo acima, 1 a 3 letras maiúsculas logo abaixo, e a barra
        # da largura delas. Antes virava fração com a letra da linha de cima ("i/AB") (06/11)
        if not cima and baixo:
            letras = "".join(c.c for c in baixo if c.c.strip())
            larg = max(c.x1 for c in baixo) - min(c.x0 for c in baixo)
            if re.fullmatch(r"[A-Z]{1,3}", letras) and abs(larg - (b.x1 - b.x0)) < 0.6 * baixo[0].tam:
                for c in baixo:
                    c.usado = True
                usadas.add(k)
                base = statistics.median(c.base for c in baixo)
                novos.append(_token(f"{ABRE}\\bar{{{letras}}}{FECHA}", min(c.x0 for c in baixo),
                                    max(c.x1 for c in baixo), base, baixo[0].tam, baixo[0]))
                continue
        if not cima:
            perto = [c for c in todos if b.y - 2.0 * c.tam < c.base < b.y + 0.05 * c.tam and c.c.strip()]
            if perto:
                y = max(c.base for c in perto)
                cima = [c for c in todos if abs(c.base - y) < 0.35 * c.tam]
                if linha_de_texto(cima, y):
                    cima = []
        if not baixo or (cima and any(c.c.startswith(ABRE + "\\frac") for c in cima)):
            perto = [c for c in todos if b.y + 0.45 * c.tam < c.base < b.y + 2.2 * c.tam and c.c.strip()]
            if perto:
                y = min(c.base for c in perto)
                baixo = [c for c in todos if abs(c.base - y) < 0.35 * c.tam]
                if linha_de_texto(baixo, y):
                    baixo = []
        if not cima or not baixo:
            continue
        # o numerador e o denominador cabem na barra (sobra pouco para os lados)
        if min(c.x0 for c in cima + baixo) < b.x0 - 3 or max(c.x1 for c in cima + baixo) > b.x1 + 3:
            continue
        # e a barra tem quase a largura da parte mais larga (linha de tabela é bem mais comprida que o texto)
        largo = max(max(c.x1 for c in g) - min(c.x0 for c in g) for g in (cima, baixo))
        if largo < 0.7 * (b.x1 - b.x0) - 2:
            continue
        # SUBLINHADO não é fração (02/11: "não" sublinhado virava "não/de a"). Numa fração de verdade, o
        # numerador e o denominador ficam sozinhos na altura deles; no sublinhado, a palavra de cima e a de baixo
        # continuam a linha de texto dos dois lados (letras coladas, a menos de 0,6 letra da barra).
        def colado(grupo):
            base = statistics.median(c.base for c in grupo)
            t = statistics.median(c.tam for c in grupo)
            return any(c.c.isalpha() and abs(c.base - base) < 0.2 * t and
                       (b.x0 - 0.6 * t < c.x1 <= b.x0 + 1 or b.x1 - 1 <= c.x0 < b.x1 + 0.6 * t)
                       for c in cars if c not in grupo and not c.usado)
        if colado(cima) and colado(baixo):
            continue
        # célula de tabela ("Onde fica" em cima da linha, "Norte e parte do..." embaixo) não é fração:
        # fração de verdade tem no máximo uma palavra comprida em cada parte ("massa" sobre "volume")
        def palavras(grupo):        # sem os comandos da marcação (\frac não é palavra)
            return len(re.findall(r"[^\W\d_]{3,}", re.sub(r"\\[a-z]+", " ", _texto_de(grupo, corpo))))
        if palavras(cima) >= 2 or palavras(baixo) >= 2:
            continue
        num, den = _texto_de(cima, corpo), _texto_de(baixo, corpo)
        # LACUNA de completar ("por meio da ______.") não é fração: o "." em cima e o ponto final embaixo viravam
        # ⟦\frac{.}{.}⟧. Fração tem número ou letra nas DUAS partes (07/12)
        if not re.search(r"\w", re.sub(r"\\[a-z]+", "", num)) or not re.search(r"\w", re.sub(r"\\[a-z]+", "", den)):
            continue
        for c in cima + baixo:
            c.usado = True
        usadas.add(k)
        tam = max(c.tam for c in cima + baixo)
        novos.append(_token(f"{ABRE}\\frac{{{num}}}{{{den}}}{FECHA}", b.x0, b.x1, b.y + 0.3 * tam, max(tam, corpo * 0.9), cima[0]))
    return novos


def _linhas_de_base(cars: list[Car]) -> list[list[Car]]:
    """Agrupa letras do mesmo tamanho que estão na mesma linha de base."""
    linhas: list[list[Car]] = []
    for c in sorted(cars, key=lambda c: (round(c.base, 1), c.x0)):
        for L in linhas:
            ref = L[0]
            mesma_base = abs(c.base - ref.base) <= 0.08 * min(c.tam, ref.tam)     # versalete ("2ª série") 
            # letra menor e um pouco abaixo/acima (ε₀ com o 0 de 10 pt 3 pt abaixo) é índice, não a mesma linha (06/11):
            # tamanhos diferentes só ficam juntos com a base praticamente igual
            parecido = 0.9 <= c.tam / ref.tam <= 1.11 or not c.c.strip() or not ref.c.strip()
            if abs(c.base - ref.base) <= 0.3 * min(c.tam, ref.tam) and (
                    parecido or (mesma_base and 0.6 <= c.tam / ref.tam <= 1.6)):
                L.append(c)
                break
        else:
            linhas.append([c])
    return linhas


def _texto_de(cars: list[Car], corpo: float) -> str:
    """Texto de um grupo pequeno (numerador, radicando): já com expoentes e índices."""
    linhas = _montar_linhas(cars, corpo)
    return " ".join(t for t, *_ in linhas).strip()


def _med_tam(g: list[Car]) -> float:
    """Tamanho típico do grupo sem contar os espaços: o PDF põe depois do expoente um espaço do tamanho da letra
    normal, e o "8" de 10⁸ parecia letra normal (06/11)."""
    letras = [c.tam for c in g if c.c.strip()]
    return statistics.median(letras or [c.tam for c in g])


def _med_base(g: list[Car]) -> float:
    letras = [c.base for c in g if c.c.strip()]
    return statistics.median(letras or [c.base for c in g])


def _montar_linhas(cars: list[Car], corpo: float):
    """Devolve [(texto, cars_principais)] por linha visual, com expoentes e índices presos à letra certa."""
    if not cars:
        return []
    for c in cars:
        c.papel, c.ancora = "", None
    grupos = _linhas_de_base(cars)
    # linhas "principais": tamanho de texto normal para a vizinhança
    principais = [g for g in grupos if _med_tam(g) >= 0.86 * corpo or len(grupos) == 1]
    # legenda de figura em letra pequena (8,6 pt num texto de 11 pt) também é linha principal quando não há
    # letra maior colada nela; sem isso, o "x" de Pₓ ia para o fim da frase (04/11)
    med = {id(g): _med_tam(g) for g in grupos}
    base = {id(g): _med_base(g) for g in grupos}
    grandes_ops = [c for c in cars if c.c in OPERADOR_GRANDE]
    for g in grupos:
        cx = (min(c.x0 for c in g) + max(c.x1 for c in g)) / 2
        # limite em cima ou embaixo de ∑/∫ ("2025" sobre o ∑, "k=1" embaixo) nunca vira linha própria (06/11)
        limite = any(op.x0 - 2 <= cx <= op.x1 + 0.5 * op.tam and abs(base[id(g)] - op.base) < 2.2 * op.tam
                     for op in grandes_ops if op not in g)
        if g not in principais and not limite and not any(
                # 1,15 e não 1,2: expoente de 10 pt em texto de 12 pt ficava no limite e caía do lado errado (06/11)
                med[id(G)] >= 1.15 * med[id(g)] and abs(base[id(G)] - base[id(g)]) < 0.8 * med[id(G)]
                and min(c.x0 for c in G) - med[id(G)] <= max(c.x1 for c in g) and min(c.x0 for c in g) <= max(c.x1 for c in G) + med[id(G)]
                for G in grupos if G is not g):
            principais.append(g)
    if not principais:
        principais = [max(grupos, key=len)]
    pequenos = [g for g in grupos if g not in principais]
    for g in pequenos:
        resto = []
        for s in g:
            dono, papel = None, ""
            for P in principais:
                ref = _med_tam(P)
                pbase = _med_base(P)
                # limite embaixo ou em cima de operador grande (∫ com C embaixo)
                grande = [c for c in P if c.c in OPERADOR_GRANDE and c.x0 - 2 <= s.cx <= c.x1 + 0.5 * ref]
                if grande and abs(s.base - pbase) < 2.2 * ref:
                    dono, papel = P, ("sub" if s.base > pbase else "sup")
                    s.ancora = grande[0].x1 - 0.01
                    break
                vizinho = any(-0.2 * ref <= s.x0 - c.x1 <= 0.6 * ref for c in P) or any(c.x0 <= s.cx <= c.x1 for c in P)
                if vizinho and abs(s.base - pbase) < 0.75 * ref and abs(s.base - pbase) > 0.12 * ref:
                    dono, papel = P, ("sup" if s.base < pbase else "sub")
                    break
            if dono:
                s.papel = papel
                dono.append(s)
            else:
                resto.append(s)
        g[:] = resto
    linhas = [g for g in principais] + [g for g in pequenos if g]
    saida = []
    for g in linhas:
        g.sort(key=lambda c: (c.ancora if c.ancora is not None else c.x0, c.papel != ""))
        saida.append((_texto_linha(g), g))
    saida.sort(key=lambda t: min(c.base for c in t[1] if not c.papel) if any(not c.papel for c in t[1]) else t[1][0].base)
    return saida


def _texto_linha(g: list[Car]) -> str:
    partes: list[str] = []
    atual_papel, buffer = "", []
    anterior = None

    def fechar():
        nonlocal buffer
        if buffer:
            corpo = "".join(buffer).strip()
            if corpo:
                partes.append(f"{ABRE}{'^' if atual_papel == 'sup' else '_'}{{{corpo}}}{FECHA}")
                if "".join(buffer).endswith(" "):      # o espaço que vinha depois do expoente ("10⁸ m/s")
                    partes.append(" ")
        buffer = []

    for c in g:
        if c.papel != atual_papel:
            fechar()
            atual_papel = c.papel
        if anterior is not None and c.c != " " and anterior.c != " ":
            folga = c.x0 - anterior.x1
            # perto de sinal de conta o espaço é menor (o PDF aperta "x² + y²")
            limite = 0.12 if (c.c in "+−-=<>×÷·" or anterior.c in "+−-=<>×÷·" or c.papel != anterior.papel) else 0.22
            if folga > limite * min(c.tam, anterior.tam) and (c.papel == anterior.papel or (not c.papel and anterior.papel)):
                (buffer if c.papel else partes).append(" ")
        (buffer if c.papel else partes).append(c.c)
        anterior = c
    fechar()
    return re.sub(r"[ \t]+", " ", "".join(partes)).strip()


def _cores_da_linha(g: list[Car], corpo: float) -> tuple[str, list[str]]:
    """Marca trechos de texto colorido com a forma da cor (P1). Devolve (texto marcado, cores).
    Título colorido é estilo, não informação: fica de fora."""
    from .transformacoes import SIMBOLOS
    principais = [c for c in g if not c.papel and c.c.strip()]
    if principais and statistics.median(c.tam for c in principais) >= 1.15 * corpo:
        return _texto_linha(g), []
    # subtítulo curto, em negrito e todo de uma cor ("O que são", em laranja) também é estilo (04/11)
    # (06/11: até 110 letras: "2.1 Papel funcional da cerâmica no sistema multicamada", em azul, ganhava símbolo de cor)
    if (principais and len(principais) <= 110 and all(c.negrito for c in principais)
            and len({nome_da_cor(c.cor) for c in principais}) == 1):
        return _texto_linha(g), []
    # faixa de cabeçalho toda de uma cor, em MAIÚSCULAS ou com letras espaçadas ("F Í S I C A · 1ª SÉRIE"): estilo (07/12)
    if principais and len({nome_da_cor(c.cor) for c in principais}) == 1 and len(principais) <= 80:
        letras = [c.c for c in principais if c.c.isalpha()]
        texto_l = _texto_linha(g)
        if letras and (all(x.isupper() for x in letras) or re.search(r"(?:\b[^\W\d] ){3,}[^\W\d]\b", texto_l)):
            return texto_l, []
    # MARCADOR colorido no começo da linha é estilo, não informação: número da questão ("01" amarelo no selo
    # preto, "3."), letra de alternativa ("A)" azul, "(b)", "c."), bolinha de lista ("•", "–") (04/11; 07/12:
    # as letras azuis da lista de Física do 9º ano ganhavam "(■)" e legenda de cor)
    visiveis = [c for c in g if c.c.strip()][:5]
    cabeca = "".join(c.c for c in visiveis)
    m = re.match(r"\(?(?:\d{1,3}|[A-Za-z])[).:\-–]\)?|\(?[A-Za-z]\)|\d{1,3}(?![\d.,])|[•●▪■◦\-–]", cabeca)
    selo = visiveis[:len(m.group(0))] if m else []
    if selo and not all(nome_da_cor(c.cor) for c in selo if c.c.strip("().:-–")):
        selo = []
    if selo and len(selo) < len([c for c in g if c.c.strip()]):
        resto = [c for c in g if c.c.strip() and c not in selo]
        if not resto or nome_da_cor(resto[0].cor) != nome_da_cor(selo[0].cor):
            g = [Car(c.c, c.x0, c.x1, c.base, c.tam, c.fonte, (0, 0, 0), c.negrito, c.usado, c.papel, c.ancora)
                 if c in selo else c for c in g]
    usadas = []
    for c in g:
        if c.papel or not c.c.strip():
            continue
        nome = nome_da_cor(c.cor)
        if nome and nome not in usadas:
            usadas.append(nome)
    if not usadas:
        return _texto_linha(g), []
    # coloca o símbolo logo depois de cada trecho colorido
    marcado: list[Car] = []
    ativo = None
    for c in g:
        nome = nome_da_cor(c.cor) if c.c.strip() and not c.papel else ativo
        if ativo and nome != ativo:
            marcado.append(Car(f" ({SIMBOLOS.get(ativo, '■')}) ", c.x0, c.x0, c.base, c.tam))
        ativo = nome
        marcado.append(c)
    if ativo:
        u = g[-1]
        marcado.append(Car(f" ({SIMBOLOS.get(ativo, '■')})", u.x1, u.x1, u.base, u.tam))
    return _texto_linha(marcado), usadas


def _zonas_de_leitura(cars: list[Car], largura: float, corpo: float, barras: list | None = None,
                      verticais: list | None = None, caixas: list | None = None) -> list[list[Car]]:
    """Separa a página na ordem em que se lê: faixas de largura inteira e, onde houver, DUAS COLUNAS (primeiro a
    coluna da esquerda inteira, depois a da direita).

    Por que (02/11): nas listas em duas colunas o leitor juntava a linha 1 da questão 01 com a linha 1 da questão 05
    e o texto saía embaralhado. Como funciona:
    1. cada linha de base vira "pedaços" (texto separado por um buraco grande);
    2. o corredor entre as colunas é o ponto do meio da página (entre 30% e 70% da largura) que menos pedaços
       atravessam. De cima para baixo, um pedaço que atravessa o corredor (título, enunciado de largura inteira)
       separa as faixas;
    3. só vira duas colunas se houver pelo menos 3 pedaços de cada lado, lado a lado na altura. Texto de uma
       coluna só (o caso comum) não muda nada."""
    letras = [c for c in cars if c.c.strip()]
    if len(letras) < 40:
        return [cars]
    passo = 2.0
    xs = [largura * 0.3 + passo * k for k in range(int(largura * 0.4 / passo) + 1)]
    # pedaços: mesma linha de base, sem buraco maior que 1,5 letra
    pedacos = []
    for g in _linhas_de_base(cars):
        g = sorted(g, key=lambda c: c.x0)
        atual = [g[0]]
        for c in g[1:]:
            ant = atual[-1]
            # lacuna de completar ("eles ______ na biblioteca") é uma linha desenhada: o texto continua
            lacuna = any(bb.x0 <= ant.x1 + 3 and bb.x1 >= c.x0 - 3 and ant.base - 0.4 * c.tam <= bb.y <= ant.base + 0.6 * c.tam
                         for bb in (barras or []))
            if c.x0 - ant.x1 > 1.5 * max(corpo, c.tam) and not lacuna:
                pedacos.append(atual)
                atual = []
            atual.append(c)
        pedacos.append(atual)
    pedacos = [p for p in pedacos if any(c.c.strip() for c in p)] + [p for p in pedacos if not any(c.c.strip() for c in p)]
    caixa = [(min(c.x0 for c in p), min(c.topo for c in p), max(c.x1 for c in p), max(c.fundo for c in p), p)
             for p in pedacos]
    caixa.sort(key=lambda t: (t[1], t[0]))
    com_letra = [b for b in caixa if any(c.c.strip() for c in b[4])]
    # o corredor: o ponto do meio da página com MAIS pedaços lado a lado (um à esquerda e outro à direita, na mesma
    # altura) e menos pedaços atravessando. Só "o que menos atravessa" falhava quando a página tinha muito texto de
    # largura inteira e um "Associe" em duas colunas.
    alcance = []                                   # para cada pedaço da esquerda: até onde vai o vizinho da direita
    for p in com_letra:
        h = p[3] - p[1]
        dir_ = [q[0] for q in com_letra if q[0] > p[2] + 2 and
                _sobrepoe(p[1], p[3], q[1], q[3]) > 0.3 * min(h, q[3] - q[1])]
        if dir_:
            alcance.append((p[2], max(dir_)))

    def nota(x):
        lado = sum(1 for a, b in alcance if a <= x <= b)
        cruza = sum(1 for b in com_letra if b[0] < x < b[2])
        return (lado - cruza, -abs(x - largura / 2))
    meio = max(xs, key=nota)
    # de cima para baixo: quem atravessa o corredor é largura inteira e separa as faixas
    # pedaços na mesma altura de um que atravessa (o "LISTA" na ponta do cabeçalho) vão junto com ele
    cruzam = [b for b in caixa if b[0] < meio < b[2]]

    def na_linha_de_quem_cruza(b):
        return any(_sobrepoe(b[1], b[3], q[1], q[3]) > 0.5 * min(b[3] - b[1], q[3] - q[1]) for q in cruzam)

    def caixa_de(b):
        """Em que cartão desenhado (caixa larga de uma questão) o pedaço está; -1 se em nenhum."""
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        dentro = [k for k, (x0, y0, x1, y1) in enumerate(caixas or []) if x0 <= cx <= x1 and y0 <= cy <= y1]
        return min(dentro, key=lambda k: (caixas[k][3] - caixas[k][1])) if dentro else -1

    faixas, atual, linha_cheia = [], [], []
    for b in caixa:
        # texto de outro cartão (outra questão) nunca entra na mesma faixa
        if atual and caixa_de(b) != caixa_de(atual[-1]):
            faixas.append(atual)
            atual = []
        if b[0] < meio < b[2] or na_linha_de_quem_cruza(b):
            if atual:
                faixas.append(atual)
                atual = []
            linha_cheia.append(b)
        else:
            if linha_cheia:
                faixas.append(linha_cheia)
                linha_cheia = []
            atual.append(b)
    for resto in (linha_cheia, atual):
        if resto:
            faixas.append(resto)

    def e_tabela(itens):
        """Tabela: 3 linhas ou mais com 3 células ou mais, e as células começam nas MESMAS posições de uma linha
        para outra (as colunas da tabela). Lê linha por linha, sem dividir.
        Os anos no eixo de um gráfico também são 3 pedaços lado a lado, mas cada um começa num lugar diferente."""
        linhas = []
        for b in sorted(itens, key=lambda b: b[1]):
            for L in linhas:
                if _sobrepoe(b[1], b[3], L[0][1], L[0][3]) > 0.5 * min(b[3] - b[1], L[0][3] - L[0][1]):
                    L.append(b)
                    break
            else:
                linhas.append([b])
        # tabela desenhada: bordas verticais dos dois lados do corredor, na altura destes pedaços
        topo, fundo = min(b[1] for b in itens), max(b[3] for b in itens)
        bordas = [x for x, y0, y1 in (verticais or []) if y1 > topo and y0 < fundo]
        # e as linhas da tabela ATRAVESSAM o corredor (caixas de questão em duas colunas também têm bordas dos dois
        # lados, mas cada caixa fica do seu lado)
        # (uma linha de tabela costuma vir em pedaços, um por célula: junta os pedaços na mesma altura que se tocam)
        juntas: list[list[float]] = []
        for b in sorted((b for b in (barras or []) if topo - 4 <= b.y <= fundo + 4), key=lambda b: (round(b.y), b.x0)):
            if juntas and abs(juntas[-1][2] - b.y) < 1 and b.x0 <= juntas[-1][1] + 3:
                juntas[-1][1] = max(juntas[-1][1], b.x1)
            else:
                juntas.append([b.x0, b.x1, b.y])
        atravessam = [j for j in juntas if j[0] < meio - 20 and j[1] > meio + 20]
        if any(x < meio for x in bordas) and any(x > meio for x in bordas) and len(bordas) >= 4 and len(atravessam) >= 2:
            return True
        inicios = Counter(round(b[0] / 6) for L in linhas for b in L)
        fixas = {x for x, n in inicios.items() if n >= 3}
        # sem linhas desenhadas: célula em coluna fixa, pelo menos 2 de CADA lado do corredor, em 3 linhas ou mais
        # (um gráfico numa coluna, ao lado do texto da outra, tem rótulos de um lado só)
        def celulas_fixas(L, lado):
            return sum(1 for b in L if round(b[0] / 6) in fixas and (b[2] <= meio if lado == "esq" else b[0] >= meio))
        return sum(1 for L in linhas if celulas_fixas(L, "esq") >= 2 and celulas_fixas(L, "dir") >= 2) >= 3

    zonas: list[list[Car]] = []
    corrida: list[Car] = []                       # faixas de uma coluna seguidas ficam juntas
    for nf, itens in enumerate(faixas):
        esq = [b for b in itens if b[2] <= meio and any(c.c.strip() for c in b[4])]
        dir_ = [b for b in itens if b[0] >= meio and any(c.c.strip() for c in b[4])]
        divide = False
        if len(esq) >= 3 and len(dir_) >= 3 and not e_tabela(itens):
            ae, be = min(b[1] for b in esq), max(b[3] for b in esq)
            ad, bd = min(b[1] for b in dir_), max(b[3] for b in dir_)
            divide = min(be, bd) - max(ae, ad) > 0.3 * min(be - ae, bd - ad)
        if divide and nf + 1 < len(faixas):
            # rótulo curto ("QUESTÃO 04") abaixo do fim da outra coluna e colado na faixa larga seguinte:
            # pertence à faixa seguinte, não ao fim da coluna
            proxima = min(b[1] for b in faixas[nf + 1])
            for lado, outro in ((esq, dir_), (dir_, esq)):
                fundo_outro = max(b[3] for b in outro)
                for b in sorted(lado, key=lambda b: -b[1]):
                    curto = sum(1 for c in b[4] if c.c.strip()) <= 15     # "QUESTÃO 04", não um item da lista
                    if curto and b[1] > fundo_outro and proxima - b[3] < 2.5 * corpo:
                        itens.remove(b)
                        faixas[nf + 1].insert(0, b)
                        proxima = b[1]
                    else:
                        break
        if not divide:
            for b in itens:
                corrida.extend(b[4])
            continue
        if corrida:
            zonas.append(corrida)
            corrida = []
        zonas.append([c for b in itens if (b[0] + b[2]) / 2 < meio for c in b[4]])
        zonas.append([c for b in itens if (b[0] + b[2]) / 2 >= meio for c in b[4]])
    if corrida:
        zonas.append(corrida)
    return [z for z in zonas if z] or [cars]


def linhas_da_pagina(pg: Pagina, n: int) -> list[Linha]:
    cars = [c for c in pg.cars if c.c]
    if not cars:
        return []
    corpo = _corpo(cars)
    _negacoes(cars)                      # antes dos acentos: o traço do ≠ também é um "acento" combinante
    _compor_acentos(cars)
    _acentos(cars)
    _operadores_grandes(cars)
    usadas: set[int] = set()
    raizes = _raizes(cars, pg.barras, usadas, corpo)
    # a fração enxerga as raízes já montadas: √2 em cima de 2 (excentricidade √2/2) perdia o numerador (06/11)
    fracoes = _fracoes(cars + raizes, pg.barras, usadas, corpo, pg.largura, pg.verticais)
    lacunas = _lacunas([c for c in cars + raizes + fracoes if not c.usado], pg.barras, usadas, corpo)
    fracoes = fracoes + lacunas
    matrizes = _matrizes([c for c in cars + raizes + fracoes if not c.usado], corpo)
    vivos = [c for c in cars + raizes + fracoes + matrizes if not c.usado]
    # as colunas saem só das letras de tamanho normal; índice e expoente (letra pequena) vão para a zona da letra
    # mais perto. Antes, o "n" de (bₙ) e o "1" de a₁ formavam uma "coluna" própria e iam parar no fim do
    # parágrafo como "n 1 1" (06/11, prova de Matemática do ITA)
    grandes = [c for c in vivos if c.tam >= 0.88 * corpo or not c.c.strip()]
    pequenos = [c for c in vivos if not (c.tam >= 0.88 * corpo or not c.c.strip())]
    if len(grandes) >= 40 and pequenos:
        zonas = _zonas_de_leitura(grandes, pg.largura, corpo, pg.barras, pg.verticais, pg.caixas)
        dona = {id(c): k for k, z in enumerate(zonas) for c in z}
        visiveis = [c for c in grandes if c.c.strip()]
        for c in pequenos:
            perto = min(visiveis, key=lambda g: abs(g.cx - c.cx) + 2 * abs(g.base - c.base))
            zonas[dona[id(perto)]].append(c)
    else:
        zonas = _zonas_de_leitura(vivos, pg.largura, corpo, pg.barras, pg.verticais, pg.caixas)
    pg.zonas = [(min(c.x0 for c in z), min(c.topo for c in z), max(c.x1 for c in z), max(c.fundo for c in z))
                for z in zonas]
    todas: list[Linha] = []
    for iz, zona in enumerate(zonas):
        saida = []
        for texto, g in _montar_linhas(zona, corpo):
            principais = [c for c in g if not c.papel] or g
            texto_cor, cores = _cores_da_linha(g, corpo)
            if not texto_cor.strip():
                continue
            # lacuna grudada na palavra ("na______", "______,") ganha espaço; a vírgula e o ponto ficam colados
            texto_cor = re.sub(r"(?<=\w)(?=______)|(?<=______)(?=\w)", " ", texto_cor)
            saida.append(Linha(
                texto_cor, statistics.median(c.tam for c in principais),
                sum(c.negrito for c in principais) > len(principais) / 2,
                min(c.x0 for c in g), max(c.x1 for c in g),
                min(c.topo for c in g), max(c.fundo for c in g), n, cores, iz))
        saida.sort(key=lambda L: (L.topo, L.x0))
        # linhas que se sobrepõem na vertical e estão lado a lado (ex.: "a)" e a fração) viram uma só
        juntas: list[Linha] = []
        for L in saida:
            if juntas:
                J = juntas[-1]
                if _sobrepoe(J.topo, J.fundo, L.topo, L.fundo) > 0.45 * min(J.fundo - J.topo, L.fundo - L.topo):
                    esq, dir_ = (J, L) if J.x0 <= L.x0 else (L, J)
                    juntas[-1] = Linha(esq.texto + " " + dir_.texto, max(J.tam, L.tam), J.negrito and L.negrito,
                                       min(J.x0, L.x0), max(J.x1, L.x1), min(J.topo, L.topo), max(J.fundo, L.fundo),
                                       n, J.cores + [c for c in L.cores if c not in J.cores], iz)
                    continue
            juntas.append(L)
        todas.extend(juntas)
    return todas


def zona_do_ponto(pg: Pagina, x: float, y: float) -> int:
    """Em que pedaço da ordem de leitura fica uma imagem (pelo centro dela). Fora de todos: o mais próximo acima."""
    melhor, dist = 0, None
    for k, (x0, y0, x1, y1) in enumerate(pg.zonas):
        if x0 - 6 <= x <= x1 + 6 and y0 - 6 <= y <= y1 + 6:
            return k
        d = abs(x - (x0 + x1) / 2) + (0 if y >= y0 else 3 * (y0 - y))
        if x0 - 6 <= x <= x1 + 6 or dist is None:
            if dist is None or d < dist:
                melhor, dist = k, d
    return melhor


# ---------------------------------------------------------------- da marcação para HTML, MathML e fala

_SIMPLES = re.compile(r"⟦([\^_])\{((?:[^{}⟦⟧]|⟦[^⟧]*⟧)*)\}⟧")


def tem_matematica(texto: str) -> bool:
    return ABRE in texto


def _ler_grupo(s: str, i: int) -> tuple[str, int]:
    """Lê {…} balanceado a partir de s[i] == '{'. Devolve (conteúdo, posição depois de '}')."""
    if i >= len(s) or s[i] != "{":
        return "", i
    nivel, j = 0, i
    while j < len(s):
        if s[j] == "{":
            nivel += 1
        elif s[j] == "}":
            nivel -= 1
            if nivel == 0:
                return s[i + 1:j], j + 1
        j += 1
    return s[i + 1:], len(s)


def _partes(texto: str):
    """Divide em ("texto", s) e ("mat", conteúdo de ⟦…⟧), respeitando ⟦ ⟧ dentro de ⟦ ⟧."""
    i, inicio, nivel = 0, 0, 0
    while i < len(texto):
        ch = texto[i]
        if ch == ABRE:
            if nivel == 0 and i > inicio:
                yield "texto", texto[inicio:i]
            if nivel == 0:
                inicio = i + 1
            nivel += 1
        elif ch == FECHA and nivel:
            nivel -= 1
            if nivel == 0:
                yield "mat", texto[inicio:i]
                inicio = i + 1
        i += 1
    if inicio < len(texto):
        yield ("mat" if nivel else "texto"), texto[inicio:]


def _esc(t: str) -> str:
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _mathml_conteudo(s: str) -> str:
    """Mini-LaTeX (só o que o leitor produz) para MathML Core."""
    out: list[str] = []
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == ABRE:          # marcação aninhada: ⟦^{2}⟧ dentro de fração etc.
            j, nivel = i, 0
            while j < len(s):
                if s[j] == ABRE:
                    nivel += 1
                elif s[j] == FECHA:
                    nivel -= 1
                    if nivel == 0:
                        break
                j += 1
            interno = s[i + 1:j]
            if interno[:1] in "^_" and out:
                grupo, _ = _ler_grupo(interno, 1)
                base = out.pop()
                tag = "msup" if interno[0] == "^" else "msub"
                out.append(f"<{tag}>{base}<mrow>{_mathml_conteudo(grupo)}</mrow></{tag}>")
            else:
                out.append(_mathml_conteudo(interno))
            i = j + 1
            continue
        if ch == "\\":
            m = re.match(r"\\([a-z]+)", s[i:])
            cmd = m.group(1) if m else ""
            j = i + 1 + len(cmd)
            if cmd == "frac":
                a, j = _ler_grupo(s, j)
                b, j = _ler_grupo(s, j)
                out.append(f"<mfrac><mrow>{_mathml_conteudo(a)}</mrow><mrow>{_mathml_conteudo(b)}</mrow></mfrac>")
            elif cmd == "sqrt":
                a, j = _ler_grupo(s, j)
                out.append(f"<msqrt><mrow>{_mathml_conteudo(a)}</mrow></msqrt>")
            elif cmd == "mat":
                a, j = _ler_grupo(s, j)
                linhas = "".join("<mtr>" + "".join(f"<mtd>{_mathml_conteudo(cel.strip())}</mtd>" for cel in lin.split("&"))
                                 + "</mtr>" for lin in a.split("¦"))
                out.append(f"<mtable>{linhas}</mtable>")
            elif cmd in ("vec", "hat", "bar"):
                a, j = _ler_grupo(s, j)
                acento = {"vec": "→", "hat": "^", "bar": "¯"}[cmd]
                out.append(f'<mover accent="true"><mrow>{_mathml_conteudo(a)}</mrow><mo>{acento}</mo></mover>')
            else:
                out.append(f"<mi>{_esc(cmd)}</mi>")
            i = j
            continue
        if ch in "^_" and i + 1 < len(s) and s[i + 1] == "{" and out:
            grupo, j = _ler_grupo(s, i + 1)
            base = out.pop()
            tag = "msup" if ch == "^" else "msub"
            out.append(f"<{tag}>{base}<mrow>{_mathml_conteudo(grupo)}</mrow></{tag}>")
            i = j
            continue
        if ch.isspace():
            i += 1
            continue
        if ch.isdigit() or (ch in ",." and out and out[-1].startswith("<mn>")):
            m = re.match(r"\d+(?:[.,]\d+)?", s[i:])
            # "²", "³", "½" contam como algarismo para isdigit() mas não para \d; vírgula solta depois de número
            # também não casa: vira símbolo, nunca derruba a produção (07/12)
            out.append(f"<mn>{m.group(0)}</mn>" if m else f"<mo>{_esc(ch)}</mo>")
            i += len(m.group(0)) if m else 1
            continue
        if ch.isalpha():
            m = re.match(r"[^\W\d_]+", s[i:])
            if not m:                       # letra que \w não reconhece (alguns símbolos): vira identificador
                out.append(f"<mi>{_esc(ch)}</mi>")
                i += 1
                continue
            palavra = m.group(0)
            if len(palavra) > 1 and palavra.lower() in ("sen", "sin", "cos", "tg", "tan", "log", "ln", "lim", "mmc", "mdc"):
                out.append(f"<mi>{_esc(palavra)}</mi>")
                i += len(palavra)
            elif len(palavra) > 2:
                out.append(f"<mtext>{_esc(palavra)}</mtext>")
                i += len(palavra)
            else:
                out.append(f"<mi>{_esc(ch)}</mi>")
                i += 1
            continue
        out.append(f"<mo>{_esc(ch)}</mo>")
        i += 1
    return "".join(out)


def _fala_conteudo(s: str) -> str:
    """Como a expressão deve ser lida em voz alta (versão Ouvir)."""
    def troca(texto: str) -> str:
        texto = re.sub(r"\\frac", " FRAC ", texto)
        return texto
    out = []
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == ABRE:
            j, nivel = i, 0
            while j < len(s):
                if s[j] == ABRE:
                    nivel += 1
                elif s[j] == FECHA:
                    nivel -= 1
                    if nivel == 0:
                        break
                j += 1
            out.append(_fala_conteudo(s[i + 1:j]))
            i = j + 1
            continue
        if ch == "\\":
            m = re.match(r"\\([a-z]+)", s[i:])
            cmd = m.group(1) if m else ""
            j = i + 1 + len(cmd)
            if cmd == "frac":
                a, j = _ler_grupo(s, j)
                b, j = _ler_grupo(s, j)
                out.append(f" {_fala_conteudo(a)} sobre {_fala_conteudo(b)} ")
            elif cmd == "sqrt":
                a, j = _ler_grupo(s, j)
                out.append(f" raiz quadrada de {_fala_conteudo(a)}, ")
            elif cmd == "mat":
                a, j = _ler_grupo(s, j)
                linhas = a.split("¦")
                out.append(f" matriz com {len(linhas)} linhas: " + "; ".join(
                    f"linha {k}: " + ", ".join(_fala_conteudo(cel).strip() for cel in lin.split("&"))
                    for k, lin in enumerate(linhas, 1)) + ". ")
            elif cmd == "vec":
                a, j = _ler_grupo(s, j)
                out.append(f" vetor {_fala_conteudo(a)} ")
            elif cmd in ("hat", "bar"):
                a, j = _ler_grupo(s, j)
                out.append(f" {_fala_conteudo(a)} {'chapéu' if cmd == 'hat' else 'barra'} ")
            i = j
            continue
        if ch in "^_" and i + 1 < len(s) and s[i + 1] == "{":
            grupo, j = _ler_grupo(s, i + 1)
            g = _fala_conteudo(grupo).strip()
            if ch == "^":
                out.append(" ao quadrado " if g == "2" else " ao cubo " if g == "3" else f" elevado a {g} ")
            else:
                out.append(f" índice {g} ")
            i = j
            continue
        out.append({"−": " menos ", "-": " menos ", "+": " mais ", "=": " igual a ", "·": " vezes ", "×": " vezes ",
                    "÷": " dividido por ", "∫": " integral ", "∑": " somatório ", "≤": " menor ou igual a ",
                    "≥": " maior ou igual a ", "<": " menor que ", ">": " maior que ", "ρ": " rô ",
                    "π": " pi ", "θ": " teta ", "α": " alfa ", "β": " beta ", "∇": " nabla ", "∞": " infinito "}.get(ch, ch))
        i += 1
    return re.sub(r"\s+", " ", "".join(out))


def para_html(texto: str) -> str:
    """Texto com marcação ⟦…⟧ para HTML seguro (o resto é escapado)."""
    saida = []
    for tipo, parte in _partes(texto):
        if tipo == "texto":
            saida.append(_esc(parte))
            continue
        simples = re.fullmatch(r"([\^_])\{(.*)\}", parte, flags=re.S)
        if simples and "\\" not in simples.group(2) and ABRE not in simples.group(2):
            tag = "sup" if simples.group(1) == "^" else "sub"
            saida.append(f"<{tag}>{_esc(simples.group(2))}</{tag}>")
        else:
            fala = _esc(_fala_conteudo(parte).strip())
            try:
                conteudo = _mathml_conteudo(parte)
            except Exception:              # fórmula que não converte sai como texto, nunca derruba o material (07/12)
                conteudo = f"<mtext>{_esc(parte)}</mtext>"
            saida.append(f'<math aria-label="{fala}"><mrow>{conteudo}</mrow></math>')
    return "".join(saida)


FALA_OPERADOR = {"+": " mais ", "=": " igual a ", "−": " menos ", "×": " vezes ", "÷": " dividido por ",
                 "≤": " menor ou igual a ", "≥": " maior ou igual a ", "∫": " integral ", "·": " vezes ", "√": " raiz de ",
                 "⇒": " então ", "≈": " aproximadamente ", "≠": " diferente de "}


def para_fala(texto: str) -> str:
    saida = []
    for tipo, parte in _partes(texto):
        if tipo == "texto":
            # símbolos de conta fora da marcação também são lidos ("x² + y²")
            parte = "".join(FALA_OPERADOR.get(ch, ch) for ch in parte) if ABRE in texto or re.search(r"\d\s*[+=−×÷]\s*\d", parte) else parte
            saida.append(parte)
        else:
            saida.append(_fala_conteudo(parte))
    return re.sub(r"\s+", " ", "".join(saida)).strip()


_SOBRESCRITO = str.maketrans("0123456789+-−=()n", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁼⁽⁾ⁿ")
_SUBSCRITO = str.maketrans("0123456789+-−=()", "₀₁₂₃₄₅₆₇₈₉₊₋₋₌₍₎")


def _leitura_conteudo(s: str) -> str:
    out = []
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == ABRE:
            j, nivel = i, 0
            while j < len(s):
                nivel += s[j] == ABRE
                nivel -= s[j] == FECHA
                if nivel == 0:
                    break
                j += 1
            out.append(_leitura_conteudo(s[i + 1:j]))
            i = j + 1
            continue
        if ch == "\\":
            m = re.match(r"\\([a-z]+)", s[i:])
            cmd = m.group(1) if m else ""
            j = i + 1 + len(cmd)
            if cmd == "frac":
                a, j = _ler_grupo(s, j)
                b, j = _ler_grupo(s, j)
                a, b = _leitura_conteudo(a).strip(), _leitura_conteudo(b).strip()
                a = a if re.fullmatch(r"[\w²³⁰-⁹₀-₉.,√]+", a) else f"({a})"
                b = b if re.fullmatch(r"[\w²³⁰-⁹₀-₉.,√]+", b) else f"({b})"
                out.append(f"{a}/{b}")
            elif cmd == "sqrt":
                a, j = _ler_grupo(s, j)
                a = _leitura_conteudo(a).strip()
                out.append("√" + (a if re.fullmatch(r"\w+", a) else f"({a})"))
            elif cmd == "mat":
                a, j = _ler_grupo(s, j)
                out.append("[" + "; ".join(" ".join(_leitura_conteudo(c).strip() for c in lin.split("&"))
                                           for lin in a.split("¦")) + "]")
            elif cmd in ("vec", "hat", "bar"):
                a, j = _ler_grupo(s, j)
                marca = {"vec": "⃗", "hat": "̂", "bar": "̅"}[cmd]
                out.append(_leitura_conteudo(a).strip() + marca)
            i = j
            continue
        if ch in "^_" and i + 1 < len(s) and s[i + 1] == "{":
            grupo, j = _ler_grupo(s, i + 1)
            g = _leitura_conteudo(grupo).strip()
            tabela = _SOBRESCRITO if ch == "^" else _SUBSCRITO
            trocado = g.translate(tabela)
            if all(c != o or c in "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿ₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎°′″*" for c, o in zip(trocado, g)) and " " not in g:
                out.append(trocado)
            else:
                out.append(("^" if ch == "^" else "_") + (g if len(g) == 1 else f"({g})"))
            i = j
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def para_leitura(texto: str) -> str:
    """Fórmula em texto que qualquer pessoa lê, sem marcação: x⁴, a₁, √2, (α + β)/2, v⃗. Para mensagens e listas
    da revisão do professor, que não desenham MathML."""
    if ABRE not in texto:
        return texto
    saida = []
    for tipo, parte in _partes(texto):
        saida.append(parte if tipo == "texto" else _leitura_conteudo(parte))
    return "".join(saida)


def para_texto_simples(texto: str) -> str:
    """Sem marcação, para contar palavras e mandar para conferências (x^2 vira x2)."""
    return re.sub(r"[⟦⟧{}\\^_]|frac|sqrt|vec", " ", texto)


# ---------------------------------------------------------------- proteção para a IA

def proteger(texto: str) -> tuple[str, list[str]]:
    """Troca cada ⟦…⟧ por [M1], [M2]... antes de mandar para a IA; `restaurar` põe de volta."""
    guardados: list[str] = []
    saida = []
    for tipo, parte in _partes(texto):
        if tipo == "texto":
            saida.append(parte)
        else:
            guardados.append(f"{ABRE}{parte}{FECHA}")
            saida.append(f"[M{len(guardados)}]")
    return "".join(saida), guardados


def restaurar(texto: str, guardados: list[str]) -> str:
    def troca(m):
        k = int(m.group(1)) - 1
        return guardados[k] if 0 <= k < len(guardados) else m.group(0)
    return re.sub(r"\[M(\d+)\]", troca, texto)
