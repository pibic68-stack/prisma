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


# ================================================================ segurança (varredura de 10/12)
# Cada item: 3 variações do ataque + 1 caso vizinho que a correção NÃO pode estragar.

import io as _io
import json as _json
import os as _os
import struct as _struct
import time as _time
import zipfile as _zipfile
import zlib as _zlib
from pathlib import Path as _Path

RAIZ_REPO = _Path(__file__).resolve().parents[2]
CODIGO_ESCOLA = "ESCOLA-TESTE-123"


@pytest.fixture
def servidor(tmp_path, monkeypatch):
    """Servidor isolado: banco e pastas num diretório temporário, sem IA e sem senha de administração."""
    from fastapi.testclient import TestClient
    from adaptador import api, cache, contas
    monkeypatch.setattr(api, "SAIDA", tmp_path / "saida")
    monkeypatch.setattr(api, "ENVIOS", tmp_path / "envios")
    monkeypatch.setattr(cache, "PASTA", tmp_path / "cache")
    monkeypatch.setattr(contas, "BANCO", tmp_path / "t.db")
    monkeypatch.setattr(api.ia, "obter_provedor", lambda: None)
    monkeypatch.setenv("PRISMA_CODIGO_ESCOLA", CODIGO_ESCOLA)
    monkeypatch.delenv("PRISMA_ADMIN_SENHA", raising=False)

    def cliente(ip="127.0.0.1", base="http://127.0.0.1:8000", **cab):
        return TestClient(api.app, base_url=base, client=(ip, 5555), headers={"X-Prisma": "1", **cab})
    return cliente


def _professor(cliente, email="prof@escola.br", ip="198.51.100.10"):
    c = cliente(ip=ip, base="http://prisma.exemplo")
    r = c.post("/api/contas/professor", json={"nome": "Prof", "email": email, "senha": "lua-de-cristal-7",
                                             "codigo_escola": CODIGO_ESCOLA})
    assert r.status_code == 201, r.text
    return c


# ---------------------------------------------------------------- item 1: outro site usando a Administração do PC

@pytest.mark.parametrize("cabecalhos", [
    {"Origin": "https://site-malicioso.exemplo"},                       # fetch de outro site
    {"Sec-Fetch-Site": "cross-site"},                                    # <img>/<form> de outro site (sem Origin)
    {"Host": "malicioso.exemplo:8000"},                                  # DNS rebinding: nome de fora em 127.0.0.1
    {"Origin": "null"},                                                  # página aberta de arquivo ou iframe isolado
])
def test_admin_local_recusa_pedido_de_outro_site(servidor, cabecalhos):
    r = servidor(**cabecalhos).get("/api/admin/estado")
    assert r.status_code == 403


def test_admin_local_sem_cors_para_outro_site(servidor):
    r = servidor().options("/api/admin/recuperacao", headers={
        "Origin": "https://site-malicioso.exemplo", "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type,x-prisma"})
    assert "access-control-allow-origin" not in r.headers


def test_vizinho_admin_da_propria_pagina_e_raiox_aberto_a_parceiros(servidor):
    # a página admin.html do próprio computador continua abrindo sem senha
    r = servidor(Origin="http://127.0.0.1:8000", **{"Sec-Fetch-Site": "same-origin"}).get("/api/admin/estado")
    assert r.status_code == 200
    # e as rotas abertas (raio-x, parceiros) continuam aceitando outros sites
    r = servidor().options("/api/raio-x/pagina", headers={
        "Origin": "https://plataforma-parceira.exemplo", "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type"})
    assert r.headers.get("access-control-allow-origin") == "*"


# ---------------------------------------------------------------- item 2: senha da Administração com limite

SENHA_ADMIN = "uma-senha-de-administracao-longa"


@pytest.mark.parametrize("chutes", [8, 9, 12])
def test_admin_tranca_depois_de_8_erros_no_mesmo_endereco(servidor, monkeypatch, chutes):
    monkeypatch.setenv("PRISMA_ADMIN_SENHA", SENHA_ADMIN)
    c = servidor(ip="203.0.113.7", base="http://prisma.exemplo")
    for i in range(chutes):
        c.get("/api/admin/estado", headers={"X-Prisma-Admin": f"chute-{i}"})
    assert c.get("/api/admin/estado", headers={"X-Prisma-Admin": SENHA_ADMIN}).status_code == 429


