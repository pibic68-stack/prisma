"""Compara modelos de IA com os mesmos materiais e os critérios do Manual. Gera um relatório HTML.

Uso (de dentro de backend/):
    python -m adaptador.comparar_ias                          # todas as IAs com chave no backend/.env
    python -m adaptador.comparar_ias --ias groq,gemini        # só estas
    python -m adaptador.comparar_ias --materiais ../materiais-teste/listas/teoria --max 3
No Windows: dois cliques em ferramentas-do-time/comparar-ias.bat (na raiz do repositório).

O que é medido em cada IA (mesmo material, mesmo perfil de turma, sem respostas guardadas de outras IAs):
- tempo total, pedidos à IA, novas tentativas e falhas (erro 429/503...);
- Leitura Fácil: trechos que precisaram do plano B (a IA não conseguiu), frases acima do limite do Manual (P3.1),
  conceitos-chave que sumiram (P3.7), tamanho médio das frases, quanto o texto ficou parecido com o original
  (parecido demais = a IA não reescreveu), tamanho do glossário;
- imagens: quantas foram descritas e quantas ficaram sem descrição.
Cada IA gera as versões numa pasta própria: dá para abrir e comparar lado a lado.
As respostas ficam guardadas por IA (a próxima rodada sai rápida). Use --sem-guardadas para pedir tudo de novo.
"""
from __future__ import annotations

import argparse
import difflib
import html
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

from . import ia, pipeline, progresso, regras
from .conceitos import contem

RAIZ = Path(__file__).resolve().parents[1]
PADRAO_MATERIAIS = [RAIZ.parent / "materiais-teste" / "1-texto-leitura-facil.pdf",
                    RAIZ.parent / "materiais-teste" / "listas" / "teoria"]
PERFIL = {"necessidades": ["leitura_facil", "daltonismo"], "preferencias": []}
EXTENSOES = {".pdf", ".pptx", ".txt", ".md", ".mp3", ".wav", ".m4a", ".mp4"}


def _materiais(caminhos: list[Path], maximo: int) -> list[Path]:
    saida = []
    for c in caminhos:
        if c.is_dir():
            saida += sorted(p for p in c.iterdir() if p.suffix.lower() in EXTENSOES and "gabarito" not in p.name)
        elif c.exists():
            saida.append(c)
    return saida[:maximo] if maximo else saida


def _ias_com_chave() -> list[str]:
    """Hoje só o Gemini: compara o modelo principal com os dois primeiros modelos reserva."""
    if not ia._config("GEMINI_API_KEY"):
        return []
    principal = ia._config("PRISMA_GEMINI_MODELO") or ia._config("PRISMA_IA_MODELO") or ia.MODELO_PADRAO
    reservas = [m.strip() for m in ia._config("PRISMA_IA_RESERVA").split(",") if m.strip()] or ia.MODELOS_RESERVA
    return [f"gemini:{m}" for m in dict.fromkeys([principal] + reservas[:2])]


def _frases(texto: str) -> list[str]:
    return [f for f in re.split(r"(?<=[.!?])\s+", texto.strip()) if f.strip()]


def _textos_html(caminho: Path) -> list[str]:
    if not caminho.exists():
        return []
    corpo = re.sub(r"<script.*?</script>|<style.*?</style>", " ", caminho.read_text(encoding="utf-8"), flags=re.S)
    corpo = corpo.split('<main id="conteudo">', 1)[-1]
    return [html.unescape(re.sub(r"<[^>]+>", " ", t)).strip()
            for t in re.findall(r"<(?:p|li)[^>]*>(.*?)</(?:p|li)>", corpo, flags=re.S)]


def medir(revisao: dict, pasta: Path, limite: int) -> dict:
    original = " ".join(_textos_html(pasta / "universal.html"))
    direto = " ".join(_textos_html(pasta / "lf2.html"))
    m = {"lf2": revisao["versoes"].get("lf2", {}).get("status", "não pedida")}
    if direto:
        frases = _frases(direto)
        palavras = [len(re.findall(r"\w+", f)) for f in frases]
        m["frases_longas"] = sum(1 for n in palavras if n > limite)
        m["palavras_por_frase"] = round(sum(palavras) / len(palavras), 1) if palavras else 0
        m["parecido_com_original"] = round(difflib.SequenceMatcher(None, original.lower(), direto.lower()).ratio(), 2)
    plano_b = 0
    for p in revisao["pendencias_para_o_professor"]:
        achou = re.search(r"(\d+) trechos? (?:ficou|ficaram) com o texto original", p)      # plano B (texto de 06/11)
        if achou:
            plano_b += int(achou.group(1))
    m["plano_b"] = plano_b
    conf = (revisao.get("conceitos") or {}).get("conferencia") or []
    m["conceitos"] = len(conf)
    m["conceitos_sumidos"] = [c["termo"] for c in conf if not all(c["versoes"].values())]
    m["glossario"] = len(re.findall(r"<li>[^<:]+:", (pasta / "lf2.html").read_text(encoding="utf-8"))) if (pasta / "lf2.html").exists() else 0
    imagens = revisao.get("imagens") or []
    m["imagens"] = len(imagens)
    m["imagens_sem_descricao"] = sum(1 for i in imagens if not i["alt"])
    m["original_tem_conceitos"] = [c for c in (revisao.get("conceitos") or {}).get("lista", []) if contem(original, c)]
    return m


