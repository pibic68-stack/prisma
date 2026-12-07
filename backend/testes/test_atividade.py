"""Gabarito, responder na tela, selo e kit de estudo (06/12).

Regra do Gabriel: "se o professor aceita tirar o gabarito, não pode sair informação além do gabarito".
Os testes conferem isso bloco por bloco e na página que o aluno recebe.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from adaptador import atividade, pipeline, regras
from adaptador.modelo import Bloco, Documento

MATERIAIS = Path(__file__).resolve().parents[2] / "materiais-teste" / "por-funcao"


def _doc(*blocos) -> Documento:
    return Documento("Teste", [Bloco(t, texto=x) if t != "lista" else Bloco(t, itens=x) for t, x in blocos])


def _visivel(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", html, flags=re.S))


# ---------------------------------------------------------------- achar o gabarito (sem tirar nada a mais)

def test_gabarito_no_fim_e_exemplo_resolvido_fica():
    doc = _doc(("titulo", "Exemplo"), ("paragrafo", "Quanto é a metade de 10?"),
               ("paragrafo", "Resolução: a metade de 10 é 5."),
               ("paragrafo", "1) Quanto é a metade de 8 laranjas?"), ("lista", ["a) 2", "b) 4"]),
               ("titulo", "Gabarito"), ("paragrafo", "1) b"))
    a = atividade.achar_gabarito(doc)
    assert a["indices"] == [5, 6] and a["respostas"] == {1: "b"}


def test_resposta_no_singular_e_so_da_questao_de_cima():
    doc = _doc(("paragrafo", "1) O que acontece com a água quando o sol esquenta?"),
               ("paragrafo", "Resposta: ela evapora."),
               ("paragrafo", "2) Onde o vapor forma as nuvens no céu?"), ("lista", ["a) no alto", "b) na terra"]),
               ("paragrafo", "Resolução: a, porque lá em cima é frio."),
               ("paragrafo", "3) Dê um exemplo de chuva no seu dia a dia."))
    a = atividade.achar_gabarito(doc)
    assert a["indices"] == [1, 4]
    assert a["respostas"] == {1: "ela evapora.", 2: "a, porque lá em cima é frio."}


def test_justifique_suas_respostas_nao_e_gabarito():
    doc = _doc(("paragrafo", "Justifique suas respostas com uma frase."),
               ("paragrafo", "Respostas incompletas não valem ponto."),
               ("paragrafo", "1) O que é fração de uma pizza inteira?"))
    assert atividade.achar_gabarito(doc)["achado"] is False


def test_gabarito_acaba_na_secao_seguinte():
    doc = _doc(("paragrafo", "1) Quanto é dois mais dois na conta?"), ("titulo", "Respostas"),
               ("paragrafo", "1) 4"), ("titulo", "Para casa"), ("paragrafo", "Leia o capítulo 2 do livro."))
    a = atividade.achar_gabarito(doc)
    assert a["indices"] == [1, 2]
    atividade.tirar_gabarito(doc, a["indices"])
    assert [b.texto for b in doc.blocos] == ["1) Quanto é dois mais dois na conta?", "Para casa", "Leia o capítulo 2 do livro."]


# ---------------------------------------------------------------- de ponta a ponta, com os PDFs de teste

@pytest.fixture(scope="module")
def pdfs():
    pytest.importorskip("fitz")
    if not (MATERIAIS / "1-lista-com-gabarito.pdf").exists():
        import runpy
        runpy.run_path(str(MATERIAIS / "gerar.py"), run_name="__main__")
    return MATERIAIS


def _gerar(tmp_path, arquivo, **perfil):
    base = {"necessidades": [], "preferencias": []}
    base.update(perfil)
    return pipeline.adaptar(arquivo, base, tmp_path, None, nome_pasta=f"m{abs(hash(json.dumps(perfil, sort_keys=True)))}")


@pytest.mark.parametrize("nome", ["1-lista-com-gabarito.pdf", "2-lista-resposta-inline.pdf"])
def test_separar_tira_so_o_gabarito(tmp_path, pdfs, nome):
    manual = regras.carregar_manual()
    doc, _ = pipeline.preparar(pdfs / nome, manual, None, "small", None, {})
    achado = atividade.achar_gabarito(doc)
    assert achado["achado"]
    so_gabarito = [atividade._texto(doc.blocos[k]) for k in achado["indices"]]
    resto = [atividade._texto(b) for k, b in enumerate(doc.blocos) if k not in achado["indices"] and b.tipo != "quadro"]
    com = _gerar(tmp_path, pdfs / nome)
    sem = _gerar(tmp_path, pdfs / nome, separar_gabarito=True)
    assert sem["gabarito_separado"] and not com["gabarito_separado"]
    for versao in ("universal", "combinada"):
        h_com = _visivel(Path(com["pasta"], f"{versao}.html").read_text(encoding="utf-8"))
        h_sem = _visivel(Path(sem["pasta"], f"{versao}.html").read_text(encoding="utf-8"))
        for g in so_gabarito:                       # o gabarito sai...
            palavras = [p for p in re.findall(r"\w{4,}", g)]
            if palavras:
                assert not all(p in h_sem for p in palavras) or not all(p in h_com for p in palavras), (versao, g)
        for t in resto:                             # ...e todo o resto continua lá
            for p in re.findall(r"\w{5,}", t)[:6]:
                assert p in h_sem, (versao, p, t)
    # o professor sempre tem o gabarito (página e PDF à parte)
    assert Path(sem["pasta"], "gabarito.pdf").exists() and Path(sem["pasta"], "gabarito.html").exists()
    assert sem["gabarito"]["origem"] == "arquivo"


def test_gabarito_so_vai_para_a_pagina_do_aluno_se_o_professor_liberar(tmp_path, pdfs):
    sem_liberar = _gerar(tmp_path, pdfs / "1-lista-com-gabarito.pdf", separar_gabarito=True)
    h = Path(sem_liberar["pasta"], "universal.html").read_text(encoding="utf-8")
    dados = json.loads(re.search(r'id="prisma-gabarito">(.*?)</script>', h, re.S).group(1))
    assert dados["conferir"] is False and dados["respostas"] == []   # tem onde responder, mas sem as respostas
    liberado = _gerar(tmp_path, pdfs / "1-lista-com-gabarito.pdf", separar_gabarito=True,
                      gabarito_alunos={"conferir": True, "pdf": False})
    h = Path(liberado["pasta"], "universal.html").read_text(encoding="utf-8")
    dados = json.loads(re.search(r'id="prisma-gabarito">(.*?)</script>', h, re.S).group(1))
    assert dados["conferir"] and {r["numero"]: r["letra"] for r in dados["respostas"]}[1] == "b"
    assert h.count('class="questao"') >= 4                       # cada questão é um cartão (onde a caixa entra)


def test_versoes_que_nao_ganham_caixa(tmp_path, pdfs):
    r = _gerar(tmp_path, pdfs / "1-lista-com-gabarito.pdf", separar_gabarito=True)
    assert "prisma-gabarito" not in Path(r["pasta"], "gabarito.html").read_text(encoding="utf-8")


def test_selo_so_com_nota_90(tmp_path, pdfs):
    r = _gerar(tmp_path, pdfs / "3-lista-sem-gabarito.pdf", selo=True)
    h = Path(r["pasta"], "universal.html").read_text(encoding="utf-8")
    assert (r["nota_raiox"] >= 90) == ("Revisado com a PRISMA" in h) == r["selo"]
    sem = _gerar(tmp_path, pdfs / "3-lista-sem-gabarito.pdf")
    assert "Revisado com a PRISMA" not in Path(sem["pasta"], "universal.html").read_text(encoding="utf-8")


# ---------------------------------------------------------------- kit de estudo (IA de mentira)

class IAdoKit:
    nome = "falsa"
    modelo = "falsa-kit"

    def gerar(self, sistema, usuario):
        return json.dumps({
            "gabarito": [{"numero": 1, "resposta": "b", "explicacao": "A planta usa a luz do sol."},
                         {"numero": 2, "resposta": "As raposas ficariam sem alimento.", "explicacao": ""},
                         {"numero": 3, "resposta": "a", "explicacao": "A toca protege o animal."}],
            "cartoes": [{"frente": "O que é cadeia alimentar?", "verso": "Mostra quem come quem."}],
            "mapa": [{"de": "planta", "liga": "alimenta", "para": "coelho"}, {"de": "coelho", "liga": "alimenta", "para": "raposa"}],
            "resumo": "Todo ser vivo precisa de água, alimento e abrigo.",
            "niveis": [{"numero": 1, "com_passos": "Passo 1: leia. Passo 2: ache quem usa o sol.", "da_prova": "Quem faz o próprio alimento?",
                        "para_ir_alem": "E no fundo do mar, quem faz o próprio alimento?"}]}, ensure_ascii=False)


def test_kit_de_estudo_e_gabarito_proposto(tmp_path, pdfs, monkeypatch):
    from adaptador import ia as ia_mod
    monkeypatch.setattr(ia_mod, "com_cache", lambda tarefa, entrada, produzir, quem="": produzir())
    r = pipeline.adaptar(pdfs / "3-lista-sem-gabarito.pdf", {"necessidades": [], "preferencias": [], "kit_estudo": True,
                         "gabarito_alunos": {"conferir": True}}, tmp_path, IAdoKit(), nome_pasta="kit")
    assert r["versoes"]["estudo"]["status"] == "gerada"
    estudo = Path(r["pasta"], "estudo.html").read_text(encoding="utf-8")
    assert "Cartões de revisão" in estudo and "Mapa de conceitos" in estudo and "Com passos" in estudo
    assert "deficiência" not in estudo.lower() and "dificuldade" not in estudo.lower()
    assert r["gabarito"]["origem"] == "IA"
    assert any("Gabarito proposto pela IA" in p for p in r["pendencias_para_o_professor"])
    assert "prisma-gabarito" not in estudo


# ---------------------------------------------------------------- pela API: o aluno nunca acha o gabarito sem liberação

def test_api_gabarito_nao_vaza_para_o_aluno(tmp_path, pdfs):
    pytest.importorskip("fastapi")
    from unittest import mock
    from fastapi.testclient import TestClient
    from adaptador import api, cache, contas
    antigos = (api.SAIDA, api.ENVIOS, cache.PASTA, contas.BANCO)
    api.SAIDA, api.ENVIOS, cache.PASTA, contas.BANCO = tmp_path / "saida", tmp_path / "envios", tmp_path / "cache", tmp_path / "t.db"
    try:
        with mock.patch.object(api.ia, "obter_provedor", return_value=None), \
                mock.patch.dict("os.environ", {"PRISMA_CODIGO_ESCOLA": "ESCOLA-TESTE-123"}):
            c = TestClient(api.app, headers={"X-Prisma": "1"})
            assert c.post("/api/contas/professor", json={"nome": "Prof. Teste", "email": "p@e.br", "senha": "senha-forte-1",
                                                          "codigo_escola": "ESCOLA-TESTE-123"}).status_code == 201
            t = c.post("/api/turmas", json={"nome": "6º A"}).json()
            a = c.post(f"/api/turmas/{t['id']}/alunos", json={"apelido": "Bia", "necessidades": []}).json()
            with open(pdfs / "1-lista-com-gabarito.pdf", "rb") as f:
                m = c.post("/api/adaptar", files={"arquivo": ("lista.pdf", f, "application/pdf")}, data={"turma_id": str(t["id"])}).json()
            d = c.get(f"/api/materiais/{m['id']}").json()
            assert d["gabarito_encontrado"]["achado"] and not d["gabarito_separado"]
            assert {r["numero"]: r["resposta"] for r in d["gabarito"]["respostas"]}[1] == "b"
            # o professor separa, corrige uma resposta e libera só o conferir
            d = c.post(f"/api/materiais/{m['id']}/ajustes", json={"separar_gabarito": True, "gabarito": {"2": "Parte de um inteiro"},
                                                                 "gabarito_alunos": {"conferir": True, "pdf": False}}).json()
            assert d["gabarito_separado"] and d["gabarito"]["origem"] == "professor"
            assert {r["numero"]: r["resposta"] for r in d["gabarito"]["respostas"]}[2] == "Parte de um inteiro"
            assert c.post(f"/api/materiais/{m['id']}/aprovar").json()["estado"] == "publicado"
            aluno = TestClient(api.app, headers={"X-Prisma": "1"})
            assert aluno.post("/api/entrar", json={"perfil": "aluno", "turma": t["codigo"], "figuras": a["figuras"]}).status_code == 200
            item = aluno.get("/api/biblioteca").json()[0]
            assert "gabarito" not in item["versoes"]
            assert aluno.get(f"/api/biblioteca/{m['id']}/gabarito.pdf").status_code == 404
            assert aluno.get(f"/api/biblioteca/{m['id']}/gabarito.html").status_code == 404
            h = aluno.get(f"/api/biblioteca/{m['id']}/universal.html").text
            assert "Gabarito" not in _visivel(h) and '"conferir": true' in h
            assert c.get(f"/api/biblioteca/{m['id']}/gabarito.pdf").status_code == 200       # o professor sempre tem
    finally:
        api.SAIDA, api.ENVIOS, cache.PASTA, contas.BANCO = antigos