def test_admin_tranca_no_total_quem_troca_de_endereco(servidor, monkeypatch):
    monkeypatch.setenv("PRISMA_ADMIN_SENHA", SENHA_ADMIN)
    for i in range(40):
        servidor(ip=f"203.0.113.{i + 1}", base="http://prisma.exemplo").get(
            "/api/admin/estado", headers={"X-Prisma-Admin": "chute"})
    r = servidor(ip="198.51.100.99", base="http://prisma.exemplo").get(
        "/api/admin/estado", headers={"X-Prisma-Admin": SENHA_ADMIN})
    assert r.status_code == 429


def test_admin_recusa_senha_curta_mesmo_certa(servidor, monkeypatch):
    monkeypatch.setenv("PRISMA_ADMIN_SENHA", "curta123")
    r = servidor(ip="203.0.113.7", base="http://prisma.exemplo").get(
        "/api/admin/estado", headers={"X-Prisma-Admin": "curta123"})
    assert r.status_code == 403


def test_vizinho_admin_com_senha_certa_de_outro_endereco(servidor, monkeypatch):
    monkeypatch.setenv("PRISMA_ADMIN_SENHA", SENHA_ADMIN)
    for i in range(8):
        servidor(ip="203.0.113.7", base="http://prisma.exemplo").get(
            "/api/admin/estado", headers={"X-Prisma-Admin": f"chute-{i}"})
    r = servidor(ip="198.51.100.20", base="http://prisma.exemplo").get(
        "/api/admin/estado", headers={"X-Prisma-Admin": SENHA_ADMIN})
    assert r.status_code == 200


# ---------------------------------------------------------------- item 3: login por conta e senha nova

def test_login_tranca_a_conta_mesmo_trocando_de_endereco(servidor):
    _professor(servidor)
    for i in range(20):                                    # 20 endereços, cada um abaixo do limite de 8
        servidor(ip=f"203.0.113.{i + 1}", base="http://prisma.exemplo").post(
            "/api/entrar", json={"perfil": "professor", "email": "prof@escola.br", "senha": f"chute-{i}"})
    r = servidor(ip="198.51.100.50", base="http://prisma.exemplo").post(
        "/api/entrar", json={"perfil": "professor", "email": "prof@escola.br", "senha": "lua-de-cristal-7"})
    assert r.status_code == 429


@pytest.mark.parametrize("senha", ["12345678", "1234567890", "professora", "aaaaaaaaaaaa", "mariana-2026!"])
def test_senha_nova_fraca_e_recusada(servidor, senha):
    r = servidor(base="http://prisma.exemplo").post("/api/contas/professor", json={
        "nome": "Mariana", "email": "mariana@escola.br", "senha": senha, "codigo_escola": CODIGO_ESCOLA})
    assert r.status_code == 400 and r.json()["detail"]["campo"] == "senha_nova"


def test_vizinho_outra_conta_nao_tranca(servidor):
    _professor(servidor, "a@escola.br")
    _professor(servidor, "b@escola.br", ip="198.51.100.11")
    for i in range(20):
        servidor(ip=f"203.0.113.{i + 1}", base="http://prisma.exemplo").post(
            "/api/entrar", json={"perfil": "professor", "email": "a@escola.br", "senha": f"chute-{i}"})
    r = servidor(ip="198.51.100.50", base="http://prisma.exemplo").post(
        "/api/entrar", json={"perfil": "professor", "email": "b@escola.br", "senha": "lua-de-cristal-7"})
    assert r.status_code == 200


# ---------------------------------------------------------------- item 4: cota da IA e contas grátis

def test_ia_conta_junto_envio_criacao_e_avaliador(servidor, monkeypatch):
    from adaptador import api
    monkeypatch.setattr(api, "ENVIOS_POR_HORA", 1)
    c = _professor(servidor)
    t = c.post("/api/turmas", json={"nome": "5º ano A"}).json()
    texto = (RAIZ_REPO / "backend" / "exemplos" / "aula-ciclo-da-agua.txt").read_bytes()
    assert c.post("/api/adaptar", files={"arquivo": ("aula.txt", texto, "text/plain")},
                  data={"turma_id": str(t["id"])}).status_code == 201
    assert c.post("/api/criar/pedido", json={"tipo": "material", "texto": "Uma aula sobre o ciclo da água."}).status_code == 429
    assert c.post("/api/professor/avaliar", files={"arquivo": ("aula.txt", texto, "text/plain")},
                  data={"pedagogica": "true"}).status_code == 429


