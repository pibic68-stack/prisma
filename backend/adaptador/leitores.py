"""Leitores: transformam o arquivo da aula (.txt, .pdf, .pptx, vídeo/áudio) num `Documento`.

Bibliotecas externas só são importadas quando o tipo de arquivo aparece,
então dá para usar .txt sem instalar nada.
"""
from __future__ import annotations

import logging
import json
import re
from collections import Counter
from pathlib import Path

from . import tipografia
from .modelo import Bloco, Documento

logging.getLogger("pdfminer").setLevel(logging.ERROR)   # avisos de fonte do pdfminer não interessam ao professor

EXT_TEXTO = {".txt", ".md"}
EXT_PDF = {".pdf"}
EXT_PPT = {".pptx"}
EXT_MIDIA = {".mp4", ".mkv", ".mov", ".webm", ".mp3", ".wav", ".m4a", ".ogg"}
EXT_FOTO = {".jpg", ".jpeg", ".png", ".webp"}           # foto de caderno, lousa ou página (07/12)

MARCA_LISTA = re.compile(r"^\s*(?:[-•–*▪●○◦‣⁃■□➢✓])\s+(.*)$")
MARCA_NUMERO = re.compile(r"^\s*(?:\d{1,2}|[a-z])[.)]\s+(.*)$", re.I)
NOME_DE_ARQUIVO = re.compile(r".*\.(png|jpe?g|gif|bmp|tiff?|svg|emf|wmf|webp)$", re.I)


def ler(caminho: Path, pasta_trabalho: Path, modelo_audio: str = "small", ia=None) -> Documento:
    """Escolhe o leitor pela extensão. Imagens extraídas vão para pasta_trabalho/imagens."""
    caminho = Path(caminho)
    ext = caminho.suffix.lower()
    if ext in EXT_TEXTO:
        doc = _ler_texto(caminho)
    elif ext in EXT_PDF:
        doc = _ler_pdf(caminho, pasta_trabalho)
        if ia is not None and any("foto das páginas" in p for p in doc.pendencias):
            doc = _ler_escaneado(doc, pasta_trabalho, ia)
    elif ext in EXT_PPT:
        doc = _ler_pptx(caminho, pasta_trabalho)
    elif ext in EXT_MIDIA:
        doc = _ler_midia(caminho, modelo_audio, ia)
    elif ext in EXT_FOTO:
        doc = _ler_foto(caminho, pasta_trabalho, ia)
    else:
        raise ValueError(
            f"Formato não suportado: {ext}. Use .pdf, .pptx, .txt, foto (.jpg, .png), .mp4 ou .mp3."
        )
    doc.origem = caminho.name
    doc.blocos = normalizar_enumeracao(doc.blocos)
    _titulo_de_serie(doc)
    # subtítulo em maiúsculas ("MATEMÁTICA") fica como frase comum: o Manual pede sem maiúsculas (06/11)
    for b in doc.blocos:
        if b.tipo == "titulo" and b.texto and ABRE_MARCA not in b.texto:
            b.texto = sem_caixa_alta(b.texto)
    return doc


ABRE_MARCA = "⟦"


# ---------- numeração de questões e alternativas, para qualquer formato (07/12) ----------
# Cada editor numera de um jeito: "1)", "1.", "01 –", "Questão 1", "01 Texto" (sem pontuação), "01" sozinho numa
# linha e o enunciado na de baixo; alternativas "a)", "(A)", "a.", "A –". A PRISMA só cria os cartões de questão
# (e as partes do "um pedaço por vez") para o que ela reconhece como questão. Aqui o formato do arquivo vira o
# formato que o resto da PRISMA conhece ("01) …", "a) …"). A decisão é pela SEQUÊNCIA do documento inteiro
# (1, 2, 3…; a, b, c…), nunca por uma linha solta: "1 kg de farinha" ou "A Terra gira" não viram questão.
NUMERO_NU = re.compile(r"^\s*(\d{1,2})\s+(?=[A-ZÀ-ÖØ-Ýa-zà-öø-ý(“\"¿])")
NUMERO_SO = re.compile(r"^\s*(?:quest[ãa]o\s*)?(\d{1,2})\s*[).:\-–]?\s*$", re.I)
LETRA_OUTRA = re.compile(r"^\s*\(?([a-eA-E])\s*[.\-–]\s+(?=\S)")


def _em_sequencia(nums: list[int]) -> bool:
    if len(nums) < 2 or nums[0] > 2:
        return False
    passos = sum(1 for a, b in zip(nums, nums[1:]) if b == a + 1)
    return passos >= max(1, round(0.7 * (len(nums) - 1)))


def _letras_em_sequencia(letras: list[str]) -> bool:
    return len(letras) >= 2 and letras[0].lower() == "a" and all(
        ord(b.lower()) == ord(a.lower()) + 1 for a, b in zip(letras, letras[1:]))


LETRA_SOLTA = r"[^\W\d_ªº]"
ESPACADAS = re.compile(rf"(?<!{LETRA_SOLTA})(?:{LETRA_SOLTA} ){{3,}}{LETRA_SOLTA}(?!{LETRA_SOLTA})")


def juntar_letras_espacadas(texto: str) -> str:
    """"F Í S I C A · 1 ª S É R I E – E M" → "FÍSICA · 1ª SÉRIE – EM" (letras espaçadas de enfeite, que o leitor de
    tela soletra). Só mexe na linha que tem um trecho com 4 letras soltas seguidas: "a e o" numa frase fica."""
    if not texto:
        return texto
    # só MAIÚSCULAS: "Marque a e b ou c e d." não pode virar "aeb ou ced"
    corridas = [c for c in re.findall(rf"(?<!{LETRA_SOLTA})(?:{LETRA_SOLTA} )+{LETRA_SOLTA}(?!{LETRA_SOLTA})", texto)
                if c.replace(" ", "").isupper()]
    # "9 º A N O – E F": nenhuma corrida de 4, mas duas corridas somando 5 letras soltas também é enfeite
    if not (any(len(c.split()) >= 4 for c in corridas) or (len(corridas) >= 2 and sum(len(c.split()) for c in corridas) >= 5)):
        return texto
    texto = re.sub(r"(\d) ([ªº°])", r"\1\2", texto)
    return re.sub(rf"(?<!{LETRA_SOLTA})(?:{LETRA_SOLTA} )+{LETRA_SOLTA}(?!{LETRA_SOLTA})",
                  lambda m: m.group(0).replace(" ", "") if m.group(0).replace(" ", "").isupper() else m.group(0), texto)


# número SOZINHO na linha ("08") é ambíguo: pode ser a questão 8 (gabarito, lista com o número num selo). Só conta
# como página com a palavra "página", "3/12", "3 de 12" ou entre traços ("– 4 –") (07/12: o "08" do gabarito sumia)
PAGINA = re.compile(r"(?i)\bp[áa]g(?:ina|\.)?\s*\d+(?:\s*(?:de|/)\s*\d+)?\b|^\s*\d+\s*(?:de|/)\s*\d+\s*$|^\s*[-–]\s*\d{1,3}\s*[-–]\s*$")
FICHA = re.compile(r"(?i)\b(nome|data|turma|n[ºo°]\.?|aluno\(?a?\)?|professor\(?a?\)?)\s*:")


def _tirar_rodapes(blocos: list[Bloco]) -> list[Bloco]:
    """Rodapé e cabeçalho que se repetem a cada página (07/12, partitura de 12 páginas):
    - número de página ("Página 1 de 12", "3/12", "– 4 –") sai, junto com o resto da mesma linha de rodapé;
    - a faixa "Nome: ___ Data: ___" repetida fica só na primeira vez;
    - linha curta IGUAL (tirando os números) que aparece 3 vezes ou mais E tinha número de página sai também.
    Instrução repetida de propósito ("Justifique.", "Escreva o nome de cada nota") fica: não tem número de página."""
    def chave(t):
        return re.sub(r"\d+", "#", re.sub(r"\s+", " ", t.strip().lower()))
    curtos = [b for b in blocos if b.tipo == "paragrafo" and b.texto and len(b.texto.split()) <= 16]
    contagem: dict[str, int] = {}
    for b in curtos:
        contagem[chave(b.texto)] = contagem.get(chave(b.texto), 0) + 1
    rodape = {k for k, n in contagem.items() if n >= 3 and PAGINA.search(k.replace("#", "1"))}
    vistos, saida = set(), []
    for b in blocos:
        if b.tipo == "paragrafo" and b.texto and len(b.texto.split()) <= 16:
            k = chave(b.texto)
            if k in rodape or PAGINA.fullmatch(b.texto.strip()):
                continue
            if FICHA.search(b.texto) and "_" in b.texto and contagem.get(k, 0) >= 2:
                if k in vistos:
                    continue
                vistos.add(k)
        saida.append(b)
    return saida


