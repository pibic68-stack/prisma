"""07/12: bateria por perfil (professor, aluno, família, escola, administração).

Procura PERDA de informação (algo que some sem ninguém pedir) e ACÚMULO (algo que se repete ou fica para trás).
Cada teste é uma jornada curta de uma pessoa; o nome diz o que a pessoa espera."""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_api import Base, TestClient, api  # noqa: E402


@unittest.skipIf(TestClient is None, "fastapi/httpx não instalados")
class TestPerfis(Base):
    def aluno(self, t, a):
        c = self.cliente()
        r = c.post("/api/entrar", json={"perfil": "aluno", "turma": t["codigo"], "figuras": a["figuras"]})
        self.assertEqual(r.status_code, 200, r.text)
        return c

    def familia(self, a):
        c = self.cliente()
        r = c.post("/api/entrar", json={"perfil": "familia", "codigo": a["codigo_familia"]})
        self.assertEqual(r.status_code, 200, r.text)
        return c

    def publicado(self):
        p = self.professor()
        t, a = self.turma_com_aluno(p)
        m = self.enviar_aula(p, t["id"]).json()
        self.assertEqual(p.post(f"/api/materiais/{m['id']}/aprovar").status_code, 200)
        return p, t, a, m["id"]

    # ---------- professor: nada se repete ----------
    def test_professor_refazer_e_aprovar_de_novo_nao_duplica(self):
        p = self.professor()
        t, a = self.turma_com_aluno(p)
        mid = self.enviar_aula(p, t["id"]).json()["id"]
        versoes = sorted(p.get(f"/api/materiais/{mid}").json()["versoes"])
        for _ in range(2):
            self.assertEqual(p.post(f"/api/materiais/{mid}/refazer").status_code, 200)
        self.assertEqual(sorted(p.get(f"/api/materiais/{mid}").json()["versoes"]), versoes)
        for _ in range(2):
            p.post(f"/api/materiais/{mid}/aprovar")
        self.assertEqual(len(p.get("/api/materiais").json()), 1)
        self.assertEqual(len(self.aluno(t, a).get("/api/biblioteca").json()), 1)

    def test_refazer_depois_de_publicado_nao_tira_do_aluno_sem_aviso(self):
        p, t, a, mid = self.publicado()
        p.post(f"/api/materiais/{mid}/refazer")
        estado = p.get(f"/api/materiais/{mid}").json()["estado"]
        bib = self.aluno(t, a).get("/api/biblioteca").json()
        # ou continua publicado, ou volta a rascunho e some da biblioteca: nunca meio-termo
        if estado == "publicado":
            self.assertEqual(len(bib), 1)
        else:
            self.assertEqual(bib, [])

    def test_ajuste_do_guia_nao_apaga_o_que_ja_estava(self):
        p = self.professor()
        t, a = self.turma_com_aluno(p)
        mid = self.enviar_aula(p, t["id"]).json()["id"]
        p.post(f"/api/materiais/{mid}/ajustes", json={"guia_familia": "Conversem sobre a chuva."})
        p.post(f"/api/materiais/{mid}/ajustes", json={"glossario": True})   # outro ajuste não pode zerar o guia
        p.post(f"/api/materiais/{mid}/aprovar")
        self.assertIn("chuva", self.familia(a).get("/api/biblioteca").json()[0]["guia_familia"])
        # depois de publicado, mudar é recusado com motivo (não some calado)
        r = p.post(f"/api/materiais/{mid}/ajustes", json={"selo": True})
        self.assertEqual(r.status_code, 409)
        self.assertIn("publicado", r.text)

    # ---------- isolamento entre pessoas ----------
    def test_outro_professor_nao_ve_nem_apaga(self):
        p, t, a, mid = self.publicado()
        outro = self.professor("outra@escola.br")
        self.assertEqual(outro.get("/api/materiais").json(), [])
        self.assertIn(outro.get(f"/api/materiais/{mid}").status_code, (403, 404))
        self.assertIn(outro.delete(f"/api/materiais/{mid}").status_code, (403, 404))
        self.assertEqual(len(p.get("/api/materiais").json()), 1)

    def test_aluno_de_outra_turma_nao_ve(self):
        p, t, a, mid = self.publicado()
        t2 = p.post("/api/turmas", json={"nome": "6º ano B"}).json()
        a2 = p.post(f"/api/turmas/{t2['id']}/alunos", json={"apelido": "Outro", "necessidades": [], "preferencias": []}).json()
        c = self.aluno(t2, a2)
        self.assertEqual(c.get("/api/biblioteca").json(), [])
        self.assertIn(c.get(f"/api/biblioteca/{mid}/universal.html").status_code, (403, 404))

    def test_aluno_nao_le_revisao_nem_guia(self):
        p, t, a, mid = self.publicado()
        c = self.aluno(t, a)
        self.assertNotIn("guia_familia", c.get("/api/biblioteca").json()[0])
        self.assertIn(c.get(f"/api/biblioteca/{mid}/revisao.json").status_code, (403, 404))
        self.assertIn(c.get(f"/api/materiais/{mid}").status_code, (401, 403))
        self.assertIn(c.post("/api/turmas", json={"nome": "x"}).status_code, (401, 403))

    # ---------- família ----------
    def test_familia_tira_so_do_proprio_aluno(self):
        p, t, a, mid = self.publicado()
        a2 = p.post(f"/api/turmas/{t['id']}/alunos", json={"apelido": "Irmã", "necessidades": [], "preferencias": []}).json()
        f = self.familia(a)
        f.post(f"/api/biblioteca/{mid}/ocultar", json={"ocultar": True})
        self.assertEqual(len(self.aluno(t, a2).get("/api/biblioteca").json()), 1)
        self.assertIn(f.post("/api/biblioteca/x/avaliacao", json={"estrelas": 3}).status_code, (403, 404))

    # ---------- aluno avalia: uma avaliação por aluno ----------
    def test_avaliar_duas_vezes_substitui(self):
        p, t, a, mid = self.publicado()
        c = self.aluno(t, a)
        c.post(f"/api/biblioteca/{mid}/avaliacao", json={"estrelas": 2, "sugestao": "letra pequena"})
        c.post(f"/api/biblioteca/{mid}/avaliacao", json={"estrelas": 5})
        fb = p.get("/api/feedbacks").json()[0]
        self.assertEqual(fb["total"], 1)
        self.assertEqual(fb["media"], 5)

    # ---------- apagar não deixa rastro ----------
    def test_apagar_material_limpa_biblioteca_feedbacks_e_pasta(self):
        p, t, a, mid = self.publicado()
        self.aluno(t, a).post(f"/api/biblioteca/{mid}/avaliacao", json={"estrelas": 4})
        self.assertTrue((api.SAIDA / mid).exists())
        self.assertEqual(p.delete(f"/api/materiais/{mid}").status_code, 200)
        self.assertFalse((api.SAIDA / mid).exists())
        self.assertEqual(self.aluno(t, a).get("/api/biblioteca").json(), [])
        self.assertEqual(p.get("/api/feedbacks").json(), [])

    def test_remover_aluno_fecha_a_familia(self):
        p, t, a, mid = self.publicado()
        self.assertEqual(p.delete(f"/api/alunos/{a['id']}").status_code, 200)
        r = self.cliente().post("/api/entrar", json={"perfil": "familia", "codigo": a["codigo_familia"]})
        self.assertNotEqual(r.status_code, 200)

    # ---------- escola: só lê ----------
    def test_escola_le_e_nao_escreve(self):
        p, t, a, mid = self.publicado()
        with mock.patch.object(api, "_do_proprio_computador", return_value=False):
            e = self.cliente()
            r = e.post("/api/contas/escola", json={"nome": "Escola Teste", "email": "coord@escola.br", "senha": "senha-da-escola",
                                                    "codigo": "CODIGO-PROF-2026", "plano": "escola", "periodo": "anual",
                                                    "pagamento": "pix"})
            self.assertEqual(r.status_code, 201, r.text)
            self.assertIn(e.post("/api/turmas", json={"nome": "x"}).status_code, (401, 403))
            self.assertIn(e.delete(f"/api/materiais/{mid}").status_code, (401, 403, 404))
            self.assertIn(e.get("/api/admin/estado").status_code, (401, 403))
            self.assertEqual(e.get("/api/escola").status_code, 200)

    # ---------- administração ----------
    def test_admin_conta_o_que_existe(self):
        p, t, a, mid = self.publicado()
        with mock.patch.dict(os.environ, {"PRISMA_ADMIN_SENHA": "segredo-do-time-com-folga"}):
            adm = TestClient(api.app, headers={"X-Prisma": "1", "X-Prisma-Admin": "segredo-do-time-com-folga"})
            r = adm.get("/api/admin/estado")
            self.assertEqual(r.status_code, 200, r.text)
            texto = str(r.json()["dados"])
            self.assertNotIn("senha-forte-1", texto)         # nada de senha no resumo
            profs = adm.get("/api/admin/professores").json()
            self.assertEqual(len(profs if isinstance(profs, list) else profs.get("professores", [])), 1)


if __name__ == "__main__":
    unittest.main()
