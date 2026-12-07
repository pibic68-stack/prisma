"""Tipografia das versões: deixa o material bonito de ler, para todos (pedido do time, 04/11).

O que este arquivo faz, sem IA e sem mudar o conteúdo:
- **Fórmulas com cara de LaTeX**: "a = F/m = 12/4 = 3 m/s²" vira MathML, com fração em pé, letra de variável em
  itálico e unidade em pé. O leitor de tela continua lendo a fórmula (MathML é acessível) e o Ouvir lê o texto.
- **Questões**: "01) Enunciado" e "A) alternativa" viram um cartão com selo do número e as alternativas em caixas.
- **Caixas**: parágrafo que começa com "Exemplo:", "Atenção:", "Dica:"… vira uma caixa com rótulo, como os
  quadros de definição e exemplo de um livro.

Regra de ouro: na dúvida, NÃO mexe. Uma fórmula só é desenhada quando tem sinal de igual (ou ≈, ≤, ⇒…) e nada
de palavra no meio. O texto fica exatamente o mesmo; muda só o desenho.
"""
from __future__ import annotations

import html
import re

from . import leitor_pdf

# ---------------------------------------------------------------- fórmulas

UNIDADES = {
    "m", "cm", "mm", "km", "s", "min", "h", "g", "kg", "mg", "t", "N", "J", "kJ", "W", "kW", "kWh", "Wh", "V", "kV",
    "mV", "A", "mA", "Ω", "kΩ", "C", "μC", "nC", "F", "μF", "K", "mol", "L", "mL", "Pa", "kPa", "atm", "Hz", "cal",
    "kcal", "T", "lx", "dB", "rad", "M", "°C", "°F", "eV", "R$", "km/h", "m/s", "%",
}
FUNCOES = {"sen", "cos", "tg", "tan", "log", "ln", "sin", "cotg", "sec", "cossec", "lim", "máx", "mín", "max", "min"}
RELACOES = set("=≈≠≤≥<>⇒⇔→≅≡∝")
OPERADORES = set("+-−·×÷/±*")
SOBRESCRITOS = "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺"
SUBSCRITOS = "₀₁₂₃₄₅₆₇₈₉ₐₑₒₓᵢⱼₖₗₘₙₚₛₜ"
CONECTIVOS = {"a", "e", "o", "é", "à", "ou", "y"}   # "y" fica de fora só quando é palavra (espanhol): raro

_TOKEN = re.compile(
    r"(?P<num>\d+(?:[.,]\d+)*°?[" + SOBRESCRITOS + r"]*)"
    r"|(?P<pal>[^\W\d_][^\W\d_]*[" + SOBRESCRITOS + SUBSCRITOS + r"]*)"
    r"|(?P<op>[=≈≠≤≥<>⇒⇔→≅≡∝+\-−·×÷/±*])"
    r"|(?P<abre>[(\[])|(?P<fecha>[)\]])"
    r"|(?P<esp>\s+)"
    r"|(?P<outro>.)", re.S)


def _tokens(texto: str) -> list[tuple[str, str]]:
    """(tipo, texto). A marcação ⟦…⟧ do leitor de PDF vira um token "marca" inteiro."""
    saida: list[tuple[str, str]] = []
    for tipo, parte in leitor_pdf._partes(texto):
        if tipo != "texto":
            saida.append(("marca", parte))
            continue
        for m in _TOKEN.finditer(parte):
            saida.append((m.lastgroup, m.group()))
    return saida


def _papel(tok: tuple[str, str]) -> str:
    """O que o token é dentro de uma conta: var, num, unid, func, rel, op, abre, fecha, esp, marca ou fim."""
    tipo, t = tok
    if tipo == "pal":
        base = t.rstrip(SOBRESCRITOS + SUBSCRITOS)
        if base in FUNCOES:
            return "func"
        if len(base) == 1:
            return "var"
        if base in UNIDADES:
            return "unid"
        return "fim"
    if tipo == "op":
        return "rel" if t in RELACOES else "op"
    if tipo == "outro":
        return "unid" if t in "%°" else "fim"
    if tipo == "pal" and t[:1] in "ªº":
        return "fim"                          # "3ª" é ordinal, não expoente
    return tipo


