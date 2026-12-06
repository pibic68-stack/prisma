"""Roda materiais pela PRISMA (IA de mentira), procura erros já reclamados e tira prints.

Uso (pasta da PRISMA):  python coordenacao/testes/vitrine.py [arquivos extras...]
Saída: coordenacao/testes/resultado.json e coordenacao/painel/prints/*.png
Arquivos extras (do time, fora do Git) entram nas contas, mas não ganham print.
"""
import json, re, sys, tempfile, time
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "backend")); sys.path.insert(0, str(RAIZ / "backend" / "testes"))
from adaptador import cache, contas, pipeline          # noqa: E402
from test_materiais_teste import IAdeMentira           # noqa: E402

COM_PRINT = ["materiais-teste/2-imagem-cores.pdf", "materiais-teste/listas/geografia/geografia_1em_lista.pdf",
             "materiais-teste/listas/quimica/quimica_1em_lista.pdf", "materiais-teste/listas/historia/historia_8ano_lista.pdf"]
# Provas públicas do ITA (materiais-teste/do-time/, fora do Git): ganham print porque são públicas e foram as que
# mais acharam erros. Outros arquivos de do-time/ (listas de professores) entram nas contas, sem print.
PROVAS_PUBLICAS = "ita-"
# Erros que o time já reclamou (conversas de 31/10 a 06/11): se aparecerem, é regressão.
VAZAMENTOS = {
    "marcador [M1] na versão": r"\[M\d+\]", "espaço reservado [INSERIR IMAGEM]": r"INSERIR IMAGEM",
    "marcação ⟦ ⟧ sem desenhar": r"[⟦⟧]", "LaTeX cru (\\frac, \\sqrt)": r"\\(frac|sqrt|alpha|mathbb)",
    "acento solto do LaTeX (¸ ˜ ´)": r"[a-z][¸˜´`]", "ligadura trocada (fci, ffi)": r"\bfci|\bffi\b|ﬁ|ﬂ",
    "\"o PRISMA\" (é a PRISMA)": r"\b[Oo] PRISMA\b|\bdo PRISMA\b|\bno PRISMA\b", "pontilhado solto (....)": r"\.{5,}|…{3,}",
    "número de página \"1 / 2\"": r">\s*\d+\s*/\s*\d+\s*<",
}

def texto(html):
    return re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S))

def main(extras):
    arquivos = [RAIZ / a for a in COM_PRINT] + sorted((RAIZ / "materiais-teste").rglob("*_lista.pdf"))
    do_time = sorted((RAIZ / "materiais-teste" / "do-time").glob("*.pdf"))
    arquivos = list(dict.fromkeys(arquivos)) + do_time + [Path(e) for e in extras]
    perfil = {"necessidades": sorted(contas.NECESSIDADES), "preferencias": sorted(contas.PREFERENCIAS)}
    res, prints = [], []
    with tempfile.TemporaryDirectory() as d, mock.patch.object(cache, "PASTA", Path(d) / "cache"):
        for arq in arquivos:
            t0 = time.time(); do_time = str(arq).startswith(str(RAIZ))
            item = {"arquivo": arq.name if do_time else f"extra-{len(res) + 1} (fora do Git)", "do_time": do_time}
            try:
                pipeline.adaptar(arq, perfil, Path(d) / "s", IAdeMentira(), nome_pasta=arq.stem)
            except Exception as e:  # noqa: BLE001
                item["erro"] = f"{type(e).__name__}: {e}"; res.append(item); continue
            pasta = Path(d) / "s" / arq.stem
            item["segundos"] = round(time.time() - t0, 1)
            item["versoes"] = sorted(p.stem for p in pasta.glob("*.html"))
            achados = {}
            for p in pasta.glob("*.html"):
                tx = texto(p.read_text(encoding="utf-8"))
                for nome, rx in VAZAMENTOS.items():
                    m = re.search(rx, tx)
                    if m: achados.setdefault(nome, []).append(f"{p.stem}: …{tx[max(0,m.start()-40):m.end()+20].strip()}…")
            # 06/12: partes do "um pedaço por vez", questões em cartão e figuras repetidas
            u = pasta / "universal.html"
            if u.exists():
                h = u.read_text(encoding="utf-8")
                imgs = re.findall(r'<img[^>]+src="([^"]+)"', h)
                item["questoes"] = h.count('class="questao"')
                item["partes"] = h.count('<section class="pagina"')
                item["figuras"] = len(imgs)
                if len(imgs) != len(set(imgs)):
                    achados.setdefault("figura repetida na versão", []).append(f"{len(imgs) - len(set(imgs))} repetida(s)")
            item["achados"] = achados
            u = pasta / "universal.html"
            item["escaneado_pela_ia"] = u.exists() and "Texto lido da página escaneada" in u.read_text(encoding="utf-8")
            item["titulo_e_nome_do_arquivo"] = u.exists() and f">{arq.stem}<" in u.read_text(encoding="utf-8")
            rev = pasta / "revisao.json"
            if rev.exists():
                r = json.loads(rev.read_text(encoding="utf-8"))
                item["avisos"] = len(r.get("avisos", [])) if isinstance(r, dict) else None
            res.append(item)
            publico = arq.name.startswith(PROVAS_PUBLICAS) and "do-time" in str(arq)
            if publico:
                item["arquivo"] = arq.name
            if publico or (str(arq.relative_to(RAIZ)) in COM_PRINT if item["do_time"] and "do-time" not in str(arq) else False):
                prints.append((arq.stem, pasta))
        _prints(prints)
    (RAIZ / "coordenacao/testes/resultado.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    ruins = [r for r in res if r.get("erro") or r.get("achados")]
    print(f"{len(res)} materiais; {len(ruins)} com problema")
    for r in ruins: print(" -", r["arquivo"], r.get("erro") or list(r["achados"]))

def _prints(prints):
    """Página inteira, com as fontes de verdade (as versões pedem /assets/...; aqui vêm de web/assets)."""
    from playwright.sync_api import sync_playwright
    destino = RAIZ / "coordenacao/painel/prints"; destino.mkdir(parents=True, exist_ok=True)
    for velho in destino.glob("*.png"):
        velho.unlink()
    assets = RAIZ / "web"

    def servir(route):
        caminho = assets / route.request.url.split("file://", 1)[1].lstrip("/")
        route.fulfill(path=str(caminho)) if caminho.exists() else route.continue_()

    with sync_playwright() as pw:
        chrome = "/usr/bin/google-chrome"
        nav = pw.chromium.launch(executable_path=chrome) if Path(chrome).exists() else pw.chromium.launch()
        for nome, pasta in prints:
            for versao, largura in (("universal", 900), ("ampliada", 390)):
                arq = pasta / f"{versao}.html"
                if not arq.exists(): continue
                pg = nav.new_page(viewport={"width": largura, "height": 900})
                pg.route("file:///assets/**", servir)
                pg.goto(arq.as_uri()); pg.wait_for_timeout(700)
                pg.screenshot(path=str(destino / f"versao-{nome}-{versao}.jpg"), type="jpeg", quality=60, full_page=True)
                pg.close()
        nav.close()


if __name__ == "__main__":
    main(sys.argv[1:])
