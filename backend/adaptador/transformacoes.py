"""Regras determinísticas do Manual. Não usam IA e sempre funcionam, mesmo sem internet.

Cada função recebe um `Documento` e devolve uma cópia nova com a regra aplicada.
O que mudou fica em `doc.aplicados` e o que precisa de gente fica em `doc.pendencias`
(é isso que o professor vê na fila de aprovação, critério P10.1).
"""
from __future__ import annotations

import copy
import re

from .modelo import Bloco, Documento
from .modelo import n_de

# ---------- P1: cor nunca sozinha ----------

# cada cor ganha uma forma diferente, que não depende de enxergar a cor
SIMBOLOS = {
    "vermelho": "▲", "verde": "●", "azul": "■", "amarelo": "◆",
    "laranja": "★", "roxo": "✚", "rosa": "♥", "preto": "▼",
    "branco": "○", "marrom": "◇", "cinza": "▬",
}
# toda forma escrita (feminino, plural) -> nome-base que tem símbolo
_FORMAS = {
    "vermelho": "vermelho", "vermelha": "vermelho", "vermelhos": "vermelho", "vermelhas": "vermelho",
    "verde": "verde", "verdes": "verde",
    "azul": "azul", "azuis": "azul",
    "amarelo": "amarelo", "amarela": "amarelo", "amarelos": "amarelo", "amarelas": "amarelo",
    "laranja": "laranja", "laranjas": "laranja",
    "roxo": "roxo", "roxa": "roxo", "roxos": "roxo", "roxas": "roxo",
    "rosa": "rosa", "rosas": "rosa",
    "preto": "preto", "preta": "preto", "pretos": "preto", "pretas": "preto",
    "branco": "branco", "branca": "branco", "brancos": "branco", "brancas": "branco",
    "marrom": "marrom", "marrons": "marrom",
    "cinza": "cinza", "cinzas": "cinza",
}
COR = re.compile(
    r"\b(" + "|".join(sorted(_FORMAS, key=len, reverse=True)) + r")\b(?!\s*\([▲●■◆★✚♥▼○◇▬]\))",
    re.I,
)


def _base(cor: str) -> str:
    return _FORMAS.get(cor.lower(), cor.lower())


def cor_com_simbolo(doc: Documento) -> Documento:
    """P1.1 (decisão do time, 31/10): a legenda entra quando o material USA cor para passar informação,
    não quando aparece a palavra "vermelho". O leitor já marcou cada trecho de texto colorido com a forma
    da cor (ex.: "as barras em vermelho (▲)") e listou as figuras coloridas. Aqui entram a legenda e os avisos."""
    novo = copy.deepcopy(doc)
    if novo.cores:
        legenda = Bloco("quadro", "Legenda das cores",
                        [f"{SIMBOLOS.get(c, '■')} = trecho que no original estava em {c}" for c in novo.cores])
        novo.blocos.insert(0, legenda)
        novo.aplicados.append(
            f"P1.1 Cor nunca sozinha: {n_de(len(novo.cores), 'cor', 'cores')} de texto ganharam símbolo e uma legenda no topo."
        )
    imagens = [f for f in novo.figuras_coloridas if f.startswith("imagens/")]
    desenhos = [f for f in novo.figuras_coloridas if not f.startswith("imagens/")]
    if imagens:
        novo.pendencias.append(
            f"P1.2: {n_de(len(imagens), 'imagem colorida', 'imagens coloridas')}. Na descrição, diga o que cada cor representa "
            "(por exemplo: \"barras vermelhas: meninas\"). É assim que o aluno daltônico e a versão Ouvir entendem o desenho."
        )
        for b in novo.blocos:
            if b.tipo == "imagem" and b.arquivo in imagens:
                b.colorida = True
    if desenhos:
        novo.pendencias.append(
            "P1.2: o material tem desenho colorido feito no próprio arquivo (" + "; ".join(desenhos) + "). "
            "Ele não vira imagem: confira se o texto explica o que cada cor significa."
        )
    return novo


# ---------- P6: estrutura previsível ----------

