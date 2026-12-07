"""Braille: arquivo pronto para o Braille Fácil e uma prévia em braille para conferência.

Por que não "imprimir em braille" direto: no Brasil, a transcrição é feita pelos Centros de Apoio Pedagógico (CAP)
e pelo AEE no programa Braille Fácil (Instituto Benjamin Constant / NCE-UFRJ), que segue a Grafia Braille para a
Língua Portuguesa (MEC, 2018) e as Normas Técnicas para Produção de Textos em Braille. A PRISMA não substitui o
transcritor: ele poupa a digitação e a preparação do texto, e marca o que precisa da decisão de uma pessoa.

O arquivo segue as convenções do Braille Fácil (manual da versão 4.0):
- parágrafo = linhas terminadas por uma linha em branco;
- linha que começa com espaço não é juntada à anterior (listas, alternativas, tabelas);
- 10 espaços no começo centralizam (títulos);
- <*** ... ***> é anotação para o transcritor: aparece na tela, não é impressa;
- <P> quebra a página.
Imagens (Normas, 5.5): viram a descrição do professor, com uma anotação quando estão num exercício, porque a
descrição pode entregar a resposta; nesse caso o transcritor decide se faz o desenho em relevo.
Fórmulas: vão em texto linear e com anotação para conferir pelo Código Matemático Unificado (CMU).

A prévia em braille (Unicode) usa a tabela da Grafia Braille (2018), grau 1: alfabeto, letras com diacríticos,
sinal de maiúscula (46), de número (3456), pontuação e sinais acessórios. É só para conferir; quem imprime é o
Braille Fácil.
"""
from __future__ import annotations

import re
import unicodedata

from .modelo import Documento
from .modelo import n_de

# ---------- tabela (Grafia Braille para a Língua Portuguesa, MEC/SECADI 2018, cap. II) ----------

LETRAS = {
    "a": "1", "b": "12", "c": "14", "d": "145", "e": "15", "f": "124", "g": "1245", "h": "125", "i": "24", "j": "245",
    "k": "13", "l": "123", "m": "134", "n": "1345", "o": "135", "p": "1234", "q": "12345", "r": "1235", "s": "234",
    "t": "2345", "u": "136", "v": "1236", "w": "2456", "x": "1346", "y": "13456", "z": "1356",
    "á": "12356", "é": "123456", "í": "34", "ó": "346", "ú": "23456", "à": "1246",
    "â": "16", "ê": "126", "ô": "1456", "ã": "345", "õ": "246", "ç": "12346", "ü": "1256",
}
DIGITOS = {"1": "1", "2": "12", "3": "14", "4": "145", "5": "15", "6": "124", "7": "1245", "8": "125", "9": "24", "0": "245"}
PONTUACAO = {
    ",": "2", ";": "23", ":": "25", ".": "3", "?": "26", "!": "235", "-": "36", "–": "36 36", "—": "36 36",
    "(": "126", ")": "345", "[": "12356", "]": "23456", '"': "236", "“": "236", "”": "236", "'": "3", "’": "3",
    "*": "35", "/": "6 2", "+": "235", "=": "2356", "×": "236", "÷": "256", "%": "456 356", "$": "56", "°": "356",
    "→": "25 135", "←": "246 25", "&": "12346",
}
MAIUSCULA, NUMERO = "46", "3456"
INFERIORES = {"1": "2", "2": "23", "3": "25", "4": "256", "5": "26", "6": "235", "7": "2356", "8": "236", "9": "35", "0": "356"}


def _cela(pontos: str) -> str:
    valor = 0
    for p in pontos:
        valor |= 1 << (int(p) - 1)
    return chr(0x2800 + valor)


def _celas(sequencia: str) -> str:
    return "".join(_cela(p) for p in sequencia.split())