SERIE_NUMERADA = re.compile(r"[\s\-–:·|]*\b(exerc[ií]cio|atividade|parte|aula|cap[ií]tulo|lista|ficha|semana|unidade|m[óo]dulo)\s*\d+\b.*$", re.I)


def _titulo_de_serie(doc: Documento) -> None:
    """"Leitura de notas - Exercício 1" como título do material, e depois "Exercício 2", "Exercício 3"… como seções:
    o título do material vira a parte comum ("Leitura de notas") e o Exercício 1 volta a ser seção, como os outros
    (07/12: a partitura de 12 exercícios perdia o título do primeiro)."""
    m = SERIE_NUMERADA.search(doc.titulo or "")
    if not m:
        return
    palavra = m.group(1).lower()[:5]
    irmaos = [b for b in doc.blocos if b.tipo == "titulo" and re.search(rf"\b{palavra}\w*\s*\d+", b.texto or "", re.I)]
    comum = doc.titulo[:m.start()].strip(" -–:·|")
    if len(irmaos) >= 1 and len(comum) >= 4:
        doc.blocos.insert(0, Bloco("titulo", texto=doc.titulo.strip(), nivel=min(b.nivel for b in irmaos) if irmaos else 2))
        doc.titulo = comum


def _alternativas_nuas(texto: str):
    """(texto antes, ["a) …", "b) …", …]) ou None. Ver o comentário em normalizar_enumeracao (2b)."""
    sozinha = lambda l: [m for m in re.finditer(rf"(?<![\w\-/.,]){l}(?=\s+[\w“\"(À-ÿ])", texto)]  # noqa: E731
    bs = sozinha("b")
    for mb in bs:
        seq = [mb]
        for letra in "cde":
            prox = [m for m in sozinha(letra) if m.start() > seq[-1].start()]
            if not prox:
                break
            seq.append(prox[0])
        if len(seq) < 2:                         # b, c pelo menos (com o a, três alternativas)
            continue
        antes_a = [m for m in sozinha("a") if m.start() < mb.start()]
        if not antes_a:
            continue
        ma = antes_a[-1]
        trecho_a = texto[ma.end():mb.start()]
        if len(trecho_a.split()) > 40:            # "a" de frase, longe demais do "b"
            continue
        seq = [ma] + seq
        itens = []
        for k, m in enumerate(seq):
            fim = seq[k + 1].start() if k + 1 < len(seq) else len(texto)
            corpo = texto[m.end():fim].strip()
            if not corpo or not re.search(r"[^\W\d_]{3,}|\d", corpo):
                break                             # "a vitamina a e b e c": "e" não é alternativa
            itens.append(f"{m.group(0)}) {corpo}")
        if len(itens) >= 3:
            return texto[:ma.start()].rstrip(), itens
    return None


def normalizar_enumeracao(blocos: list[Bloco]) -> list[Bloco]:
    from . import tipografia
    blocos = list(blocos)
    for b in blocos:
        if b.texto and b.tipo in ("paragrafo", "titulo"):
            b.texto = juntar_letras_espacadas(b.texto)
    blocos = _tirar_rodapes(blocos)
    # coluna de números de equação do LaTeX ("(6) (7) (8)") solta da fórmula: não diz nada a ninguém (07/12)
    so_numeros = [b for b in blocos if b.tipo == "paragrafo" and b.texto and re.fullmatch(r"\s*(?:\(\d{1,3}[a-z]?\)\s*)+", b.texto)]
    if len(so_numeros) >= 2:
        blocos = [b for b in blocos if b not in so_numeros]
    # 1) número sozinho numa linha ("01") e o enunciado no bloco seguinte
    sos = [(k, int(NUMERO_SO.match(b.texto).group(1))) for k, b in enumerate(blocos[:-1])
           if b.tipo in ("paragrafo", "titulo") and b.texto and NUMERO_SO.match(b.texto)
           and blocos[k + 1].tipo == "paragrafo" and len((blocos[k + 1].texto or "").split()) >= 3]
    if (len(sos) >= 3 or (len(sos) == 2 and all(len(blocos[k].texto.strip()) >= 2 for k, _ in sos))) \
            and _em_sequencia([n for _, n in sos]):
        fora = set()
        for k, n in sos:
            novo = f"{blocos[k].texto.strip().rstrip(').:-–').split()[-1]}) {blocos[k + 1].texto.strip()}"
            if tipografia.numero_de_questao(novo):
                blocos[k + 1] = Bloco("paragrafo", texto=novo, nivel=blocos[k + 1].nivel)
                fora.add(k)
        blocos = [b for k, b in enumerate(blocos) if k not in fora]
    # 2) "01 Um ônibus percorre…" (número e espaço, sem pontuação)
    nus = [(k, int(NUMERO_NU.match(b.texto).group(1))) for k, b in enumerate(blocos)
           if b.tipo == "paragrafo" and b.texto and NUMERO_NU.match(b.texto) and not tipografia.numero_de_questao(b.texto)]
    zeros = all(NUMERO_NU.match(blocos[k].texto).group(1).startswith("0") for k, _ in nus)
    if (len(nus) >= 3 or (len(nus) == 2 and zeros)) and _em_sequencia([n for _, n in nus]):
        for k, _ in nus:
            novo = NUMERO_NU.sub(lambda m: f"{m.group(1)}) ", blocos[k].texto, count=1)
            if tipografia.numero_de_questao(novo):
                blocos[k].texto = novo
    # 2b) alternativas com a letra num selo, sem pontuação, no meio do texto: "…histórica? a Uma panela… b O
    #     depoimento… c Uma carta…" ou "…usada para: a pintar… b registrar… c escrever…". Evidência: as letras
    #     b, c (e d, e) SOZINHAS e em ordem; em português "b", "c" e "d" não são palavras. O "a" é o último "a"
    #     sozinho antes do "b". Vale no parágrafo da questão e nos 3 blocos seguintes (depois de figura ou tabela).
    saida2, desde_questao = [], 99
    for b in blocos:
        q = tipografia.numero_de_questao(b.texto) if b.tipo == "paragrafo" and b.texto else None
        desde_questao = 0 if q else desde_questao + 1
        partido = _alternativas_nuas(b.texto) if b.tipo == "paragrafo" and b.texto and desde_questao <= 3 else None
        if partido:
            antes, itens = partido
            if antes:
                saida2.append(Bloco("paragrafo", texto=antes, nivel=b.nivel))
            saida2.append(Bloco("lista", itens=itens, nivel=b.nivel))
            continue
        saida2.append(b)
    blocos = saida2
    # 3) alternativas "a. 2 m/s²" ou "A – 60 km/h": numa lista, ou em parágrafos seguidos
    for b in blocos:
        if b.tipo == "lista" and b.itens and all(LETRA_OUTRA.match(x) for x in b.itens) \
                and _letras_em_sequencia([LETRA_OUTRA.match(x).group(1) for x in b.itens]):
            b.itens = [LETRA_OUTRA.sub(lambda m: f"{m.group(1)}) ", x, count=1) for x in b.itens]
    k = 0
    while k < len(blocos):
        fim = k
        while fim < len(blocos) and blocos[fim].tipo == "paragrafo" and blocos[fim].texto and LETRA_OUTRA.match(blocos[fim].texto):
            fim += 1
        if fim - k >= 2 and _letras_em_sequencia([LETRA_OUTRA.match(blocos[j].texto).group(1) for j in range(k, fim)]):
            for j in range(k, fim):
                blocos[j].texto = LETRA_OUTRA.sub(lambda m: f"{m.group(1)}) ", blocos[j].texto, count=1)
        k = max(fim, k + 1)
    return blocos


# ---------- utilidades ----------

SERIE = re.compile(r"\d+\s*[ºª°]\s*([Aa][Nn][Oo]|[Ss][ÉéEe][Rr][Ii][Ee])|\b(EF|EM)\b|[Ee]nsino ([Ff]undamental|[Mm]édio)")


def _sem_espacamento(texto: str) -> str:
    """Letras espaçadas de enfeite ("Q U Í M I C A · 2 ª S É R I E") viram palavras ("QUÍMICA · 2ª SÉRIE")."""
    if not re.search(r"(?:^|\s)(?:\S ){4,}\S(?:\s|$)", texto):
        return texto
    junto = re.sub(r"(?<=\S) (?=\S(?: |$))|(?<=\S) (?=\S$)", "", texto)
    junto = re.sub(r"\s*([·–—•|])\s*", r" \1 ", junto)
    return re.sub(r"(\d[ºª])(?=[^\W\d_])", r"\1 ", junto).strip()