def _trechos_de_conta(toks: list[tuple[str, str]]) -> list[tuple[int, int]]:
    """Intervalos [i, j) de tokens que formam uma conta com sinal de relação."""
    papeis = [_papel(t) for t in toks]
    # símbolo de elemento colado num sinal ("Na = 23", "Cl = 35,5") também é letra de conta
    for k, (tipo, t) in enumerate(toks):
        if papeis[k] == "fim" and tipo == "pal" and re.fullmatch(r"[A-Z][a-z]", t):
            depois = next((papeis[x] for x in range(k + 1, len(toks)) if papeis[x] != "esp"), "")
            if depois == "rel":
                papeis[k] = "var"
    trechos: list[tuple[int, int]] = []
    i = 0
    while i < len(toks):
        if papeis[i] != "rel" or (trechos and i < trechos[-1][1]):
            i += 1
            continue
        a = i
        while a > 0 and papeis[a - 1] not in ("fim",):
            a -= 1
        b = i + 1
        while b < len(toks) and papeis[b] not in ("fim",):
            b += 1
        # letra sozinha que é palavra em português ("e", "a", "o") fecha a conta, a não ser que esteja colada
        # num sinal ("a = F/m" é conta; "Pₓ = … e Pᵧ = …" são duas)
        def conectivo(k: int) -> bool:
            if papeis[k] != "var" or toks[k][1].lower() not in CONECTIVOS:
                return False
            # "a" com índice colado (a₁ = b₁ = 4, ITA 2024) é letra de conta, não o artigo (06/12)
            if k + 1 < len(toks) and toks[k + 1][0] == "marca" and toks[k + 1][1].startswith(("_", "^")):
                return False
            viz = [papeis[x] for x in (k - 2, k - 1, k + 1, k + 2) if 0 <= x < len(toks) and papeis[x] != "esp"]
            antes = next((papeis[x] for x in range(k - 1, -1, -1) if papeis[x] != "esp"), "")
            depois = next((papeis[x] for x in range(k + 1, len(toks)) if papeis[x] != "esp"), "")
            return antes not in ("rel", "op") and depois not in ("rel", "op") and bool(viz)
        for k in range(i - 1, a - 1, -1):
            if conectivo(k):
                a = k + 1
                break
        for k in range(i + 1, b):
            if conectivo(k):
                b = k
                break
        # tira espaço, sinal solto e parêntese sem par das pontas
        while a < b and papeis[a] in ("esp", "op", "rel", "fecha"):
            a += 1
        while b > a and papeis[b - 1] in ("esp", "op", "rel", "abre"):
            b -= 1
        trecho = papeis[a:b]
        lados = "".join(toks[k][1] for k in range(a, b))
        relacao = any(p == "rel" for p in trecho)
        conta = sum(p in ("var", "num", "marca") for p in trecho) >= 2
        par = lados.count("(") + lados.count("[") == lados.count(")") + lados.count("]")
        # equação química (H₂ + O₂ → H₂O) já fica bonita como texto; e sem símbolo de elemento, ela quebraria
        quimica = any(c in SUBSCRITOS for c in lados) and any(c in "→⇌⇒" for c in lados)
        if relacao and conta and par and not quimica and not re.fullmatch(r"[\d\s=]+", lados):
            trechos.append((a, b))
        i = max(b, i + 1)
    return trechos


def _esc(t: str) -> str:
    return html.escape(t, quote=True)


def _letras_pequenas(t: str) -> tuple[str, str, str]:
    """"x²" → ("x", "2", ""); "H₂" → ("H", "", "2")."""
    base = t.rstrip(SOBRESCRITOS + SUBSCRITOS)
    resto = t[len(base):]
    sup = "".join("0123456789-+"[SOBRESCRITOS.index(c)] for c in resto if c in SOBRESCRITOS)
    sub = "".join(("0123456789aeoxijklmnpst"[SUBSCRITOS.index(c)]) for c in resto if c in SUBSCRITOS)
    return base, sup, sub