def rodar(servicos: list[str], materiais: list[Path], saida: Path, novas: bool) -> list[dict]:
    manual = regras.carregar_manual()
    limite = int(regras.limites(manual, "P3.1")[1])
    resultados = []
    for item in servicos:
        # "gemini" ou "gemini:modelo" (compara modelos do mesmo serviço)
        servico, _, modelo = item.partition(":")
        os.environ["PRISMA_IA"] = servico
        for k in ("PRISMA_IA_IMAGEM", "PRISMA_IA_AUDIO", "PRISMA_IA_SEGUNDA"):
            os.environ.pop(k, None)
        if modelo:
            os.environ[f"PRISMA_{servico.upper()}_MODELO"] = modelo
        os.environ["PRISMA_IA_RESERVA"] = "nenhum"           # cada modelo sozinho, sem pular para um reserva
        try:
            provedor = ia.obter_provedor()
            provedor.reservas = {}                       # comparar é ver cada IA sozinha
            servico = item.replace(":", "_")
        except RuntimeError as erro:
            print(f"  {servico}: {erro}")
            continue
        if novas:
            provedor.assinatura = f"{provedor.assinatura}-{time.time()}"
            for p in provedor.partes.values():
                if p is not None:
                    p.assinatura = f"{p.assinatura}-{time.time()}"
        for material in materiais:
            print(f"  {servico} · {material.name} …", flush=True)
            acompanhamento = progresso.comecar(f"comparar-{servico}-{material.stem}")
            inicio = time.time()
            erro = None
            try:
                revisao = pipeline.adaptar(material, PERFIL, saida / servico, provedor,
                                           nome_pasta=re.sub(r"[^\w-]+", "-", material.stem))
            except Exception as e:                       # um material ruim não para a comparação
                revisao, erro = None, str(e)
            progresso.terminar(erro)
            numeros = acompanhamento.para_dict()["ia"] if acompanhamento else {}
            linha = {"ia": servico, "modelo": getattr(provedor.para("texto"), "modelo", ""), "material": material.name,
                     "segundos": round(time.time() - inicio, 1), "pedidos": numeros.get("pedidos", 0),
                     "tentativas_extras": numeros.get("tentativas_extras", 0), "falhas": numeros.get("falhas", 0),
                     "erro": erro}
            if revisao:
                linha.update(medir(revisao, Path(revisao["pasta"]), limite))
                linha["pasta"] = os.path.relpath(revisao["pasta"], saida)
            resultados.append(linha)
    return resultados