IMPERATIVOS = (
    "abra|anote|apague|calcule|circule|compare|complete|copie|corrija|desenhe|discuta|"
    "escolha|escreva|explique|faça|identifique|ligue|leia|marque|meça|observe|ordene|"
    "pegue|pesquise|pinte|preencha|recorte|responda|resolva|separe|sublinhe|use|"
    "verifique|visite|junte|cole|conte|descreva|liste|monte|mostre|relacione|resuma"
)
INICIA_COM_ORDEM = re.compile(rf"^\W*(?:primeiro,?\s+)?({IMPERATIVOS})\b", re.I)
SEPARADOR = re.compile(
    r"\s*;\s*|[,.]?\s+(?:e,?\s+)?(?:depois|em seguida|a seguir|logo depois|por fim|finalmente|então)\b,?\s+"
    rf"|\s+e\s+(?=(?:{IMPERATIVOS})\b)|,\s+(?=(?:{IMPERATIVOS})\b)",
    re.I,
)


def _limpar_passo(texto: str) -> str:
    texto = re.sub(r"^\W*(?:primeiro|depois|em seguida|por fim)\b,?\s*", "", texto, flags=re.I)
    texto = re.sub(r"\s+e$", "", texto.strip(" ,;."))  # sobra de "…, e por fim,"
    texto = texto.strip(" ,;.")
    return texto[:1].upper() + texto[1:] if texto else texto


def _passos(paragrafo: str) -> list[str]:
    passos = []
    for frase in re.split(r"(?<=[.!?])\s+", paragrafo.strip()):
        passos.extend(_limpar_passo(p) for p in SEPARADOR.split(frase) if p and p.strip())
    return [p for p in passos if p]


def instrucoes_em_etapas(doc: Documento) -> Documento:
    novo = copy.deepcopy(doc)
    saida: list[Bloco] = []
    convertidos = 0
    for b in novo.blocos:
        # conta e expressão não se dividem em passos: "mmc (20 ; 30)" tem ";" mas não é lista de ações
        com_conta = "⟦" in b.texto or re.search(r"\([^)]*;[^)]*\)", b.texto)
        if b.tipo == "paragrafo" and not com_conta and INICIA_COM_ORDEM.match(b.texto):
            passos = _passos(b.texto)
            if len(passos) >= 2:
                saida.append(Bloco("etapas", itens=passos))
                convertidos += 1
                continue
        saida.append(b)
    novo.blocos = saida
    if convertidos:
        novo.aplicados.append(
            f"P6.2 Estrutura previsível: {n_de(convertidos, 'instrução virou', 'instruções viraram')} passos numerados, um por ação."
        )
    return novo


def quadro_hoje_vamos(doc: Documento, maximo: int = 5) -> Documento:
    """P6.1: abre o material dizendo o que vai acontecer (usa os títulos da aula; até `maximo` etapas)."""
    novo = copy.deepcopy(doc)
    titulos = [b.texto for b in novo.blocos if b.tipo == "titulo" and b.nivel <= 2]
    if len(titulos) >= 2:
        # fica depois da legenda de cores (se houver), mas antes do conteúdo
        pos = sum(1 for b in novo.blocos[:1] if b.tipo == "quadro")
        novo.blocos.insert(pos, Bloco("quadro", "Hoje vamos", titulos[:maximo]))
        novo.aplicados.append("P6.1: quadro \"Hoje vamos\" acrescentado no começo, com os assuntos da aula.")
        if len(titulos) > maximo:
            novo.pendencias.append(
                f"P6.1: a aula tem {len(titulos)} assuntos e o quadro aceita no máximo {maximo}. "
                "Escolha quais mostrar ou divida a aula."
            )
    return novo


def sinalizar_linguagem_figurada(doc: Documento) -> Documento:
    """Só avisa o professor; não reescreve (reescrever exige revisão humana)."""
    novo = copy.deepcopy(doc)
    expressoes = ["chover no molhado", "pagar o pato", "de cabeça", "pisar na bola",
                  "um mar de", "quebrar a cabeça", "ficar de olho", "dar uma mão"]
    # olha também dentro de listas e passos (a instrução costuma virar passos antes desta regra)
    textos = [b.texto for b in novo.blocos if b.texto] + [i for b in novo.blocos for i in b.itens]
    achadas = sorted({e for x in textos for e in expressoes if e in x.lower()})
    if achadas:
        novo.pendencias.append(
            "P6.3: expressões de sentido figurado encontradas (" + ", ".join(achadas)
            + "). Considere trocar por linguagem literal."
        )
    return novo


# ---------- P4: imagem com descrição ----------