@pytest.mark.parametrize("plano", ["gratis", "mais"])
def test_contas_sem_codigo_tem_limite_por_dia(servidor, monkeypatch, plano):
    from adaptador import contas
    monkeypatch.setattr(contas, "CONTAS_NOVAS_POR_DIA", 2)
    c = servidor(ip="203.0.113.7", base="http://prisma.exemplo")
    codigos = []
    for i in range(3):
        codigos.append(c.post("/api/contas/professor", json={
            "nome": "Robô", "email": f"robo{i}@x.br", "senha": "lua-de-cristal-7", "plano": plano,
            "periodo": "mensal"}).status_code)
    assert codigos == [201, 201, 429]


def test_vizinho_conta_com_codigo_da_escola_nao_entra_no_limite(servidor, monkeypatch):
    from adaptador import contas
    monkeypatch.setattr(contas, "CONTAS_NOVAS_POR_DIA", 1)
    c = servidor(ip="203.0.113.7", base="http://prisma.exemplo")
    for i in range(3):                                       # a sala dos professores da escola, mesmo endereço
        r = c.post("/api/contas/professor", json={"nome": "Prof", "email": f"p{i}@escola.br",
                                                 "senha": "lua-de-cristal-7", "codigo_escola": CODIGO_ESCOLA})
        assert r.status_code == 201


# ---------------------------------------------------------------- item 5: códigos de turma e turma trancada

def _turma(cliente):
    c = _professor(cliente)
    t = c.post("/api/turmas", json={"nome": "5º ano A"}).json()
    a = c.post(f"/api/turmas/{t['id']}/alunos", json={"apelido": "Aluno A"}).json()
    return c, t, a


def test_mesma_resposta_para_turma_que_nao_existe_e_figurinha_errada(servidor):
    _, t, a = _turma(servidor)
    aluno = servidor(ip="203.0.113.8", base="http://prisma.exemplo")
    errada = [f for f in ("coracao", "sol", "lua", "raio") if f not in a["figuras"]][:3]
    r1 = aluno.post("/api/entrar", json={"perfil": "aluno", "turma": "XYZ-0000", "figuras": a["figuras"]})
    r2 = aluno.post("/api/entrar", json={"perfil": "aluno", "turma": t["codigo"], "figuras": errada})
    assert r1.status_code == r2.status_code == 401
    assert r1.json() == r2.json()


@pytest.mark.parametrize("quantos", [30, 31, 45])
def test_varrer_codigos_de_turma_tranca_o_endereco(servidor, quantos):
    _, t, a = _turma(servidor)
    aluno = servidor(ip="203.0.113.8", base="http://prisma.exemplo")
    for i in range(quantos):
        aluno.post("/api/entrar", json={"perfil": "aluno", "turma": f"SOL-{1000 + i}", "figuras": ["sol"]})
    r = aluno.post("/api/entrar", json={"perfil": "aluno", "turma": t["codigo"], "figuras": a["figuras"]})
    assert r.status_code == 429


def test_professor_destrava_a_turma(servidor):
    c, t, a = _turma(servidor)
    errada = [f for f in ("coracao", "sol", "lua", "raio") if f not in a["figuras"]][:3]
    for i in range(40):                                       # 40 erros, de vários aparelhos
        servidor(ip=f"203.0.113.{i % 5 + 1}", base="http://prisma.exemplo").post(
            "/api/entrar", json={"perfil": "aluno", "turma": t["codigo"], "figuras": errada})
    certo = {"perfil": "aluno", "turma": t["codigo"], "figuras": a["figuras"]}
    assert servidor(ip="198.51.100.30", base="http://prisma.exemplo").post("/api/entrar", json=certo).status_code == 429
    assert c.post(f"/api/turmas/{t['id']}/destravar").status_code == 200
    assert servidor(ip="198.51.100.30", base="http://prisma.exemplo").post("/api/entrar", json=certo).status_code == 200


def test_vizinho_outro_professor_nao_destrava(servidor):
    _, t, _ = _turma(servidor)
    outro = _professor(servidor, "outro@escola.br", ip="198.51.100.12")
    assert outro.post(f"/api/turmas/{t['id']}/destravar").status_code == 404


# ---------------------------------------------------------------- item 7: restaurar cópia sem sair da pasta

def _zip(nomes: dict) -> _Path:
    import tempfile
    arq = _Path(tempfile.mkdtemp()) / "copia.zip"
    with _zipfile.ZipFile(arq, "w") as z:
        for n, conteudo in nomes.items():
            z.writestr(n, conteudo)
    return arq