def relatorio(resultados: list[dict], saida: Path) -> Path:
    por_ia: dict[str, list[dict]] = {}
    for r in resultados:
        por_ia.setdefault(r["ia"], []).append(r)
    resumo = []
    for servico, linhas in por_ia.items():
        ok = [l for l in linhas if not l.get("erro") and l.get("lf2") == "gerada"]
        soma = lambda k: sum(l.get(k) or 0 for l in linhas)
        resumo.append({
            "ia": ia.CATALOGO.get(servico.split("_")[0], {}).get("nome", servico), "modelo": linhas[0]["modelo"],
            "materiais": len(linhas), "leitura_facil_ok": len(ok), "segundos": round(soma("segundos"), 1),
            "falhas": soma("falhas"), "tentativas": soma("tentativas_extras"), "plano_b": soma("plano_b"),
            "frases_longas": soma("frases_longas"), "conceitos_sumidos": sum(len(l.get("conceitos_sumidos") or []) for l in linhas),
            "palavras_por_frase": round(sum(l.get("palavras_por_frase") or 0 for l in ok) / len(ok), 1) if ok else "-",
            "parecido": round(sum(l.get("parecido_com_original") or 0 for l in ok) / len(ok), 2) if ok else "-",
            "imagens_sem_descricao": soma("imagens_sem_descricao"), "treina": ia.CATALOGO.get(servico.split("_")[0], {}).get("treina")})

    def tabela(cab, linhas):
        return ("<table><thead><tr>" + "".join(f"<th>{html.escape(c)}</th>" for c in cab) + "</tr></thead><tbody>"
                + "".join("<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in l) + "</tr>" for l in linhas)
                + "</tbody></table>")

    t_resumo = tabela(
        ["IA", "Modelo", "Materiais", "Leitura Fácil saiu", "Tempo total (s)", "Falhas", "Novas tentativas",
         "Trechos no plano B", "Frases longas", "Conceitos que sumiram", "Palavras por frase", "Parecido com o original",
         "Imagens sem descrição", "Pode treinar com o conteúdo"],
        [[r["ia"], r["modelo"], r["materiais"], r["leitura_facil_ok"], str(r["segundos"]).replace(".", ","), r["falhas"],
          r["tentativas"], r["plano_b"], r["frases_longas"], r["conceitos_sumidos"], str(r["palavras_por_frase"]).replace(".", ","),
          str(r["parecido"]).replace(".", ","), r["imagens_sem_descricao"], "sim" if r["treina"] else "não"] for r in resumo])
    t_detalhe = tabela(
        ["IA", "Material", "Tempo (s)", "Pedidos", "Falhas", "Plano B", "Frases longas", "Conceitos sumidos", "Erro", "Pasta"],
        [[r["ia"], r["material"], str(r["segundos"]).replace(".", ","), r["pedidos"], r["falhas"], r.get("plano_b", "-"),
          r.get("frases_longas", "-"), ", ".join(r.get("conceitos_sumidos") or []) or "nenhum", r.get("erro") or "",
          r.get("pasta", "")] for r in resultados])
    pagina = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Comparação de IAs · PRISMA</title><style>
body {{ margin:0; background:#FBF7EE; color:#1E2235; font-family:'Atkinson Hyperlegible Next',Verdana,sans-serif; font-size:14pt; line-height:1.5; }}
main {{ max-width:1200px; margin:0 auto; padding:1.5rem 1rem 4rem; }}
h1, h2 {{ color:#1F6FB2; }} table {{ border-collapse:collapse; width:100%; margin:1rem 0 2rem; background:#fff; }}
th, td {{ border:2px solid #1E2235; padding:.4rem .6rem; text-align:left; vertical-align:top; }} th {{ background:#F3EDDF; }}
.nota {{ border:3px solid #1E2235; background:#F3EDDF; padding:.6rem 1rem; }}
</style></head><body><main>
<h1>Comparação de IAs</h1>
<p>{datetime.now().strftime("%d/%m/%Y %H:%M")} · perfil da turma: texto mais direto e cor com símbolo.</p>
<div class="nota"><p><strong>Como ler:</strong> menos falhas, menos trechos no plano B, menos frases longas e nenhum conceito
sumido é melhor. "Parecido com o original" perto de 1 quer dizer que a IA quase não reescreveu; muito baixo pode
quer dizer que cortou demais. Os números só ajudam: abra as versões nas pastas e leia algumas antes de decidir.</p></div>
<h2>Resumo por IA</h2>{t_resumo}<h2>Cada material</h2>{t_detalhe}
</main></body></html>"""
    arquivo = saida / "relatorio.html"
    arquivo.write_text(pagina, encoding="utf-8")
    (saida / "resultados.json").write_text(json.dumps({"resumo": resumo, "materiais": resultados}, ensure_ascii=False, indent=2),
                                           encoding="utf-8")
    return arquivo


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ias", help="lista separada por vírgula (padrão: todas com chave no .env)")
    ap.add_argument("--materiais", action="append", help="arquivo ou pasta (pode repetir)")
    ap.add_argument("--max", type=int, default=6, help="no máximo quantos materiais (0 = todos)")
    ap.add_argument("--sem-guardadas", action="store_true", help="pede tudo de novo à IA")
    a = ap.parse_args()
    servicos = [s.strip() for s in a.ias.split(",")] if a.ias else _ias_com_chave()
    if not servicos:
        print("Nenhuma IA com chave. Abra a página Administração da PRISMA e cole a chave de pelo menos uma.")
        return 1
    materiais = _materiais([Path(m) for m in a.materiais] if a.materiais else PADRAO_MATERIAIS, a.max)
    saida = RAIZ / "comparacoes" / datetime.now().strftime("%Y-%m-%d_%Hh%M")
    saida.mkdir(parents=True, exist_ok=True)
    print(f"Comparando {', '.join(servicos)} em {len(materiais)} material(is). Isso pode levar alguns minutos.")
    resultados = rodar(servicos, materiais, saida, a.sem_guardadas)
    arquivo = relatorio(resultados, saida)
    print(f"\nPronto. Relatório: {arquivo}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
