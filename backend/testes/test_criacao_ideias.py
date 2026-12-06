"""Ideias aprovadas em 06/12: gráficos novos (D2), legenda amigável para Libras (D3), gabarito da criação e atividade
com as mãos (M1, M2), avaliador com mapa da página, ordem de leitura, tempo e comparação (V1, V2, V3, V6)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptador import criacao

MATERIAIS = Path(__file__).resolve().parents[2] / "materiais-teste" / "por-funcao"


@pytest.mark.parametrize("forma,extra", [("barras", {"valores": [3, 7, 5]}), ("pizza", {"valores": [1, 2, 1]}),
                                         ("reta", {"valores": [0, 0.5, 1]}),
                                         ("mapa", {"ligacoes": [[0, 1, "alimenta"], [1, 2, "alimenta"]]})])
def test_formas_novas_viram_imagem(forma, extra):
    pytest.importorskip("fitz")
    svg = criacao.desenho_svg({"forma": forma, "itens": ["planta", "coelho", "raposa"], **extra})
    assert svg.startswith("<svg") and "planta" in svg
    assert len(criacao._png_do_svg(svg)) > 1000


def test_pizza_tem_numero_em_cada_fatia_e_valores_ruins_nao_quebram():
    svg = criacao.desenho_svg({"forma": "pizza", "itens": ["a", "b"], "valores": ["x", None]})
    assert ">1<" in svg and ">2<" in svg            # a cor nunca é a única pista (P1)


def test_legenda_para_libras():
    boas = [{"narracao": "A água do rio esquenta. Ela sobe para o céu."}]
    ruins = [{"narracao": "A fórmula é v = d/t (em m/s), com 2,5 e 3,7."},
             {"narracao": "Vamos matar dois coelhos com uma cajadada só nesta aula de hoje sobre o ciclo da água no planeta."}]
    assert criacao.problemas_para_libras(boas) == []
    achados = criacao.problemas_para_libras(ruins)
    assert any("símbolo" in a for a in achados) and any("figurada" in a for a in achados) and any("frase com" in a for a in achados)


class IAdoRoteiro:
    """1ª resposta com fórmula na narração; a correção vem limpa."""
    nome, modelo = "falsa", "falsa-roteiro"

    def __init__(self):
        self.chamadas = 0

    def gerar(self, sistema, usuario):
        self.chamadas += 1
        fala = "A velocidade é v = d/t." if self.chamadas == 1 else "A velocidade diz quanto andamos em cada segundo."
        return json.dumps({"titulo": "Velocidade", "cenas": [{"titulo": "Começo", "tela": "Velocidade", "narracao": fala},
                                                            {"titulo": "Fim", "tela": "Revisão", "narracao": "Agora você sabe."}]})


def test_roteiro_corrige_a_legenda_para_libras(monkeypatch):
    from adaptador import ia as ia_mod
    monkeypatch.setattr(ia_mod, "com_cache", lambda tarefa, entrada, produzir, quem="": produzir())
    ia = IAdoRoteiro()
    r = criacao.roteiro(ia, {"assunto": "velocidade"})
    assert ia.chamadas == 2 and r["libras_avisos"] == [] and "=" not in r["cenas"][0]["narracao"]
    html = criacao.video_html(r)
    assert 'id="libras"' in html and "vlibras.gov.br" in html


def test_gabarito_da_criacao_e_pdf_com_linhas_e_parenteses():
    pytest.importorskip("fitz")
    spec = {"titulo": "Frações", "blocos": [
        {"tipo": "titulo", "texto": "Para praticar"},
        {"tipo": "maos", "texto": "Dobre uma folha ao meio e pinte uma parte."},
        {"tipo": "questao", "texto": "1. Quanto é metade de 8?", "alternativas": ["a) 2", "b) 4"], "resposta": "b)", "explicacao": "8 dividido por 2."},
        {"tipo": "questao", "texto": "2. Explique o que é fração.", "resposta": "Uma parte de um inteiro."}]}
    assert criacao.gabarito_da_spec(spec) == {1: {"resposta": "b", "explicacao": "8 dividido por 2."},
                                              2: {"resposta": "Uma parte de um inteiro.", "explicacao": ""}}
    pdf, _ = criacao.material_pdf(spec)
    import fitz
    texto = fitz.open(stream=pdf, filetype="pdf")[0].get_text()
    plano = " ".join(texto.replace("\xa0", " ").split())
    assert "Faça com as mãos" in plano and "( ) a) 2" in plano and plano.count("Para praticar") == 1
    assert "Uma parte de um inteiro" not in texto and "8 dividido por 2" not in texto   # a resposta não vai para o aluno
    assert "______" in texto


def test_avaliador_mapa_ordem_tempo(tmp_path):
    pytest.importorskip("fitz")
    if not (MATERIAIS / "4-material-com-barreiras.pdf").exists():
        import runpy
        runpy.run_path(str(MATERIAIS / "gerar.py"), run_name="__main__")
    r = criacao.avaliar(MATERIAIS / "4-material-com-barreiras.pdf")
    tipos = {m["tipo"] for p in r["paginas"] for m in p["marcas"]}
    assert {"letra", "contraste", "maiusculas", "imagem"} <= tipos
    assert r["paginas"][0]["imagem"].startswith("data:image/jpeg;base64,")
    assert r["tempo"]["abertas"] == 2 and r["tempo"]["minutos"] >= 8
    assert r["gabarito"] is None
    r1 = criacao.avaliar(MATERIAIS / "1-lista-com-gabarito.pdf")
    assert r1["gabarito"] and "1) b" in r1["gabarito"]["previa"]
    o = criacao.avaliar(MATERIAIS / "5-ordem-trocada.pdf")["ordem"]
    assert o["fora_de_ordem"] >= 1


def test_comparar_com_a_avaliacao_anterior(tmp_path):
    h = criacao.registrar_historico(tmp_path, 1, "lista.pdf", b"a", 60, 90, ["Letra pequena", "Pouco contraste"])
    assert criacao.comparar_com_anterior(h) is None
    h = criacao.registrar_historico(tmp_path, 1, "lista.pdf", b"b", 80, 95, ["Pouco contraste", "Imagem sem descrição"])
    c = criacao.comparar_com_anterior(h)
    assert c["resolvidos"] == ["Letra pequena"] and c["novos"] == ["Imagem sem descrição"] and c["continuam"] == ["Pouco contraste"]


class IAPedagogica:
    nome, modelo = "falsa", "falsa-ped"

    def gerar(self, sistema, usuario):
        return json.dumps({"objetivo": "x", "conceitos": [], "achados": [],
                           "questoes": [{"numero": 1, "bloom": "Lembrar"}, {"numero": 2, "bloom": "entender"}],
                           "bncc": [{"codigo": "EF06MA07", "descricao": "frações"}, {"codigo": "inventado-9", "descricao": "outra"}],
                           "atividade_concreta": "Dobrar papel."})


def test_conferencia_pedagogica_bloom_bncc(monkeypatch):
    from adaptador import ia as ia_mod
    monkeypatch.setattr(ia_mod, "com_cache", lambda tarefa, entrada, produzir, quem="": produzir())
    p = criacao.conferencia_pedagogica(IAPedagogica(), "texto")
    assert p["bloom"]["so_lembrar"] is True and p["bloom"]["contagem"]["lembrar"] == 1
    assert [h["codigo"] for h in p["bncc"]] == ["EF06MA07", ""]       # código fora do formato some (o professor confere)
    assert p["atividade_concreta"] == "Dobrar papel."