@pytest.mark.parametrize("nome", ["saida/C:/Users/Public/x.txt", "saida/..\\..\\x.txt", "saida/../../x.txt",
                                  "/etc/x.txt"])
def test_copia_com_caminho_para_fora_e_recusada(servidor, nome):
    from adaptador import copia
    with pytest.raises(ValueError):
        copia.restaurar(_zip({"prisma.db": b"", nome: b"invasor"}))


def test_copia_zip_bomba_e_recusada(servidor):
    from adaptador import inspecao
    arq = _zip({})
    with _zipfile.ZipFile(arq, "w", _zipfile.ZIP_DEFLATED) as z:
        z.writestr("saida/grande.bin", b"\0" * 30_000_000)
    with _zipfile.ZipFile(arq) as z:
        assert "zip-bomba" in inspecao.problema_no_zip(z)


# ---------------------------------------------------------------- item 10: /docs só no computador do time

@pytest.mark.parametrize("caminho", ["/docs", "/openapi.json", "/redoc"])
def test_lista_de_rotas_fechada_para_fora(servidor, caminho):
    assert servidor(ip="203.0.113.7", base="http://prisma.exemplo").get(caminho).status_code == 404


def test_vizinho_lista_de_rotas_no_proprio_computador(servidor):
    r = servidor().get("/openapi.json")
    assert r.status_code == 200 and "/api/admin/estado" in r.text


# ---------------------------------------------------------------- item 11: raio-x não entra na rede interna

@pytest.mark.parametrize("ip", ["::ffff:127.0.0.1", "100.64.0.1", "169.254.169.254", "10.0.0.5"])
def test_raiox_recusa_endereco_interno_disfarcado(monkeypatch, ip):
    import socket
    from adaptador import raiox
    familia = socket.AF_INET6 if ":" in ip else socket.AF_INET
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [(familia, 1, 6, "", (ip, 443))])
    assert raiox._ips_publicos("site.exemplo") == []


def test_vizinho_raiox_aceita_endereco_publico(monkeypatch):
    import socket
    from adaptador import raiox
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [(socket.AF_INET, 1, 6, "", ("93.184.215.14", 443))])
    assert raiox._ips_publicos("site.exemplo") == ["93.184.215.14"]


# ---------------------------------------------------------------- item 9: nuvem não apaga o que o outro gravou

def test_nuvem_leitura_nao_sobrescreve_gravacao_de_outra_copia(tmp_path, monkeypatch):
    from adaptador import estado_nuvem as e
    monkeypatch.setenv("PRISMA_ESTADO_ARQUIVO", str(tmp_path / "estado.bin"))
    monkeypatch.setattr(e, "_armazem", None)
    monkeypatch.setattr(e, "_versao_local", -1)
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir(); b.mkdir()
    (a / "prisma.db").write_text("v1")
    e.subir(a)                                               # versão 1
    e._versao_local = -1
    e.baixar(b)                                              # cópia B baixa a 1
    e._abrir().guardar(b"outra copia gravou")               # cópia A grava a 2 no meio
    (b / "sessao.txt").write_text("limpeza pequena")
    assert e.subir(b, so_se_ninguem_gravou=True) is False   # B desiste: não apaga o que A gravou
    assert e._abrir().dados()[1] == b"outra copia gravou"


def test_vizinho_nuvem_grava_quando_ninguem_gravou(tmp_path, monkeypatch):
    from adaptador import estado_nuvem as e
    monkeypatch.setenv("PRISMA_ESTADO_ARQUIVO", str(tmp_path / "estado.bin"))
    monkeypatch.setattr(e, "_armazem", None)
    monkeypatch.setattr(e, "_versao_local", -1)
    (tmp_path / "prisma.db").write_text("v1")
    e.subir(tmp_path)
    (tmp_path / "prisma.db").write_text("v2")
    assert e.subir(tmp_path, so_se_ninguem_gravou=True) is True


# ---------------------------------------------------------------- item 8: demonstração pública apaga o do visitante

