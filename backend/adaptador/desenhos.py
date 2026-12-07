"""Biblioteca de desenhos da PRISMA (07/12, decisão do Gabriel: "biblioteca de desenhos").

A IA gratuita escreve bem, mas desenha mal. Aqui ficam ~60 desenhos simples, feitos à mão em SVG (64 × 64), nas cores
da PRISMA. A IA só ESCOLHE pelo nome ("sol", "gota", "celula"); se não escolher, a PRISMA acha pelo sentido das
palavras da cena (`achar`). Assim a cena nunca fica vazia nem com desenho errado.

Para acrescentar um desenho: um nome curto, as palavras que o chamam e o SVG (só formas simples; texto, nunca).
"""
from __future__ import annotations

import re
import unicodedata

C, L, T, V, A, M, B, R = "#1F6FB2", "#A3401F", "#1E2235", "#2E7D4F", "#FFC93C", "#8C6D1F", "#FFFFFF", "#C0392B"

# nome: (palavras que chamam, SVG interno)
DESENHOS: dict[str, tuple[str, str]] = {
    # natureza e ciências
    "sol": ("sol calor luz dia energia solar", f'<circle cx="32" cy="32" r="13" fill="{A}"/><g stroke="{A}" stroke-width="4" stroke-linecap="round"><path d="M32 6v8M32 50v8M6 32h8M50 32h8M13 13l6 6M45 45l6 6M51 13l-6 6M19 45l-6 6"/></g>'),
    "lua": ("lua noite satelite", f'<path d="M40 10a22 22 0 1 0 14 34A18 18 0 0 1 40 10z" fill="{A}"/>'),
    "estrela": ("estrela astro ceu galaxia", f'<path d="M32 6l7 17 18 1-14 11 5 18-16-10-16 10 5-18L7 24l18-1z" fill="{A}" stroke="{T}" stroke-width="2"/>'),
    "nuvem": ("nuvem ceu condensacao", f'<path d="M18 46h30a10 10 0 0 0 0-20 14 14 0 0 0-27-4 11 11 0 0 0-3 24z" fill="{B}" stroke="{T}" stroke-width="3"/>'),
    "chuva": ("chuva precipitacao chover temporal", f'<path d="M18 34h30a9 9 0 0 0 0-18 13 13 0 0 0-25-3 10 10 0 0 0-5 21z" fill="{B}" stroke="{T}" stroke-width="3"/><g stroke="{C}" stroke-width="4" stroke-linecap="round"><path d="M22 42l-3 8M34 42l-3 8M46 42l-3 8"/></g>'),
    "gota": ("agua gota liquido evaporacao umidade", f'<path d="M32 6C24 20 16 30 16 40a16 16 0 0 0 32 0c0-10-8-20-16-34z" fill="{C}"/><path d="M24 40a8 8 0 0 0 8 8" stroke="{B}" stroke-width="3" fill="none"/>'),
    "vapor": ("vapor gas evaporar fumaca", f'<g fill="none" stroke="{C}" stroke-width="4" stroke-linecap="round"><path d="M20 54c-6-8 6-12 0-20s6-12 0-20"/><path d="M32 54c-6-8 6-12 0-20s6-12 0-20"/><path d="M44 54c-6-8 6-12 0-20s6-12 0-20"/></g>'),
    "gelo": ("gelo solido congelar frio neve", f'<rect x="14" y="14" width="36" height="36" rx="4" fill="#CDEBFE" stroke="{C}" stroke-width="3"/><path d="M22 22l8 8" stroke="{B}" stroke-width="3"/>'),
    "fogo": ("fogo chama calor combustao queimar", f'<path d="M32 6c4 12 16 16 16 30a16 16 0 0 1-32 0c0-8 6-12 8-20 4 6 4 10 8 12 2-8 0-14 0-22z" fill="{L}"/><path d="M32 40c2 4 6 6 6 10a6 6 0 0 1-12 0c0-4 4-6 6-10z" fill="{A}"/>'),
    "rio": ("rio lago mar oceano agua corrente", f'<path d="M4 24c10-8 18 8 28 0s18 8 28 0v12c-10 8-18-8-28 0S14 28 4 36z" fill="{C}"/><path d="M4 44c10-8 18 8 28 0s18 8 28 0v8c-10 8-18-8-28 0S14 44 4 52z" fill="#57B3F9"/>'),
    "montanha": ("montanha relevo serra morro", f'<path d="M4 54L24 18l12 20 8-12 16 28z" fill="{V}"/><path d="M24 18l6 10-6-2-6 4z" fill="{B}"/>'),
    "arvore": ("arvore floresta mata vegetacao", f'<rect x="28" y="36" width="8" height="20" fill="{M}"/><circle cx="32" cy="26" r="18" fill="{V}"/>'),
    "planta": ("planta folha fotossintese vegetal broto semente", f'<path d="M32 58V30" stroke="{V}" stroke-width="4"/><path d="M32 34c-14 0-20-10-20-20 12 0 20 8 20 20zM32 30c12 0 18-8 18-18-10 0-18 6-18 18z" fill="{V}"/><rect x="20" y="52" width="24" height="8" fill="{M}"/>'),
    "flor": ("flor polinizacao petala", f'<path d="M32 58V34" stroke="{V}" stroke-width="4"/><g fill="{L}"><circle cx="32" cy="16" r="8"/><circle cx="44" cy="26" r="8"/><circle cx="20" cy="26" r="8"/><circle cx="26" cy="38" r="7"/><circle cx="38" cy="38" r="7"/></g><circle cx="32" cy="28" r="6" fill="{A}"/>'),
    "terra": ("terra planeta mundo globo", f'<circle cx="32" cy="32" r="26" fill="{C}"/><path d="M18 18c6 2 10 8 6 14s4 10 2 16M40 10c-2 8 6 10 10 14M44 40c4 2 6 6 4 10" stroke="{V}" stroke-width="7" fill="none" stroke-linecap="round"/>'),
    "celula": ("celula nucleo membrana citoplasma organela", f'<ellipse cx="32" cy="32" rx="26" ry="20" fill="#E8F5E9" stroke="{V}" stroke-width="3"/><circle cx="30" cy="30" r="8" fill="{V}"/><g fill="{L}"><ellipse cx="46" cy="24" rx="5" ry="3"/><ellipse cx="18" cy="40" rx="5" ry="3"/></g>'),
    "atomo": ("atomo eletron proton materia quimica", f'<circle cx="32" cy="32" r="5" fill="{L}"/><g fill="none" stroke="{C}" stroke-width="3"><ellipse cx="32" cy="32" rx="26" ry="10"/><ellipse cx="32" cy="32" rx="26" ry="10" transform="rotate(60 32 32)"/><ellipse cx="32" cy="32" rx="26" ry="10" transform="rotate(120 32 32)"/></g>'),
    "molecula": ("molecula ligacao composto substancia", f'<g stroke="{T}" stroke-width="3"><path d="M20 40L32 24 44 40"/></g><circle cx="32" cy="24" r="9" fill="{R}"/><circle cx="18" cy="42" r="7" fill="{B}" stroke="{T}" stroke-width="2"/><circle cx="46" cy="42" r="7" fill="{B}" stroke="{T}" stroke-width="2"/>'),
    "tubo": ("tubo ensaio experimento laboratorio reacao", f'<path d="M24 6h16M28 6v36a4 4 0 0 0 8 0V6" fill="none" stroke="{T}" stroke-width="3"/><path d="M28 30h8v12a4 4 0 0 1-8 0z" fill="{V}"/>'),
    "ima": ("ima magnetismo magnetico polo campo", f'<path d="M14 10v22a18 18 0 0 0 36 0V10H38v22a6 6 0 0 1-12 0V10z" fill="{R}"/><rect x="14" y="10" width="12" height="8" fill="#9AA0A8"/><rect x="38" y="10" width="12" height="8" fill="#9AA0A8"/>'),
    "raio": ("raio eletricidade energia eletrica corrente tensao", f'<path d="M36 4L14 36h14l-6 24 24-34H32z" fill="{A}" stroke="{T}" stroke-width="2"/>'),
    "lampada": ("lampada ideia luz circuito", f'<path d="M32 6a16 16 0 0 0-10 28c2 2 3 4 3 8h14c0-4 1-6 3-8A16 16 0 0 0 32 6z" fill="{A}" stroke="{T}" stroke-width="3"/><rect x="25" y="44" width="14" height="10" fill="#9AA0A8"/>'),
    "pilha": ("pilha bateria circuito gerador", f'<rect x="12" y="20" width="36" height="24" rx="3" fill="{T}"/><rect x="48" y="27" width="6" height="10" fill="{T}"/><rect x="14" y="22" width="14" height="20" fill="{A}"/>'),
    "termometro": ("termometro temperatura calor frio grau", f'<rect x="27" y="6" width="10" height="38" rx="5" fill="{B}" stroke="{T}" stroke-width="3"/><circle cx="32" cy="48" r="9" fill="{R}" stroke="{T}" stroke-width="3"/><rect x="30" y="20" width="4" height="26" fill="{R}"/>'),
    "bussola": ("bussola direcao norte sul orientacao", f'<circle cx="32" cy="32" r="26" fill="{B}" stroke="{T}" stroke-width="3"/><path d="M32 10l6 22-6 22-6-22z" fill="{R}"/><path d="M32 32l6 0-6 22-6-22z" fill="#9AA0A8"/>'),
    "coracao": ("coracao sangue circulacao corpo saude", f'<path d="M32 54L10 32a12 12 0 0 1 22-14 12 12 0 0 1 22 14z" fill="{R}"/>'),
    "pulmao": ("pulmao respiracao ar oxigenio", f'<path d="M32 8v20" stroke="{T}" stroke-width="4"/><path d="M30 24c-10-4-20 6-20 22 0 8 8 10 14 6 6-4 6-14 6-28zM34 24c10-4 20 6 20 22 0 8-8 10-14 6-6-4-6-14-6-28z" fill="#E88C9E"/>'),
    "olho": ("olho visao ver enxergar luz", f'<path d="M4 32c16-20 40-20 56 0-16 20-40 20-56 0z" fill="{B}" stroke="{T}" stroke-width="3"/><circle cx="32" cy="32" r="10" fill="{C}"/><circle cx="32" cy="32" r="4" fill="{T}"/>'),
    "cerebro": ("cerebro mente pensar memoria", f'<path d="M20 50c-10 0-14-10-10-16-6-6 0-16 8-16 2-8 14-10 18-4 8-4 18 2 16 10 8 4 6 16-2 18 0 8-10 10-14 8z" fill="#E88C9E" stroke="{T}" stroke-width="3"/>'),
    "osso": ("osso esqueleto corpo", f'<path d="M18 14a6 6 0 1 0-4 10l26 26a6 6 0 1 0 10 4 6 6 0 1 0-4-10L20 18a6 6 0 0 0-2-4z" fill="{B}" stroke="{T}" stroke-width="3"/>'),
    "peixe": ("peixe animal aquatico mar", f'<path d="M8 32c10-14 30-14 40 0-10 14-30 14-40 0z" fill="{C}"/><path d="M48 32l10-10v20z" fill="{C}"/><circle cx="18" cy="30" r="2.5" fill="{B}"/>'),
    "passaro": ("passaro ave voar animal", f'<path d="M8 34c10-6 20-6 26 0 8-10 18-12 24-10-6 4-10 10-14 18-10 6-26 4-36-8z" fill="{L}"/><circle cx="46" cy="26" r="2" fill="{T}"/>'),
    "coelho": ("coelho animal herbivoro mamifero cadeia", f'<ellipse cx="32" cy="44" rx="16" ry="12" fill="#D9D2C5" stroke="{T}" stroke-width="2"/><ellipse cx="26" cy="18" rx="4" ry="12" fill="#D9D2C5" stroke="{T}" stroke-width="2"/><ellipse cx="38" cy="18" rx="4" ry="12" fill="#D9D2C5" stroke="{T}" stroke-width="2"/><circle cx="32" cy="34" r="10" fill="#D9D2C5" stroke="{T}" stroke-width="2"/>'),
    "inseto": ("inseto abelha formiga bicho", f'<ellipse cx="32" cy="36" rx="12" ry="16" fill="{A}" stroke="{T}" stroke-width="3"/><path d="M22 32h20M22 40h20" stroke="{T}" stroke-width="3"/><ellipse cx="20" cy="20" rx="10" ry="6" fill="#CDEBFE"/><ellipse cx="44" cy="20" rx="10" ry="6" fill="#CDEBFE"/>'),
    # matemática
    "pizza": ("pizza fracao parte inteiro metade terco quarto", f'<circle cx="32" cy="32" r="26" fill="{A}" stroke="{L}" stroke-width="4"/><path d="M32 32V6M32 32l22 13M32 32L10 45" stroke="{L}" stroke-width="3"/><g fill="{R}"><circle cx="24" cy="22" r="3"/><circle cx="42" cy="26" r="3"/><circle cx="30" cy="44" r="3"/></g>'),
    "regua": ("regua medida comprimento centimetro metro medir", f'<rect x="4" y="22" width="56" height="20" fill="{A}" stroke="{T}" stroke-width="2"/><path d="M10 22v8M16 22v5M22 22v8M28 22v5M34 22v8M40 22v5M46 22v8M52 22v5" stroke="{T}" stroke-width="2"/>'),
    "balanca": ("balanca equilibrio peso massa igualdade equacao", f'<path d="M32 10v40M14 50h36M10 18h44" stroke="{T}" stroke-width="3"/><path d="M10 18l-6 14h12zM54 18l-6 14h12z" fill="{C}"/>'),
    "grafico": ("grafico dados estatistica barras pesquisa", f'<path d="M8 8v48h48" stroke="{T}" stroke-width="3" fill="none"/><rect x="14" y="34" width="8" height="20" fill="{C}"/><rect x="28" y="22" width="8" height="32" fill="{L}"/><rect x="42" y="14" width="8" height="40" fill="{C}"/>'),
    "relogio": ("relogio tempo hora minuto segundo duracao", f'<circle cx="32" cy="32" r="26" fill="{B}" stroke="{T}" stroke-width="3"/><path d="M32 14v18l12 8" stroke="{T}" stroke-width="4" stroke-linecap="round" fill="none"/>'),
    "calculadora": ("calculadora conta calculo numero operacao", f'<rect x="14" y="6" width="36" height="52" rx="4" fill="{T}"/><rect x="18" y="10" width="28" height="10" fill="#CDEBFE"/><g fill="{B}"><rect x="18" y="26" width="7" height="7"/><rect x="29" y="26" width="7" height="7"/><rect x="40" y="26" width="7" height="7"/><rect x="18" y="38" width="7" height="7"/><rect x="29" y="38" width="7" height="7"/><rect x="40" y="38" width="7" height="16" fill="{L}"/></g>'),
    "triangulo": ("triangulo geometria angulo forma figura", f'<path d="M32 8L58 54H6z" fill="#CDEBFE" stroke="{C}" stroke-width="4"/>'),
    "cubo": ("cubo solido volume geometria espacial", f'<path d="M14 22l18-10 18 10v22L32 54 14 44z" fill="#CDEBFE" stroke="{C}" stroke-width="3"/><path d="M14 22l18 10 18-10M32 32v22" stroke="{C}" stroke-width="3" fill="none"/>'),
    "moedas": ("moeda dinheiro real preco troco compra porcentagem juros", f'<ellipse cx="26" cy="40" rx="16" ry="8" fill="{A}" stroke="{M}" stroke-width="3"/><ellipse cx="26" cy="32" rx="16" ry="8" fill="{A}" stroke="{M}" stroke-width="3"/><ellipse cx="40" cy="24" rx="16" ry="8" fill="{A}" stroke="{M}" stroke-width="3"/>'),
    # física
    "seta": ("forca movimento direcao sentido vetor empurrar", f'<path d="M6 32h40" stroke="{L}" stroke-width="6"/><path d="M42 18l16 14-16 14z" fill="{L}"/>'),
    "carro": ("carro velocidade movimento estrada viagem", f'<path d="M6 40v-8l8-12h28l10 12h6v8z" fill="{C}"/><circle cx="18" cy="42" r="7" fill="{T}"/><circle cx="46" cy="42" r="7" fill="{T}"/><path d="M18 22h10v10H12zM32 22h10l6 10H32z" fill="#CDEBFE"/>'),
    "bola": ("bola queda lancamento movimento gravidade", f'<circle cx="32" cy="22" r="12" fill="{L}"/><path d="M32 40v16M26 50l6 6 6-6" stroke="{T}" stroke-width="3" fill="none"/>'),
    "mola": ("mola elastica deformacao energia potencial", f'<path d="M10 32h6l4-12 6 24 6-24 6 24 6-24 4 12h6" stroke="{T}" stroke-width="3" fill="none"/>'),
    "plano": ("plano inclinado rampa bloco atrito", f'<path d="M4 54h56V18z" fill="#CDEBFE" stroke="{C}" stroke-width="3"/><path d="M26 36l12-8 6 10-12 8z" fill="{L}"/>'),
    "onda": ("onda som luz frequencia vibracao", f'<path d="M4 32c6-16 12-16 18 0s12 16 18 0 12-16 18 0" stroke="{C}" stroke-width="5" fill="none"/>'),
    "espelho": ("espelho reflexao imagem optica", f'<rect x="38" y="8" width="8" height="48" fill="#9AA0A8"/><path d="M8 14l30 18L8 50" stroke="{A}" stroke-width="4" fill="none"/>'),
    # história, geografia, linguagem
    "livro": ("livro leitura texto historia ler estudar", f'<path d="M6 14c10-4 18-4 26 2 8-6 16-6 26-2v38c-10-4-18-4-26 2-8-6-16-6-26-2z" fill="{B}" stroke="{T}" stroke-width="3"/><path d="M32 16v38" stroke="{T}" stroke-width="3"/>'),
    "pergaminho": ("pergaminho documento escrita antiguidade carta", f'<rect x="14" y="10" width="36" height="44" fill="#F3EDDF" stroke="{M}" stroke-width="3"/><path d="M20 20h24M20 28h24M20 36h18" stroke="{M}" stroke-width="2"/>'),
    "piramide": ("piramide egito antigo civilizacao", f'<path d="M32 10L60 54H4z" fill="{A}" stroke="{M}" stroke-width="3"/><path d="M32 10l6 44" stroke="{M}" stroke-width="2"/>'),
    "coroa": ("coroa rei rainha monarquia poder imperio faraó", f'<path d="M8 46l4-26 12 12 8-18 8 18 12-12 4 26z" fill="{A}" stroke="{M}" stroke-width="3"/>'),
    "casa": ("casa moradia cidade abrigo familia", f'<path d="M8 30L32 10l24 20v26H8z" fill="{B}" stroke="{T}" stroke-width="3"/><rect x="26" y="38" width="12" height="18" fill="{L}"/>'),
    "fabrica": ("fabrica industria revolucao industrial trabalho", f'<path d="M6 56V30l12 8v-8l12 8v-8l12 8V12h10v44z" fill="#9AA0A8" stroke="{T}" stroke-width="3"/>'),
    "mapa": ("mapa territorio regiao pais localizacao", f'<path d="M6 14l16-6 20 6 16-6v42l-16 6-20-6-16 6z" fill="#E8F5E9" stroke="{V}" stroke-width="3"/><path d="M22 8v42M42 14v42" stroke="{V}" stroke-width="2"/>'),
    "pessoa": ("pessoa gente sociedade povo cidadao", f'<circle cx="32" cy="16" r="9" fill="{L}"/><path d="M16 56c0-14 6-22 16-22s16 8 16 22z" fill="{C}"/>'),
    "grupo": ("grupo turma comunidade populacao familia", f'<circle cx="20" cy="22" r="7" fill="{L}"/><circle cx="44" cy="22" r="7" fill="{L}"/><circle cx="32" cy="18" r="8" fill="{A}"/><path d="M8 54c0-10 4-18 12-18s12 8 12 18zM32 54c0-10 4-18 12-18s12 8 12 18z" fill="{C}"/>'),
    "balao": ("fala dialogo conversa comunicacao lingua palavra", f'<path d="M8 12h48v30H26l-12 12v-12H8z" fill="{B}" stroke="{T}" stroke-width="3"/><path d="M16 22h32M16 30h22" stroke="{T}" stroke-width="3"/>'),
    "lapis": ("lapis escrever escrita redacao texto", f'<path d="M12 52l4-14 30-30 10 10-30 30z" fill="{A}" stroke="{T}" stroke-width="3"/><path d="M12 52l4-14 10 10z" fill="#F3EDDF"/>'),
    "nota": ("musica nota som partitura melodia", f'<path d="M24 46V14l26-6v32" stroke="{T}" stroke-width="4" fill="none"/><ellipse cx="18" cy="48" rx="8" ry="6" fill="{T}"/><ellipse cx="44" cy="42" rx="8" ry="6" fill="{T}"/>'),
    "computador": ("computador tecnologia internet digital", f'<rect x="8" y="10" width="48" height="32" rx="3" fill="{T}"/><rect x="12" y="14" width="40" height="24" fill="#CDEBFE"/><path d="M24 54h16M32 42v12" stroke="{T}" stroke-width="4"/>'),
    "lixo": ("lixo reciclagem residuo meio ambiente poluicao", f'<path d="M14 18h36l-4 38H18z" fill="{V}"/><rect x="10" y="12" width="44" height="6" fill="{T}"/><path d="M26 26v24M38 26v24" stroke="{B}" stroke-width="3"/>'),
    "alimento": ("alimento comida nutricao maca fruta alimentacao", f'<path d="M32 18c-14-8-24 4-22 16 2 14 12 22 22 18 10 4 20-4 22-18 2-12-8-24-22-16z" fill="{R}"/><path d="M32 18c0-6 2-10 6-12" stroke="{M}" stroke-width="3" fill="none"/><path d="M34 12c6-4 12-2 14 2-6 2-10 2-14-2z" fill="{V}"/>'),
    "pergunta": ("pergunta duvida questao problema por que", f'<circle cx="32" cy="32" r="26" fill="{C}"/><path d="M24 24a8 8 0 1 1 12 7c-3 2-4 4-4 8" stroke="{B}" stroke-width="5" fill="none" stroke-linecap="round"/><circle cx="32" cy="48" r="3" fill="{B}"/>'),
    "certo": ("certo resposta correto resumo lembrar conclusao", f'<circle cx="32" cy="32" r="26" fill="{V}"/><path d="M18 32l10 10 18-20" stroke="{B}" stroke-width="6" fill="none" stroke-linecap="round"/>'),
}


def _sem_acento(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def nomes() -> list[str]:
    return sorted(DESENHOS)


def svg(nome: str, tamanho: int = 96) -> str:
    """O desenho inteiro, com aria-hidden (a cena já diz em texto o que ele mostra)."""
    if nome not in DESENHOS:
        return ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="{tamanho}" height="{tamanho}" '
            f'aria-hidden="true" focusable="false">{DESENHOS[nome][1]}</svg>')


def interno(nome: str) -> str:
    return DESENHOS.get(nome, ("", ""))[1]


def achar(texto: str) -> str:
    """O desenho que mais combina com o texto (palavras em comum, sem acento, singular). "" se nenhum."""
    palavras = {re.sub(r"(oes|aes|s)$", "", w) for w in re.findall(r"[a-z]{3,}", _sem_acento(texto))}
    melhor, pontos = "", 0
    for nome, (chave, _) in DESENHOS.items():
        alvo = {re.sub(r"(oes|aes|s)$", "", w) for w in _sem_acento(chave).split()}
        p = len(palavras & alvo)
        if p > pontos:
            melhor, pontos = nome, p
    return melhor