def imagens_com_descricao(doc: Documento, descrever=None) -> Documento:
    """`descrever(caminho_da_imagem) -> str|None` é a IA (opcional). Sem ela, vira pendência (P4.1)."""
    novo = copy.deepcopy(doc)
    sem = por_ia = decorativas = reservados = 0
    fica = []
    contexto = ""
    for b in novo.blocos:
        if b.tipo in ("paragrafo", "titulo"):
            contexto = b.texto                    # o enunciado logo antes da figura ajuda a descrição (06/11)
        elif b.tipo == "lista":
            contexto = " ".join(b.itens)
        if b.tipo == "imagem" and not b.alt:
            try:
                texto = descrever(b.arquivo, contexto) if descrever else None
            except TypeError:                     # descrever antigo, que só recebe o arquivo
                texto = descrever(b.arquivo) if descrever else None
            if texto and texto.upper().startswith("RESERVADO:"):
                reservados += 1                   # "[INSERIR IMAGEM: …]" de slide: não é figura, sai da versão
                continue
            if texto:
                if texto.upper().startswith("DECORATIVA:"):      # P4.5: a IA acha que é só enfeite
                    texto = texto[len("DECORATIVA:"):].strip()
                    decorativas += 1
                b.alt, b.origem_alt = texto, "ia"
                por_ia += 1
            else:
                sem += 1
        fica.append(b)
    novo.blocos = fica
    if reservados:
        novo.aplicados.append(f"P4: {n_de(reservados, 'espaço reservado', 'espaços reservados')} de slide sem figura (\"[INSERIR IMAGEM]\") "
                              "ficaram de fora da versão.")
    if por_ia:
        um = por_ia == 1
        novo.aplicados.append(f"P4.2: {'1 descrição de imagem escrita' if um else f'{por_ia} descrições de imagem escritas'}"
                              " pela IA, explicando a figura como um professor faria.")
        novo.pendencias.append(
            f"P4.2: {'1 descrição de imagem foi escrita' if um else f'{por_ia} descrições de imagem foram escritas'} pela IA. "
            "Leia e corrija o que precisar antes de aprovar."
        )
    if decorativas:
        um = decorativas == 1
        novo.pendencias.append(
            f"P4.5: {'1 imagem parece' if um else f'{decorativas} imagens parecem'} só enfeite. Decida se "
            f"{'fica' if um else 'ficam'} no material."
        )
    if sem:
        um = sem == 1
        novo.pendencias.append(
            f"P4.1: {'1 imagem ainda não tem' if um else f'{sem} imagens ainda não têm'} descrição. Escreva abaixo: "
            "é o que o aluno cego e a versão Ouvir recebem."
        )
    return novo


# ---------- P3: Leitura Fácil (usa IA; o código confere os limites do manual) ----------

ABREVIACAO = re.compile(r"\b(?:ex|etc|obs|p\.ex|cf|aprox)\.|[\\&<§#]", re.I)


def _frases(texto: str) -> list[str]:
    """Frases do texto. Pedaço sem letra nem número ("." de linha pontilhada) não é frase."""
    return [f.strip() for f in re.split(r"(?<=[.!?])\s+", texto.strip()) if TEM_CONTEUDO.search(f)]


# ---------- estrutura: sumário, subtítulos numerados, marcadores ----------

NOMES_SUMARIO = {"sumário", "sumario", "índice", "indice", "conteúdo", "conteudo", "conteúdos", "lista de figuras",
                 "lista de tabelas"}
ENTRADA_SUMARIO = re.compile(r"^(?:\d+(?:\.\d+)*\s+)?[^\d=×].{0,90}?(?:\s*(?:[._…·]\s?){2,}\s*|\s+)\d{1,3}$")
SUBTITULO_NUMERADO = re.compile(r"^(\d{1,2}(?:\.\d{1,2}){1,2})\s+([A-ZÁÉÍÓÚÂÊÔÃÕÇ][^=×<>]{2,80})$")
MARCADOR = re.compile(r"^\s*[•▪●◦‣⁃■□➢✓–-]\s+(.+)$", re.S)


def _setas(texto: str) -> str:
    """Setas de equação química que o LaTeX desenha com pedaços ("−↽−−⇀−", "−−→") viram um símbolo só."""
    texto = re.sub(r"[−-]*↽[−-]*⇀[−-]*|[−-]*⇀[−-]*↽[−-]*", " ⇌ ", texto)
    texto = re.sub(r"[−-]{2,}\s*(⟦\^\{[^}]*\}⟧)\s*→", r" →\1 ", texto)
    texto = re.sub(r"[−-]{2,}→", " → ", texto)
    return re.sub(r"\s{2,}", " ", texto).strip()