def _equacao_destacada(L, pg) -> bool:
    """Linha que é só uma conta, centralizada na página (\\[ … \\] do LaTeX, equação do Word)."""
    meio = (L.x0 + L.x1) / 2
    return (abs(meio - pg.largura / 2) < 0.08 * pg.largura and (L.x1 - L.x0) < 0.6 * pg.largura
            and tipografia.so_formula(L.texto))


def _sobre_faixa(pg, L) -> bool:
    """A linha está escrita sobre uma faixa colorida larga (cabeçalho de apostila)?"""
    for cor, (x0, y0, x1, y1) in pg.desenhos_cor:
        clara = cor and min(cor) > 0.9                  # papel branco não é faixa
        if not clara and x1 - x0 > 0.5 * pg.largura and y0 - 2 <= L.topo and L.fundo <= y1 + 2:
            return True
    return False


INSTITUICAO = re.compile(r"^(minist[ée]rio|instituto|universidade|faculdade|escola|col[ée]gio|governo|secretaria|"
                         r"ex[ée]rcito|departamento|prefeitura|centro (de|universit))\b", re.I)
DISCIPLINA = re.compile(r"^(matem[áa]tica|f[íi]sica|qu[íi]mica|biologia|portugu[êe]s|l[íi]ngua portuguesa|hist[óo]ria|"
                        r"geografia|ingl[êe]s|espanhol|ci[êe]ncias|artes?|filosofia|sociologia|reda[çc][ãa]o)\b", re.I)
PROVA = re.compile(r"(vestibular|simulado|prova|avalia[çc][ãa]o|\b\d+\s*[ªºa]\s*fase\b|\b(19|20)\d{2}\b)", re.I)


def _palavras_de_verdade(texto: str) -> int:
    """Palavras só de letras, com 3 ou mais: "ATENÇÃO LEIA TUDO" tem 3; "R₁ = 2 Ω R₂ = 4 Ω" tem 0 (07/12)."""
    return sum(1 for w in texto.split() if len(w.strip(".,;:!?()\"'")) >= 3 and w.strip(".,;:!?()\"'").isalpha())


def sem_caixa_alta(texto: str) -> str:
    """"MATEMÁTICA" → "Matemática", "APRESTAMENTO CAMPO BÁSICO - 2026" → "Aprestamento campo básico - 2026".
    O Manual pede sem maiúsculas (frase em caixa alta é mais difícil de ler). Siglas curtas ficam (ITA, IME, NA)."""
    letras = [c for c in texto if c.isalpha() and c not in "ªº"]
    if len(letras) < 4 or any(c.islower() for c in letras) or _palavras_de_verdade(texto) == 0 or "=" in texto:
        return texto                       # "R₁ = 2 Ω", "U = R·I": variáveis e unidades, não frase em maiúsculas
    if INSTITUICAO.match(texto):            # nome próprio: "Instituto Tecnológico de Aeronáutica"
        return " ".join(w.lower() if w.lower() in ("de", "da", "do", "das", "dos", "e") else w.capitalize()
                        for w in texto.split(" "))
    palavras = []
    for k, w in enumerate(texto.split(" ")):
        sigla = 2 <= len(w) <= 3 and w.isalpha() and w.isupper() and not re.fullmatch(r"(DE|DA|DO|DAS|DOS|E|EM|NO|NA|AO|OU)", w)
        palavras.append(w if sigla else w.lower())
    frase = " ".join(palavras)
    return frase[:1].upper() + frase[1:]


def _tirar_titulo(blocos: list[Bloco], padrao: str) -> tuple[str, list[Bloco], str]:
    """Escolhe o título do documento e devolve (título, blocos sem ele, rótulo de cima).
    Não serve de título (06/11): nome de instituição ("Instituto Tecnológico de Aeronáutica", "Ministério da Defesa")
    nem seção numerada ("1. Introdução", "1. Finalidade"). Em prova, a disciplina ("Matemática") é o título, e
    instituição, vestibular e fase vão para o rótulo de cima."""
    candidatos = [(b.nivel, i) for i, b in enumerate(blocos[:10]) if b.tipo == "titulo"]
    bons = [(n, i) for n, i in candidatos
            if not INSTITUICAO.match(blocos[i].texto) and not TITULO_NUMERADO.match(blocos[i].texto)]
    disciplina = [(n, i) for n, i in bons if DISCIPLINA.match(blocos[i].texto) and len(blocos[i].texto) <= 40]
    rotulo: list[str] = []
    if disciplina:
        _, i = disciplina[0]
        # o que vem antes da disciplina e diz de que prova é (instituição, "VESTIBULAR 2025", "2ª FASE") vira rótulo
        tirar = [k for k in range(i) if blocos[k].tipo in ("titulo", "paragrafo") and len(blocos[k].texto) <= 60
                 and (INSTITUICAO.match(blocos[k].texto) or PROVA.search(blocos[k].texto))]
        rotulo = [sem_caixa_alta(blocos[k].texto) for k in tirar]
        blocos = [b for k, b in enumerate(blocos) if k not in tirar]
        i -= sum(1 for k in tirar if k < i)
    elif bons:
        _, i = min(bons)
    elif candidatos:
        # só há seção numerada ou instituição: o título de verdade costuma ser o parágrafo curto do começo,
        # antes da "1. Introdução" (só neste caso: num texto de um parágrafo só, o parágrafo não é título)
        primeiro = next((k for k, b in enumerate(blocos[:3]) if b.tipo == "paragrafo"), None)
        if (primeiro is not None and primeiro < candidatos[0][1] and len(blocos[primeiro].texto) <= 220
                and "⟦" not in blocos[primeiro].texto and not re.search(r"[.:;]\s*$", blocos[primeiro].texto)):
            i = primeiro
        else:
            _, i = min(candidatos)
    else:
        return padrao, blocos, ""
    # "Leitura e tirinhas  Data: ___/___/___": o campo de preencher não faz parte do título (04/11)
    titulo = re.sub(r"\s+(data|nome|turma|n\.?º)\s*(:\s*[_/.\s]*|\s*_{2,}[_/.\s]*)$", "", blocos[i].texto, flags=re.I).strip()
    titulo = sem_caixa_alta(titulo or blocos[i].texto)
    return titulo, blocos[:i] + blocos[i + 1:], " · ".join(rotulo)


def _bloco_de_linhas(linhas: list[str]) -> Bloco | None:
    """Decide se um grupo de linhas é lista, etapas ou parágrafo."""
    linhas = [l for l in (x.strip() for x in linhas) if l]
    if not linhas:
        return None
    if all(MARCA_NUMERO.match(l) for l in linhas) and len(linhas) >= 2:
        return Bloco("etapas", itens=[MARCA_NUMERO.match(l).group(1) for l in linhas])
    if all(MARCA_LISTA.match(l) for l in linhas):
        return Bloco("lista", itens=[MARCA_LISTA.match(l).group(1) for l in linhas])
    return Bloco("paragrafo", texto=" ".join(linhas))


CONVENCAO = re.compile(r"(?<=[.;])\s+(?=[^.;:]{1,40}\s:\s+denota\b)")
TRAVESSAO = re.compile(r"(?<=[;.])\s+[–—-]\s+")


SIGLAS = {"ITA", "IME", "ENEM", "BNCC", "PDF", "EF", "EM", "DNA", "RNA", "USP", "UFRJ", "ONU", "SI", "PH", "UV", "TV", "EUA"}