def _com_indices(nucleo: str, sup: str, sub: str) -> str:
    if sup and sub:
        return f"<msubsup>{nucleo}<mn>{_esc(sub)}</mn><mn>{_esc(sup)}</mn></msubsup>"
    if sup:
        return f"<msup>{nucleo}<mn>{_esc(sup)}</mn></msup>"
    if sub:
        return f"<msub>{nucleo}<mi>{_esc(sub)}</mi></msub>"
    return nucleo


def _mathml(toks: list[tuple[str, str]]) -> str:
    """Tokens de uma conta → MathML. Fração em pé só entre duas peças simples ("F/m", "12/4").
    Unidade depois de número ("3 m/s²") fica em pé e junta, sem virar fração."""
    pecas: list[list] = []          # [tipo, mathml]: tipo = "atomo", "op", "unid"
    k = 0
    ultimo_num = False
    while k < len(toks):
        tipo, t = toks[k]
        papel = _papel(toks[k])
        if papel == "fim" and tipo == "pal":
            papel = "var"                     # símbolo de elemento ("Na") aceito pela conta
        if papel == "esp":
            k += 1
            continue
        # unidade logo depois de número: junta "kg·m/s²" num texto só
        if ultimo_num and papel in ("var", "unid") and (t.rstrip(SOBRESCRITOS) in UNIDADES or t in "%°"):
            j, partes = k, []
            while j < len(toks):
                pj, tj = _papel(toks[j]), toks[j][1]
                if pj in ("var", "unid") and (tj.rstrip(SOBRESCRITOS) in UNIDADES or tj in "%°"):
                    partes.append(tj)
                elif pj == "op" and tj in "·/" and j + 1 < len(toks) and _papel(toks[j + 1]) in ("var", "unid"):
                    partes.append(tj)
                elif pj == "esp" and not partes:
                    pass
                else:
                    break
                j += 1
            pecas.append(["unid", f'<mspace width="0.25em"/><mtext>{_esc("".join(partes))}</mtext>'])
            k, ultimo_num = j, False
            continue
        ultimo_num = False
        if papel == "num":
            base, sup, _ = _letras_pequenas(t)
            pecas.append(["atomo", _com_indices(f"<mn>{_esc(base)}</mn>", sup, "")])
            ultimo_num = True
        elif papel == "var":
            base, sup, sub = _letras_pequenas(t)
            pecas.append(["atomo", _com_indices(f"<mi>{_esc(base)}</mi>", sup, sub)])
        elif papel == "func":
            pecas.append(["op", f'<mi>{_esc(t)}</mi><mo>&#x2061;</mo><mspace width="0.2em"/>'])
        elif papel == "unid":
            pecas.append(["unid", f"<mtext>{_esc(t)}</mtext>"])
        elif papel == "marca":
            simples = re.fullmatch(r"([\^_])\{(.*)\}", t, flags=re.S)
            if simples and pecas and pecas[-1][0] == "atomo" and "\\" not in simples.group(2):
                tag = "msup" if simples.group(1) == "^" else "msub"
                dentro = simples.group(2)
                filho = f"<mn>{_esc(dentro)}</mn>" if dentro.isdigit() else f"<mi>{_esc(dentro)}</mi>"
                pecas[-1][1] = f"<{tag}>{pecas[-1][1]}{filho}</{tag}>"
            else:
                pecas.append(["atomo", f"<mrow>{leitor_pdf._mathml_conteudo(t)}</mrow>"])
        elif papel in ("rel", "op"):
            simbolo = {"-": "−", "*": "·"}.get(t, t)
            pecas.append(["op" if t != "/" else "barra", f"<mo>{_esc(simbolo)}</mo>"])
        elif papel == "abre":
            pecas.append(["abre", f"<mo>{_esc(t)}</mo>"])
        elif papel == "fecha":
            pecas.append(["fecha", f"<mo>{_esc(t)}</mo>"])
        k += 1
    # grupos entre parênteses viram um átomo só (para "(a+b)/2")
    pilha: list[int] = []
    p = 0
    while p < len(pecas):
        if pecas[p][0] == "abre":
            pilha.append(p)
        elif pecas[p][0] == "fecha" and pilha:
            a = pilha.pop()
            junto = "".join(x[1] for x in pecas[a:p + 1])
            pecas[a:p + 1] = [["atomo", f"<mrow>{junto}</mrow>"]]
            p = a
        p += 1
    # fração: átomo / átomo
    p = 1
    while p < len(pecas) - 1:
        if pecas[p][0] == "barra" and pecas[p - 1][0] == "atomo" and pecas[p + 1][0] == "atomo":
            pecas[p - 1:p + 2] = [["atomo", f"<mfrac>{pecas[p - 1][1]}{pecas[p + 1][1]}</mfrac>"]]
        else:
            p += 1
    return "".join(x[1] for x in pecas)


