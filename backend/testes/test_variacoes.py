"""Variações dos defeitos de 07/12 (nova postura sobre erros, pedido do Gabriel).

Cada defeito corrigido ganha aqui as FORMAS PARECIDAS que podem aparecer em material novo, inclusive as que NÃO
podem ser mexidas (o caso vizinho que a correção não pode estragar). Regra: corrigiu um defeito, escreva pelo menos
3 variações e 1 caso vizinho. Ver `coordenacao/como-o-gabriel-trabalha.md`, "Postura sobre erros".
"""
from __future__ import annotations

import random
import re

import pytest

from adaptador import atividade, leitor_pdf, renderizador, tipografia
from adaptador.leitores import juntar_letras_espacadas, normalizar_enumeracao, sem_caixa_alta
from adaptador.modelo import Bloco


def P(t):
    return Bloco("paragrafo", texto=t)


# ---------------------------------------------------------------- 1. numeração de questões (partes juntas)

@pytest.mark.parametrize("marcas", [
    ["01 Um ônibus percorre", "02 Uma velocidade de", "03 Sobre massa e peso"],       # zero à esquerda, sem pontuação
    ["1 Um ônibus percorre", "2 Uma velocidade de", "3 Sobre massa e peso"],          # sem zero
    ["01 Um ônibus percorre", "02 Uma velocidade de"],                                # só duas, com zero
])
def test_numero_sem_pontuacao_vira_questao(marcas):
    blocos = normalizar_enumeracao([P(m + " 300 km em 4 horas, qual é a velocidade?") for m in marcas])
    assert all(tipografia.numero_de_questao(b.texto) for b in blocos)


def test_numero_sozinho_na_linha_junta_com_o_enunciado():
    blocos = [P("01"), P("Um ônibus percorre 300 km em 4 horas. A velocidade é:"),
              P("02"), P("Uma velocidade de 72 km/h corresponde, em m/s, a:"),
              P("03"), P("Sobre massa e peso, marque V ou F:")]
    saida = normalizar_enumeracao(blocos)
    assert [tipografia.numero_de_questao(b.texto)[0] for b in saida] == ["01", "02", "03"]


@pytest.mark.parametrize("textos", [
    ["1 kg de farinha custa caro no mercado.", "2 litros de leite também custam."],   # unidade
    ["1 Terra gira em torno do Sol todos os dias.", "Outro parágrafo qualquer aqui."],  # um número só
    ["2024 foi um ano bom para a escola.", "2025 também foi um ano bom."],            # ano
    ["5 Rua das Flores fica no centro.", "9 Avenida Brasil é longe."],                # não começa em 1
])
def test_caso_vizinho_nao_vira_questao(textos):
    saida = normalizar_enumeracao([P(t) for t in textos])
    assert [b.texto for b in saida] == textos


@pytest.mark.parametrize("itens", [["a. 2 m/s²", "b. 4 m/s²", "c. 5 m/s²"], ["A – 60 km/h", "B – 75 km/h"],
                                   ["a- 1", "b- 2", "c- 3"]])
def test_alternativas_em_outros_formatos(itens):
    lista = normalizar_enumeracao([Bloco("lista", itens=list(itens))])[0]
    assert all(tipografia.alternativa(x) for x in lista.itens)


def test_alternativa_fora_de_ordem_nao_muda():
    itens = ["b. Silva escreveu", "a. Souza leu"]
    assert normalizar_enumeracao([Bloco("lista", itens=list(itens))])[0].itens == itens


@pytest.mark.parametrize("enunciado,esperado", [
    ("Ainda sobre o gráfico, calcule:", True), ("No circuito, determine:", True), ("Explique:", True),
    ("A aceleração no trecho I vale:", False), ("Assinale a alternativa correta.", False),
    ("Qual das opções está correta?", False),
])
def test_itens_de_questao_aberta_nao_sao_alternativas(enunciado, esperado):
    assert tipografia.pede_itens(enunciado, ["a) o deslocamento total;", "b) a velocidade média."]) is esperado


# ---------------------------------------------------------------- 2. letras espaçadas e maiúsculas

