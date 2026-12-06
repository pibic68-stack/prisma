"""Banco de provas da Leitura Fácil com a IA de verdade (G8, 06/12).

Uso (no computador do time, com a IA escolhida na Administração):
    cd backend && python -m adaptador.banco_de_provas
Passa cada trecho de testes/banco_de_provas.json pela IA, confere com as regras sem IA e grava
dados/banco-de-provas-<data>.json. Rodar a cada mudança no pedido da IA e comparar com a rodada anterior.
"""
import json
import time
from pathlib import Path

from . import ia
from .leitor_pdf import proteger

AQUI = Path(__file__).resolve().parents[1]


def rodar(provedor=None) -> dict:
    provedor = provedor or ia.obter_provedor()
    if not provedor:
        raise SystemExit("Nenhuma IA escolhida. Abra a Administração e escolha a IA.")
    casos = json.loads((AQUI / "testes" / "banco_de_provas.json").read_text(encoding="utf-8"))["casos"]
    linhas, bons = [], 0
    for caso in casos:
        t0 = time.time()
        try:
            textos, _, avisos = ia.leitura_facil(provedor, [caso["original"]], caso["nivel"], 15)
            novo = textos[0]
            motivo = ia.problema_lf(proteger(caso["original"])[0], proteger(novo)[0], 15, caso["nivel"])
            plano_b = bool(avisos)
        except ia.ErroIA as erro:
            novo, motivo, plano_b = "", f"IA: {erro}", True
        bons += not motivo and not plano_b
        linhas.append({"original": caso["original"], "novo": novo, "problema": motivo, "plano_b": plano_b,
                       "segundos": round(time.time() - t0, 1)})
    resumo = {"quando": time.strftime("%Y-%m-%d %H:%M"), "ia": getattr(provedor, "assinatura", "?"),
              "bons": bons, "total": len(casos), "casos": linhas}
    destino = AQUI / "dados" / f"banco-de-provas-{time.strftime('%Y%m%d-%H%M')}.json"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{bons} de {len(casos)} trechos bons. Detalhes em {destino}")
    return resumo


if __name__ == "__main__":
    rodar()