FALA = {"=": " igual a ", "≈": " aproximadamente ", "≠": " diferente de ", "≤": " menor ou igual a ",
        "≥": " maior ou igual a ", "<": " menor que ", ">": " maior que ", "⇒": " então ", "→": " vai para ",
        "+": " mais ", "−": " menos ", "-": " menos ", "·": " vezes ", "×": " vezes ", "÷": " dividido por ",
        "/": " sobre ", "±": " mais ou menos ", "²": " ao quadrado", "³": " ao cubo", "°": " graus"}


def _fala(trecho: str) -> str:
    """Como a conta é dita (rótulo para o leitor de tela): "a = F/m" → "a igual a F sobre m"."""
    texto = leitor_pdf.para_fala(trecho)
    texto = "".join(FALA.get(c, c) for c in texto)
    return re.sub(r"\s+", " ", texto).strip()


def realcar(texto: str) -> str:
    """Texto do material → HTML, com as contas desenhadas como fórmula. Sem conta, é igual a `para_html`."""
    toks = _tokens(texto)
    trechos = _trechos_de_conta(toks)
    if not trechos:
        return leitor_pdf.para_html(texto)
    saida, ant = [], 0

    def original(i: int, j: int) -> str:
        return "".join(f"{leitor_pdf.ABRE}{t}{leitor_pdf.FECHA}" if tp == "marca" else t for tp, t in toks[i:j])

    for a, b in trechos:
        saida.append(leitor_pdf.para_html(original(ant, a)))
        fala = _esc(_fala(original(a, b)))
        saida.append(f'<math class="conta" aria-label="{fala}"><mrow>{_mathml(toks[a:b])}</mrow></math>')
        ant = b
    saida.append(leitor_pdf.para_html(original(ant, len(toks))))
    return "".join(saida)


def so_formula(texto: str) -> bool:
    """O parágrafo inteiro é uma conta (vai em destaque, centralizado, como equação de livro)?"""
    limpo = texto.strip().rstrip(".;,")
    if not limpo or len(limpo) > 80:
        return False
    toks = _tokens(limpo)
    trechos = _trechos_de_conta(toks)
    if len(trechos) != 1:
        return False
    a, b = trechos[0]
    return all(_papel(t) == "esp" for t in toks[:a] + toks[b:])


# ---------------------------------------------------------------- questões e caixas

# "Questão 3.", "Exercício 2 –", "3)" ou "3." no começo. Número seguido só de espaço ("1 cantil pleno", "10 questões")
# não é questão (06/11: um checklist com "1 porta cantil" virava cartões de "Questão")
QUESTAO = re.compile(r"^\s*(?:(?:quest[ãa]o|exerc[íi]cio|problema)\s*(\d{1,2})\s*(?:-\s*\)|[).:–-])?|(\d{1,2})\s*(?:-\s*\)|[).:–-]))"
                     r"\s*(?=\S)(.*)$", re.I | re.S)
ALTERNATIVA = re.compile(r"^\s*\(?([A-Ea-e])\)\s+(.+)$", re.S)
PARENTESES_VAZIO = re.compile(r"^\s*\(\s*([VFvf]?)\s*\)\s+(.+)$", re.S)

