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


# ---------------------------------------------------------------- 10. modo escuro (alto contraste) com fundo fixo (07/12)
# Defeito: no painel do professor, com "Alto contraste", atalhos, aba escolhida e passos do cartão ficavam BRANCOS
# (letra branca em fundo branco). Causa geral: fundo escrito com cor fixa (#fff) em vez do papel do tema
# (var(--cor-superficie)), que o modo escuro troca; e campos do navegador sem `color-scheme: dark`.
# Guarda: nenhum CSS carregado pelos painéis (professor, aluno, família, escola) pode ter fundo CLARO fixo, a não
# ser que a mesma regra tenha uma troca em :root[data-contraste="alto"]. Fallback dentro de var() vale.
from pathlib import Path as _Path

_WEB = _Path(__file__).resolve().parents[2] / "web"


def _luz(hexa: str) -> float:
    h = hexa.lstrip("#")
    h = "".join(c * 2 for c in h) if len(h) == 3 else h[:6]
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def fundos_claros_fixos(css: str) -> list[str]:
    """Regras com fundo claro em cor fixa que o modo escuro não troca."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"@media\s+print\s*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", css)     # impressão é sempre em papel
    regras = re.findall(r"([^{}]+)\{([^{}]*)\}", css)
    trocadas = {re.sub(r'\s+', ' ', s.split(']', 1)[1]).strip() for s, _ in regras for s in s.split(",")
                if 'data-contraste="alto"' in s}
    ruins = []
    for sel, corpo in regras:
        sel = sel.split("{")[-1].strip()
        if 'data-contraste' in sel or sel.startswith("@"):
            continue
        for valor in re.findall(r"background(?:-color)?\s*:\s*([^;]+)", corpo):
            valor = re.sub(r"var\([^()]*\)", "", valor)                       # fallback do var() não conta
            cores = re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", valor) + (["#fff"] if re.search(r"\bwhite\b", valor) else [])
            if any(_luz(c) > 0.75 for c in cores):          # papel, branco, tons pastel (o céu da arte fica)
                seletores = [re.sub(r"\s+", " ", x).strip() for x in sel.split(",")]
                if not all(x in trocadas for x in seletores):
                    ruins.append(sel)
    return ruins


@pytest.mark.parametrize("css", [
    ".atalho { padding: 1rem; background: #fff; color: var(--tinta); }",          # o caso do painel
    ".aba[aria-selected=\"true\"] { background: #FFFFFF; }",                     # outra grafia
    ".passo summary { background-color: white; }",                               # nome da cor
    ".etiqueta--erro { background: #FBD9CC; }",                                  # claro, mas não branco
    "@media (max-width: 40rem) { .cartao { background: #F3EDDF; } }",            # dentro de @media de tela
])
def test_fundo_claro_fixo_e_pego(css):
    assert fundos_claros_fixos(css)


@pytest.mark.parametrize("css", [
    ".atalho { background: var(--cor-superficie, #fff); }",                      # tema com fallback
    ".x { background: #FBD9CC; }\n:root[data-contraste=\"alto\"] .x { background: #000; }",   # tem a troca
    ".passo-num { background: var(--laranja-escuro); color: #fff; }",           # letra branca em fundo escuro
    "@media print { body { background: #fff; } }",                               # impressão
    ".rodape { background: #2F4F3E; }",                                          # fundo escuro fixo
])
def test_vizinhos_do_fundo_claro_nao_sao_pegos(css):
    assert not fundos_claros_fixos(css)


def test_paineis_sem_fundo_claro_fixo_e_com_color_scheme():
    css_dos_paineis = set()
    for html in (_WEB / "painel").glob("*.html"):
        css_dos_paineis |= set(re.findall(r'href="\.\./css/([\w-]+\.css)"', html.read_text(encoding="utf-8")))
    assert "painel-api.css" in css_dos_paineis
    problemas = {f: fundos_claros_fixos((_WEB / "css" / f).read_text(encoding="utf-8")) for f in sorted(css_dos_paineis)}
    assert not {f: p for f, p in problemas.items() if p}, problemas
    tokens = (_WEB / "css" / "tokens.css").read_text(encoding="utf-8")
    assert re.search(r':root\[data-contraste="alto"\]\s*\{[^}]*color-scheme:\s*dark', tokens)


# ---------------------------------------------------------------- 11. nome de arquivo interno na tela do professor (07/12)
# Defeito (auditoria 9.16): o avaliador mostrava "Informação em cor: imagens/img-002.png". Causa geral: o raio-x de
# material repassava o nome interno das imagens. Agora todo texto do raio-x de material passa por `_sem_caminhos`,
# que diz "a imagem 2 (página 1)", na ordem em que a imagem aparece no material.
import json as _json

from adaptador import raiox
from adaptador.modelo import Documento


def _doc_imgs(origem="lista.pdf"):
    return Documento("Lista", [P("Questão 1"), Bloco("imagem", arquivo="imagens/img-001.png", alt="mapa", pagina=1),
                               Bloco("imagem", arquivo="imagens/img-002.png", pagina=1, arquivo_cores="imagens/img-002-cores.png"),
                               Bloco("imagem", arquivo="imagens/img-003.jpeg", pagina=3)], origem=origem)


@pytest.mark.parametrize("caminho, esperado", [
    ("imagens/img-002.png", "a imagem 2 (página 1)"),             # o caso do avaliador
    ("imagens/img-003.jpeg", "a imagem 3 (página 3)"),            # outro formato, outra página
    ("imagens/img-002-cores.png", "a imagem 2 (página 1)"),       # a cópia com sinais de cor
    ("imagens/pagina-004.png", "a página 4"),                     # página escaneada que não está no documento
    ("imagens/img-009.png", "a imagem 9"),                        # imagem que não está mais nos blocos
])
def test_nome_da_imagem(caminho, esperado):
    assert raiox.nome_da_imagem(caminho, _doc_imgs()) == esperado


def test_slide_diz_slide():
    assert raiox.nome_da_imagem("imagens/img-001.png", _doc_imgs("aula.pptx")) == "a imagem 1 (slide 1)"


def test_raiox_de_material_nao_mostra_caminho():
    doc = _doc_imgs()
    doc.figuras_coloridas = ["imagens/img-002.png", "desenho na página 3 (azul, vermelho)"]
    r = raiox.analisar_documento(doc)
    texto = _json.dumps(r, ensure_ascii=False)
    assert "imagens/" not in texto and "img-0" not in texto
    cor = next(i for i in r["itens"] if i["criterio"] == "P1.1")
    assert "a imagem 2 (página 1)" in cor["detalhe"]
    assert "desenho na página 3 (azul, vermelho)" in cor["detalhe"]     # vizinho: o que já era frase fica igual


def test_raiox_de_pdf_real_nao_mostra_caminho(tmp_path):
    from adaptador import leitores
    raiz = _Path(__file__).resolve().parents[2]
    doc = leitores.ler(raiz / "materiais-teste" / "2-imagem-cores.pdf", tmp_path)
    doc.origem = "2-imagem-cores.pdf"
    texto = _json.dumps(raiox.analisar_documento(doc), ensure_ascii=False)
    assert not raiox.CAMINHO_INTERNO.search(texto), texto
    assert any(b.pagina >= 1 for b in doc.blocos if b.tipo == "imagem")


# ---------------------------------------------------------------- 12. figura desenhada pequena e borrada (07/12)
# Defeito: desenho técnico pequeno saía com ~250 pixels (recorte sempre a 150 dpi) e aparecia pequeno na versão.
# Causa geral: a resolução do recorte não dependia do tamanho da figura. Agora `dpi_do_recorte` busca ~900 pixels de
# largura (a coluna), até 400 dpi, sem esticar foto além da resolução dela.
def _pdf_com_desenho(tmp_path, largura, altura=None, foto_px=None):
    import pymupdf
    altura = altura or largura * 0.7
    doc = pymupdf.open()
    pg = doc.new_page(width=595, height=842)
    pg.insert_text((60, 80), "Questão 1. Observe a peça e responda qual é a vista de frente.", fontsize=11)
    x0, y0 = 120, 120
    if foto_px:                                             # foto de baixa resolução dentro do quadro desenhado
        import io
        from PIL import Image
        b = io.BytesIO(); Image.new("RGB", (foto_px, foto_px), (90, 90, 90)).save(b, "PNG")
        pg.insert_image(pymupdf.Rect(x0 + 6, y0 + 6, x0 + largura - 6, y0 + altura - 6), stream=b.getvalue())
    pg.draw_rect(pymupdf.Rect(x0, y0, x0 + largura, y0 + altura), width=1)
    pg.draw_rect(pymupdf.Rect(x0 + largura * .2, y0 + altura * .2, x0 + largura * .6, y0 + altura * .7), width=1)
    pg.draw_line((x0, y0 + altura * .5), (x0 + largura, y0 + altura * .5), width=.6)
    pg.draw_line((x0 + largura * .8, y0), (x0 + largura * .8, y0 + altura), width=.6)
    pg.insert_text((60, y0 + altura + 40), "a) somente a vista lateral b) a vista de cima", fontsize=11)
    caminho = tmp_path / f"desenho-{largura}-{foto_px}.pdf"
    doc.save(caminho)
    return caminho


def _figuras(caminho):
    import io
    from PIL import Image
    return [Image.open(io.BytesIO(f.dados)).size for pg in leitor_pdf.ler_paginas(caminho) for f in pg.imagens]


@pytest.mark.parametrize("largura", [70, 120, 200])              # pequeno, o do desenho técnico, médio
def test_desenho_pequeno_sai_na_largura_da_coluna(tmp_path, largura):
    tamanhos = _figuras(_pdf_com_desenho(tmp_path, largura))
    assert tamanhos, "o desenho tem de virar figura"
    antes = (largura + 8) * 150 / 72                             # o que saía a 150 dpi
    assert tamanhos[0][0] >= min(2 * antes, 700), (tamanhos, antes)


def test_desenho_alto_e_estreito_nao_passa_da_altura(tmp_path):
    w, h = _figuras(_pdf_com_desenho(tmp_path, 60, altura=400))[0]
    assert h <= leitor_pdf.ALTURA_MAX_PX + 10


def test_desenho_grande_continua_como_era(tmp_path):              # vizinho: o que já era grande não muda
    w, _ = _figuras(_pdf_com_desenho(tmp_path, 420))[0]
    assert abs(w - (420 + 8) * 150 / 72) < 12


def test_foto_de_baixa_resolucao_nao_e_esticada():                 # vizinho: foto não ganha pixels inventados
    class C:                                                       # recorte de 120 pt com uma foto de 100 pixels
        x0, y0, x1, y1 = 100, 100, 220, 200
    assert leitor_pdf.dpi_do_recorte(C, [((106, 106, 214, 194), 100)]) == leitor_pdf.DPI_MIN
    assert leitor_pdf.dpi_do_recorte(C, [((106, 106, 214, 194), 2000)]) == leitor_pdf.DPI_MAX
    assert leitor_pdf.dpi_do_recorte(C) == leitor_pdf.DPI_MAX


# ---------------------------------------------------------------- 13. "um pedaço por vez" no celular (07/12)
# Defeito: no celular, "Próxima parte" levava ao TOPO da página (o quadro "Do meu jeito"); a questão ficava uma tela
# abaixo e a barra das partes, outra tela abaixo. Causa geral: a troca de parte rolava para a página, não para a parte.
# Conferido com print a 390 px (Playwright): a parte começa a 16 px do topo e a barra fica presa embaixo.
def _combinada():
    from adaptador.modelo import Documento
    blocos = [P(f"{k}. Quanto é {k} + {k}?") for k in range(1, 6)]
    return renderizador.para_html_combinado(Documento("Prova", blocos), None)


def test_trocar_de_parte_vai_ao_comeco_da_parte():
    html = _combinada()
    assert "window.scrollTo(0, 0); });" not in html                   # o jeito antigo, nos dois botões
    assert "s.scrollIntoView({ block: \"start\" })" in html and "s.focus(" in html


def test_barra_das_partes_presa_embaixo_e_com_nome():
    html = _combinada()
    assert re.search(r"body\.passos \.navegar \{ position:sticky; bottom:0", html)
    assert 'id="ant" aria-label="Parte anterior"' in html and 'id="prox" aria-label="Próxima parte"' in html


def test_prova_de_5_questoes_tem_5_partes():                             # vizinho: as partes continuam uma por questão
    assert _combinada().count('<section class="pagina">') == 5
