"""Gera PAINEL.html (pasta principal) a partir dos arquivos de coordenacao/. Nunca editar o HTML à mão.
Uso: python coordenacao/painel/gerar_painel.py
"""
import base64, html, json, re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
C = RAIZ / "coordenacao"


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', t)
    return t


def md(texto):
    out, lista, tabela, bloco = [], False, [], None
    def fecha():
        nonlocal lista, tabela
        if lista: out.append("</ul>"); lista = False
        if tabela:
            cab, *corpo = [r for r in tabela if not re.match(r"^\|[-| ]+\|$", r)]
            cel = lambda r: [c.strip() for c in r.strip("|").split("|")]
            out.append('<div class="rolar"><table><thead><tr>' + "".join(f"<th>{inline(c)}</th>" for c in cel(cab)) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cel(r)) + "</tr>" for r in corpo) + "</tbody></table></div>")
            tabela = []
    ultima_vazia = True
    for linha in texto.splitlines():
        anterior_vazia, ultima_vazia = ultima_vazia, not linha.strip()
        if linha.startswith("```"):
            if bloco is None: fecha(); bloco = []
            else: out.append("<pre>" + html.escape("\n".join(bloco)) + "</pre>"); bloco = None
            continue
        if bloco is not None: bloco.append(linha); continue
        if linha.startswith("|"): tabela.append(linha); continue
        if tabela: fecha()
        m = re.match(r"^(#{1,4}) (.*)", linha)
        if m: fecha(); n = min(len(m.group(1)) + 1, 4); out.append(f"<h{n}>{inline(m.group(2))}</h{n}>"); continue
        m = re.match(r"^\s*(?:[-*]|\d+\.) (.*)", linha)
        if m:
            if not lista: out.append("<ul>"); lista = True
            out.append(f"<li>{inline(m.group(1))}</li>"); continue
        if not linha.strip(): fecha(); continue
        if lista and linha.startswith("  "): out[-1] = out[-1][:-5] + " " + inline(linha.strip()) + "</li>"; continue
        if out and out[-1].startswith("<p>") and not anterior_vazia:
            out[-1] = out[-1][:-4] + " " + inline(linha.strip()) + "</p>"
        else:
            fecha(); out.append(f"<p>{inline(linha)}</p>")
    fecha()
    return "\n".join(out)


def secao(arquivo):
    p = C / arquivo
    return md(p.read_text(encoding="utf-8")) if p.exists() else "<p>(ainda vazio)</p>"


def _figura(p):
    """Imagem embutida no próprio painel (abre em qualquer lugar). Clique para ver em tela cheia."""
    import io
    from PIL import Image
    im = Image.open(p).convert("RGB")
    if im.width > 720:                                  # painel leve: até 720 px de largura e 3200 de altura
        im = im.resize((720, round(im.height * 720 / im.width)))
    im = im.crop((0, 0, im.width, min(im.height, 3200)))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=55, optimize=True)
    tipo = "jpeg"
    b64 = base64.b64encode(buf.getvalue()).decode()
    return (f'<figure tabindex="0" role="button" aria-label="Ampliar: {p.stem}"><div class="moldura">'
            f'<img loading="lazy" src="data:image/{tipo};base64,{b64}" alt="Print: {p.stem}"></div>'
            f'<figcaption>{p.stem}</figcaption></figure>')


def prints():
    pasta = C / "painel" / "prints"
    site = [_figura(p) for p in sorted(pasta.glob("site-*.jpg"))]
    versoes = [_figura(p) for p in sorted(pasta.glob("versao-*.jpg"))]
    res = C / "testes" / "resultado.json"
    resumo = ""
    if res.exists():
        r = json.loads(res.read_text(encoding="utf-8"))
        ruins = [x for x in r if x.get("erro") or x.get("achados")]
        resumo = f"<p><b>Vitrine:</b> {len(r)} materiais, {len(ruins)} com problema.</p>"
        if ruins:
            resumo += "<ul>" + "".join(f"<li>{html.escape(x['arquivo'])}: {html.escape(x.get('erro') or ', '.join(x['achados']))}</li>" for x in ruins) + "</ul>"
    return (resumo + "<p>Clique numa imagem para ver em tela cheia (Esc fecha). Dentro da moldura dá para rolar.</p>"
            + "<h3>O site (servidor de verdade, modo demonstração)</h3><div class=\"prints\">" + "".join(site) + "</div>"
            + "<h3>Versões geradas dos materiais de teste</h3><div class=\"prints\">" + "".join(versoes) + "</div>")