def arrumar_estrutura(doc: Documento) -> Documento:
    """Ajustes de estrutura que muitos PDFs (relatórios, apostilas em LaTeX/Word) pedem:
    - o sumário sai: os números de página não valem na versão adaptada, e o quadro "Hoje vamos" já lista os assuntos;
    - "2.1 Materiais e reagentes" em letra comum vira subtítulo (P6: estrutura previsível);
    - parágrafos seguidos que começam com "•" viram uma lista."""
    novo = copy.deepcopy(doc)
    saida: list[Bloco] = []
    blocos = novo.blocos
    i, sumario = 0, 0
    while i < len(blocos):
        b = blocos[i]
        texto = (b.texto or "").strip()
        if b.tipo in ("titulo", "paragrafo") and texto.lower().rstrip(":") in NOMES_SUMARIO:
            j = i + 1
            while j < len(blocos) and blocos[j].tipo in ("titulo", "paragrafo") \
                    and ENTRADA_SUMARIO.match((blocos[j].texto or "").strip()):
                j += 1
            if j - i >= 3:                      # pelo menos 2 entradas: é sumário mesmo
                sumario += j - i - 1
                i = j
                continue
        if b.tipo == "paragrafo" and (m := SUBTITULO_NUMERADO.match(texto)) and not texto.endswith((".", ":", ";")) \
                and len(texto.split()) <= 14:
            saida.append(Bloco("titulo", texto=texto, nivel=3))
            i += 1
            continue
        if b.tipo == "paragrafo" and MARCADOR.match(texto):
            itens = []
            while i < len(blocos) and blocos[i].tipo == "paragrafo" and (m := MARCADOR.match((blocos[i].texto or "").strip())):
                itens.append(m.group(1).strip())
                i += 1
            if len(itens) >= 2:
                saida.append(Bloco("lista", itens=itens))
            else:
                saida.append(Bloco("paragrafo", texto=texto))
            continue
        if b.tipo == "paragrafo":
            b.texto = _setas(b.texto)
            anterior = saida[-1] if saida else None
            # parágrafo cortado pela troca de página: "...com água" + "dura. Ao término..."
            # (equação em destaque não é parágrafo cortado: "1/2 + 1/4 = 3/4" + "metade", 04/11)
            from . import tipografia
            if anterior is not None and anterior.tipo == "paragrafo" and re.match(r"[a-zà-ú]", texto) \
                    and not re.search(r"[.!?:;)⟧]$", anterior.texto.strip()) \
                    and not tipografia.so_formula(anterior.texto):
                anterior.texto = anterior.texto.rstrip() + " " + b.texto.lstrip()
                i += 1
                continue
        saida.append(b)
        i += 1
    novo.blocos = saida
    if sumario:
        novo.aplicados.append(f"P6: o sumário ({sumario} linhas) saiu, porque os números de página não valem "
                              "na versão adaptada. O quadro \"Hoje vamos\" mostra os assuntos.")
    return novo


# ---------- linhas para o aluno escrever a resposta ----------

TEM_CONTEUDO = re.compile(r"[^\W_]")                     # letra ou número
PREENCHER = re.compile(r"(?:[._…·\-–—]\s?){5,}")       # "..........", "_____", "-----"


