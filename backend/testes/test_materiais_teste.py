"""Rede de segurança: TODO material de materiais-teste/ passa pelo PRISMA inteiro, com TODAS as necessidades
ligadas e uma IA de mentira, e cada versão precisa sair. Se um dia uma mudança quebrar um PDF de teste,
este teste falha antes de o problema chegar a um professor.

Por que existe (02/11): as listas de física e química quebravam no braille (H₂O, m/s²) e o erro derrubava o
material inteiro. Nenhum teste rodava os materiais reais com todas as versões ligadas.
"""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptador import cache, contas, pipeline  # noqa: E402

MATERIAIS = Path(__file__).resolve().parents[2] / "materiais-teste"
EXTENSOES = {".pdf", ".txt", ".md", ".pptx"}


class IAdeMentira:
    """Responde no formato certo de cada tarefa, na hora, sem internet."""
    nome, modelo, assinatura = "teste", "teste", "teste:materiais"

    def para(self, tarefa):
        return self

    def gerar(self, sistema, usuario, imagem=None):
        if "conceitos-chave que um estudante" in sistema:
            return json.dumps({"conceitos": ["força", "energia", "água"]})
        if "diferencie" in sistema.lower():
            return json.dumps({"desafios": [{"titulo": "Investigue", "proposta": "Faça um teste simples."}]})
        if "escaneadas" in sistema:
            return json.dumps({"blocos": [{"tipo": "paragrafo", "texto": "1. Texto lido da página escaneada."}]})
        if imagem:
            return "Figura com os rótulos da questão."
        pedido = json.loads(usuario)
        manter = pedido.get("manter") or [[] for _ in pedido["textos"]]
        textos = []
        for k, t in enumerate(pedido["textos"]):
            primeira = (re.findall(r"[^.!?]+[.!?]?", t) or [t])[0].strip()
            textos.append({"i": k, "texto": " ".join([primeira] + list(manter[k]))})
        return json.dumps({"textos": textos, "glossario": [{"termo": "força", "significado": "empurrão ou puxão"}]})


class TestTodosOsMateriais(unittest.TestCase):
    def test_cada_material_gera_todas_as_versoes(self):
        arquivos = sorted(a for a in MATERIAIS.rglob("*") if a.suffix.lower() in EXTENSOES)
        self.assertGreater(len(arquivos), 30)
        perfil = {"necessidades": sorted(contas.NECESSIDADES), "preferencias": sorted(contas.PREFERENCIAS)}
        problemas = []
        with tempfile.TemporaryDirectory() as d, mock.patch.object(cache, "PASTA", Path(d) / "cache"):
            for arq in arquivos:
                with self.subTest(arquivo=arq.name):
                    try:
                        r = pipeline.adaptar(arq, perfil, Path(d) / "saida", IAdeMentira(), nome_pasta=arq.stem)
                    except Exception as erro:          # noqa: BLE001
                        problemas.append(f"{arq.name}: {type(erro).__name__}: {erro}")
                        continue
                    ruins = {k: v.get("motivo") for k, v in r["versoes"].items() if v["status"] != "gerada"}
                    if ruins:
                        problemas.append(f"{arq.name}: {ruins}")
                    for nome in ("universal", "combinada", "lf2", "ampliada", "audio", "braille"):
                        if nome not in r["versoes"]:
                            problemas.append(f"{arq.name}: faltou a versão {nome}")
        self.assertEqual(problemas, [], "\n".join(problemas))


if __name__ == "__main__":
    unittest.main()