def manual():
    """O Manual dentro do painel (decisão 06/12: fácil de achar sem abrir a plataforma). Fonte: padroes.json."""
    d = json.loads((RAIZ / "docs/manual/padroes.json").read_text(encoding="utf-8"))
    from collections import Counter
    cont = Counter(c.get("situacao", "na plataforma") for p in d["padroes"] for c in p["criterios"])
    linhas = [f"Manual PRISMA v{d['versao']} ({d['atualizado']}). PDF completo: `docs/manual/manual-prisma-v1.pdf` "
              "(na pasta e no zip). Fonte única: `docs/manual/padroes.json`.", "",
              f"Hoje: **{cont['na plataforma']} na plataforma, {cont['em parte']} em parte, {cont['planejado']} planejados.**", ""]
    for p in d["padroes"]:
        linhas += [f"## {p['id']}. {p['nome']}", "", "| Código | Critério | Limite | Hoje |", "|---|---|---|---|"]
        for c in p["criterios"]:
            sit = c.get("situacao", "na plataforma") + (f" ({c['situacao_nota']})" if c.get("situacao_nota") else "")
            crit = str(c["criterio"]).replace("|", "/")
            lim = str(c["limite"]).replace("|", "/")
            linhas.append(f"| {c['id']} | {crit} | {lim} | {sit} |")
        linhas.append("")
    return md("\n".join(linhas))


def mudancas(dias=4):
    """07/12: "O que mudou desde ontem". Commits dos últimos dias; o navegador marca os novos desde a última visita."""
    import subprocess
    try:
        saida = subprocess.run(["git", "log", f"--since={dias} days ago", "--date=format:%d/%m %H:%M",
                                "--pretty=%ct\t%ad\t%an\t%s"], cwd=RAIZ, capture_output=True, text=True, timeout=20).stdout
    except Exception:
        saida = ""
    linhas = [l.split("\t", 3) for l in saida.splitlines() if l.count("\t") >= 3]
    if not linhas:
        return "<p>Nada novo no Git nos últimos dias (ou o Git não estava disponível ao gerar).</p>"
    itens = "".join(f'<li data-t="{t}"><span class="novo" hidden>novo · </span><b>{html.escape(d)}</b> ({html.escape(a)}): {html.escape(m)}</li>'
                    for t, d, a, m in linhas)
    return ("<p>Commits dos últimos " + str(dias) + " dias, do mais novo ao mais antigo. "
            "O que entrou depois da sua última visita a este painel ganha a marca <b>novo</b>.</p>"
            f'<ul id="mudancas">{itens}</ul>')


