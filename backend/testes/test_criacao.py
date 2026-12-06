"""06/12: criar com a PRISMA (pedido melhorado, material, vídeo) e o avaliador do professor, com IA de mentira."""
import json
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_escola_avaliacao as base  # noqa: E402
from adaptador import api, criacao  # noqa: E402

MATERIAL = {"titulo": "O ciclo da água", "rotulo": "Ciências · 5º ano", "blocos": [
    {"tipo": "paragrafo", "texto": "Você já viu a roupa secar no varal? A água da roupa vira vapor e sobe para o ar."},
    {"tipo": "desenho", "forma": "ciclo", "titulo": "O ciclo da água", "itens": ["Evaporação", "Condensação", "Chuva", "Rios"],
     "descricao": "Ciclo com quatro etapas ligadas por setas: evaporação, condensação, chuva e rios."},
    {"tipo": "questao", "texto": "1. O que acontece com a água no varal?", "alternativas": ["a) Vira vapor.", "b) Vira gelo."]}]}
ROTEIRO = {"titulo": "A chuva", "rotulo": "Ciências · 5º ano", "cenas": [
    {"titulo": "O sol", "tela": "O sol esquenta a água", "narracao": "O sol esquenta a água do mar e ela vira vapor.",
     "desenho": {"forma": "etapas", "itens": ["Sol", "Vapor"], "descricao": "Sol e vapor subindo."}},
    {"titulo": "A nuvem", "tela": "O vapor forma nuvens", "narracao": "No alto, o vapor esfria e forma as nuvens."},
    {"titulo": "A chuva", "tela": "A nuvem pesada chove", "narracao": "Quando a nuvem fica pesada, a água cai como chuva."}]}


class IAdeCriar:
    nome = modelo = "mentira"
    assinatura = "mentira:criar"

    def para(self, tarefa):
        return self

    def gerar(self, sistema, usuario, imagem=None):
        if "pedir um" in sistema:
            return json.dumps({"pedido": {"assunto": "ciclo da água", "serie": "5º ano", "objetivo": "entender a chuva",
                                          "conceitos": ["evaporação", "condensação"], "tamanho": "1 página",
                                          "formato": "texto com desenho", "observacoes": ""},
                               "supus": ["a série"], "perguntas": [], "nao_da": ["fotos reais: a PRISMA desenha"]})
        if "roteiro de um vídeo" in sistema:
            return json.dumps(ROTEIRO)
        if "material didático" in sistema:
            return json.dumps(MATERIAL)
        if "revisor pedagógico" in sistema:
            return json.dumps({"objetivo": "entender a chuva", "conceitos": ["evaporação"],
                               "achados": [{"tipo": "ambígua", "trecho": "O que acontece", "sugestao": "Diga em que parte do dia."}]})
        return json.dumps({"textos": []})


class TestCriarComAPrisma(base.TestEscola):
    def esperar(self, prof, mid):
        for _ in range(60):
            m = prof.get(f"/api/materiais/{mid}").json()
            if m.get("estado") != "processando":
                return m
            time.sleep(0.5)
        return m

    def test_pedido_material_e_video(self):
        prof = self.professor()
        t, _ = self.turma_com_aluno(prof)
        with mock.patch.object(api.ia, "obter_provedor", return_value=IAdeCriar()):
            r = prof.post("/api/criar/pedido", json={"tipo": "material", "texto": "Uma ficha sobre o ciclo da água para o 5º ano"})
            self.assertEqual(r.status_code, 200, r.text)
            pedido = r.json()
            self.assertIn("nao_da", pedido)
            self.assertEqual(pedido["pedido"]["serie"], "5º ano")
            r = prof.post("/api/criar/gerar", json={"tipo": "material", "pedido": pedido["pedido"], "turma_id": t["id"]})
            self.assertEqual(r.status_code, 201, r.text)
            self.assertGreaterEqual(r.json()["conferencia"]["nota"], 90)
            m = self.esperar(prof, r.json()["material"]["id"])
            self.assertIn("universal", m["versoes"])
            r = prof.post("/api/criar/gerar", json={"tipo": "video", "pedido": pedido["pedido"], "turma_id": t["id"]})
            self.assertEqual(r.status_code, 201, r.text)
            m = self.esperar(prof, r.json()["material"]["id"])
            self.assertEqual(m["versoes"]["video"]["status"], "gerada")
            video = prof.get(m["versoes"]["video"]["url"]).text
            self.assertIn("speechSynthesis", video)
            self.assertIn("A nuvem pesada chove", video)

    def test_avaliador_com_historico(self):
        prof = self.professor()
        pdf, desc = criacao.material_pdf(MATERIAL)
        with mock.patch.object(api.ia, "obter_provedor", return_value=IAdeCriar()):
            for _ in range(2):
                r = prof.post("/api/professor/avaliar", files={"arquivo": ("ficha-agua.pdf", pdf, "application/pdf")})
                self.assertEqual(r.status_code, 200, r.text)
        d = r.json()
        self.assertIn("nota", d["raiox"])
        self.assertIsNotNone(d["depois"]["nota"])
        self.assertEqual(d["pedagogica"]["achados"][0]["tipo"], "ambígua")
        self.assertEqual(len(d["historico"]), 2)

    def test_nao_cabe_em_duas_paginas(self):
        grande = {"titulo": "Longo", "blocos": [{"tipo": "paragrafo", "texto": "Texto comprido de aula. " * 120}] * 4}
        with self.assertRaises(ValueError):
            criacao.material_pdf(grande)


if __name__ == "__main__":
    unittest.main()