@pytest.mark.parametrize("entrada,saida", [
    ("F Í S I C A · 1 ª S É R I E – E M", "FÍSICA · 1ª SÉRIE – EM"), ("9 º A N O – E F", "9º ANO – EF"),
    ("P R I S M A", "PRISMA"),
    ("Marque a e b ou c e d.", "Marque a e b ou c e d."),          # vizinho: letras soltas em minúscula numa frase
    ("Vitamina A e B são boas", "Vitamina A e B são boas"), ("Leia a e o texto", "Leia a e o texto"),
])
def test_letras_espacadas(entrada, saida):
    assert juntar_letras_espacadas(entrada) == saida


@pytest.mark.parametrize("texto", ["R₁ = 2 Ω R₂ = 4 Ω", "U = R·I", "V = 12 V", "F = M·A"])
def test_formula_em_maiusculas_nao_vira_minuscula(texto):
    assert sem_caixa_alta(texto) == texto


def test_titulo_em_maiusculas_continua_virando_frase():
    assert sem_caixa_alta("CICLO DA ÁGUA") == "Ciclo da água"


# ---------------------------------------------------------------- 3. áudio: ruído de gráfico e de fórmula

@pytest.mark.parametrize("texto", ["0 2 4 6 8 10", "(6) (7) (8)", "1 1 2 2 (16) (17)", "12 V", "x", "V i",
                                   "t (s)", "v (m/s)", "⟦\\bar{V}⟧ 3", "0,5 1,0 1,5"])
def test_ruido_nao_e_lido(texto):
    assert renderizador.ruido_falado(texto)


@pytest.mark.parametrize("texto", ["W = 0.", "Logo,", "Daí,", "Sumário", "R₁ = 2 Ω R₂ = 4 Ω", "O carro anda 20 m.",
                                   "Resposta: 5", "x > 2", "Se V = constante,"])
def test_frase_e_formula_continuam_lidas(texto):
    assert not renderizador.ruido_falado(texto)


def test_rotulos_ao_lado_da_figura():
    blocos = [P("01) O gráfico mostra a velocidade do carro. Qual é a aceleração?"),
              Bloco("imagem", arquivo="g.png", alt="Gráfico da velocidade: sobe de 0 a 20 m/s em 4 s."),
              P("0"), P("4"), P("8"), P("t (s)"), P("Depois do gráfico vem uma frase comum que continua sendo lida.")]
    r = renderizador.rotulos_de_figura(blocos)
    assert sorted(r) == [2, 3, 4, 5] and r[2]["com_descricao"]


# ---------------------------------------------------------------- 4. fórmula que não converte não derruba nada

def test_formula_esquisita_nunca_derruba():
    random.seed(7)
    pecas = ["²", "³", "½", ",", ".", "⟦", "⟧", "\\frac{", "}", "{", "^", "_", "√", "Ω", "x", "1", "ª", "°", " "]
    for _ in range(400):
        s = "".join(random.choice(pecas) for _ in range(random.randint(1, 14)))
        leitor_pdf.para_html(s)                    # não pode levantar erro
        leitor_pdf.para_fala(s)


# ---------------------------------------------------------------- 5. gabarito em arquivo à parte

def _doc(*textos):
    from adaptador.modelo import Documento
    return Documento("Gabarito", [Bloco("paragrafo", texto=t) if not isinstance(t, list) else Bloco("tabela", itens=t) for t in textos])


@pytest.mark.parametrize("doc,esperado", [
    (_doc(["01\tC", "\ta = 5 m/s².", "02\tB 72 ÷ 3,6 = 20 m/s.", "03\tV – F – V Ação e reação."]), {1: "c", 2: "b", 3: "V – F – V"}),
    (_doc("01) C TF = 77 °F.", "02) D TK = 300 K.", "03) Q = 10 000 cal."), {1: "c", 2: "d", 3: "Q = 10 000 cal."}),
    (_doc("Gabarito: 1 - b, 2 - a, 3 - e"), {1: "b", 2: "a", 3: "e"}),
    (_doc("Questão 1: A", "Questão 2: C"), {1: "a", 2: "c"}),
])
def test_gabarito_em_arquivo_formatos(doc, esperado):
    g = atividade.ler_gabarito_arquivo(doc)
    assert {k: v["resposta"] for k, v in g.items() if k in esperado} == esperado