def linhas_de_resposta(doc: Documento) -> Documento:
    """Linha pontilhada ou sublinhada (espaço para o aluno escrever) vira um bloco "resposta":
    na página aparece como pauta, e a IA e o leitor de voz não recebem pontinhos.
    Dentro de uma frase ("Nome: ______"), a linha fica curta e igual em todo lugar."""
    novo = copy.deepcopy(doc)
    saida: list[Bloco] = []

    def resposta(n: int) -> None:
        if saida and saida[-1].tipo == "resposta":
            saida[-1].nivel += n
        else:
            saida.append(Bloco("resposta", nivel=n))         # nivel = quantas linhas

    def so_preencher(t: str) -> bool:
        return bool(t.strip()) and not TEM_CONTEUDO.search(t)

    def encurtar(t: str) -> str:
        return re.sub(r"\s{2,}", " ", PREENCHER.sub(" ______ ", t)).strip()

    for b in novo.blocos:
        if b.tipo == "paragrafo":
            if so_preencher(b.texto):
                resposta(max(1, b.texto.count("\n") + 1, round(len(re.sub(r"\s", "", b.texto)) / 80)))
                continue
            # título seguido de pontilhado na mesma linha ("3.1 Ação do Sabão ........")
            b.texto = re.sub(r"\s*(?:[.…·]\s?){5,}\s*$", "", b.texto)
            b.texto = encurtar(b.texto)
            saida.append(b)
        elif b.tipo in ("lista", "etapas", "quadro"):
            vazios = sum(1 for x in b.itens if so_preencher(x) or not x.strip())
            b.itens = [encurtar(x) for x in b.itens if x.strip() and not so_preencher(x)]
            if b.itens or b.tipo == "quadro":
                saida.append(b)
            if vazios:
                resposta(vazios)
        elif b.tipo == "titulo":
            b.texto = re.sub(r"[\s._…·]+$", "", b.texto) or b.texto     # título não termina em ponto
            saida.append(b)
        else:
            saida.append(b)
    novo.blocos = saida
    return novo


def _palavras(frase: str) -> int:
    # fórmula (⟦…⟧) conta como uma palavra só
    return len(re.findall(r"\w+", re.sub(r"⟦(?:[^⟦⟧]|⟦[^⟧]*⟧)*⟧", " F ", frase)))


def _chave_trecho(texto: str) -> str:
    """O mesmo trecho, mesmo com espaços diferentes, tem a mesma chave."""
    return re.sub(r"\s+", " ", str(texto)).strip()