def main():
    frentes = "".join(f"<details><summary>{inline(p.read_text(encoding='utf-8').splitlines()[0][2:])}</summary>{md(p.read_text(encoding='utf-8'))}</details>"
                      for p in sorted((C / "frentes").glob("*.md")))
    humanos = sorted((C / "para-humanos").glob("*.md"))
    abas = [
        ("comece", "Como abrir", "<pre class=\"tutorial\">" + html.escape((RAIZ / "COMECE-AQUI.txt").read_text(encoding="utf-8")) + "</pre>"),
        ("estado", "Precisa de você e fila", secao("estado.md")),
        ("mudou", "O que mudou", mudancas()),
        ("pedidos", "Pedimos a você", secao("pedidos-de-material.md") + "<h2>Materiais já testados</h2>" + secao("base/materiais-testados.md")),
        ("auditoria", "Auditoria e testes", secao("auditoria.md") + "<h2>Prints das versões</h2>" + prints()),
        ("frentes", "Frentes (conversas)", md((C / "LEIA-ME.md").read_text(encoding="utf-8")) + "<h2>Fichas</h2>" + frentes),
        ("manual", "Manual", manual()),
        ("publica", "Versão pública", md((RAIZ / "docs/versao-publica.md").read_text(encoding="utf-8"))),
        ("testar", "Materiais para testar", md((RAIZ / "materiais-teste/por-funcao/LEIA-ME.md").read_text(encoding="utf-8"))),
        ("acesso", "Acesso (conversa nova)", secao("ACESSO.md")),
        ("como-pedir", "Como o Gabriel pede", secao("como-o-gabriel-trabalha.md")),
        ("estudos", "Estudos", secao("estudos.md")),
        ("base", "Base de pesquisa", secao("base/catalogo.md")),
        ("decisoes", "Decisões", secao("decisoes.md")),
        ("humanos", "Relatórios", md(humanos[-1].read_text(encoding="utf-8")) if humanos else "<p>(nenhum)</p>"),
    ]
    # 06/12: as abas tapavam a tela; agora um botão "Seções" abre a lista e o topo fica numa linha só
    itens_menu = "".join(f'<li><button type="button" data-alvo="{i}">{t}</button></li>' for i, t, _ in abas)
    paineis = "".join(f'<section id="{i}" aria-label="{t}"{"" if k == 0 else " hidden"}>{h}</section>' for k, (i, t, h) in enumerate(abas))
    pagina = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Painel do time · PRISMA</title><style>