def test_gabarito_em_arquivo_nao_confunde_conta_com_questao():
    g = atividade.ler_gabarito_arquivo(_doc("F Í S I C A · 1ª SÉRIE", "Gabarito", "01 C a = 20/4 = 5 m/s². 02 B F = 10/2 = 5 N."))
    assert sorted(g) == [1, 2]


def test_letra_artigo_em_questao_aberta():
    questoes = [{"numero": 8, "enunciado": "Explique o efeito fotoelétrico.", "alternativas": []}]
    g = atividade.montar_gabarito(questoes, {8: {"resposta": "a", "explicacao": "", "trecho": "A energia vem em pacotes."}})
    assert g[0]["resposta"] == "A energia vem em pacotes." and g[0]["tipo"] == "aberta"


# ---------------------------------------------------------------- 6. vídeo: cena vazia ou desconexa

def test_cenas_ruins_viram_cartao():
    from adaptador import criacao
    cenas, avisos = criacao.consertar_cenas([
        {"titulo": "Pizza", "narracao": "Vamos dividir a pizza."},
        {"titulo": "Partes", "tela": "Cada pedaço é uma parte", "narracao": "Cortamos a pizza em quatro partes.",
         "desenho": {"forma": "etapas", "itens": ["Pizza"]}},
        {"tipo": "conceito", "titulo": "Fração", "tela": "Parte do inteiro", "narracao": "Fração é parte do inteiro.",
         "desenho": {"forma": "pizza", "itens": ["pego", "sobra"]}},
        {"tipo": "passo", "titulo": "Conta", "tela": "1 de 4", "narracao": "Uma parte de quatro é um quarto.",
         "desenho": {"forma": "ciclo", "itens": ["Planeta", "Estrela", "Lua"]}},
        {"tipo": "conceito", "titulo": "Ciclo", "tela": "Evaporação e chuva", "narracao": "A água evapora, vira nuvem e chove.",
         "desenho": {"forma": "ciclo", "itens": ["Evaporação", "Nuvem", "Chuva"]}},       # vizinho: desenho bom fica
        {"titulo": "Fim", "narracao": "Fração é parte de um inteiro."}])
    assert [c["tipo"] for c in cenas] == ["abertura", "conceito", "conceito", "passo", "conceito", "resumo"]
    assert [bool(c.get("cartao")) for c in cenas] == [False, True, True, True, False, False]
    assert cenas[4]["desenho"]["itens"] == ["Evaporação", "Nuvem", "Chuva"] and len(avisos) == 3


# ---------------------------------------------------------------- 7. alternativas sem pontuação e lacunas (07/12)

from adaptador.leitores import _alternativas_nuas  # noqa: E402


@pytest.mark.parametrize("texto,n", [
    ("Qual não é fonte? a Uma panela de barro. b O depoimento gravado. c Uma carta antiga.", 3),
    ("A escrita era usada para: a pintar paredes. b registrar impostos. c escrever poemas. d enviar mensagens.", 4),
    ("Período I Período II a I – Neolítico; II – Paleolítico. b I – Paleolítico. c I – Idade dos Metais.", 3),
])
def test_alternativas_com_letra_sem_pontuacao(texto, n):
    assert len(_alternativas_nuas(texto)[1]) == n


@pytest.mark.parametrize("texto", ["Ele foi a casa e voltou.", "Leia a página b do livro.", "A vitamina a e b e c fazem bem.",
                                   "Use a fórmula: a + b = c", "Marque: a) x b) y"])
def test_frase_com_letras_soltas_nao_vira_alternativa(texto):
    assert _alternativas_nuas(texto) is None


def test_numero_sozinho_nao_e_rodape():
    from adaptador.leitores import _tirar_rodapes
    blocos = [P("07) B Os escribas."), P("08"), Bloco("lista", itens=["a) Nilo;", "b) faraó."]), P("09) Os rios.")]
    assert [b.texto or b.itens for b in _tirar_rodapes(blocos)][1] == "08"