def para_braille(texto: str) -> str:
    """Texto comum -> braille Unicode (grau 1). Caractere sem tabela vira o sinal fundamental (123456).
    Nunca levanta erro: índices e expoentes (H₂O, m/s²) viram algarismos comuns; qualquer outro símbolo
    desconhecido vira a cela cheia, para o transcritor ver que ali há algo a conferir."""
    # ₂ ² ½ e afins: "isdigit" diz que são números, mas não estão na tabela. Viram os algarismos comuns.
    texto = "".join(unicodedata.normalize("NFKC", c) if (c.isdigit() and c not in DIGITOS) else c for c in texto)
    saida = []
    for palavra in re.split(r"(\s+)", texto):
        if not palavra or palavra.isspace():
            saida.append(" " if palavra else "")
            continue
        letras = [c for c in palavra if c.isalpha()]
        caixa_alta = len(letras) > 1 and all(c.isupper() for c in letras)
        if caixa_alta:
            saida.append(_celas(f"{MAIUSCULA} {MAIUSCULA}"))
        em_numero = False
        for i, c in enumerate(palavra):
            if c in DIGITOS:
                if not em_numero:
                    saida.append(_cela(NUMERO))
                    em_numero = True
                saida.append(_cela(DIGITOS[c]))
                continue
            if em_numero and c in ",." and i + 1 < len(palavra) and palavra[i + 1].isdigit():
                saida.append(_cela("2" if c == "," else "3"))           # vírgula decimal e ponto de milhar
                continue
            if c in "ºª" and saida and em_numero:
                # ordinal (Grafia, item 15): algarismos da 5ª série + a/o. Refaz os dígitos já escritos.
                k = len(saida)
                while k > 0 and saida[k - 1] != _cela(NUMERO):
                    k -= 1
                digitos = [d for d in palavra[:i] if d in DIGITOS][-(len(saida) - k):]
                saida[k:] = [_cela(INFERIORES[d]) for d in digitos]
                saida.append(_cela(LETRAS["o" if c == "º" else "a"]))
                em_numero = False
                continue
            if em_numero and c.isalpha() and c.lower() in "abcdefghij":
                saida.append(_cela("5"))                                # sinal de letra latina minúscula (item 16c)
            em_numero = False
            minuscula = c.lower()
            if minuscula in LETRAS:
                if c.isupper() and not caixa_alta:
                    saida.append(_cela(MAIUSCULA))
                saida.append(_cela(LETRAS[minuscula]))
            elif c in PONTUACAO:
                saida.append(_celas(PONTUACAO[c]))
            else:
                base = unicodedata.normalize("NFKD", c)[0]
                saida.append(_cela(LETRAS[base.lower()]) if base.lower() in LETRAS else _cela("123456"))
    return "".join(saida)


# ---------- arquivo para o Braille Fácil ----------

SIMBOLOS_COR = "▲●■◆★✚♥▼○◇▬"
EXERCICIO = re.compile(r"^\s*(\d+\s*[-.)]|quest[aã]o|exerc[ií]cio|atividade|responda|marque|observe)", re.I)


def _linear(texto: str) -> tuple[str, bool]:
    """Tira a marcação de fórmula (⟦…⟧) e os símbolos de cor. Devolve (texto, tinha_formula)."""
    from . import leitor_pdf
    tinha = "⟦" in texto
    if tinha:
        texto = leitor_pdf.para_fala(texto)
    texto = "".join(c for c in texto if c not in SIMBOLOS_COR)
    return re.sub(r"[ \t]+", " ", texto).strip(), tinha


def para_braille_facil(doc: Documento) -> str:
    linhas: list[str] = ["<*** Preparado pela PRISMA para o Braille Fácil. Confira as anotações antes de imprimir. ***>", "",
                         " " * 10 + _linear(doc.titulo)[0], ""]
    formulas = 0
    ultimo_era_exercicio = False

    def paragrafo(texto: str) -> None:
        nonlocal formulas
        t, f = _linear(texto)
        if not t:
            return
        if f:
            formulas += 1
            linhas.append("<*** Fórmula em texto: conferir e transcrever pelo Código Matemático Unificado (CMU). ***>")
        linhas.extend([t, ""])

    for b in doc.blocos:
        if b.tipo == "titulo":
            t, _ = _linear(b.texto)
            if b.nivel <= 1:
                linhas.extend([" " * 10 + t, ""])
            else:
                linhas.extend([t, ""])
            ultimo_era_exercicio = bool(EXERCICIO.match(b.texto))
        elif b.tipo == "paragrafo":
            paragrafo(b.texto)
            ultimo_era_exercicio = bool(EXERCICIO.match(b.texto)) or ultimo_era_exercicio
        elif b.tipo in ("lista", "etapas"):
            for k, item in enumerate(b.itens, 1):
                t, f = _linear(item)
                if f:
                    formulas += 1
                linhas.append(" " + (f"{k}. " if b.tipo == "etapas" else "") + t)
            linhas.append("")
        elif b.tipo == "quadro":
            linhas.append(_linear(b.texto)[0] + ":")
            linhas.extend(" " + _linear(x)[0] for x in b.itens)
            linhas.append("")
        elif b.tipo == "tabela":
            # tabela em braille: linha por linha, com o nome da coluna antes de cada dado (forma linear)
            linhas_t = [x.split("\t") for x in b.itens]
            nomes = linhas_t[0] if b.nivel >= 1 and linhas_t else []
            linhas.append("<*** Tabela em forma linear: cada linha da tabela traz o nome da coluna antes do dado. ***>")
            for lin in linhas_t[1 if nomes else 0:]:
                partes_l = [(f"{_linear(nomes[k])[0]}: " if k < len(nomes) and nomes[k] else "") + _linear(c)[0]
                            for k, c in enumerate(lin) if c]
                linhas.append(" " + "; ".join(partes_l) + ".")
            linhas.append("")
        elif b.tipo == "resposta":
            linhas.extend(["<*** Espaço para resposta no original: o aluno responde na reglete ou na máquina braille. ***>", ""])
        elif b.tipo == "imagem":
            if b.alt:
                if ultimo_era_exercicio:
                    linhas.append("<*** Imagem de exercício: a descrição pode entregar a resposta. Decida se faz o "
                                  "desenho em relevo (Normas Técnicas, 5.5). ***>")
                linhas.extend([f"Descrição da imagem: {b.alt}", ""])
            else:
                linhas.extend(["<*** Imagem sem descrição: peça ao professor antes de transcrever. ***>", ""])
    if formulas:
        linhas.insert(1, f"<*** {n_de(formulas, 'trecho', 'trechos')} com fórmula: conferir pelo CMU. ***>")
    return "\r\n".join(linhas).rstrip() + "\r\n"


