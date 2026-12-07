"""Testes do que entrou em 07/12: foto como material, glossário, biblioteca de desenhos, exemplos-modelo por área,
lacunas na tela, gabarito em arquivo pela API, revisão espaçada e destaque do vídeo."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from adaptador import atividade, criacao, desenhos
from adaptador.modelo import Bloco, Documento

RAIZ = Path(__file__).resolve().parents[2]


def sem_cache(monkeypatch):
    from adaptador import ia as ia_mod
    monkeypatch.setattr(ia_mod, "com_cache", lambda tarefa, entrada, produzir, quem="": produzir())


# ---------------------------------------------------------------- biblioteca de desenhos e exemplos

def test_desenhos_sao_svg_validos_e_sem_texto():
    import xml.etree.ElementTree as ET
    assert len(desenhos.DESENHOS) >= 60
    for nome in desenhos.nomes():
        s = desenhos.svg(nome)
        ET.fromstring(s)                                   # SVG bem formado
        assert "<text" not in s and 'aria-hidden="true"' in s, nome


@pytest.mark.parametrize("texto,esperado", [("O sol esquenta a água", "sol"), ("a pizza dividida em partes", "pizza"),
                                            ("as fábricas da Revolução Industrial", "fabrica"), ("o ímã atrai o ferro", "ima")])
def test_achar_desenho_pelo_texto(texto, esperado):
    assert desenhos.achar(texto) == esperado


@pytest.mark.parametrize("area", list(criacao.EXEMPLOS_ROTEIRO))
def test_exemplos_seguem_o_molde(area):
    """O exemplo-modelo é o que a IA imita: ele mesmo não pode precisar de conserto."""
    ex = criacao.EXEMPLOS_ROTEIRO[area]
    cenas, avisos = criacao.consertar_cenas(ex["cenas"])
    assert avisos == [] and criacao.problemas_para_libras(ex["cenas"]) == []
    assert cenas[0]["tipo"] == "abertura" and cenas[-1]["tipo"] == "resumo" and 4 <= len(cenas) <= 6
    assert all(c.get("icone") in desenhos.DESENHOS for c in ex["cenas"])


@pytest.mark.parametrize("pedido,area", [({"assunto": "frações"}, "matematica"), ({"assunto": "Leis de Newton"}, "fisica"),
                                         ({"assunto": "Revolução Industrial"}, "historia"), ({"assunto": "verbo e gramática"}, "portugues"),
                                         ({"assunto": "fotossíntese das plantas"}, "ciencias"), ({"assunto": "xyz"}, "ciencias")])
def test_exemplo_da_area_certa(pedido, area):
    assert json.loads(criacao.exemplo_para(pedido))["titulo"] == criacao.EXEMPLOS_ROTEIRO[area]["titulo"]


def test_cena_sem_icone_ganha_um():
    cenas, _ = criacao.consertar_cenas([{"titulo": "Sol", "tela": "O sol aquece", "narracao": "O sol aquece a Terra."},
                                        {"tipo": "resumo", "titulo": "Fim", "narracao": "Xyz."}])
    assert cenas[0]["icone"] == "sol" and cenas[1]["icone"] == "certo"
    html = criacao.video_html({"titulo": "T", "cenas": cenas})
    assert html.count('class=icone-cena') == 2 and "prefers-reduced-motion:no-preference" in html


# ---------------------------------------------------------------- glossário

def test_palavras_dificeis_sem_ia():
    doc = Documento("T", [Bloco("paragrafo", texto="A evaporação e a condensação formam o ciclo. A questão pede a precipitação.")])
    p = [x.lower() for x in atividade.palavras_dificeis(doc)]
    assert "evaporação" in p and "condensação" in p and "questão" not in p


def test_glossario_do_professor_vence():
    assert atividade.ler_glossario_professor("evaporação: a água vira vapor\nlinha sem dois pontos") == \
        [{"palavra": "evaporação", "explicacao": "a água vira vapor"}]
    assert "Palavras da aula" in atividade.glossario_html([{"palavra": "a", "explicacao": "b"}])


# ---------------------------------------------------------------- foto como material

class IAdaFoto:
    nome, modelo = "falsa", "falsa-foto"

    def gerar(self, sistema, usuario, midia=None):
        assert "ANOTAÇÃO À MÃO" in sistema
        return json.dumps({"blocos": [{"tipo": "titulo", "texto": "Tonicidades"},
                                      {"tipo": "lista", "itens": ["Hipertônico: soluto > solvente", "Hipotônico: soluto < solvente"]},
                                      {"tipo": "paragrafo", "texto": "Hemácia em água pura: [ilegível]."}]})


def test_foto_de_caderno_vira_texto(tmp_path, monkeypatch):
    pytest.importorskip("fitz")
    sem_cache(monkeypatch)
    from adaptador import leitores
    foto = tmp_path / "caderno.png"
    import fitz
    fitz.open("svg", b'<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20"/>').load_page(0).get_pixmap().save(str(foto))
    doc = leitores.ler(foto, tmp_path / "t", ia=IAdaFoto())
    assert doc.titulo == "Tonicidades" and any(b.tipo == "lista" for b in doc.blocos)
    assert any(b.tipo == "imagem" for b in doc.blocos)                 # a foto original vem junto, para conferir
    assert any("[ilegível]" in p or "confira" in p for p in doc.pendencias)
    sem = leitores.ler(foto, tmp_path / "t2", ia=None)
    assert [b.tipo for b in sem.blocos] == ["imagem"] and "sem a IA" in sem.pendencias[0]


# ---------------------------------------------------------------- lacunas e responder falando na página do aluno

def test_lacunas_e_microfone_vao_para_a_pagina(tmp_path):
    pagina = tmp_path / "universal.html"
    pagina.write_text('<html><body><main><article class="questao"><span class="selo">1</span><p>O rio ______ é longo.</p>'
                      '</article></main></body></html>', encoding="utf-8")
    atividade.injetar(pagina, [{"numero": 1, "resposta": "Nilo", "letra": "", "tipo": "aberta", "explicacao": ""}], True, falar=True)
    h = pagina.read_text(encoding="utf-8")
    dados = json.loads(re.search(r'id="prisma-gabarito">(.*?)</script>', h, re.S).group(1))
    assert dados["falar"] is True and "Conferir as lacunas" in h and "webkitSpeechRecognition" in h


def test_revisao_espacada_no_kit():
    h = atividade.estudo_html("T", {"cartoes": [{"frente": "a", "verso": "b"}], "mapa": [], "resumo": "r", "niveis": []})
    assert "prisma-revisao:" in h and "Revisei hoje" in h


# ---------------------------------------------------------------- gabarito em arquivo pela API

def test_api_gabarito_em_arquivo(tmp_path):
    pytest.importorskip("fastapi")
    lista = RAIZ / "materiais-teste" / "listas" / "historia" / "historia_6ano_lista.pdf"
    gab = RAIZ / "materiais-teste" / "listas" / "historia" / "historia_6ano_gabarito.pdf"
    if not lista.exists():
        pytest.skip("listas do time")
    from unittest import mock
    from fastapi.testclient import TestClient
    from adaptador import api, cache, contas
    antigos = (api.SAIDA, api.ENVIOS, cache.PASTA, contas.BANCO)
    api.SAIDA, api.ENVIOS, cache.PASTA, contas.BANCO = tmp_path / "saida", tmp_path / "envios", tmp_path / "cache", tmp_path / "t.db"
    try:
        with mock.patch.object(api.ia, "obter_provedor", return_value=None), \
                mock.patch.dict("os.environ", {"PRISMA_CODIGO_ESCOLA": "ESCOLA-TESTE-123"}):
            c = TestClient(api.app, headers={"X-Prisma": "1"})
            c.post("/api/contas/professor", json={"nome": "Prof", "email": "p@e.br", "senha": "senha-forte-1", "codigo_escola": "ESCOLA-TESTE-123"})
            t = c.post("/api/turmas", json={"nome": "6º A"}).json()
            with open(lista, "rb") as f:
                m = c.post("/api/adaptar", files={"arquivo": ("lista.pdf", f, "application/pdf")}, data={"turma_id": str(t["id"])}).json()
            with open(gab, "rb") as f:
                d = c.post(f"/api/materiais/{m['id']}/gabarito-arquivo", files={"arquivo": ("gab.pdf", f, "application/pdf")}).json()
            resp = {r["numero"]: r for r in d["gabarito"]["respostas"]}
            assert d["gabarito"]["origem"] == "arquivo enviado" and resp[1]["letra"] == "e" and resp[1]["tipo"] == "alternativa"
            assert "Nilo" in resp[8]["resposta"]
            with open(lista, "rb") as f:                   # arquivo sem respostas numeradas: erro claro, nada muda
                r = c.post(f"/api/materiais/{m['id']}/gabarito-arquivo", files={"arquivo": ("x.txt", b"nada aqui", "text/plain")})
            assert r.status_code == 422
    finally:
        api.SAIDA, api.ENVIOS, cache.PASTA, contas.BANCO = antigos