# ---------------------------------------------------------------- 8. lacuna com o traço grudado na letra (07/12, bateria)
# Achado no material próprio `materiais-teste/por-funcao/6-completar-lacunas.pdf`: "na______" (traço encostando na
# última letra, comum no Word) perdia a lacuna, porque a borda da letra sobre o traço contava como sublinhado.

def _pdf_lacuna(tmp_path, antes, depois, folga, sublinhar=False):
    import pymupdf
    doc = pymupdf.open()
    pag = doc.new_page()
    pag.insert_text((60, 120), antes, fontsize=12)
    palavras = pag.get_text("words")                 # posição REAL das letras (a medida da fonte não bate)
    x = max(w[2] for w in palavras) + folga
    if sublinhar:                                    # vizinho: palavra sublinhada (o traço passa debaixo dela)
        pag.draw_line((palavras[-1][0], 122), (x, 122), width=0.8)
    else:
        pag.draw_line((x, 122), (x + 90, 122), width=0.8)
        pag.insert_text((x + 94, 120), depois, fontsize=12)
    caminho = tmp_path / "l.pdf"
    doc.save(caminho)
    return caminho


def _texto_lacuna(caminho):
    from adaptador import leitores
    d = leitores.ler(caminho, caminho.parent)
    return " ".join(getattr(b, "texto", "") or "" for b in d.blocos) + " " + (d.titulo or "")


@pytest.mark.parametrize("antes,depois,folga", [
    ("O gelo é a água no estado", ".", -6),              # traço entra na última letra
    ("O gelo é a água no estado", ".", -2),              # só a borda encosta
    ("O gelo é a água no estado", ".", 4),               # com espaço (já funcionava)
    ("A capital do Brasil é", ", no centro do país.", -4),  # vírgula depois do traço
])
def test_lacuna_com_traco_grudado(tmp_path, antes, depois, folga):
    texto = _texto_lacuna(_pdf_lacuna(tmp_path, antes, depois, folga))
    assert "______" in texto
    assert not re.search(r"\w______|______\w", texto)        # a lacuna nunca gruda na palavra


def test_palavra_sublinhada_nao_vira_lacuna(tmp_path):
    texto = _texto_lacuna(_pdf_lacuna(tmp_path, "Leia com atenção a palavra estado", "", 0, sublinhar=True))
    assert "______" not in texto and "estado" in texto


# ---------------------------------------------------------------- 9. plural com parênteses (07/12, bateria)
# O avaliador mostrava "5 questão(ões)". Causa geral: cada texto improvisava o plural. Agora há UM jeito
# (`modelo.n_de` no Python, `Prisma.n` no site) e este teste barra "(s)", "(es)", "(ns)", "(ões)" em qualquer texto.

def test_plural_sem_parenteses_no_codigo():
    from pathlib import Path
    raiz = Path(__file__).resolve().parents[2]
    arquivos = list((raiz / "backend/adaptador").glob("*.py")) + list((raiz / "web/js").glob("*.js"))
    aspas = re.compile(r'"[^"\n]*"|\'[^\'\n]*\'|`[^`\n]*`')
    ruim = re.compile(r"[^\W\d_]{2,}\((?:s|es|ns|ões)\)")
    achados = []
    for arq in arquivos:
        for n, linha in enumerate(arq.read_text(encoding="utf-8").splitlines(), 1):
            limpa = linha.strip()
            if limpa.startswith(("#", "//", "*", "/*", '"""', "r\"", "r'")) or '"""' in limpa or "re.compile" in limpa:
                continue                                   # comentário, documentação e expressão regular
            if any(ruim.search(s) for s in aspas.findall(linha)):
                achados.append(f"{arq.name}:{n}: {limpa[:90]}")
    assert not achados, "Use n_de() / Prisma.n() em vez de plural com parênteses:\n" + "\n".join(achados)