def test_demo_apaga_o_que_o_visitante_criou_ha_mais_de_uma_hora(servidor):
    from datetime import datetime, timedelta, timezone
    from adaptador import api, contas, demo
    demo.garantir()
    pid = demo._professor_id()

    def material(id_, horas):
        p = api.SAIDA / id_
        p.mkdir(parents=True)
        criado = (datetime.now(timezone.utc) - timedelta(hours=horas)).isoformat(timespec="seconds")
        (p / "estado.json").write_text(_json.dumps({"estado": "rascunho", "criado": criado, "professor_id": pid}))
        return p
    velho, novo, semente = material("a" * 12, 2), material("b" * 12, 0.1), material("c" * 12, 5)
    demo._guardar_registro({"1-texto.pdf": "c" * 12})
    turma = contas.turmas_do_professor(pid)[0]
    with contas.conexao() as con:                            # aluno que um visitante criou há 2 horas
        con.execute("INSERT INTO alunos (apelido, turma_id, figuras, codigo_familia, criado) VALUES (?, ?, ?, ?, ?)",
                    ("Nome Real", turma["id"], "sol,lua,casa", "ZZZZ-ZZZZ", _time.time() - 7200))
    demo.limpar_visitantes()
    assert not velho.exists() and novo.exists() and semente.exists()
    apelidos = [a["apelido"] for a in contas.turmas_do_professor(pid)[0]["alunos"]]
    assert "Nome Real" not in apelidos and len(apelidos) == 3     # os 3 alunos fictícios ficam


# ---------------------------------------------------------------- inspeção de arquivo danoso

def _pptx_minimo(extra: dict | None = None, tamanho_extra: int = 0) -> bytes:
    buf = _io.BytesIO()
    with _zipfile.ZipFile(buf, "w", _zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types/>')
        z.writestr("ppt/presentation.xml", '<?xml version="1.0"?><p:presentation/>')
        for n, c in (extra or {}).items():
            z.writestr(n, c)
    return buf.getvalue()


def _png_gigante(largura=40000, altura=40000) -> bytes:
    def bloco(tipo, dados):
        return _struct.pack(">I", len(dados)) + tipo + dados + _struct.pack(">I", _zlib.crc32(tipo + dados) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", _struct.pack(">IIBBBBB", largura, altura, 8, 2, 0, 0, 0))
            + bloco(b"IDAT", _zlib.compress(b"\0")) + bloco(b"IEND", b""))


@pytest.mark.parametrize("nome, conteudo, trecho", [
    ("aula.pdf", b"isto e um texto, nao um pdf", "não bate"),                       # disfarçado
    ("aula.pdf", b"MZ\x90\x00programa do windows", "não bate"),                     # programa com nome de PDF
    ("aula.txt", b"texto\x00\x01\x02binario", "não bate"),                          # binário com nome de texto
    ("slides.pptx", _pptx_minimo({"ppt/vbaProject.bin": b"macro"}), "macro"),       # PowerPoint com macro
    ("slides.pptx", _pptx_minimo({"ppt/slides/slide1.xml":
                                  '<?xml version="1.0"?><!DOCTYPE a [<!ENTITY x "xx">]><a>&x;</a>'}), "entidades"),
    ("slides.pptx", _pptx_minimo({"ppt/media/bomba.bin": b"\0" * 30_000_000}), "zip-bomba"),
    ("foto.png", _png_gigante(), "grande demais"),                                   # bomba de pixels
    ("vazio.pdf", b"", "vazio"),
])
def test_inspecao_recusa_arquivo_danoso(tmp_path, nome, conteudo, trecho):
    from adaptador import inspecao
    arq = tmp_path / nome
    arq.write_bytes(conteudo)
    problema = inspecao.conferir(arq, onde="teste")
    assert problema and trecho in problema, problema


def test_inspecao_recusa_quem_demora_demais(tmp_path):
    from adaptador import inspecao
    arq = tmp_path / "aula.pdf"
    arq.write_bytes((RAIZ_REPO / "materiais-teste" / "1-texto-leitura-facil.pdf").read_bytes())
    assert "demorou" in inspecao.ensaio_isolado(arq, tempo=0.01)


@pytest.mark.parametrize("arquivo", ["materiais-teste/1-texto-leitura-facil.pdf", "materiais-teste/2-imagem-cores.pdf",
                                     "materiais-teste/novos/ciencias_6ano_slides.pptx",
                                     "backend/exemplos/aula-ciclo-da-agua.txt"])
def test_vizinho_inspecao_aceita_material_de_verdade(arquivo):
    pytest.importorskip("pymupdf")
    from adaptador import inspecao
    assert inspecao.conferir(RAIZ_REPO / arquivo, onde="teste") is None