def _frases_em_maiusculas(blocos: list[Bloco]) -> list[Bloco]:
    """Parágrafo inteiro em maiúsculas ("AS QUESTÕES NUMÉRICAS DEVEM SER…") vira frase comum (P2.3: maiúsculas
    cansam a leitura e atrapalham quem tem dislexia). Siglas curtas (ITA, BNCC) continuam como estão (06/12)."""
    for b in blocos:
        t = b.texto or ""
        letras = [c for c in t if c.isalpha()]
        if (b.tipo == "paragrafo" and len(t.split()) >= 5 and letras and all(c.isupper() for c in letras) and "⟦" not in t
                and _palavras_de_verdade(t) >= max(2, len(t.split()) // 3)):
            palavras = [p if re.sub(r"\W", "", p) in SIGLAS or any(ch.isdigit() for ch in p) else p.lower() for p in t.split()]
            frase = " ".join(palavras)
            b.texto = frase[:1].upper() + frase[1:]
    return blocos


def _convencoes_em_lista(blocos: list[Bloco]) -> list[Bloco]:
    """"Convenções" das provas (ℕ : denota…, AB : denota…) num parágrafo só viram lista, uma por item (06/12)."""
    novos = []
    for b in blocos:
        if b.tipo == "paragrafo" and len(re.findall(r"\s:\s+denota\b", b.texto or "")) >= 3:
            pedacos = CONVENCAO.split(b.texto)
            if not re.search(r"\s:\s+denota\b", pedacos[0]):
                novos.append(Bloco("paragrafo", pedacos.pop(0), nivel=b.nivel))
            novos.append(Bloco("lista", itens=[p.strip() for p in pedacos if p.strip()], nivel=b.nivel))
        else:
            novos.append(b)
    return novos


def _lista_em_colunas(blocos: list[Bloco]) -> list[Bloco]:
    """Lista de travessões em 2 ou 3 colunas ("– uma ponte liga A e B;   – uma ponte liga B e C;") era lida linha
    por linha, misturando as colunas. Vira uma lista só, na ordem das colunas, como o autor escreveu (06/12)."""
    novos, k = [], 0
    while k < len(blocos):
        linhas = []
        while (k < len(blocos) and blocos[k].tipo == "paragrafo" and re.match(r"\s*[–—]\s", blocos[k].texto or "")
               and TRAVESSAO.search(blocos[k].texto)):
            linhas.append([re.sub(r"^\s*[–—-]\s*", "", p).strip() for p in TRAVESSAO.split(blocos[k].texto.strip())])
            k += 1
        if len(linhas) >= 2:
            colunas = max(len(l) for l in linhas)
            itens = [l[c] for c in range(colunas) for l in linhas if c < len(l)]
            novos.append(Bloco("lista", itens=itens, nivel=2))
            continue
        if linhas:                       # uma linha só: não dá para saber as colunas; volta como estava
            novos.append(blocos[k - 1])
            continue
        novos.append(blocos[k]); k += 1
    return novos


QUESTAO_NUMERADA = re.compile(r"^\s*(?:quest[aã]o\s*)?\d{1,3}\s*[.)\-–]\s*\S", re.I)


def _questao_nao_e_titulo(blocos: list[Bloco]) -> list[Bloco]:
    """Enunciado numerado em letra maior ("01. Às 10h em São Paulo…?") não é título: vira parágrafo, para
    ganhar o cartão de questão e não entrar no quadro "Hoje vamos" (06/12, lista de Geografia)."""
    # lista em que todo item é enunciado de questão ("1) O que acontece…? 2) Onde…?") são questões, uma por
    # parágrafo; "Resposta: …" grudada no enunciado vira parágrafo próprio, para o gabarito ser achado (06/12)
    novos: list[Bloco] = []
    for b in blocos:
        if (b.tipo == "lista" and len(b.itens) >= 2 and all(QUESTAO_NUMERADA.match(x) for x in b.itens)
                and sum(len(x.split()) >= 6 for x in b.itens) >= len(b.itens) - 1):
            for x in b.itens:
                partes = re.split(r"\s+(?=(?:Resposta|Resp\.)\s*:)", x, maxsplit=1)
                novos += [Bloco("paragrafo", texto=p.strip()) for p in partes if p.strip()]
        else:
            novos.append(b)
    blocos[:] = novos
    for b in blocos:
        # "2) Para os desenhos a seguir, fazer…" lido como lista de um item só: é enunciado de questão (06/12,
        # desenho técnico). Sem isso, a questão não virava cartão nem parte própria no "um pedaço por vez".
        if (b.tipo == "lista" and len(b.itens) == 1 and QUESTAO_NUMERADA.match(b.itens[0])
                and len(b.itens[0].split()) >= 6):
            b.tipo, b.texto, b.itens = "paragrafo", b.itens[0], []
        t = (b.texto or "").strip()
        if (b.tipo == "titulo" and QUESTAO_NUMERADA.match(t)
                and (t.endswith(("?", ":")) or len(t.split()) >= 12)):
            b.tipo, b.nivel = "paragrafo", 0
    return blocos


def _parece_titulo(linha: str) -> bool:
    linha = linha.strip()
    return (
        0 < len(linha) <= 70
        and not linha.endswith((".", ":", ";", ",", "!", "?"))
        and not MARCA_LISTA.match(linha)
        and not MARCA_NUMERO.match(linha)
    )


# ---------- texto ----------

def _ler_texto(caminho: Path) -> Documento:
    texto = caminho.read_text(encoding="utf-8", errors="replace")
    grupos = re.split(r"\n\s*\n", texto.strip())
    blocos: list[Bloco] = []
    for grupo in grupos:
        linhas = grupo.splitlines()
        if len(linhas) == 1 and linhas[0].lstrip().startswith("#"):
            marcas = len(linhas[0]) - len(linhas[0].lstrip("#"))
            blocos.append(Bloco("titulo", linhas[0].lstrip("# ").strip(), nivel=min(marcas, 3)))
        elif len(linhas) == 1 and _parece_titulo(linhas[0]) and blocos is not None:
            blocos.append(Bloco("titulo", linhas[0].strip(), nivel=2))
        else:
            b = _bloco_de_linhas(linhas)
            if b:
                blocos.append(b)
    titulo, blocos, _ = _tirar_titulo(blocos, caminho.stem.replace("-", " ").replace("_", " "))
    return Documento(titulo, blocos)


# ---------- PDF ----------

QUESTAO = re.compile(r"(?:(?<=\s)|^)(\d{1,2})\s*-?\s*\)\s*")
ITEM_LETRA = re.compile(r"(?:(?<=\s)|^)\(?([a-h])\)\s*")
# número de página: "3", "1 / 2", "1/2", "Página 2 de 5", "pág. 2", "- 3 -"
NUMERO_DE_PAGINA = re.compile(r"(?i)(p[áa]g(ina)?\.?\s*)?[-–]?\s*\d{1,3}\s*([/|]\s*\d{1,3}|de\s+\d{1,3})?\s*[-–]?")
# começo de item: "1)", "a)", "•", "( )" de verdadeiro ou falso e "01 " de questão numerada
TITULO_NUMERADO = re.compile(r"^\d{1,2}(\.\d{1,2})*\.?\s+[A-ZÀ-Ú].{2,}$")
COMECA_MARCA = re.compile(r"^\s*(?:\d{1,2}\s*-?\s*[).]|\(?[a-h]\)|[a-h]\.\s+(?=[A-ZÀ-Ú0-9])|[-•–*▪●○◦‣⁃■□➢✓]\s|\(\s*[VFvf]?\s*\)\s|0\d\s)", re.I)


PRONOMES_DEPOIS_DO_HIFEN = {"se", "me", "te", "lhe", "lhes", "o", "a", "os", "as", "lo", "la", "los", "las",
                            "no", "na", "nos", "nas", "vos"}


def juntar_palavra_quebrada(texto: str) -> str:
    """"congru- entes" → "congruentes"; "encontra- se" → "encontra-se" (o hífen do pronome fica, 06/11).
    Também quando a quebra cai antes de uma fórmula ("car- ⟦…⟧ tesiano" → "cartesiano ⟦…⟧")."""
    def junta(m):
        formula, palavra = (m.group(2) or "").strip(), m.group(3)
        hifen = "-" if palavra.lower() in PRONOMES_DEPOIS_DO_HIFEN else ""
        return m.group(1) + hifen + palavra + (" " + formula if formula else "")
    return re.sub("(\\w)[-­‐‑] (⟦[^⟧]*⟧ )?([a-zà-ú]+)\\b", junta, texto)


def arrumar_simbolos(texto: str) -> str:
    """Acertos pequenos que o PDF deixa (06/11): grau, reticências, vírgula decimal separada, caracteres invisíveis."""
    texto = re.sub("[\u200b\u200c\u200d\ufeff]", "", texto)
    texto = re.sub(r"⟦\^\{\s*[◦∘o°]\s*\}⟧", "°", texto)                 # 90⟦^{◦}⟧ → 90°
    texto = texto.replace(". . .", "…").replace("· · ·", "⋯")
    texto = re.sub(r"([…⋯])\s+(?=[}\])])", r"\1", texto)                  # {1, 2, 3, … }  → {1, 2, 3, …}
    texto = re.sub(r"(?<=\d), (?=\d{3,}(?!\d))", ",", texto)            # 0, 3010 → 0,3010
    texto = re.sub(r"(?<=\d), (?=\d+ ?[×·])", ",", texto)               # 1, 6 × 10 → 1,6 × 10
    texto = re.sub(r"(?<=⟧) (?=[)\]])", "", texto)                       # (aᵢⱼ ) → (aᵢⱼ)
    return texto


def _cortes_em_sequencia(texto: str, padrao: re.Pattern, primeiro, proximo) -> list[int]:
    """Posições onde começa cada marcador de uma sequência (1, 2, 3... ou a, b, c...).
    Só conta se a sequência estiver em ordem: "(14 ; 5 )" não vira questão 5."""
    cortes, esperado = [], None
    for m in padrao.finditer(texto):
        valor = m.group(1)
        if esperado is None:
            if valor != primeiro(valor) and m.start() > 0:
                continue
            # no meio do texto, a numeração só começa no 1: o "0)" de "(x = 0)" e o "1)" de "N – 1)" não são
            # questões (06/11: a questão 2 de Física aparecia duas vezes, uma delas cortada em "(x =")
            if m.start() > 0 and valor.isdigit() and int(valor) != 1:
                continue
            esperado = valor
        if valor == esperado:
            cortes.append(m.start())
            esperado = proximo(valor)
    return cortes


def dividir_questoes_e_itens(texto: str) -> list[Bloco]:
    """Uma linha com "1-) … a) … b) … 2-) …" vira questões separadas, e os itens a), b) viram lista."""
    blocos: list[Bloco] = []
    q = _cortes_em_sequencia(texto, QUESTAO, lambda v: v, lambda v: str(int(v) + 1))
    if len(q) >= 2:
        # o que vem antes da 1ª questão é um pedaço; depois, cada questão vai do seu número até o próximo
        partes = ([texto[:q[0]].strip()] if q[0] > 0 else []) + [texto[a:b].strip() for a, b in zip(q, q[1:] + [len(texto)])]
    else:
        partes = [texto]
    for parte in (p for p in partes if p):
        itens = _cortes_em_sequencia(parte, ITEM_LETRA, lambda v: "a", lambda v: chr(ord(v) + 1))
        if len(itens) >= 2:
            cabeca = parte[:itens[0]].strip()
            if cabeca:
                blocos.append(Bloco("paragrafo", texto=cabeca))
            blocos.append(Bloco("lista", itens=[parte[a:b].strip() for a, b in zip(itens, itens[1:] + [len(parte)])]))
        else:
            blocos.append(Bloco("paragrafo", texto=parte))
    return blocos


def _juntar_paragrafo_partido(blocos: list[Bloco]) -> list[Bloco]:
    """Frase que continua na página seguinte (ou depois de uma figura que ficou no meio) volta a ser um parágrafo só:
    o de cima não terminou e o de baixo começa com minúscula ("…justamente por concilia-" / "ou compósita, contém…").
    Antes, cada página fechava os parágrafos e a frase ficava partida em dois (06/11)."""
    saida: list[Bloco] = []
    for b in blocos:
        if b.tipo == "paragrafo" and saida:
            k = len(saida) - 1
            while k >= 0 and saida[k].tipo == "imagem" and len(saida) - k <= 2:
                k -= 1                                       # pula uma figura que caiu no meio da frase
            ant = saida[k] if k >= 0 else None
            if (ant is not None and ant.tipo == "paragrafo" and not re.search(r"[.:;!?…][\"”’)]?\s*$", ant.texto)
                    and re.match(r"[a-zà-ú(]", b.texto) and not COMECA_MARCA.match(b.texto)):
                ant.texto = arrumar_simbolos(juntar_palavra_quebrada(ant.texto.rstrip() + " " + b.texto.lstrip()))
                continue
        saida.append(b)
    return saida


ITEM_SEGUIDO = re.compile(r"^\(?([a-z]|\d{1,2})\s*[).]\s+")


def _proximo(marca: str) -> str:
    return str(int(marca) + 1) if marca.isdigit() else chr(ord(marca) + 1)


def _juntar_itens_de_letra(blocos: list[Bloco]) -> list[Bloco]:
    """Parágrafos seguidos que começam com a), b)… (ou a., b., ou 1), 2)…) viram UMA lista, com o mesmo visual.
    Uma linha solta entre dois itens ("Use cordel velame e borracha.", continuação do item d) vai junto do item
    de cima. Antes, uns itens viravam caixas e outros parágrafos comuns (06/11)."""
    saida: list[Bloco] = []
    for k, b in enumerate(blocos):
        m = ITEM_SEGUIDO.match(b.texto) if b.tipo == "paragrafo" else None
        if saida and saida[-1].tipo == "lista" and saida[-1].itens and getattr(saida[-1], "_seq", None):
            ultimo = saida[-1]._seq
            if m and m.group(1).lower() == _proximo(ultimo).lower():
                saida[-1].itens.append(b.texto)
                saida[-1]._seq = m.group(1)
                continue
            # continuação do item: parágrafo sem marcador, curto, com o próximo item logo depois
            prox = blocos[k + 1] if k + 1 < len(blocos) else None
            pm = ITEM_SEGUIDO.match(prox.texto) if prox is not None and prox.tipo == "paragrafo" else None
            if (not m and b.tipo == "paragrafo" and len(b.texto) <= 600 and pm
                    and pm.group(1).lower() == _proximo(ultimo).lower()):
                saida[-1].itens[-1] += " " + b.texto
                continue
        # lista que continua depois de uma foto no meio ("3) Escova…", foto, "4) Panos…")
        antes = next((x for x in reversed(saida) if x.tipo != "imagem"), None)
        continua = (m and antes is not None and antes.tipo == "lista" and getattr(antes, "_seq", None)
                    and m.group(1).lower() == _proximo(antes._seq).lower() and saida[-1].tipo == "imagem")
        if m and b.tipo == "paragrafo" and (m.group(1).lower() in ("a", "1") or continua):
            nova = Bloco("lista", itens=[b.texto])
            nova._seq = m.group(1)
            saida.append(nova)
            continue
        saida.append(b)
    # lista de um item só volta a ser parágrafo
    return [Bloco("paragrafo", texto=b.itens[0]) if b.tipo == "lista" and len(b.itens) == 1 and ITEM_SEGUIDO.match(b.itens[0])
            and ITEM_SEGUIDO.match(b.itens[0]).group(1).lower() in ("a", "1") else b
            for b in saida]


def _ler_pdf(caminho: Path, pasta_trabalho: Path) -> Documento:
    from . import leitor_pdf as lp

    paginas = lp.ler_paginas(caminho)
    linhas_pg = [lp.linhas_da_pagina(pg, n) for n, pg in enumerate(paginas)]

    # tamanho de letra mais comum = corpo do texto; maiores = títulos
    pesos: Counter = Counter()
    for linhas in linhas_pg:
        for L in linhas:
            pesos[round(L.tam)] += len(L.texto)
    corpo = pesos.most_common(1)[0][0] if pesos else 12

    pasta_img = pasta_trabalho / "imagens"
    n_img = 0
    blocos: list[Bloco] = []
    cores: list[str] = []
    figuras_coloridas: list[str] = []
    no_topo: set[int] = set()
    fotos_da_pagina: dict[int, list] = {}     # página → [(bloco da imagem, fração da página que ela ocupa)]
    tam_titulo: dict[int, float] = {}

    for n, (pg, linhas) in enumerate(zip(paginas, linhas_pg)):
        # ordem de leitura: primeiro o pedaço (coluna da esquerda antes da direita), depois a altura
        itens = [("linha", (L.zona, L.topo), L) for L in linhas]
        for f in pg.imagens:
            z = lp.zona_do_ponto(pg, (f.x0 + f.x1) / 2, (f.y0 + f.y1) / 2)
            if f.ext == "pauta":
                itens.append(("pauta", (z, f.y0), f))
                continue
            if f.ext == "tabela":
                itens.append(("tabela", (z, f.y0), f))
                continue
            if min(f.x1 - f.x0, f.y1 - f.y0) < 40:
                continue                      # ícones e enfeites minúsculos
            itens.append(("imagem", (z, (f.y0 + f.y1) / 2), f))   # pelo meio: o título que passa por cima vem antes
        itens.sort(key=lambda x: x[1])

        grupo: list = []

        def fechar_grupo():
            if not grupo:
                return
            texto = arrumar_simbolos(juntar_palavra_quebrada(" ".join(L.texto for L in grupo)))   # palavra quebrada no fim da linha
            tam = max(L.tam for L in grupo)
            negrito = all(L.negrito for L in grupo)
            sem_simbolo = re.sub(r"\s*\([^\w\s()]\)", "", texto).strip()      # "1 / 1 (■)" → "1 / 1"
            if not re.search(r"[^\W_]", sem_simbolo) and len(sem_simbolo) <= 3 and not re.search(r"_{3,}", sem_simbolo):
                grupo.clear()                                                 # enfeite sozinho ("❦", "* * *")
                return
            if NUMERO_DE_PAGINA.fullmatch(sem_simbolo):
                grupo.clear()                                                 # número de página: nem a cor dele conta
                return
            if n == 0 and grupo[0].topo < 0.15 * pg.altura and len(texto) <= 80 and _sobre_faixa(pg, grupo[0]):
                no_topo.add(len(blocos))          # faixa do cabeçalho ("Física · 1ª série"): talvez rótulo
                tam_titulo[len(blocos)] = tam
            if (len(texto) <= 120 and tam >= corpo * 1.2) or (
                    len(texto) <= 60 and tam >= corpo * 1.12 and not texto.endswith((".", ":", ";", ","))):
                tam_titulo[len(blocos)] = tam
                blocos.append(Bloco("titulo", lp.para_texto_simples(texto).strip() if lp.tem_matematica(texto) else texto,
                                    nivel=1 if tam >= corpo * 1.6 else 2))
            elif len(texto) <= 80 and negrito and not texto.endswith(".") and (
                    not COMECA_MARCA.match(texto) or (texto.rstrip().endswith(":") and re.match(r"[a-h]\.\s", texto))):
                blocos.append(Bloco("titulo", texto, nivel=3))      # "a. Kit de Higiene Pessoal (…):" em negrito
            elif (len(texto) <= 110 and negrito and not re.search(r"[.;,]\s*$", texto)
                  and TITULO_NUMERADO.match(re.sub(r"\s*\([^\w\s()]\)", "", texto))):
                # título de seção numerado em negrito ("2. A Camada Frontal…", "2.1 Papel funcional…", "1. Finalidade").
                # Antes virava parágrafo (o "2." parecia item de lista) e, na versão, um cartão de "Questão 2" (06/11)
                blocos.append(Bloco("titulo", texto, nivel=2 if not re.match(r"\d+\.\d", texto) else 3))
            else:
                linhas_txt = [L.texto for L in grupo]
                if len(linhas_txt) >= 2 and all(MARCA_LISTA.match(l) for l in linhas_txt):
                    blocos.append(Bloco("lista", itens=[MARCA_LISTA.match(l).group(1) for l in linhas_txt]))
                else:
                    blocos.extend(dividir_questoes_e_itens(texto))
            for L in grupo:
                cores.extend(c for c in L.cores if c not in cores)
            grupo.clear()

        for tipo, _, x in itens:
            if tipo == "pauta":                       # linhas para responder desenhadas como imagem
                fechar_grupo()
                n_linhas = int(x.dados.decode() or 1)
                if blocos and blocos[-1].tipo == "resposta":
                    blocos[-1].nivel = min(12, blocos[-1].nivel + n_linhas)
                else:
                    blocos.append(Bloco("resposta", nivel=min(12, n_linhas)))
                continue
            if tipo == "tabela":
                fechar_grupo()
                linhas_tab = json.loads(x.dados.decode())
                # a 1ª linha é cabeçalho quando tem nome em todas as colunas e não começa com número ("01 | C" é dado)
                cabecalho = all(c and not re.match(r"^\d", c) and len(c) <= 40 for c in linhas_tab[0])
                blocos.append(Bloco("tabela", itens=["\t".join(c.replace("\t", " ") for c in lin) for lin in linhas_tab],
                                    nivel=1 if cabecalho else 0))
                continue
            if tipo == "imagem":
                fechar_grupo()
                n_img += 1
                pasta_img.mkdir(parents=True, exist_ok=True)
                nome = f"img-{n_img:03d}.{x.ext}"
                (pasta_img / nome).write_bytes(x.dados)
                blocos.append(Bloco("imagem", arquivo=f"imagens/{nome}", pagina=n + 1))
                fotos_da_pagina.setdefault(n, []).append(
                    (blocos[-1], (x.x1 - x.x0) * (x.y1 - x.y0) / max(1.0, pg.largura * pg.altura)))
                if lp.imagem_colorida(x.dados):
                    figuras_coloridas.append(f"imagens/{nome}")
                continue
            L = x
            if grupo:
                ant = grupo[-1]
                # frase que continua na linha de baixo: a linha de cima não terminou e a de baixo começa com
                # minúscula. Vale mesmo se só uma das duas está em negrito ("…compasso. É" / "proibido portar…",
                # "caderno de" / "soluções." em negrito viravam parágrafos soltos; 06/11)
                continua = bool(re.match(r"[a-zà-ú(]", L.texto)) and not re.search(r"[.:;!?]\s*$", ant.texto)
                # linha com fração alta fica mais funda: quando a frase continua, a folga pode ser maior
                mesma = (L.zona == ant.zona and -0.5 * L.tam < L.topo - ant.fundo < (1.6 if continua else 0.9) * L.tam
                         and 0.9 <= L.tam / ant.tam <= 1.11   # "Peso" (12,9 pt) em cima do texto (11 pt) é subtítulo
                         and (L.negrito == ant.negrito or continua) and not COMECA_MARCA.match(L.texto)
                         # "Atenção:" ou "Exemplo:" no começo da linha abrem outro bloco (vira caixa na versão);
                         # fórmula sozinha e centralizada é equação em destaque, não pedaço do parágrafo (04/11)
                         and not tipografia.caixa(L.texto)
                         and not _equacao_destacada(L, pg) and not _equacao_destacada(ant, pg))
                if not mesma:
                    fechar_grupo()
            grupo.append(L)
        fechar_grupo()
        # formas coloridas desenhadas no PDF (gráficos de barras, mapas feitos no Word)
        nomes = lp.desenho_informativo(pg)
        if nomes:
            figuras_coloridas.append(f"desenho na página {n + 1} ({', '.join(sorted(nomes))})")

    # dois tamanhos de título no mesmo nível ("2ª Lei" em 15 pt e "Peso" em 12,9 pt): o menor vira nível 3
    nivel2 = {i: t for i, t in tam_titulo.items() if blocos[i].tipo == "titulo" and blocos[i].nivel == 2}
    if nivel2 and max(nivel2.values()) >= 1.12 * min(nivel2.values()):
        for i, t in nivel2.items():
            if t < 0.92 * max(nivel2.values()):
                blocos[i].nivel = 3
    # faixa do cabeçalho seguida do título de verdade: a faixa vira o rótulo de cima ("Física · 1ª série – EM"),
    # e não o título da aula (04/11)
    rotulo = ""
    # linha curta logo no começo com disciplina e série ("História — 8º ano – EF") também é rótulo
    serie = set()
    for i, b in enumerate(blocos[:3]):
        limpo = re.sub(r"\s*\([^\w\s()]\)", "", b.texto).strip()
        # "Lista de frações (6º ano)" na MAIOR letra do topo é o título da aula, não faixa (06/12)
        outro_titulo = any(x.tipo == "titulo" and tam_titulo.get(k, 0) >= tam_titulo.get(i, 0)
                           for k, x in enumerate(blocos[:5]) if k != i)
        if (b.tipo == "paragrafo" or (b.tipo == "titulo" and outro_titulo)) and len(limpo) <= 60 \
                and SERIE.search(_sem_espacamento(limpo)):
            serie.add(i)
    faixa = sorted(i for i in no_topo | serie if i < 4)
    campo = re.compile(r"^(nome|data|turma)\s*:", re.I)        # "Nome: ____ Turma: ___" não é rótulo
    titulo_i = None
    na_faixa = [i for i in faixa if i in no_topo and blocos[i].tipo == "titulo"]
    if len(na_faixa) >= 1 and len([i for i in faixa if i in no_topo]) >= 2:
        # faixa com várias linhas (rótulo, título, nome): a maior letra é o título da aula
        titulo_i = max(na_faixa, key=lambda i: tam_titulo.get(i, 0))
    else:
        fora = [i for i, b in enumerate(blocos[:6]) if b.tipo == "titulo" and i not in faixa]
        titulo_i = fora[0] if fora and faixa else None
    if titulo_i is not None:
        partes = [i for i in faixa if i != titulo_i and not campo.match(blocos[i].texto)]
        rotulo = " · ".join(_sem_espacamento(re.sub(r"\s*\([^\w\s()]\)", "", blocos[i].texto).strip()) for i in partes)
        blocos[titulo_i].nivel = 1                    # o título da aula
        blocos = [b for i, b in enumerate(blocos) if i not in partes]
    blocos = _juntar_paragrafo_partido(blocos)
    blocos = _juntar_itens_de_letra(blocos)
    blocos = _juntar_titulo_cortado(blocos)
    blocos = _questao_nao_e_titulo(blocos)
    blocos = _convencoes_em_lista(blocos)
    blocos = _frases_em_maiusculas(blocos)
    blocos = _lista_em_colunas(blocos)
    titulo, blocos, rotulo_prova = _tirar_titulo(blocos, _titulo_do_arquivo(caminho))
    if rotulo_prova and not rotulo:
        rotulo = rotulo_prova
    # a legenda de cores só fala de cor que ficou marcada em algum trecho
    from .transformacoes import SIMBOLOS
    texto_todo = titulo + " ".join(b.texto + " ".join(b.itens) for b in blocos)
    cores = [c for c in cores if f"({SIMBOLOS.get(c, '■')})" in texto_todo]
    doc = Documento(titulo, blocos, cores=cores, figuras_coloridas=figuras_coloridas, rotulo=rotulo)
    # escaneado = página sem nenhuma letra de verdade (um slide com só título e figura não é escaneado)
    letras = sum(1 for pg in paginas for c in pg.cars if c.c.strip())
    if letras == 0 and fotos_da_pagina:
        _paginas_como_o_aluno_ve(doc, caminho, pasta_img, fotos_da_pagina, len(paginas))
    if letras < 20 and not any(b.tipo in ("paragrafo", "lista") for b in blocos):
        if letras == 0:
            doc.pendencias.append("PDF escaneado: este arquivo é uma foto das páginas, sem texto. Com a IA ligada, a "
                                  "PRISMA lê o texto; sem ela, envie o arquivo com texto (o original do Word, por exemplo).")
        elif any(b.tipo == "imagem" for b in blocos):
            doc.pendencias.append(
                "Quase todo o conteúdo deste material está dentro de imagem. Na descrição, escreva também os textos "
                "que aparecem na figura: é o único jeito de eles chegarem à versão Ouvir e ao leitor de tela.")
    return doc


def _paginas_como_o_aluno_ve(doc: Documento, caminho: Path, pasta_img: Path, fotos: dict, n_paginas: int) -> None:
    """PDF sem texto (escaneado, ou slides exportados como imagem): cada página vira uma FOTO da página inteira, como
    o aluno vê, seguida das fotos menores coladas nela (a foto do minério no slide). Antes, a IA lia só a imagem de
    fundo: lia o texto escondido embaixo da foto ("[INSERIR IMAGEM: …]") e a foto nunca chegava à versão (05/11)."""
    try:
        import pymupdf
    except ImportError:
        return
    novos: list[Bloco] = []
    with pymupdf.open(caminho) as pdf:
        for n in range(min(n_paginas, len(pdf))):
            nome = f"pagina-{n + 1:03d}.png"
            pasta_img.mkdir(parents=True, exist_ok=True)
            pdf[n].get_pixmap(dpi=150).save(str(pasta_img / nome))
            novos.append(Bloco("imagem", arquivo=f"imagens/{nome}", pagina=n + 1))
            novos.extend(b for b, fracao in fotos.get(n, []) if fracao < 0.6)
    doc.blocos = novos
    doc.figuras_coloridas = [f for f in doc.figuras_coloridas if any(b.arquivo == f for b in novos)]


def _e_pagina(b: Bloco) -> bool:
    return b.tipo == "imagem" and Path(b.arquivo).name.startswith("pagina-")


def _recortar(pasta_trabalho: Path, pagina: Bloco, caixa, k: int) -> Bloco | None:
    """Recorta a figura da foto da página pela caixa que a IA deu (0 a 1000 em cada eixo)."""
    try:
        from PIL import Image
        x0, y0, x1, y1 = [max(0, min(1000, float(v))) for v in caixa]
        if x1 - x0 < 40 or y1 - y0 < 40 or (x1 - x0) * (y1 - y0) > 0.8e6:
            return None                                       # pequena demais ou a página quase toda
        im = Image.open(pasta_trabalho / pagina.arquivo)
        w, h = im.size
        nome = Path(pagina.arquivo).stem + f"-fig{k}.png"
        im.crop((int(x0 * w / 1000), int(y0 * h / 1000), int(x1 * w / 1000), int(y1 * h / 1000))).save(
            pasta_trabalho / "imagens" / nome)
        return Bloco("imagem", arquivo=f"imagens/{nome}", pagina=pagina.pagina)
    except Exception:
        return None


def _ler_foto(caminho: Path, pasta_trabalho: Path, ia) -> Documento:
    """Foto como material (07/12): caderno, lousa, página de livro. Com IA, vira texto organizado (o professor confere);
    sem IA, entra como imagem, com aviso para descrever ou ligar a IA."""
    import shutil
    pasta_img = Path(pasta_trabalho) / "imagens"
    pasta_img.mkdir(parents=True, exist_ok=True)
    destino = pasta_img / f"foto{caminho.suffix.lower()}"
    shutil.copyfile(caminho, destino)
    titulo = _titulo_do_arquivo(caminho)
    foto = Bloco("imagem", arquivo=f"imagens/{destino.name}")
    if ia is None:
        doc = Documento(titulo, [foto])
        doc.pendencias.append("Foto: sem a IA, a PRISMA não transcreve. Descreva a foto ou ligue a IA e gere de novo.")
        return doc
    from . import ia as ia_mod
    try:
        blocos = ia_mod.ler_pagina_escaneada(ia, destino, foto=True)
    except Exception as erro:
        doc = Documento(titulo, [foto])
        doc.pendencias.append(f"Foto: a IA não conseguiu transcrever agora ({erro}). Descreva a foto ou gere de novo.")
        return doc
    titulos = [b for b in blocos if b.tipo == "titulo"]
    doc = Documento(titulos[0].texto if titulos else titulo, [b for b in blocos if b is not (titulos[0] if titulos else None)])
    doc.pendencias.append("Foto transcrita pela IA (anotação à mão pode ter erro): confira o texto com a foto antes de aprovar. "
                          "Palavras marcadas [ilegível] a IA não conseguiu ler.")
    doc.blocos.append(Bloco("quadro", "Foto original", ["A foto enviada está abaixo, para conferir."]))
    doc.blocos.append(foto)
    return doc


def _ler_escaneado(doc: Documento, pasta_trabalho: Path, ia) -> Documento:
    """PDF escaneado (só imagem): a IA lê cada página como uma pessoa leria (OCR) e devolve o texto em blocos.
    As figuras que estavam na página viram descrições para o professor conferir."""
    from . import ia as ia_mod
    imagens = [b for b in doc.blocos if b.tipo == "imagem"]
    if not imagens:
        return doc
    # grupos: a foto da página + as fotos coladas nela (quando o leitor separou assim); senão, cada imagem é uma página
    if any(_e_pagina(b) for b in imagens):
        grupos: list[tuple[Bloco, list[Bloco]]] = []
        for b in imagens:
            if _e_pagina(b) or not grupos:
                grupos.append((b, []))
            else:
                grupos[-1][1].append(b)
    else:
        grupos = [(b, []) for b in imagens]
    paginas = [g[0] for g in grupos]
    novos: list[Bloco] = []
    falhou = []
    for pagina, fotos in grupos:
        try:
            dados = ia_mod.ler_pagina_escaneada(ia, pasta_trabalho / pagina.arquivo)
        except ia_mod.ErroIA as erro:
            falhou.append(str(erro))
            novos.append(pagina)                       # sem leitura: a página aparece como imagem, e as fotos junto
            novos.extend(fotos)
            continue
        fotos = list(fotos)
        for k, d in enumerate(dados, 1):
            if d.tipo == "quadro" and d.texto.startswith("Figura da página"):
                descricao = d.itens[0] if d.itens else ""
                foto = fotos.pop(0) if fotos else _recortar(pasta_trabalho, pagina, getattr(d, "caixa", None) or (), k)
                if foto is not None:
                    # a figura de verdade, no lugar dela, com a descrição da IA para o professor conferir (P4)
                    foto.alt, foto.origem_alt = descricao or None, "ia" if descricao else ""
                    novos.append(foto)
                    continue
            novos.append(d)
        novos.extend(fotos)                            # foto que a IA não citou: entra no fim da página
    if falhou and len(falhou) == len(paginas):
        from . import diario_erros
        doc.pendencias.append("PDF escaneado: as páginas entraram como imagem por enquanto. Use \"Gerar as versões "
                              "de novo\" daqui a pouco para a PRISMA ler o texto delas ("
                              + diario_erros.para_pessoa("ler PDF escaneado", RuntimeError(falhou[0])) + ").")
        return doc
    titulo, blocos, _ = _tirar_titulo(novos, doc.titulo)
    doc.titulo, doc.blocos = titulo, blocos
    doc.pendencias = [p for p in doc.pendencias if "foto das páginas" not in p]
    doc.pendencias.append("PDF escaneado: o texto foi lido da imagem pela IA. Confira palavras, números e fórmulas "
                          "antes de aprovar.")
    return doc


def _juntar_titulo_cortado(blocos: list[Bloco]) -> list[Bloco]:
    """Frase com começo em negrito ("Apresentação do laboratório: foi realizada uma visita") e fim em letra normal
    ("ao laboratório e..."): o leitor via um subtítulo e um parágrafo. Se o "subtítulo" não termina com pontuação
    e o parágrafo seguinte começa com minúscula, é uma frase só."""
    saida: list[Bloco] = []
    for b in blocos:
        ant = saida[-1] if saida else None
        if (ant is not None and ant.tipo == "titulo" and ant.nivel >= 3 and b.tipo == "paragrafo"
                and not re.search(r"[.!?:;]$", ant.texto.strip()) and re.match(r"[a-zà-ú]", b.texto.strip())):
            saida[-1] = Bloco("paragrafo", texto=f"{ant.texto.strip()} {b.texto.strip()}")
            continue
        saida.append(b)
    return saida


# ---------- PowerPoint ----------

def _ler_pptx(caminho: Path, pasta_trabalho: Path) -> Documento:
    try:
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE
    except ImportError as erro:
        raise RuntimeError("Para ler PowerPoint instale: pip install python-pptx") from erro

    apresentacao = Presentation(str(caminho))
    pasta_img = pasta_trabalho / "imagens"
    n_img = 0
    blocos: list[Bloco] = []
    cores: list[str] = []
    figuras_coloridas: list[str] = []
    for n_slide, slide in enumerate(apresentacao.slides, 1):
        titulo_slide = slide.shapes.title
        if titulo_slide is not None and titulo_slide.text_frame.text.strip():
            blocos.append(Bloco("titulo", titulo_slide.text_frame.text.strip(), nivel=2))
        formas = sorted(slide.shapes, key=lambda s: (s.top or 0, s.left or 0))
        for forma in formas:
            if titulo_slide is not None and forma.shape_id == titulo_slide.shape_id:
                continue
            if forma.shape_type == MSO_SHAPE_TYPE.PICTURE:
                n_img += 1
                pasta_img.mkdir(parents=True, exist_ok=True)
                nome = f"img-{n_img:03d}.{forma.image.ext}"
                (pasta_img / nome).write_bytes(forma.image.blob)
                from .leitor_pdf import imagem_colorida
                if imagem_colorida(forma.image.blob):
                    figuras_coloridas.append(f"imagens/{nome}")
                alt = forma._element.xpath(".//p:cNvPr")[0].get("descr") or None
                if alt and NOME_DE_ARQUIVO.match(alt.strip()):
                    alt = None  # o PowerPoint às vezes grava o nome do arquivo como "descrição"
                blocos.append(Bloco("imagem", arquivo=f"imagens/{nome}", alt=alt, pagina=n_slide))
            elif getattr(forma, "has_table", False) and forma.has_table:
                # tabela de verdade (04/11): o leitor de tela anda por linha e coluna
                linhas = [[re.sub(r"\s+", " ", c.text).strip() for c in l.cells] for l in forma.table.rows]
                linhas = [l for l in linhas if any(l)]
                if linhas:
                    cab = all(c and not re.match(r"^\d", c) and len(c) <= 40 for c in linhas[0]) and len(linhas) > 1
                    blocos.append(Bloco("tabela", itens=["\t".join(l) for l in linhas], nivel=1 if cab else 0))
            elif forma.has_text_frame:
                paragrafos = [_texto_pptx_com_cor(p, cores) for p in forma.text_frame.paragraphs if p.text.strip()]
                if len(paragrafos) == 1:
                    blocos.append(Bloco("paragrafo", texto=paragrafos[0]))
                elif paragrafos:
                    b = _bloco_de_linhas(paragrafos)
                    # vários parágrafos no mesmo quadro de slide são tópicos, mesmo sem marcador
                    blocos.append(b if b and b.tipo != "paragrafo" else Bloco("lista", itens=paragrafos))
    # título: o da apresentação; se não houver, o do 1º slide (e não o nome do arquivo, 04/11).
    # O subtítulo curto do 1º slide com disciplina e série ("Ciências · 6º ano") vira o rótulo de cima.
    primeiro = (apresentacao.core_properties.title or "").strip()
    rotulo = ""
    if not primeiro and blocos and blocos[0].tipo == "titulo":
        seguinte = blocos[1] if len(blocos) > 1 else None
        capa = seguinte is None or seguinte.tipo == "titulo" or (seguinte.tipo == "paragrafo" and len(seguinte.texto) <= 80)
        if capa:                                     # slide de capa: título e, no máximo, um subtítulo curto
            primeiro = blocos.pop(0).texto
            if blocos and blocos[0].tipo == "paragrafo" and len(blocos[0].texto) <= 60 and SERIE.search(blocos[0].texto):
                rotulo = blocos.pop(0).texto
        else:                                        # 1º slide já é conteúdo: o título dele serve, e ele continua
            primeiro = blocos[0].texto
    return Documento(primeiro or _titulo_do_arquivo(caminho), blocos, cores=cores, figuras_coloridas=figuras_coloridas,
                     rotulo=rotulo)


def _texto_pptx_com_cor(paragrafo, cores: list[str]) -> str:
    """Trecho com cor própria (não preta nem cinza) ganha a forma da cor logo depois (P1)."""
    from .leitor_pdf import nome_da_cor
    from .transformacoes import SIMBOLOS
    partes = []
    for run in paragrafo.runs:
        texto = run.text
        nome = None
        try:
            if run.font.color is not None and run.font.color.type is not None and run.font.color.rgb is not None:
                rgb = run.font.color.rgb
                nome = nome_da_cor((rgb[0] / 255, rgb[1] / 255, rgb[2] / 255))
        except (AttributeError, TypeError, ValueError):
            nome = None
        if nome and texto.strip():
            if nome not in cores:
                cores.append(nome)
            texto = texto.rstrip() + f" ({SIMBOLOS.get(nome, '■')}) "
        partes.append(texto)
    return re.sub(r"\s+", " ", "".join(partes)).strip()


# ---------- vídeo e áudio ----------

def _titulo_do_arquivo(caminho: Path) -> str:
    """"3-audio-aula" -> "Audio aula"; "Aula-falada-sobre-a-água" -> "Aula falada sobre a água"."""
    nome = re.sub(r"^\d+[-_ .]*", "", caminho.stem)
    nome = re.sub(r"[-_]+", " ", nome).strip() or caminho.stem
    return nome[:1].upper() + nome[1:]


def _ler_midia(caminho: Path, modelo: str, ia=None) -> Documento:
    """Transcreve o áudio. 1º faster-whisper (local, sem internet depois de baixar o modelo);
    se não estiver instalado, a IA (Gemini) ouve o arquivo; sem os dois, explica o que fazer."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        if ia is not None:
            return _ler_midia_pela_ia(caminho, ia)
        raise RuntimeError(
            "Vídeo e áudio precisam da inteligência artificial, que ainda não foi ligada neste PRISMA. "
            "Avise quem cuida da PRISMA (página Administração)."
        ) from None

    whisper = WhisperModel(modelo, device="cpu", compute_type="int8")
    segmentos, _ = whisper.transcribe(str(caminho), language="pt", vad_filter=True)

    # agrupa frases em parágrafos: nova pausa longa (>1,5 s) ou ~5 frases
    paragrafos, atual, fim_anterior = [], [], 0.0
    for seg in segmentos:
        if atual and (seg.start - fim_anterior > 1.5 or len(atual) >= 5):
            paragrafos.append(" ".join(atual))
            atual = []
        atual.append(seg.text.strip())
        fim_anterior = seg.end
    if atual:
        paragrafos.append(" ".join(atual))

    doc = Documento(_titulo_do_arquivo(caminho), [Bloco("paragrafo", texto=p) for p in paragrafos])
    _pendencia_transcricao(doc)
    return doc


def _ler_midia_pela_ia(caminho: Path, ia) -> Documento:
    from . import ia as ia_mod
    try:
        dados = ia_mod.transcrever_midia(ia, caminho)
    except ia_mod.ErroIA as erro:
        raise RuntimeError(f"Não consegui transcrever o arquivo: {erro}") from None
    if not dados["paragrafos"]:
        raise RuntimeError("Não encontrei fala neste arquivo. Confira se o áudio está ligado.")
    blocos = [Bloco("paragrafo", texto=p) for p in dados["paragrafos"]]
    if dados["na_tela"]:
        blocos += [Bloco("titulo", texto="O que aparece na tela", nivel=2), Bloco("lista", itens=dados["na_tela"])]
    doc = Documento(_titulo_do_arquivo(caminho), blocos)
    _pendencia_transcricao(doc, pela_ia=not dados.get("so_fala"))
    if dados.get("so_fala"):
        doc.pendencias.append("A IA escolhida para áudio só ouviu a fala do vídeo: slides, fórmulas e imagens "
                              "mostrados na tela não entraram. Acrescente o que for importante.")
    return doc


def _pendencia_transcricao(doc: Documento, pela_ia: bool = False) -> None:
    if pela_ia:
        doc.pendencias.append(
            "O texto veio da transcrição feita pela IA: o professor precisa conferir nomes, números e termos "
            "técnicos, e a lista \"O que aparece na tela\", antes de aprovar.")
        return
    doc.pendencias.append(
        "O texto veio da transcrição automática do áudio: o professor precisa conferir nomes, "
        "números e termos técnicos. Imagens e slides mostrados no vídeo não foram lidos."
    )
