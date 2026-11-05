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
        if ia is not None and any("escaneada" in p for p in doc.pendencias):
            doc = _ler_escaneado(doc, pasta_trabalho, ia)
    elif ext in EXT_PPT:
        doc = _ler_pptx(caminho, pasta_trabalho)
    elif ext in EXT_MIDIA:
        doc = _ler_midia(caminho, modelo_audio, ia)
    else:
        raise ValueError(
            f"Formato não suportado: {ext}. Use .pdf, .pptx, .txt, .mp4 ou .mp3."
        )
    doc.origem = caminho.name
    return doc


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


def _tirar_titulo(blocos: list[Bloco], padrao: str) -> tuple[str, list[Bloco]]:
    """O título principal (nível mais alto entre os 3 primeiros blocos) vira o título do documento.
    Cobre apostilas com cabeçalho pequeno antes do título ("Ciências - 5º ano")."""
    # capa de trabalho acadêmico: nome da instituição vem antes do título de verdade (que é o maior)
    candidatos = [(b.nivel, i) for i, b in enumerate(blocos[:10]) if b.tipo == "titulo"]
    if not candidatos:
        return padrao, blocos
    _, i = min(candidatos)
    # "Leitura e tirinhas  Data: ___/___/___": o campo de preencher não faz parte do título (04/11)
    titulo = re.sub(r"\s+(data|nome|turma|n\.?º)\s*(:\s*[_/.\s]*|\s*_{2,}[_/.\s]*)$", "", blocos[i].texto, flags=re.I).strip()
    return titulo or blocos[i].texto, blocos[:i] + blocos[i + 1:]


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
    titulo, blocos = _tirar_titulo(blocos, caminho.stem.replace("-", " ").replace("_", " "))
    return Documento(titulo, blocos)


# ---------- PDF ----------

QUESTAO = re.compile(r"(?:(?<=\s)|^)(\d{1,2})\s*-?\s*\)\s*")
ITEM_LETRA = re.compile(r"(?:(?<=\s)|^)\(?([a-h])\)\s*")
# número de página: "3", "1 / 2", "1/2", "Página 2 de 5", "pág. 2", "- 3 -"
NUMERO_DE_PAGINA = re.compile(r"(?i)(p[áa]g(ina)?\.?\s*)?[-–]?\s*\d{1,3}\s*([/|]\s*\d{1,3}|de\s+\d{1,3})?\s*[-–]?")
# começo de item: "1)", "a)", "•", "( )" de verdadeiro ou falso e "01 " de questão numerada
COMECA_MARCA = re.compile(r"^\s*(?:\d{1,2}\s*-?\s*[).]|\(?[a-h]\)|[-•–*▪●○◦‣⁃■□➢✓]\s|\(\s*[VFvf]?\s*\)\s|0\d\s)", re.I)


def _cortes_em_sequencia(texto: str, padrao: re.Pattern, primeiro, proximo) -> list[int]:
    """Posições onde começa cada marcador de uma sequência (1, 2, 3... ou a, b, c...).
    Só conta se a sequência estiver em ordem: "(14 ; 5 )" não vira questão 5."""
    cortes, esperado = [], None
    for m in padrao.finditer(texto):
        valor = m.group(1)
        if esperado is None:
            if valor != primeiro(valor) and m.start() > 0:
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
    partes = [texto[a:b].strip() for a, b in zip([0] + q[1:], q[1:] + [len(texto)])] if len(q) >= 2 else [texto]
    if q and q[0] > 0 and len(q) >= 2:
        partes = [texto[:q[0]].strip()] + partes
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


def _juntar_itens_de_letra(blocos: list[Bloco]) -> list[Bloco]:
    """Parágrafos seguidos que começam com (a), (b)... viram uma lista só."""
    saida: list[Bloco] = []
    for b in blocos:
        m = ITEM_LETRA.match(b.texto) if b.tipo == "paragrafo" else None
        if m and saida and saida[-1].tipo == "lista" and saida[-1].itens:
            ultimo = ITEM_LETRA.match(saida[-1].itens[-1])
            if ultimo and ord(m.group(1)) == ord(ultimo.group(1)) + 1:
                saida[-1].itens.append(b.texto)
                continue
        if m and m.group(1) == "a" and b.tipo == "paragrafo":
            saida.append(Bloco("lista", itens=[b.texto]))
            continue
        saida.append(b)
    # lista de um item só volta a ser parágrafo
    return [Bloco("paragrafo", texto=b.itens[0]) if b.tipo == "lista" and len(b.itens) == 1 and ITEM_LETRA.match(b.itens[0]) else b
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
            texto = " ".join(L.texto for L in grupo)
            texto = re.sub(r"(\w)[-\u00ad\u2010\u2011] (?=[a-zà-ú])", r"\1", texto)   # palavra quebrada no fim da linha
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
            elif len(texto) <= 80 and negrito and not texto.endswith(".") and not COMECA_MARCA.match(texto):
                blocos.append(Bloco("titulo", texto, nivel=3))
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
                blocos.append(Bloco("imagem", arquivo=f"imagens/{nome}"))
                fotos_da_pagina.setdefault(n, []).append(
                    (blocos[-1], (x.x1 - x.x0) * (x.y1 - x.y0) / max(1.0, pg.largura * pg.altura)))
                if lp.imagem_colorida(x.dados):
                    figuras_coloridas.append(f"imagens/{nome}")
                continue
            L = x
            if grupo:
                ant = grupo[-1]
                mesma = (L.zona == ant.zona and -0.5 * L.tam < L.topo - ant.fundo < 0.9 * L.tam
                         and 0.9 <= L.tam / ant.tam <= 1.11   # "Peso" (12,9 pt) em cima do texto (11 pt) é subtítulo
                         and L.negrito == ant.negrito and not COMECA_MARCA.match(L.texto)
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
        outro_titulo = any(x.tipo == "titulo" for k, x in enumerate(blocos[:5]) if k != i)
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
    blocos = _juntar_itens_de_letra(blocos)
    blocos = _juntar_titulo_cortado(blocos)
    titulo, blocos = _tirar_titulo(blocos, caminho.stem)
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
            doc.pendencias.append("Este PDF parece ser uma imagem escaneada (sem texto). É preciso aplicar OCR antes.")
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
            novos.append(Bloco("imagem", arquivo=f"imagens/{nome}"))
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
        return Bloco("imagem", arquivo=f"imagens/{nome}")
    except Exception:
        return None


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
        doc.pendencias.append(f"PDF escaneado: a IA não conseguiu ler as páginas ({falhou[0]}).")
        return doc
    titulo, blocos = _tirar_titulo(novos, doc.titulo)
    doc.titulo, doc.blocos = titulo, blocos
    doc.pendencias = [p for p in doc.pendencias if "escaneada" not in p]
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
    for slide in apresentacao.slides:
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
                blocos.append(Bloco("imagem", arquivo=f"imagens/{nome}", alt=alt))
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
            "Avise quem cuida do PRISMA (página Administração)."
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