def pagina_previa(doc: Documento, arquivo_txt: str) -> str:
    """Página para o professor e o CAP: baixar o .txt e ver a prévia em braille de cada parágrafo."""
    import html
    blocos = []
    for b in doc.blocos:
        textos = [b.texto] if b.tipo in ("titulo", "paragrafo") else list(b.itens) if b.tipo in ("lista", "etapas", "quadro") else \
            [x.replace("\t", "; ") for x in b.itens] if b.tipo == "tabela" else \
            [f"Descrição da imagem: {b.alt}"] if b.tipo == "imagem" and b.alt else []
        for t in textos:
            limpo, _ = _linear(t)
            if limpo:
                blocos.append(f'<div class="par"><p class="tinta">{html.escape(limpo)}</p>'
                              f'<p class="braille" lang="pt-BR" aria-hidden="true">{para_braille(limpo)}</p></div>')
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(doc.titulo)} · braille</title>
<style>
body {{ margin:0; background:#FBF7EE; color:#1E2235; font-family:'Atkinson Hyperlegible Next',Verdana,sans-serif; font-size:14pt; line-height:1.6; }}
main {{ max-width:60ch; margin:0 auto; padding:1.5rem 1rem 4rem; }}
h1 {{ color:#1F6FB2; font-size:1.6em; line-height:1.25; }}
.aviso {{ border:3px solid #1E2235; background:#F3EDDF; padding:.6rem 1rem; }}
.botao {{ display:inline-block; font-weight:700; padding:.5rem 1rem; border:3px solid #1E2235; background:#FFC93C; color:#1E2235; text-decoration:none; min-height:44px; }}
.par {{ border-bottom:2px solid #d8d0c0; padding:.4rem 0; }}
.tinta {{ margin:.2rem 0; }}
.braille {{ margin:.2rem 0 .6rem; font-size:1.6em; letter-spacing:.08em; word-break:break-all; }}
.pular {{ position:absolute; left:-999px; }} .pular:focus {{ left:1rem; top:1rem; background:#fff; padding:.5rem; }}
</style></head><body><a class="pular" href="#conteudo">Pular para o conteúdo</a><main id="conteudo">
<h1>{html.escape(doc.titulo)}: braille</h1>
<p class="aviso">Este arquivo é para o Centro de Apoio Pedagógico (CAP) ou o AEE. Abra o .txt no <strong>Braille Fácil</strong>:
ele transcreve, formata a página e imprime. As linhas entre &lt;*** e ***&gt; são anotações para o transcritor e não
são impressas. Fórmulas e imagens de exercício precisam da decisão de uma pessoa.</p>
<p><a class="botao" href="{html.escape(arquivo_txt)}" download>Baixar o arquivo para o Braille Fácil (.txt)</a></p>
<h2>Prévia em braille (grau 1), para conferência</h2>
<div class="par"><p class="tinta"><strong>{html.escape(_linear(doc.titulo)[0])}</strong></p><p class="braille" aria-hidden="true">{para_braille(_linear(doc.titulo)[0])}</p></div>
{''.join(blocos)}
</main></body></html>
"""
