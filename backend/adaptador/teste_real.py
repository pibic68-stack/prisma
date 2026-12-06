"""Teste com a IA de verdade e com a internet de verdade (05/11), para rodar no computador do time.

    ferramentas-do-time/testar-com-ia-de-verdade.bat     (ou: cd backend && python -m adaptador.teste_real)

Por que existe: o Claude testa tudo com uma "IA de mentira" e sem internet (o ambiente dele bloqueia o Google).
Este roteiro faz no computador de vocês o que ele não consegue: passa materiais pela IA escolhida na Administração,
faz o raio-x de sites públicos e escreve um relatório. Mande o relatório (o .zip) para o Claude analisar.

O que entra:
  1. os materiais de `materiais-teste/` (os 4 do ciclo da água e `novos/`);
  2. tudo o que vocês puserem em `materiais-teste/do-time/` (ex.: o seminário). Essa pasta fica FORA do Git;
  3. raio-x de alguns sites públicos (lista em SITES) e das páginas do Cursinho Exemplo.
O relatório NÃO leva a chave nem os arquivos originais: só números, avisos e as versões geradas.
"""
from __future__ import annotations

import json
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
MATERIAIS = RAIZ / "materiais-teste"
SITES = ["https://www.gov.br/mec/pt-br", "https://www.wikipedia.org", "https://www.ime.eb.mil.br"]
PERFIL = {"necessidades": ["baixa_visao", "daltonismo", "leitura_facil", "audio", "braille", "desafio"],
          "preferencias": ["audio"]}


def _lista() -> list[Path]:
    arqs = [p for p in sorted(MATERIAIS.glob("*")) if p.suffix.lower() in (".pdf", ".pptx", ".txt", ".wav", ".mp4")]
    arqs += sorted(p for p in (MATERIAIS / "novos").glob("*") if p.suffix.lower() in (".pdf", ".pptx"))
    arqs += sorted(p for p in (MATERIAIS / "do-time").glob("*") if p.is_file() and not p.name.startswith("."))
    return arqs


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    from . import ia, pipeline, progresso, raiox
    try:
        provedor = ia.obter_provedor()
    except RuntimeError as erro:
        print("A IA não está pronta:", erro)
        return 1
    if provedor is None:
        print("Nenhuma IA escolhida. Abra a página Administração da PRISMA, cole a chave do Gemini e salve.")
        return 1
    quando = datetime.now().strftime("%Y-%m-%d_%H%M")
    saida = RAIZ / "backend" / "dados" / "teste-real" / quando
    saida.mkdir(parents=True, exist_ok=True)
    resultados = {"quando": quando, "ia": ia.descricao_config(), "materiais": [], "sites": []}

    for arq in _lista():
        print(f"\n== {arq.name}")
        progresso.comecar(f"teste-{arq.stem}")
        inicio = time.time()
        item = {"arquivo": arq.name, "pasta": str(arq.parent.name)}
        try:
            r = pipeline.adaptar(arq, PERFIL, saida / "versoes", provedor, nome_pasta=arq.stem)
            acomp = progresso.obter(f"teste-{arq.stem}")
            item.update(ok=True, segundos=round(time.time() - inicio, 1),
                        versoes={k: v["status"] for k, v in r["versoes"].items()},
                        motivos={k: v.get("motivo") for k, v in r["versoes"].items() if v.get("motivo")},
                        pendencias=r["pendencias_para_o_professor"], aplicado=r["transformacoes_aplicadas"],
                        ia=(acomp.para_dict().get("ia") if acomp else {}),
                        diario=(acomp.para_dict().get("diario") if acomp else [])[-30:])
            print(f"   ok em {item['segundos']} s: {item['versoes']}")
        except Exception as erro:                    # noqa: BLE001 (o teste segue para o próximo material)
            from . import diario_erros
            item.update(ok=False, segundos=round(time.time() - inicio, 1), erro=diario_erros.registrar("teste real", erro))
            print("   DEU ERRADO:", item["erro"])
        finally:
            progresso.terminar()
        resultados["materiais"].append(item)

    for url in SITES:
        print(f"\n== raio-x {url}")
        try:
            final, pagina = raiox.buscar(url)
            r = raiox.analisar_html(pagina, final)
            resultados["sites"].append({"url": url, "nota": r["nota"], "falhas": [i["titulo"] for i in r["itens"]
                                                                                   if not i["ok"] and not i["nao_se_aplica"]]})
            print(f"   nota {r['nota']}")
        except Exception as erro:                    # noqa: BLE001
            resultados["sites"].append({"url": url, "erro": str(erro)})
            print("   não deu:", erro)

    (saida / "resultado.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    pacote = saida.parent / f"teste-real-{quando}.zip"
    with zipfile.ZipFile(pacote, "w", zipfile.ZIP_DEFLATED) as z:
        for f in saida.rglob("*"):
            if f.is_file() and f.suffix.lower() in (".json", ".html", ".txt", ".png", ".jpg", ".jpeg", ".webp"):
                z.write(f, f.relative_to(saida.parent).as_posix())
    certos = sum(1 for m in resultados["materiais"] if m.get("ok"))
    print(f"\nPronto: {certos} de {len(resultados['materiais'])} materiais sem erro.")
    print(f"Mande este arquivo para o Claude: {pacote}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
