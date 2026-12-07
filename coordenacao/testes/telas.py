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
        # 07/12: o painel do professor tem abas; o endereço com #feedbacks abre a aba certa
        pp.goto(URL + "/painel/professor.html#feedbacks")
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
        pp.goto(URL + "/painel/professor.html#criar"); pp.wait_for_timeout(1500)
        pp.set_input_files("#avaliar-arquivo", str(RAIZ / "materiais-teste/listas/geografia/geografia_1em_lista.pdf"))
        pp.locator("#avaliar-material button.botao").first.click()
        try:
            pp.wait_for_selector(".nota-avaliacao", timeout=120000)
        except Exception:
            print("avaliador:", pp.locator(".resultado-avaliacao").inner_text()[:300])
        pp.locator(".area-criar").scroll_into_view_if_needed()
        foto(pp, "professor-avaliador")
        # avaliador com o mapa da página (V1) e o simulador de daltonismo (V2)
        pp.emulate_media(reduced_motion="reduce")        # sem rolagem suave: o Playwright clica onde o elemento está
        pp.set_input_files("#avaliar-arquivo", str(RAIZ / "materiais-teste/por-funcao/4-material-com-barreiras.pdf"))
        pp.locator("#avaliar-material button.botao").first.click()
        pp.wait_for_selector(".nota-avaliacao >> text=40 de 100", timeout=120000)   # o resultado novo, não o anterior
        # o topo fixo cobre o alto da tela e a rolagem é suave: centraliza, espera parar e clica
        centro = lambda loc: (loc.evaluate("e => e.scrollIntoView({block: 'center', behavior: 'instant'})"), pp.wait_for_timeout(300), loc.click())
        centro(pp.locator(".mapa-paginas summary"))
        centro(pp.locator(".marca-mapa").nth(1))
        pp.locator(".mapa-paginas").scroll_into_view_if_needed()
        foto(pp, "professor-avaliador-mapa")
        pp.select_option("#sim-daltonismo", "deuteranopia"); pp.locator(".folha-mapa").first.scroll_into_view_if_needed()
        foto(pp, "professor-avaliador-daltonismo")
        # lista com gabarito (06/12): a caixa "Respostas, gabarito e estudo" no cartão do material
        lista = (RAIZ / "materiais-teste/por-funcao/1-lista-com-gabarito.pdf").read_bytes()
        import base64
        mid2 = pp.evaluate("""([b64, tid]) => { const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0)); const f = new FormData();
                          f.append('arquivo', new Blob([bin], {type:'application/pdf'}), 'lista-fracoes.pdf'); f.append('turma_id', String(tid));
                          return fetch('/api/adaptar', {method:'POST', body:f, headers:{'X-Prisma':'1'}}).then(r => r.json()).then(j => j.id); }""",
                           [base64.b64encode(lista).decode(), tid])
        for _ in range(60):
            if pp.evaluate(f"() => fetch('/api/materiais/{mid2}', {{headers:{{'X-Prisma':'1'}}}}).then(r => r.json())").get("estado") != "processando":
                break
            time.sleep(1)
        pp.goto(URL + "/painel/professor.html#materiais"); pp.wait_for_timeout(1500)
        cx = pp.locator(f'[data-id="{mid2}"] .caixa-atividade')
        if cx.count():
            cx.scroll_into_view_if_needed(); foto(pp, "professor-gabarito")
        pp.evaluate(f"() => fetch('/api/materiais/{mid2}/ajustes', {{method:'POST', headers:{{'Content-Type':'application/json','X-Prisma':'1'}}, body: JSON.stringify({{separar_gabarito:true, gabarito_alunos:{{conferir:true, pdf:false}}, selo:true}})}})")
        time.sleep(2)
        pp.evaluate(f"() => fetch('/api/materiais/{mid2}/aprovar', {{method:'POST', headers:{{'X-Prisma':'1'}}}})")
        alu = nav.new_context(viewport={"width": 900, "height": 1000}); pa = alu.new_page(); pa.goto(URL + "/entrar.html")
        pa.evaluate("() => fetch('/api/demo/entrar', {method:'POST', headers:{'Content-Type':'application/json','X-Prisma':'1'}, body: JSON.stringify({perfil:'aluno', aluno:0})})")
        pa.goto(URL + f"/api/biblioteca/{mid2}/universal.html"); pa.wait_for_timeout(800)
        q = pa.locator("article.questao").first
        q.locator("input[value=a]").evaluate("e => e.scrollIntoView({block: 'center', behavior: 'instant'})")
        q.locator("input[value=a]").check(); q.locator(".responder button").click()
        q.scroll_into_view_if_needed(); foto(pa, "aluno-conferir")
        alu.close()
        # painel da escola: acessibilidade dos materiais (V8)
        esc = nav.new_context(viewport={"width": 1100, "height": 1000}); pe = esc.new_page(); pe.goto(URL + "/entrar.html")
        pe.evaluate("() => fetch('/api/demo/entrar', {method:'POST', headers:{'Content-Type':'application/json','X-Prisma':'1'}, body: JSON.stringify({perfil:'escola'})})")
        pe.goto(URL + "/painel/escola.html"); pe.wait_for_timeout(1500)
        h = pe.locator("h2", has_text="Acessibilidade")
        if h.count():
            h.scroll_into_view_if_needed()
        foto(pe, "escola-acessibilidade"); esc.close()
        prof.close()
        nav.close()


if __name__ == "__main__":
    main()