def leitura_facil(doc: Documento, nivel: str, reescrever, max_palavras: int,
                  conceitos: list[str] | None = None, do_professor: dict | None = None) -> Documento:
    """`reescrever(textos, refazer=False, obrigatorios=None) -> (textos, glossario, avisos)` é a IA.
    Aplica P3.2, P3.4 e confere P3.1, P3.5 e os conceitos-chave (P3.7)."""
    from .conceitos import contem
    novo = copy.deepcopy(doc)
    alvos = []  # (bloco, índice do item ou None, texto)
    for b in novo.blocos:
        if b.tipo == "paragrafo" and TEM_CONTEUDO.search(b.texto):
            alvos.append((b, None, b.texto))
        elif b.tipo in ("lista", "etapas"):
            alvos.extend((b, i, x) for i, x in enumerate(b.itens) if TEM_CONTEUDO.search(x))
    if not alvos:
        return novo

    conceitos = conceitos or []
    # trechos que o professor reescreveu à mão (05/11): não vão para a IA e valem em toda nova geração
    do_professor = {_chave_trecho(k): v for k, v in (do_professor or {}).items() if str(v).strip()}
    meus = {k for k, a in enumerate(alvos) if _chave_trecho(a[2]) in do_professor}
    para_ia = [k for k in range(len(alvos)) if k not in meus]
    textos: list[str] = [""] * len(alvos)
    glossario, avisos = [], []
    for k in meus:
        textos[k] = do_professor[_chave_trecho(alvos[k][2])].strip()
    if para_ia:
        termos_ia = [[c for c in conceitos if contem(alvos[k][2], c)] for k in para_ia]
        entrada = [alvos[k][2] for k in para_ia]
        resultado = reescrever(entrada, obrigatorios=termos_ia) if conceitos else reescrever(entrada)
        for k, t in zip(para_ia, resultado[0]):
            textos[k] = t
        glossario = resultado[1]
        avisos = list(resultado[2]) if len(resultado) > 2 else []
    termos = [[c for c in conceitos if contem(a[2], c)] for a in alvos]
    if meus:
        novo.aplicados.append(f"P10: {n_de(len(meus), 'trecho', 'trechos')} do texto mais direto escritos pelo professor.")

    # P3.1: trecho com frase longa volta para a IA uma vez, com a instrução reforçada
    refazer = [k for k, t in enumerate(textos) if k not in meus and any(_palavras(f) > max_palavras for f in _frases(t))]
    if refazer:
        segundo = (reescrever([textos[k] for k in refazer], refazer=True, obrigatorios=[termos[k] for k in refazer])
                   if conceitos else reescrever([textos[k] for k in refazer], refazer=True))
        novos, glos2 = segundo[0], segundo[1]
        avisos += list(segundo[2]) if len(segundo) > 2 else []
        for k, t in zip(refazer, novos):
            antes = sum(_palavras(f) > max_palavras for f in _frases(textos[k]))
            if sum(_palavras(f) > max_palavras for f in _frases(t)) < antes:
                textos[k] = t
        nomes = {g["termo"] for g in glossario}
        glossario = glossario + [g for g in glos2 if g["termo"] not in nomes]
        novo.aplicados.append(f"P3.1: {n_de(len(refazer), 'trecho com frase longa voltou', 'trechos com frase longa voltaram')} para a IA reescrever.")

    # os pares (original → texto mais direto) ficam guardados para o professor revisar trecho por trecho
    novo.trechos = [{"original": a[2], "adaptado": t, "professor": k in meus} for k, (a, t) in enumerate(zip(alvos, textos))]
    for (b, i, original), texto in zip(alvos, textos):
        if not TEM_CONTEUDO.search(texto or ""):
            texto = original                  # a IA devolveu só pontuação: fica o texto original
        if i is None:
            b.texto = texto
        else:
            b.itens[i] = texto

    # P3.2: uma frase por linha
    saida: list[Bloco] = []
    for b in novo.blocos:
        if b.tipo == "paragrafo":
            saida.extend(Bloco("paragrafo", texto=f) for f in (_frases(b.texto) or [b.texto]))
        else:
            saida.append(b)
    novo.blocos = saida

    # P3.4: glossário
    if glossario:
        novo.blocos.append(Bloco("quadro", "Palavras difíceis", [f"{g['termo']}: {g['significado']}" for g in glossario]))

    # P3.1 e P3.5: conferência automática do que a IA devolveu
    todas = [f for b in novo.blocos if b.tipo in ("paragrafo", "lista", "etapas")
             for f in (_frases(b.texto) if b.tipo == "paragrafo" else b.itens)]
    longas = [f for f in todas if _palavras(f) > max_palavras]
    sujas = [f for f in todas if ABREVIACAO.search(re.sub(r"⟦(?:[^⟦⟧]|⟦[^⟧]*⟧)*⟧", " ", f))]
    rotulo = {"lf2": "Leitura Fácil II", "lf1": "Leitura Fácil I"}.get(nivel, nivel)
    novo.pendencias.extend(avisos)
    novo.aplicados.append(f"P3 ({rotulo}): {n_de(len(textos), 'texto reescrito', 'textos reescritos')} por IA, uma frase por linha.")
    if conceitos:
        texto_novo = " ".join(todas) + " " + " ".join(b.texto for b in novo.blocos if b.tipo == "titulo")
        texto_antigo = " ".join(a[2] for a in alvos) + " " + " ".join(b.texto for b in doc.blocos if b.tipo == "titulo")
        presentes = [c for c in conceitos if contem(texto_antigo, c)]
        sumidos = [c for c in presentes if not contem(texto_novo, c)]
        novo.conceitos = [{"termo": c, "ok": c not in sumidos} for c in presentes]
        if sumidos:
            novo.pendencias.append(f"P3.7 ({rotulo}): "
                                   + ("1 conceito-chave não aparece" if len(sumidos) == 1
                                      else f"{len(sumidos)} conceitos-chave não aparecem")
                                   + f" no texto mais direto: {', '.join(sumidos)}. Acrescente em \"Trecho por trecho\".")
        else:
            novo.aplicados.append(f"P3.7 ({rotulo}): os {len(presentes)} conceitos-chave conferidos continuam no texto.")
            novo.pendencias.append(f"P3.7 ({rotulo}): os {len(presentes)} conceitos-chave continuam no texto. Leia antes "
                                   "de aprovar: o sentido de cada frase só uma pessoa confere.")
    else:
        novo.pendencias.append(
            f"P3.7 ({rotulo}): a IA reescreveu o texto. Confira se todos os conceitos da aula foram conservados.")
    if longas:
        from .ia import _inicio
        novo.pendencias.append(f"P3.1 ({rotulo}): "
                               + ("1 frase passa" if len(longas) == 1 else f"{len(longas)} frases passam")
                               + f" de {max_palavras} palavras. Por exemplo: \"{_inicio(longas[0], 90)}\"")
    if sujas:
        novo.pendencias.append(f"P3.5 ({rotulo}): "
                               + ("1 frase tem" if len(sujas) == 1 else f"{len(sujas)} frases têm")
                               + " abreviação ou caractere especial.")
    return novo