:root{{--papel:#FBF7EE;--tinta:#1E2235;--ceu:#1F6FB2;--laranja:#A3401F}}
body{{margin:0;background:var(--papel);color:var(--tinta);font:1.1rem/1.6 "Atkinson Hyperlegible Next","Atkinson Hyperlegible",system-ui,sans-serif}}
header{{background:var(--tinta);color:var(--papel);padding:.5rem 1rem}} header h1{{margin:0;font-size:1.2rem}} header p{{margin:.2rem 0 0}} header code{{background:#333a55;color:#fff}} @media(max-width:600px){{header p{{display:none}}}}
nav.topo{{display:flex;align-items:center;gap:.8rem;padding:.4rem 1rem;border-bottom:3px solid var(--tinta);position:sticky;top:0;background:var(--papel);z-index:20}}
#abrir-menu{{font:inherit;font-size:1rem;padding:.35rem .8rem;border:2px solid var(--tinta);background:#fff;color:var(--tinta);cursor:pointer}}
#abrir-menu:focus-visible,#menu button:focus-visible{{outline:3px solid var(--laranja);outline-offset:2px}} #atual{{font-weight:bold}}
#menu{{position:absolute;top:100%;left:1rem;margin:0;padding:.4rem;list-style:none;background:#fff;border:2px solid var(--tinta);box-shadow:4px 4px 0 var(--tinta);max-height:75vh;overflow:auto;min-width:16rem}}
#menu button{{display:block;width:100%;text-align:left;font:inherit;font-size:1rem;padding:.45rem .6rem;border:0;background:none;color:var(--tinta);cursor:pointer}}
#menu button[aria-current=true]{{background:var(--ceu);color:#fff}} #menu button:hover{{background:#EDE6D6}}
section{{padding:1rem 1.5rem 3rem;max-width:72rem}} h2{{color:var(--ceu);border-bottom:2px solid var(--ceu)}} h3{{color:var(--laranja)}}
.rolar{{overflow-x:auto}} table{{border-collapse:collapse;margin:.5rem 0;font-size:.95rem}} th,td{{border:1px solid #9a9a9a;padding:.35rem .5rem;text-align:left;vertical-align:top}} th{{background:#EDE6D6}}
code{{background:#EDE6D6;padding:0 .2rem;font-size:.9em}} pre{{background:#fff;border:2px solid var(--tinta);padding:.8rem;overflow-x:auto;white-space:pre-wrap}}
pre.tutorial{{font-size:1rem;max-width:52rem}} details{{border:2px solid var(--tinta);background:#fff;margin:.5rem 0;padding:.3rem .8rem}} summary{{cursor:pointer;font-weight:bold}}
.prints{{display:grid;grid-template-columns:repeat(auto-fill,minmax(26rem,1fr));gap:1rem;align-items:start}} figure{{margin:0;border:2px solid var(--tinta);background:#fff}} figure .moldura{{max-height:30rem;overflow:auto}} figure img{{width:100%;display:block}} figure{{cursor:zoom-in}} figure.aberta{{position:fixed;inset:0;z-index:50;margin:0;background:#000c;padding:2rem;cursor:zoom-out}} figure.aberta .moldura{{height:calc(100vh - 5rem);max-width:60rem;margin:auto}} figure.aberta figcaption{{color:#fff;text-align:center}} figcaption{{padding:.3rem .5rem;font-size:.9rem}}
</style></head><body><header><h1>Painel do time da PRISMA</h1><p>Gerado de <code>coordenacao/</code> por <code>gerar_painel.py</code>. Para mudar, mude os arquivos de lá.</p></header>
<nav class="topo" aria-label="Seções do painel"><button type="button" id="abrir-menu" aria-expanded="false" aria-controls="menu">☰ Seções</button><span id="atual" aria-live="polite">{abas[0][1]}</span>
<ul id="menu" hidden>{itens_menu}</ul></nav>{paineis}
<script>
var botao=document.getElementById('abrir-menu'),menu=document.getElementById('menu'),atual=document.getElementById('atual');
function fecha(){{menu.hidden=true;botao.setAttribute('aria-expanded','false');}}
function abre(id,foco){{document.querySelectorAll('main section, body > section').forEach(function(s){{s.hidden=s.id!==id;}});
  menu.querySelectorAll('button').forEach(function(b){{b.setAttribute('aria-current',b.dataset.alvo===id);if(b.dataset.alvo===id)atual.textContent=b.textContent;}});
  fecha(); if(location.hash!=='#'+id)history.replaceState(null,'','#'+id); window.scrollTo(0,0); if(foco)botao.focus();}}
botao.addEventListener('click',function(){{var a=menu.hidden;menu.hidden=!a;botao.setAttribute('aria-expanded',a);if(a)(menu.querySelector('[aria-current=true]')||menu.querySelector('button')).focus();}});
menu.addEventListener('click',function(e){{var b=e.target.closest('button');if(b)abre(b.dataset.alvo,true);}});
menu.addEventListener('keydown',function(e){{var bs=[].slice.call(menu.querySelectorAll('button')),k=bs.indexOf(document.activeElement);
  if(e.key==='ArrowDown'){{e.preventDefault();bs[(k+1)%bs.length].focus();}} if(e.key==='ArrowUp'){{e.preventDefault();bs[(k-1+bs.length)%bs.length].focus();}}
  if(e.key==='Escape'){{fecha();botao.focus();}}}});
document.addEventListener('click',function(e){{if(!e.target.closest('nav.topo'))fecha();}});
try{{var visto=+localStorage.getItem('prisma-painel-visto')||0;document.querySelectorAll('#mudancas li').forEach(function(l){{if(+l.dataset.t>visto&&visto)l.querySelector('.novo').hidden=false;}});
  localStorage.setItem('prisma-painel-visto',Math.floor(Date.now()/1000));}}catch(e){{}}
var ini=(location.hash||'').slice(1); abre(document.getElementById(ini)?ini:'{abas[0][0]}',false);
document.querySelectorAll('figure').forEach(function(f){{function t(){{f.classList.toggle('aberta');}}f.addEventListener('click',t);f.addEventListener('keydown',function(e){{if(e.key==='Enter'||e.key===' '){{e.preventDefault();t();}}if(e.key==='Escape')f.classList.remove('aberta');}});}});
document.addEventListener('keydown',function(e){{if(e.key==='Escape')document.querySelectorAll('figure.aberta').forEach(function(f){{f.classList.remove('aberta');}});}});
</script></body></html>"""
    (RAIZ / "PAINEL.html").write_text(pagina, encoding="utf-8")
    print("PAINEL.html", len(pagina) // 1024, "KB")


if __name__ == "__main__":
    main()
