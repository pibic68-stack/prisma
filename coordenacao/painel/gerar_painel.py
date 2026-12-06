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


def main():
    frentes = "".join(f"<details><summary>{inline(p.read_text(encoding='utf-8').splitlines()[0][2:])}</summary>{md(p.read_text(encoding='utf-8'))}</details>"
                      for p in sorted((C / "frentes").glob("*.md")))
    humanos = sorted((C / "para-humanos").glob("*.md"))
    abas = [
        ("comece", "Como abrir", "<pre class=\"tutorial\">" + html.escape((RAIZ / "COMECE-AQUI.txt").read_text(encoding="utf-8")) + "</pre>"),
        ("estado", "Precisa de você e fila", secao("estado.md")),
        ("pedidos", "Pedimos a você", secao("pedidos-de-material.md")),
        ("auditoria", "Auditoria e testes", secao("auditoria.md") + "<h2>Prints das versões</h2>" + prints()),
        ("frentes", "Frentes (conversas)", md((C / "LEIA-ME.md").read_text(encoding="utf-8")) + "<h2>Fichas</h2>" + frentes),
        ("manual", "Manual", manual()),
        ("acesso", "Acesso (conversa nova)", secao("ACESSO.md")),
        ("como-pedir", "Como o Gabriel pede", secao("como-o-gabriel-trabalha.md")),
        ("estudos", "Estudos", secao("estudos.md")),
        ("base", "Base de pesquisa", secao("base/catalogo.md")),
        ("decisoes", "Decisões", secao("decisoes.md")),
        ("humanos", "Relatórios", md(humanos[-1].read_text(encoding="utf-8")) if humanos else "<p>(nenhum)</p>"),
    ]
    botoes = "".join(f'<button role="tab" aria-controls="{i}" aria-selected="{str(k == 0).lower()}" id="b-{i}">{t}</button>' for k, (i, t, _) in enumerate(abas))
    paineis = "".join(f'<section role="tabpanel" id="{i}" aria-labelledby="b-{i}"{"" if k == 0 else " hidden"}>{h}</section>' for k, (i, _, h) in enumerate(abas))
    pagina = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Painel do time · PRISMA</title><style>
:root{{--papel:#FBF7EE;--tinta:#1E2235;--ceu:#1F6FB2;--laranja:#A3401F}}
body{{margin:0;background:var(--papel);color:var(--tinta);font:1.1rem/1.6 "Atkinson Hyperlegible Next","Atkinson Hyperlegible",system-ui,sans-serif}}
header{{background:var(--tinta);color:var(--papel);padding:1rem 1.5rem}} header h1{{margin:0;font-size:1.6rem}} header p{{margin:.2rem 0 0}} header code{{background:#333a55;color:#fff}}
[role=tablist]{{display:flex;flex-wrap:wrap;gap:.4rem;padding:.8rem 1.5rem;border-bottom:3px solid var(--tinta);position:sticky;top:0;background:var(--papel)}}
[role=tab]{{font:inherit;font-size:1rem;padding:.4rem .8rem;border:2px solid var(--tinta);background:#fff;color:var(--tinta);cursor:pointer}}
[role=tab][aria-selected=true]{{background:var(--ceu);color:#fff}} [role=tab]:focus-visible{{outline:3px solid var(--laranja);outline-offset:2px}}
section{{padding:1rem 1.5rem 3rem;max-width:72rem}} h2{{color:var(--ceu);border-bottom:2px solid var(--ceu)}} h3{{color:var(--laranja)}}
.rolar{{overflow-x:auto}} table{{border-collapse:collapse;margin:.5rem 0;font-size:.95rem}} th,td{{border:1px solid #9a9a9a;padding:.35rem .5rem;text-align:left;vertical-align:top}} th{{background:#EDE6D6}}
code{{background:#EDE6D6;padding:0 .2rem;font-size:.9em}} pre{{background:#fff;border:2px solid var(--tinta);padding:.8rem;overflow-x:auto;white-space:pre-wrap}}
pre.tutorial{{font-size:1rem;max-width:52rem}} details{{border:2px solid var(--tinta);background:#fff;margin:.5rem 0;padding:.3rem .8rem}} summary{{cursor:pointer;font-weight:bold}}
.prints{{display:grid;grid-template-columns:repeat(auto-fill,minmax(26rem,1fr));gap:1rem;align-items:start}} figure{{margin:0;border:2px solid var(--tinta);background:#fff}} figure .moldura{{max-height:30rem;overflow:auto}} figure img{{width:100%;display:block}} figure{{cursor:zoom-in}} figure.aberta{{position:fixed;inset:0;z-index:50;margin:0;background:#000c;padding:2rem;cursor:zoom-out}} figure.aberta .moldura{{height:calc(100vh - 5rem);max-width:60rem;margin:auto}} figure.aberta figcaption{{color:#fff;text-align:center}} figcaption{{padding:.3rem .5rem;font-size:.9rem}}
</style></head><body><header><h1>Painel do time da PRISMA</h1><p>Gerado de <code>coordenacao/</code> por <code>gerar_painel.py</code>. Para mudar, mude os arquivos de lá.</p></header>
<div role="tablist" aria-label="Seções do painel">{botoes}</div>{paineis}
<script>
var bs=document.querySelectorAll('[role=tab]');
function abre(b){{bs.forEach(function(x){{x.setAttribute('aria-selected',x===b);document.getElementById(x.getAttribute('aria-controls')).hidden=x!==b;}});b.focus();}}
bs.forEach(function(b,k){{b.addEventListener('click',function(){{abre(b)}});b.addEventListener('keydown',function(e){{if(e.key==='ArrowRight')abre(bs[(k+1)%bs.length]);if(e.key==='ArrowLeft')abre(bs[(k+bs.length-1)%bs.length]);}});}});
document.querySelectorAll('figure').forEach(function(f){{function t(){{f.classList.toggle('aberta');}}f.addEventListener('click',t);f.addEventListener('keydown',function(e){{if(e.key==='Enter'||e.key===' '){{e.preventDefault();t();}}if(e.key==='Escape')f.classList.remove('aberta');}});}});
document.addEventListener('keydown',function(e){{if(e.key==='Escape')document.querySelectorAll('figure.aberta').forEach(function(f){{f.classList.remove('aberta');}});}});
</script></body></html>"""
    (RAIZ / "PAINEL.html").write_text(pagina, encoding="utf-8")
    print("PAINEL.html", len(pagina) // 1024, "KB")


if __name__ == "__main__":
    main()
