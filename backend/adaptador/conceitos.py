"""Conceitos-chave que não podem sumir na Leitura Fácil (pedido da banca do hackathon, 02/11).

Na final, um teste mostrou a Leitura Fácil perdendo "condensação" e "lençóis freáticos". Agora:
1. a lista de conceitos do material sai de três fontes: o professor (campo opcional no envio), a IA (lista os
   conceitos com as palavras exatas do texto) e uma regra simples sem IA (palavras técnicas que se repetem ou
   aparecem em títulos);
2. cada trecho reescrito é conferido: se um conceito que estava no original sumiu, o trecho volta para a IA
   com a ordem de manter aquele termo; se ainda assim sumir, o trecho fica com o texto original dividido em
   frases curtas (o conceito fica) e o professor é avisado;
3. a revisão mostra a lista: cada conceito, em cada versão, conferido.
A comparação ignora acento, maiúscula e plural ("Lençol freático" casa com "lençóis freáticos").
"""
from __future__ import annotations

import re
import unicodedata

from .modelo import Documento

MAXIMO = 15
SUFIXOS = re.compile(r"(?:ção|ções|são|sões|mento|mentos|dade|dades|ismo|ismos|ose|oses|logia|grafia|ário|ária|"
                     r"ários|árias|ico|ica|icos|icas|ência|ências|ância|âncias)$")
COMUNS = {"educação", "atenção", "questão", "questões", "condição", "condições", "situação", "situações", "relação",
          "relações", "informação", "informações", "explicação", "alternativa", "alternativas", "exercício",
          "exercícios", "resposta", "respostas", "importância", "momento", "momentos", "seguinte", "seguintes",
          "conhecimento", "conhecimentos", "específico", "específica", "possibilidade", "realidade", "verdade",
          "necessidade", "atividade", "atividades", "quantidade", "dificuldade", "dificuldades", "público",
          "prático", "prática", "básico", "básica", "único", "única", "último", "última", "lógico", "lógica"}


def normalizar(texto: str) -> str:
    sem = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in sem if not unicodedata.combining(c))


def _radical(palavra: str) -> str:
    p = normalizar(palavra)
    # plural e gênero: "lencois/lencol", "freaticos/freatico", "condensacoes/condensacao"
    for fim, troca in (("oes", "ao"), ("ois", "ol"), ("eis", "el"), ("ais", "al"), ("res", "r"), ("s", "")):
        if len(p) > 4 and p.endswith(fim):
            p = p[: -len(fim)] + troca
            break
    if len(p) > 5 and p[-1] in "aeo":
        p = p[:-1]
    return p[: max(4, len(p) - 1)] if len(p) > 6 else p


def contem(texto: str, termo: str) -> bool:
    """O texto traz o termo? Ignora acento, maiúscula e plural; nas expressões, aceita até 2 palavras no meio."""
    alvo = [_radical(p) for p in re.findall(r"[^\W\d_]+|\d+", texto)]
    partes = [_radical(p) for p in re.findall(r"[^\W\d_]+|\d+", termo)]
    if not partes:
        return True
    for inicio, r in enumerate(alvo):
        if r != partes[0]:
            continue
        pos, ok = inicio, True
        for parte in partes[1:]:
            achou = next((k for k in range(pos + 1, min(pos + 4, len(alvo))) if alvo[k] == parte), None)
            if achou is None:
                ok = False
                break
            pos = achou
        if ok:
            return True
    return False


def _textos(doc: Documento) -> list[tuple[str, bool]]:
    saida = []
    for b in doc.blocos:
        if b.tipo == "titulo":
            saida.append((b.texto, True))
        elif b.tipo in ("paragrafo",):
            saida.append((b.texto, False))
        elif b.tipo in ("lista", "etapas", "quadro", "tabela"):
            saida.extend((x.replace("\t", "; "), False) for x in b.itens)
    return saida


def candidatos_sem_ia(doc: Documento) -> list[str]:
    """Palavras técnicas (terminações como -ção, -ose, -ico) que se repetem no material ou aparecem num título."""
    contagem: dict[str, list] = {}
    for texto, em_titulo in _textos(doc):
        for palavra in re.findall(r"[^\W\d_]{8,}", texto):
            chave = _radical(palavra)
            if palavra.lower() in COMUNS or not SUFIXOS.search(palavra.lower()):
                continue
            item = contagem.setdefault(chave, [palavra.lower(), 0, False])
            item[1] += 1
            item[2] = item[2] or em_titulo
    escolhidos = [(p, n, t) for p, n, t in contagem.values() if n >= 2 or t]
    escolhidos.sort(key=lambda x: (-x[2], -x[1]))
    return [p for p, _, _ in escolhidos[:MAXIMO]]


def escolher(doc: Documento, do_professor: list[str] | None, ia=None) -> tuple[list[str], str]:
    """Lista final (sem repetir) e de onde veio, para a revisão do professor."""
    lista: list[str] = []
    fontes = []

    def juntar(termos, fonte):
        novos = 0
        for t in termos:
            t = re.sub(r"\s+", " ", str(t)).strip(" .,;:")
            if t and len(t) <= 60 and not any(normalizar(t) == normalizar(x) for x in lista):
                lista.append(t)
                novos += 1
        if novos:
            fontes.append(fonte)

    juntar(do_professor or [], "professor")
    if ia is not None:
        from . import ia as ia_mod
        texto = "\n".join(t for t, _ in _textos(doc))
        try:
            pela_ia = [t for t in ia_mod.extrair_conceitos(ia, texto) if contem(texto, t)]   # só o que está no texto
        except Exception:                      # a lista é uma ajuda: se a IA falhar, segue com o resto
            pela_ia = []
        juntar(pela_ia, "IA")
    juntar(candidatos_sem_ia(doc), "regra automática")
    return lista[: MAXIMO + len(do_professor or [])], ", ".join(fontes)


def faltando(original: str, novo: str, termos: list[str]) -> list[str]:
    """Termos que estavam no original e sumiram no texto novo."""
    return [t for t in termos if contem(original, t) and not contem(novo, t)]
