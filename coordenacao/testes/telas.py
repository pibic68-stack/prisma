"""Prints do SITE de verdade (servidor local, modo demonstração, sem IA), para o painel do time.

Uso: python coordenacao/testes/telas.py   (liga um servidor numa pasta temporária, porta 8765)
Saída: coordenacao/painel/prints/site-*.jpg
"""
import json, os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DESTINO = RAIZ / "coordenacao" / "painel" / "prints"
URL = "http://127.0.0.1:8765"


def esperar():
    for _ in range(40):
        try:
            urllib.request.urlopen(URL + "/api/saude", timeout=1); return
        except Exception:
            time.sleep(0.5)
    raise SystemExit("o servidor não subiu")


def main():
    pasta = tempfile.mkdtemp()
    env = {**os.environ, "PRISMA_DADOS": pasta, "PRISMA_DEMO_PUBLICA": "1", "PORT": "8765"}
    srv = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "adaptador.api"], cwd=RAIZ / "backend", env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        esperar()
        tirar()
    finally:
        srv.terminate()


def tirar():
    from playwright.sync_api import sync_playwright
    DESTINO.mkdir(parents=True, exist_ok=True)
    chrome = "/usr/bin/google-chrome"
    with sync_playwright() as pw:
        nav = pw.chromium.launch(executable_path=chrome) if Path(chrome).exists() else pw.chromium.launch()

        def foto(pg, nome, cheia=False):
            pg.wait_for_timeout(600)
            pg.screenshot(path=str(DESTINO / f"site-{nome}.jpg"), type="jpeg", quality=70, full_page=cheia)

        # 1) página inicial: normal, "Cores com sinais" e simulador
        for nome, pref in (("inicio", {}), ("inicio-ver-como-protanopia", {"daltonismo": "simular-protanopia"}),
                           ("inicio-cores-com-sinais", {"daltonismo": "sinais"})):
            ctx = nav.new_context(viewport={"width": 1280, "height": 820})
            ctx.add_init_script(f"localStorage.setItem('prisma-acessibilidade', '{json.dumps(pref)}')")
            pg = ctx.new_page(); pg.goto(URL + "/index.html#para-quem" if pref else URL + "/index.html")
            foto(pg, nome); ctx.close()

        # 2) Entrar > Esqueci a senha
        ctx = nav.new_context(viewport={"width": 1100, "height": 900}); pg = ctx.new_page()
        pg.goto(URL + "/entrar.html")
        pg.click('[data-perfil="professor"]'); pg.click("#esqueci")
        pg.locator("#form-recuperar").scroll_into_view_if_needed()
        foto(pg, "esqueci-a-senha"); ctx.close()

        # 3) professora publica, aluna dá 2 estrelas, painel mostra o alerta (P9.4)
        prof = nav.new_context(viewport={"width": 1200, "height": 900}); pp = prof.new_page()
        pp.goto(URL + "/entrar.html")
        pp.evaluate("""() => fetch('/api/demo/entrar', {method:'POST', headers:{'Content-Type':'application/json','X-Prisma':'1'},
                        body: JSON.stringify({perfil:'professor'})})""")
        turmas = pp.evaluate("() => fetch('/api/turmas', {headers:{'X-Prisma':'1'}}).then(r => r.json())")
        tid = turmas[0]["id"]
        texto = (RAIZ / "backend/exemplos/aula-ciclo-da-agua.txt").read_text(encoding="utf-8")
        mid = pp.evaluate("""([t, tid]) => { const f = new FormData(); f.append('arquivo', new Blob([t], {type:'text/plain'}), 'ciclo-da-agua.txt');
                          f.append('turma_id', String(tid));
                          return fetch('/api/adaptar', {method:'POST', body:f, headers:{'X-Prisma':'1'}}).then(r => r.json()).then(j => j.id); }""",
                          [texto, tid])
        for _ in range(60):
            est = pp.evaluate(f"() => fetch('/api/materiais/{mid}', {{headers:{{'X-Prisma':'1'}}}}).then(r => r.json())")
            if est.get("estado") != "processando":
                break
            time.sleep(1)
        pp.evaluate(f"() => fetch('/api/materiais/{mid}/ajustes', {{method:'POST', headers:{{'Content-Type':'application/json','X-Prisma':'1'}}, body: JSON.stringify({{guia_familia: 'Hoje a turma estudou o ciclo da água. Em casa, observem juntos a água fervendo na panela e conversem: para onde vai o vapor?'}})}})")
        time.sleep(2)
        pp.evaluate(f"() => fetch('/api/materiais/{mid}/aprovar', {{method:'POST', headers:{{'X-Prisma':'1'}}}})")
        alu = nav.new_context(viewport={"width": 1100, "height": 900}); pa = alu.new_page(); pa.goto(URL + "/entrar.html")
        pa.evaluate("() => fetch('/api/demo/entrar', {method:'POST', headers:{'Content-Type':'application/json','X-Prisma':'1'}, body: JSON.stringify({perfil:'aluno', aluno:0})})")
        pa.evaluate(f"() => fetch('/api/biblioteca/{mid}/avaliacao', {{method:'POST', headers:{{'Content-Type':'application/json','X-Prisma':'1'}}, body: JSON.stringify({{estrelas:2, sugestao:'Achei difícil a parte da condensação.'}})}})")
        alu.close()
        pp.goto(URL + "/painel/professor.html")
        pp.wait_for_timeout(1500)
        pp.locator("#area-feedbacks").scroll_into_view_if_needed()
        foto(pp, "professor-alerta-estrelas")
        fam = nav.new_context(viewport={"width": 1100, "height": 900}); pf = fam.new_page(); pf.goto(URL + "/entrar.html")
        pf.evaluate("() => fetch('/api/demo/entrar', {method:'POST', headers:{'Content-Type':'application/json','X-Prisma':'1'}, body: JSON.stringify({perfil:'familia'})})")
        pf.goto(URL + "/painel/familia.html"); pf.wait_for_timeout(1500)
        g = pf.locator(".guia-familia")
        if g.count():
            g.first.scroll_into_view_if_needed()
        foto(pf, "familia-guia"); fam.close()
        # avaliador do professor (sem IA: raio-x, nível de leitura e "com a PRISMA")
        pp.goto(URL + "/painel/professor.html"); pp.wait_for_timeout(1500)
        pp.set_input_files("#avaliar-arquivo", str(RAIZ / "materiais-teste/listas/geografia/geografia_1em_lista.pdf"))
        pp.click(".area-criar .ferramenta[open] button.botao")
        try:
            pp.wait_for_selector(".nota-avaliacao", timeout=120000)
        except Exception:
            print("avaliador:", pp.locator(".resultado-avaliacao").inner_text()[:300])
        pp.locator(".area-criar").scroll_into_view_if_needed()
        foto(pp, "professor-avaliador")
        # versão gerada, servida pelo servidor (com as fontes de verdade)
        pp.goto(URL + f"/api/materiais/{mid}/arquivo/universal.html") if False else None
        prof.close()
        nav.close()


if __name__ == "__main__":
    main()