CAIXAS = [
    # (tipo, rótulo mostrado, começos aceitos)
    ("definicao", "Definição", ("definição", "conceito")),
    ("exemplo", "Exemplo", ("exemplo", "exemplos", "exercício resolvido", "resolução", "veja")),
    ("atencao", "Atenção", ("atenção", "importante", "cuidado", "observação", "obs", "nota")),
    ("dica", "Dica", ("dica", "lembre", "lembre-se", "curiosidade", "você sabia", "saiba mais")),
    ("dado", "Dados", ("dado", "dados", "massas molares", "use", "considere")),
]


def numero_de_questao(texto: str) -> tuple[str, str] | None:
    """"01) Enunciado" → ("01", "Enunciado"). Ano ("1789 foi…") e "2ª Lei" não contam."""
    m = QUESTAO.match(texto)
    if not m or len(m.group(3)) < 8:
        return None
    resto, numero = m.group(3), m.group(1) or m.group(2)
    if re.match(r"^[ªº°%]", resto) or re.match(r"^(kg|g|m|cm|km|s|h|N|J|W|V|°C|mol|L|anos?|dias?|horas?)\b", resto):
        return None
    return numero, resto


PEDE_ITENS = re.compile(r"\b(calcule|determine|responda|explique|descreva|justifique|classifique|compare|cite|"
                        r"escreva|construa|esboce|desenhe|represente|identifique|indique|encontre|obtenha|resolva|"
                        r"mostre|demonstre|analise|complete|relacione|associe|converta|expresse)\b", re.I)
PEDE_ESCOLHA = re.compile(r"\b(assinale|marque a|alternativa|op[çc][ãa]o (correta|certa)|est[áa] corret|"
                          r"[ée] (igual a|de)?\s*:?$|vale:?$|ser[áa]:?$|corresponde)", re.I)


def pede_itens(enunciado: str, itens: list[str]) -> bool:
    """"Calcule: a) o deslocamento; b) a velocidade" são ITENS de uma questão aberta, não alternativas de marcar.
    Sinais: o enunciado pede uma ação (calcule, explique…) e não pede para escolher; ou os itens são frases que
    terminam em ";" ou "?" (07/12: a lista de Física do 1º ano virava questão de marcar com "a) o deslocamento")."""
    texto = enunciado or ""
    if PEDE_ESCOLHA.search(texto.strip()):
        return False
    terminam = sum(1 for x in itens if x.rstrip().endswith((";", "?"))) >= max(1, len(itens) - 1)
    return bool(PEDE_ITENS.search(texto)) or terminam


def alternativas_na_linha(texto: str) -> list[tuple[str, str]]:
    """"A) 6/10 B) 5/3 C) 3/10" → [("A", "6/10"), ("B", "5/3"), ("C", "3/10")]. Só com letras em sequência."""
    marcas = list(re.finditer(r"(?:^|\s)\(?([A-Ea-e])\)\s", texto))
    if not marcas or marcas[0].start() > 1:
        return []
    usadas = [marcas[0]]
    for m in marcas[1:]:
        if ord(m.group(1)) == ord(usadas[-1].group(1)) + 1:
            usadas.append(m)
    if len(usadas) < 2:
        return []
    saida = []
    for k, m in enumerate(usadas):
        fim = usadas[k + 1].start() if k + 1 < len(usadas) else len(texto)
        resto = texto[m.end():fim].strip()
        if not resto:
            return []
        saida.append((m.group(1), resto))
    return saida


def alternativa(texto: str) -> tuple[str, str] | None:
    m = ALTERNATIVA.match(texto)
    return (m.group(1), m.group(2)) if m else None


def caixa(texto: str) -> tuple[str, str, str] | None:
    """"Exemplo: num ônibus…" → ("exemplo", "Exemplo", "num ônibus…")."""
    m = re.match(r"^\s*([^\W\d_][^:?!.]{0,22}?)\s*([:?!])\s+(.+)$", texto, re.S)
    if not m:
        return None
    comeco = m.group(1).strip().lower()
    for tipo, rotulo, comecos in CAIXAS:
        if comeco in comecos:
            nome = m.group(1).strip()
            # o rótulo do próprio material vale ("Exercício resolvido", "Você sabia?")
            nome = (nome[0].upper() + nome[1:]) + ("" if m.group(2) == ":" else m.group(2))
            return tipo, nome or rotulo, m.group(3)
    return None
