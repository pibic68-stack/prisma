"""Banco de testes do vídeo (07/12, frente IA do Ricardo).

Roda a IA DE VERDADE nos 5 pedidos (um por área) e mede a distância até o roteiro-modelo escrito pelo time
(`adaptador.criacao.EXEMPLOS_ROTEIRO`). Serve para comparar prompts e modelos com número, não com impressão.

    cd backend
    python ../ferramentas-do-time/banco-video/medir.py            # usa a IA escolhida na Administração
    python ../ferramentas-do-time/banco-video/medir.py --rotulo "prompt v4"

O resultado vai para ferramentas-do-time/banco-video/resultados.md (uma linha por rodada). Mudou o prompt? Rode de
novo e compare. Notas de 0 a 100 (100 = igual ao modelo em forma):
- molde: tem abertura e resumo, de 4 a 6 cenas, tipos válidos;
- desenho: cenas de situação/conceito/passo com desenho próprio (não consertado pela PRISMA);
- libras: narração sem símbolo, sem número com vírgula, sem frase longa;
- conceitos: conceitos do pedido que aparecem na narração;
- icone: cenas com desenho da biblioteca escolhido pela IA (e não achado pela PRISMA).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "backend"))
from adaptador import criacao, desenhos, ia  # noqa: E402

CASOS = json.loads((AQUI / "casos.json").read_text(encoding="utf-8"))


def notas(r: dict, cru: dict, caso: dict) -> dict:
    cenas = r["cenas"]
    tipos = [c["tipo"] for c in cenas]
    molde = 100 * sum([tipos[:1] == ["abertura"], tipos[-1:] == ["resumo"], 4 <= len(cenas) <= 6,
                       all(t in criacao.TIPOS_CENA for t in tipos)]) / 4
    precisa = [c for c in cenas if c["tipo"] in ("situacao", "conceito", "passo")]
    desenho = 100 * (1 - len(r.get("cena_avisos") or []) / max(1, len(precisa)))
    libras = 100 * (1 - min(1, len(r.get("libras_avisos") or []) / max(1, len(cenas))))
    narr = " ".join(c.get("narracao", "") for c in cenas).lower()
    conceitos = 100 * sum(1 for x in caso["conceitos"] if x.lower() in narr) / max(1, len(caso["conceitos"]))
    escolhidos = [c for c in (cru.get("cenas") or []) if isinstance(c, dict) and str(c.get("icone", "")).lower() in desenhos.DESENHOS]
    icone = 100 * len(escolhidos) / max(1, len(cenas))
    return {"molde": round(molde), "desenho": round(desenho), "libras": round(libras), "conceitos": round(conceitos),
            "icone": round(icone)}


def main() -> None:
    rotulo = sys.argv[sys.argv.index("--rotulo") + 1] if "--rotulo" in sys.argv else "sem rótulo"
    provedor = ia.obter_provedor()
    if provedor is None:
        sys.exit("Nenhuma IA escolhida. Abra a Administração, escolha a IA e rode de novo.")
    linhas = []
    for caso in CASOS:
        cru = {}
        guardar = criacao._json

        def espiar(p, s, u, t):                     # guarda a resposta crua (antes do conserto da PRISMA)
            d = guardar(p, s, u, t)
            if not cru:
                cru.update(d)
            return d
        criacao._json = espiar
        try:
            inicio = time.time()
            r = criacao.roteiro(provedor, caso["pedido"])
            n = notas(r, cru, caso)
            n["segundos"] = round(time.time() - inicio)
        except Exception as erro:                     # noqa: BLE001
            n = {"erro": str(erro)[:80]}
        finally:
            criacao._json = guardar
        linhas.append((caso["area"], n))
        print(caso["area"], n)
    media = {k: round(sum(n.get(k, 0) for _, n in linhas) / len(linhas)) for k in ("molde", "desenho", "libras", "conceitos", "icone")}
    arq = AQUI / "resultados.md"
    if not arq.exists():
        arq.write_text("# Resultados do banco de vídeo\n\n| data | rótulo | modelo | molde | desenho | libras | conceitos | ícone |\n|---|---|---|---|---|---|---|---|\n", encoding="utf-8")
    with arq.open("a", encoding="utf-8") as f:
        f.write(f"| {time.strftime('%d/%m %H:%M')} | {rotulo} | {getattr(provedor, 'modelo', '?')} | {media['molde']} | {media['desenho']} | "
                f"{media['libras']} | {media['conceitos']} | {media['icone']} |\n")
    print("média:", media, "→ gravado em", arq)


if __name__ == "__main__":
    main()