@pytest.mark.parametrize("qtd,esperado", [(0, "0 questões"), (1, "1 questão"), (2, "2 questões"), (11, "11 questões")])
def test_n_de(qtd, esperado):
    from adaptador.modelo import n_de
    assert n_de(qtd, "questão", "questões") == esperado


# ---------------------------------------------------------------- 10. raciocínio do modelo no texto (10/12, IA)
# O Gemma 4 devolveu "*   Input: ..." (o raciocínio) junto da resposta. Causa geral: `_extrair_texto` juntava TODAS
# as partes do candidato, inclusive as marcadas "thought". Agora a parte de raciocínio nunca entra na resposta.

from adaptador import ia as ia_mod  # noqa: E402


def _resposta(*partes):
    return {"candidates": [{"content": {"parts": list(partes)}}]}


@pytest.mark.parametrize("partes,esperado", [
    ([{"text": "*   Input: pensar...", "thought": True}, {"text": "ok"}], "ok"),                 # raciocínio antes
    ([{"text": "ok"}, {"text": "pensei depois", "thought": True}], "ok"),                       # raciocínio depois
    ([{"text": "a", "thought": True}, {"text": "{\"x\": 1}"}, {"text": "b", "thought": True}], "{\"x\": 1}"),  # JSON no meio
])
def test_raciocinio_nao_entra_na_resposta(partes, esperado):
    assert ia_mod._extrair_texto(_resposta(*partes)) == esperado


def test_resposta_em_varias_partes_continua_inteira():
    # caso vizinho: partes normais (sem "thought") continuam sendo juntadas
    assert ia_mod._extrair_texto(_resposta({"text": "O sol "}, {"text": "esquenta a água."})) == "O sol esquenta a água."
    with pytest.raises(ia_mod.ErroIA):                      # só raciocínio = resposta vazia
        ia_mod._extrair_texto(_resposta({"text": "pensando", "thought": True}))


# ---------------------------------------------------------------- 11. pedido da questão pela metade (10/12, IA)
# "09) O que foi o Tratado…? Explique por que ele foi assinado." voltava só com a pergunta. Causa geral: a conferência
# via se o pedido SUMIU, não se uma PARTE dele sumiu. Agora conta as partes (verbos de pedido e perguntas).

@pytest.mark.parametrize("original,novo", [
    ("09) O que foi o Tratado de Tordesilhas (1494)? Explique por que ele foi assinado.",
     "09) O que foi o Tratado de Tordesilhas no ano de 1494?"),                                    # perdeu o "Explique"
    ("3. Cite dois rios brasileiros e descreva um deles.", "3. Cite dois rios do Brasil."),            # perdeu o "descreva"
    ("2) Calcule a área do terreno. Depois, compare com a da escola.", "2) Calcule a área do terreno."),  # perdeu a 2ª
])
def test_parte_do_pedido_sumiu(original, novo):
    assert ia_mod.problema_lf(original, novo, 15, "lf2") == "uma parte do pedido da questão sumiu"


def test_pedido_dividido_em_frases_continua_bom():
    # caso vizinho: dividir o pedido em duas frases, ou trocar o verbo por outro, não é perder o pedido
    assert ia_mod.problema_lf("3. Cite dois rios brasileiros e descreva um deles.",
                              "3. Cite dois rios do Brasil. Depois, descreva um desses rios.", 15, "lf2") == ""
    assert ia_mod.problema_lf("3. Leia o texto e indique a alternativa correta sobre o ciclo da água.",
                              "3. Leia o texto. Escolha a alternativa certa sobre o ciclo da água.", 15, "lf2") == ""


@pytest.mark.parametrize("original", [
    "01 Observe a rosa dos ventos. Escreva o nome dos pontos marcados com “?”: o ponto entre o Sul e o Leste.",
    "2) Complete com o sinal que falta (\"?\" ou \"!\"): Que dia lindo",
    "3. Troque cada ? pelo número certo: 2 + ? = 5.",
])
def test_interrogacao_que_nao_e_pergunta(original):
    # caso vizinho da regra 11: "?" como símbolo (entre aspas, no lugar de um número) não é uma parte do pedido
    assert ia_mod._partes_pedido(original) == len(ia_mod.PEDIDO.findall(original))
