"""Transforma um `Documento` em uma página HTML acessível (padrão P2: página limpa e legível).

Identidade visual do site (web/css/tokens.css): Atkinson Hyperlegible Next, tinta #1E2235,
fundo creme #FBF7EE (decisão do time em 31/10), bordas retas de pixel. A fonte vem do próprio
servidor (/assets/fontes); fora dele, cai para fontes do sistema sem serifa.
"""
from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path

from . import leitor_pdf, tipografia
from .modelo import Documento
from .regras import parametros_p2

FONTE = "'Atkinson Hyperlegible Next', 'Atkinson Hyperlegible', Verdana, Arial, sans-serif"
FONTES_SITE = """
@font-face { font-family: "Atkinson Hyperlegible Next"; src: url("/assets/fontes/atkinson-400.woff2") format("woff2"); font-weight: 400; font-display: swap; }
@font-face { font-family: "Atkinson Hyperlegible Next"; src: url("/assets/fontes/atkinson-700.woff2") format("woff2"); font-weight: 700; font-display: swap; }
@font-face { font-family: "Departure Mono"; src: url("/assets/fontes/departure-mono.woff2") format("woff2"); font-display: swap; }
@font-face { font-family: "PRISMA Math"; src: url("/assets/fontes/latinmodern-math.woff") format("woff"); font-display: swap; }
"""
MONO = "'Departure Mono', ui-monospace, 'Cascadia Mono', monospace"

# Cores do site (tokens.css). Os testes conferem o contraste contra o manual (P2.1).
ESTILOS = {
    "padrao": {"texto": "#1E2235", "fundo": "#FBF7EE", "destaque": "#1F6FB2",
               "quadro_fundo": "#F3EDDF", "borda": "#1E2235"},
    "ampliada": {"texto": "#000000", "fundo": "#FBF7EE", "destaque": "#0E4A82",
                 "quadro_fundo": "#FFFFFF", "borda": "#000000"},
}

# Temas de leitura que o aluno escolhe na própria página (decisão do time, 31/10).
# A versão Ampliada abre em amarelo no preto, como o alto contraste do site. A preferência de cada pessoa
# com baixa visão varia (fundo escuro ofusca menos, mas há quem leia melhor no claro), então todos escolhem.
TEMAS = {
    "creme":   {"nome": "Creme (padrão)",   "texto": "#1E2235", "fundo": "#FBF7EE", "destaque": "#1F6FB2", "quadro": "#F3EDDF", "borda": "#1E2235", "link": "#1F6FB2"},
    "amarelo": {"nome": "Amarelo no preto", "texto": "#FFE600", "fundo": "#000000", "destaque": "#FFE600", "quadro": "#000000", "borda": "#FFE600", "link": "#FFFFFF"},
    "branco":  {"nome": "Branco no preto",  "texto": "#FFFFFF", "fundo": "#000000", "destaque": "#FFFFFF", "quadro": "#000000", "borda": "#FFFFFF", "link": "#FFE600"},
    "preto":   {"nome": "Preto no branco",  "texto": "#000000", "fundo": "#FFFFFF", "destaque": "#000000", "quadro": "#FFFFFF", "borda": "#000000", "link": "#0E4A82"},
}


def luminancia(hexcor: str) -> float:
    r, g, b = (int(hexcor[i:i + 2], 16) / 255 for i in (1, 3, 5))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contraste(a: str, b: str) -> float:
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _css_temas() -> str:
    linhas = []
    for chave, t in TEMAS.items():
        linhas.append(f':root[data-tema="{chave}"] {{ --texto:{t["texto"]}; --fundo:{t["fundo"]}; --destaque:{t["destaque"]}; '
                      f'--quadro:{t["quadro"]}; --borda:{t["borda"]}; --link:{t["link"]}; }}')
    return "\n".join(linhas)


def _css(estilo: str, params: dict) -> str:
    cor = ESTILOS[estilo]
    pt = params["pt_ampliada"] if estilo == "ampliada" else params["pt_padrao"]
    return FONTES_SITE + f"""
:root {{ --texto:{cor['texto']}; --fundo:{cor['fundo']}; --destaque:{cor['destaque']};
         --quadro:{cor['quadro_fundo']}; --borda:{cor['borda']}; --link:{cor['destaque']}; --escala:1; }}
{_css_temas()}
* {{ box-sizing: border-box; }}
html {{ background:var(--fundo); }}
body {{ margin:0; background:var(--fundo); color:var(--texto); font-family:{FONTE};
        font-size:calc({pt}pt * var(--escala) * var(--tela, 1)); line-height:{max(params['espacamento_minimo'], 1.8 if estilo == 'ampliada' else 1.6)};
        text-align:left; hyphens:none; font-style:normal; {"font-weight:700; letter-spacing:.01em;" if estilo == "ampliada" else ""} }}
a {{ color:var(--link); text-decoration-thickness:2px; text-underline-offset:3px; }}
/* fórmulas (MathML): mesma cor do texto, fonte de matemática do sistema */
math {{ font-family:"PRISMA Math","Latin Modern Math","STIX Two Math","Cambria Math",math; font-size:1.15em; color:inherit; math-style:normal; }}
mfrac {{ padding:0 .1em; }}
sup, sub {{ font-size:.75em; line-height:0; }}
ul.itens {{ list-style:none; padding-left:0; }}
ul.itens li {{ padding-left:1.5em; text-indent:-1.5em; }}
/* barra de ajustes de leitura */
.ajustes {{ display:flex; flex-wrap:wrap; gap:.6rem 1rem; align-items:center; margin:0 0 1.2rem; padding:.6rem .8rem;
  border:3px solid var(--borda); background:var(--quadro); font-size:max(14pt, .8em); font-weight:400; }}
.ajustes label {{ font-weight:700; }}
.ajustes select, .ajustes button {{ font:inherit; font-weight:700; min-height:44px; padding:.2rem .7rem; color:var(--texto);
  background:var(--fundo); border:3px solid var(--borda); border-radius:0; cursor:pointer; }}
.ajustes .grupo {{ display:inline-flex; gap:.4rem; align-items:center; }}
.ajustes button[aria-pressed="true"] {{ background:var(--destaque); color:var(--fundo); }}
.aviso-libras:empty {{ display:none; }}
figure img {{ border:3px solid var(--borda); background:#fff; }}
.legenda-cores {{ display:flex; flex-wrap:wrap; gap:.3rem 1.1rem; margin:.5rem 0; padding:.5rem .8rem;
  border:3px solid var(--borda); background:var(--quadro); }}
.legenda-cores .simbolo {{ font-size:1.25em; }}
details.sem-simbolos {{ margin:.5rem 0; }} details.sem-simbolos summary {{ cursor:pointer; min-height:44px; font-weight:700; }}
.cor-aviso {{ font-size:.9em; }}
.resposta {{ height:calc(var(--linhas) * 2.2em); margin:.6em 0 1.2em;
  background:repeating-linear-gradient(to bottom, transparent 0, transparent calc(2.2em - 2px), var(--borda) calc(2.2em - 2px), var(--borda) 2.2em); opacity:.55; }}

/* P2.4: até 60 letras por linha. "60ch" mede o zero, e a Atkinson é mais estreita (dava 68 letras, 04/11):
   0,47em por letra foi medido na auditoria. */
main {{ max-width:{params['caracteres_por_linha'] * 0.47:.1f}em; margin:0 auto; padding:1.5rem 1rem 4rem; }}
/* Tela de computador (06/11, pedido do Ricardo: a coluna ficava fina demais): a letra cresce e a coluna cresce
   junto, sem passar de 60 letras por linha (P2.4). Figura e tabela soltas podem passar da coluna do texto. */
{"" if estilo == "ampliada" else '''@media (min-width: 64rem) { :root { --tela:1.14; } }
@media (min-width: 90rem) { :root { --tela:1.26; } }'''}
@media (min-width: 64rem) {{
  main > section > figure, main > figure, main > section > .tabela-rolar, main > .tabela-rolar {{
    width:min(130%, calc(100vw - 4rem)); margin-left:calc((100% - min(130%, 100vw - 4rem)) / 2); }}
  main > section > figure img, main > figure img {{ display:block; margin:0 auto; }}
  /* o cartão da questão cresce o tamanho da própria borda: o texto dentro dele também chega às 60 letras */
  main .questao {{ margin-left:calc(-1.2rem - 3px); margin-right:calc(-1.2rem - 3px); }}
}}
h1, h2, h3 {{ line-height:1.25; color:var(--destaque); }}
h1 {{ font-size:1.7em; }} h2 {{ font-size:1.35em; margin-top:2rem; }} h3 {{ font-size:1.15em; }}
p, li {{ margin:.6em 0; }}
ol.etapas {{ padding-left:1.6em; }}
ol.etapas li {{ margin:.9em 0; padding-left:.3em; }}
ol.etapas li::marker {{ font-weight:700; color:var(--destaque); }}
aside.quadro {{ background:var(--quadro); border:3px solid var(--borda); border-radius:0;
                padding:.6rem 1.2rem; margin:1.2rem 0; }}
aside.quadro h2 {{ margin:.4rem 0; font-size:1.1em; }}
figure {{ margin:1.2rem 0; }} img {{ max-width:100%; height:auto; }} figure img {{ max-height:70vh; width:auto; }}
.pendente {{ border:2px dashed var(--borda); padding:.5rem; }}
.pular {{ position:absolute; left:-999px; }} .pular:focus {{ left:1rem; top:1rem; background:#fff; padding:.5rem; }}
:focus-visible {{ outline:4px solid var(--destaque); outline-offset:2px; }}
@media print {{ section.pagina {{ break-before:page; }} }}
{CSS_DESENHO.replace("__MONO__", MONO)}
"""


# ---------- o desenho das versões (04/11): editorial com toques de pixel ----------
# Pedido do time: "não só transcrever; tornar bonito de ver, algo parecido com LaTeX, até para quem não tem
# deficiência". Escolha do time: misturar o caderno editorial (fórmulas, caixas de definição e exemplo, figura
# numerada) com o pixel do site (selo das questões, quadradinho nos títulos, faixa do prisma).
# Nos temas de alto contraste (amarelo, branco no preto, preto no branco) TODO enfeite vira a cor do texto:
# cor de enfeite nunca atrapalha quem precisa de contraste.
CSS_DESENHO = """
:root { --px:4px; --sub:#A3401F; --ceu-c:#E3F1FC; --sol-c:#FFF1C7; --grama-c:#E3F5E6; --laranja-c:#FDEDE4;
        --lilas-c:#EFE8FC; --e1:#1F6FB2; --e2:#2E7D32; --e3:#C99A06; --e4:#A3401F; --e5:#7E57C2; --e6:#57B3F9; }
:root:not([data-tema="creme"]) { --sub:var(--destaque); --ceu-c:var(--quadro); --sol-c:var(--quadro);
        --grama-c:var(--quadro); --laranja-c:var(--quadro); --lilas-c:var(--quadro);
        --e1:var(--borda); --e2:var(--borda); --e3:var(--borda); --e4:var(--borda); --e5:var(--borda); --e6:var(--borda); }
body { counter-reset: figura; }
p, li { text-wrap:pretty; }
/* capa */
.capa { margin:0 0 1.6rem; }
.capa .rotulo { font-family:__MONO__; font-size:max(14pt, .8em); margin:0 0 .4rem; color:var(--texto); }
.capa h1 { font-size:2em; line-height:1.15; margin:0 0 .7rem; color:var(--texto); letter-spacing:-.01em; }
.espectro { display:flex; height:10px; max-width:16rem; }
.espectro span { flex:1; background:var(--e1); } .espectro span:nth-child(2) { background:var(--e6); }
.espectro span:nth-child(3) { background:var(--e2); } .espectro span:nth-child(4) { background:var(--e3); }
.espectro span:nth-child(5) { background:var(--e4); } .espectro span:nth-child(6) { background:var(--e5); }
/* títulos: quadradinho de pixel */
main h2 { display:flex; gap:.55em; align-items:baseline; color:var(--texto); font-size:1.4em; margin:2.4rem 0 .8rem;
  padding-bottom:.3rem; border-bottom:3px solid var(--borda); }
main h2::before { content:""; flex:none; width:.55em; height:.55em; background:var(--destaque);
  box-shadow:.16em .16em 0 var(--sub); transform:translateY(-.05em); }
main h3 { color:var(--sub); font-size:1.18em; margin:1.8rem 0 .5rem; }
/* fórmula em destaque, como equação de livro */
.equacao { text-align:center; margin:1.1rem 0; padding:.6rem .5rem; overflow-x:auto; }
.equacao math { font-size:1.3em; }
math.conta { padding:0 .08em; }
/* caixas: definição, exemplo, atenção, dica, dados */
.caixa { margin:1.4rem 0; padding:.8rem 1.1rem 1rem; background:var(--cx-fundo, var(--quadro)); border:3px solid var(--borda);
  box-shadow:var(--px) var(--px) 0 var(--borda); }
.caixa > p { margin:.35rem 0; }
.caixa .rotulo-caixa { display:flex; gap:.5em; align-items:center; margin:0 0 .35rem; font-family:__MONO__;
  font-size:max(14pt, .8em); font-weight:400; }
.caixa .rotulo-caixa::before { content:""; flex:none; width:.75em; height:.75em; background:var(--cx-cor, var(--destaque)); }
.caixa-definicao { --cx-fundo:var(--ceu-c); --cx-cor:var(--e1); }
.caixa-exemplo { --cx-fundo:var(--grama-c); --cx-cor:var(--e2); }
.caixa-atencao { --cx-fundo:var(--laranja-c); --cx-cor:var(--e4); }
.caixa-dica { --cx-fundo:var(--sol-c); --cx-cor:var(--e3); }
.caixa-dado { --cx-fundo:var(--lilas-c); --cx-cor:var(--e5); }
.caixa-roteiro { --cx-fundo:var(--quadro); }
.caixa-dica.com-mascote { display:grid; grid-template-columns:1fr auto; column-gap:1rem; }
.caixa-dica.com-mascote > * { grid-column:1; }
.caixa-dica .mascote { grid-column:2; grid-row:1 / span 3; width:56px; height:56px; image-rendering:pixelated;
  border:3px solid var(--borda); background:#fff; align-self:start; }
aside.quadro { box-shadow:var(--px) var(--px) 0 var(--borda); }
aside.quadro h2 { border:0; padding:0; margin:.3rem 0; font-size:1.05em; font-family:__MONO__; font-weight:400; }
aside.quadro h2::before { width:.7em; height:.7em; box-shadow:none; }
/* questões: cartão com selo do número */
.questao { margin:1.8rem 0; padding:1rem 1.2rem 1.1rem; background:var(--fundo); border:3px solid var(--borda);
  box-shadow:var(--px) var(--px) 0 var(--borda); break-inside:avoid; }
.questao > .q-cab { display:flex; gap:.6em; align-items:center; margin:-.2rem 0 .6rem; padding:0; border:0;
  font-size:1em; color:var(--texto); }
.questao > .q-cab::before { display:none; }
.q-cab .selo { order:-1; display:inline-grid; place-items:center; min-width:2.4em; height:2.1em; padding:0 .4em;
  background:var(--destaque); color:var(--fundo); font-weight:700; box-shadow:.14em .14em 0 var(--sub); }
.q-cab .q-nome { font-family:__MONO__; font-weight:400; font-size:max(14pt, .8em); }
.questao > p:first-of-type { margin-top:0; }
ol.alternativas, ul.vf { list-style:none; padding:0; margin:.8rem 0 .2rem; display:grid; gap:.55rem; }
ol.alternativas.curtas { grid-template-columns:repeat(auto-fill, minmax(9rem, 1fr)); }
ol.alternativas li, ul.vf li { display:flex; gap:.7em; align-items:baseline; margin:0; padding:0; text-indent:0; }
ol.alternativas .letra { flex:none; display:inline-grid; place-items:center; width:1.9em; height:1.9em;
  border:2px solid var(--borda); font-weight:700; background:var(--quadro); }
ul.vf .marcar { flex:none; width:1.6em; height:1.4em; border:2px solid var(--borda); background:var(--quadro);
  transform:translateY(.25em); }
/* tabelas */
.tabela-rolar { overflow-x:auto; margin:1.4rem 0; border:3px solid var(--borda); box-shadow:var(--px) var(--px) 0 var(--borda);
  background:var(--fundo); }
.tabela-rolar table { border-collapse:collapse; width:100%; min-width:28rem; }
.tabela-rolar th, .tabela-rolar td { text-align:left; vertical-align:top; padding:.55rem .75rem; border-bottom:2px solid var(--borda); }
.tabela-rolar thead th { background:var(--quadro); font-family:__MONO__; font-weight:400; font-size:max(14pt, .85em);
  border-bottom:3px solid var(--borda); }
.tabela-rolar tbody th { font-weight:700; }
.tabela-rolar tbody tr:nth-child(even) { background:var(--ceu-c); }
.tabela-rolar tbody tr:last-child th, .tabela-rolar tbody tr:last-child td { border-bottom:0; }
/* figuras numeradas */
figure { counter-increment: figura; }
figure figcaption { margin-top:.5rem; }
figure figcaption::before { content:"figura " counter(figura) " · "; font-family:__MONO__; font-size:.85em; }
figure img { box-shadow:var(--px) var(--px) 0 var(--borda); }
/* rodapé */
.colofao { display:flex; gap:.8rem; align-items:center; margin:3.5rem 0 0; padding-top:1rem; border-top:3px dotted var(--borda);
  font-family:__MONO__; font-size:max(14pt, .75em); }
.colofao img { width:44px; height:auto; image-rendering:pixelated; border:0; box-shadow:none; background:transparent; }
.colofao p { margin:0; }
@media print { .ajustes, .barra-audio, .navegar, .meu-jeito, .pular, #salvar-pdf { display:none !important; }
  /* no PDF: todas as partes aparecem (mesmo com "um pedaço por vez"), fundo branco, figura e questão sem cortar */
  section.pagina, section.pagina[hidden] { display:block !important; }
  html, body, main { background:#fff !important; color:#000 !important; }
  .questao, .caixa, figure, table, .alternativas li { box-shadow:none !important; break-inside:avoid; }
  figure img { max-height:none; max-width:100%; }
  .questao + .questao { break-before:page; }
  a[href^="http"]::after { content:" (" attr(href) ")"; font-size:.85em; }
  @page { margin:1.6cm; } }
@media (max-width: 30rem) { .caixa-dica.com-mascote { display:block; } .caixa-dica .mascote { float:right; margin:0 0 .4rem .6rem; } }
"""

FALA_SIMBOLOS = {"▲": "triângulo", "●": "círculo", "■": "quadrado", "◆": "losango", "★": "estrela",
                 "✚": "cruz", "♥": "coração", "▼": "triângulo para baixo", "○": "círculo vazio",
                 "◇": "losango vazio", "▬": "barra"}

CSS_AUDIO = """
.barra-audio { position:sticky; top:0; z-index:5; display:flex; flex-wrap:wrap; gap:.6rem; align-items:center;
  background:var(--quadro); border:3px solid var(--borda); padding:.6rem .8rem; margin:1rem 0; }
.barra-audio button, .barra-audio select { font:inherit; font-size:max(14pt, .8em); font-weight:700; min-height:44px; padding:.3rem .9rem;
  color:var(--texto); background:var(--fundo); border:3px solid var(--borda); cursor:pointer; }
.barra-audio p { margin:0; flex-basis:100%; }
.lendo { outline:5px solid var(--destaque); outline-offset:6px; border-left:10px solid var(--destaque); padding-left:.6rem; }
"""

BARRA_AUDIO = """<div class="barra-audio" role="group" aria-label="Ouvir o material">
<button type="button" id="ouvir">Ouvir</button>
<button type="button" id="pausar">Pausar</button>
<button type="button" id="parar">Parar</button>
<label>Velocidade <select id="vel"><option value="0.8">Devagar</option><option value="1" selected>Normal</option><option value="1.25">Rápido</option></select></label>
<p id="aviso-audio" role="status"></p>
</div>"""

SCRIPT_AUDIO = r"""<script>
(function () {
  var falas = __FALAS__;
  var itens = document.querySelectorAll("[data-fala]");
  var aviso = document.getElementById("aviso-audio");
  if (!("speechSynthesis" in window)) { aviso.textContent = "Este navegador não sabe ler em voz alta. Tente o Chrome ou o Edge."; return; }
  var atual = 0, tocando = false, rodada = 0;
  function limpar() { itens.forEach(function (e) { e.classList.remove("lendo"); }); }
  function destacar(i) {
    limpar();
    var e = document.querySelector('[data-fala="' + i + '"]');
    if (e) { e.classList.add("lendo"); e.scrollIntoView({ block: "center" }); }
  }
  function ler(i) {
    if (!tocando) return;
    if (i >= falas.length) { parar(); return; }
    var id = ++rodada;
    atual = i; destacar(i);
    var u = new SpeechSynthesisUtterance(falas[i]);
    u.lang = "pt-BR"; u.rate = parseFloat(document.getElementById("vel").value);
    u.onend = function () { if (tocando && id === rodada) ler(i + 1); };
    speechSynthesis.speak(u);
  }
  function parar() { tocando = false; rodada++; speechSynthesis.cancel(); limpar(); atual = 0; aviso.textContent = ""; }
  document.getElementById("ouvir").addEventListener("click", function () {
    if (speechSynthesis.paused) { speechSynthesis.resume(); aviso.textContent = ""; return; }
    if (!tocando) { tocando = true; aviso.textContent = "Lendo em voz alta…"; ler(atual); }
  });
  document.getElementById("pausar").addEventListener("click", function () { speechSynthesis.pause(); aviso.textContent = "Pausado."; });
  document.getElementById("parar").addEventListener("click", parar);
  document.getElementById("vel").addEventListener("change", function () { if (tocando) { speechSynthesis.cancel(); ler(atual); } });
  window.addEventListener("pagehide", function () { speechSynthesis.cancel(); });
})();
</script>"""


RUIDO_FALADO = "Pedaço de fórmula ou de desenho: veja na tela."
NUMEROS_DE_EQUACAO = re.compile(r"^\s*(?:\(\d{1,3}[a-z]?\)\s*)+$")
PALAVRAS_DA_FALA = {"índice", "barra", "sobre", "elevado", "raiz", "integral", "vetor", "chapéu", "seta"}


def ruido_falado(texto: str) -> bool:
    """Trecho que, lido em voz alta, só atrapalha (07/12, pedido do Gabriel: "perde-se muito tempo lendo gráfico"):
    números do eixo de um gráfico ("0 2 4 6 8 10"), números de equação em fila ("(6) (7) (8)"), pedaços de fração
    ou de desenho sem nenhuma palavra ("1 2 2 1", "V i", "x", "12 V"). Fórmula com "=" e frase com palavra ficam."""
    # comandos da marcação de fórmula ("\bar", "\frac") não são palavras
    t = re.sub(r"\s+", " ", leitor_pdf.para_texto_simples(re.sub(r"\\[a-zA-Z]+", " ", texto or ""))).strip()
    if not t:
        return False
    if NUMEROS_DE_EQUACAO.match(t):
        return True
    sem_eq = re.sub(r"\(\d{1,3}[a-z]?\)", " ", t).strip()          # "1 1 2 2 (16) (17) (18)"
    if not sem_eq or (re.fullmatch(r"[\d\s.,−\-–+%°]+", sem_eq) and len(t.split()) >= 2):
        return True
    reais = [w for w in re.findall(r"[^\W\d_]{3,}", t) if w.lower() not in PALAVRAS_DA_FALA]
    return not reais and len(t) <= 16 and "=" not in t and not re.search(r"[<>≤≥≈≠]", t)


def _parece_rotulo(b) -> bool:
    if b.tipo != "paragrafo" or not b.texto or tipografia.numero_de_questao(b.texto) or tipografia.alternativa(b.texto):
        return False
    t = leitor_pdf.para_texto_simples(b.texto).strip()
    return 0 < len(t.split()) <= 6 and len(t) <= 40 and not re.search(r"[.!?:;]$", t) and not tipografia.caixa(b.texto)


def rotulos_de_figura(blocos) -> dict[int, dict]:
    """Parágrafos curtos colados numa figura (até 8 antes ou depois, sem frase no meio) são rótulos dela:
    números e nomes dos eixos, valores de um circuito. {índice: grupo} (07/12)."""
    saida: dict[int, dict] = {}
    for k, b in enumerate(blocos):
        if b.tipo != "imagem":
            continue
        for passo in (1, -1):
            idx, j = [], k + passo
            while 0 <= j < len(blocos) and len(idx) < 8 and _parece_rotulo(blocos[j]) and j not in saida:
                idx.append(j)
                j += passo
            if not idx or (len(idx) == 1 and not ruido_falado(blocos[idx[0]].texto)):
                continue               # um parágrafo curto só, com palavra, pode ser legenda ou frase: fica
            idx.sort()
            grupo = {"primeiro": idx[0], "com_descricao": bool(b.alt),
                     "textos": [leitor_pdf.para_texto_simples(blocos[x].texto).strip() for x in idx]}
            for x in idx:
                saida[x] = grupo
    return saida


def _fala(texto: str) -> str:
    """Texto como deve ser falado: fórmulas viram palavras ("x ao quadrado"), símbolos viram o nome da forma."""
    texto = re.sub(r"_{3,}", " (lacuna) ", texto)          # "______" de completar: falado, não soletrado (07/12)
    texto = leitor_pdf.para_fala(texto)
    # número de equação no fim de uma fórmula ("δW = p dV. (2)") não se lê (07/12)
    if "=" in texto or "igual a" in texto:
        texto = re.sub(r"[\s.]*(?:\(\d{1,3}[a-z]?\)\s*)+$", ".", texto)
    for simbolo, nome in FALA_SIMBOLOS.items():
        texto = texto.replace(f"({simbolo})", f"({nome})").replace(f"{simbolo} =", f"{nome}:")
    return texto


def _barra_ajustes(estilo: str, libras: bool = True) -> str:
    opcoes = "".join(f'<option value="{k}">{_esc(t["nome"])}</option>' for k, t in TEMAS.items())
    return (f'<div class="ajustes" role="group" aria-label="Ajustes de leitura">'
            f'<span class="grupo"><label for="tema">Cores da página</label><select id="tema">{opcoes}</select></span>'
            f'<span class="grupo" role="group" aria-label="Tamanho da letra">'
            f'<button type="button" id="letra-menor" aria-label="Diminuir a letra">A−</button>'
            f'<button type="button" id="letra-maior" aria-label="Aumentar a letra">A+</button></span>'
            + (f'<button type="button" id="libras" aria-pressed="false" aria-label="Libras: o VLibras traduz o texto">Libras</button>'
               f'<span class="aviso-libras" role="status"></span>' if libras else "")
            # Salvar em PDF (06/12, decisão do Gabriel): o navegador gera o PDF com o estilo de impressão abaixo
            + '<button type="button" id="salvar-pdf" aria-label="Salvar esta versão em PDF ou imprimir">Salvar em PDF</button>'
            + '</div>')


SCRIPT_AJUSTES = r"""<script>
(function () {
  var CHAVE = "prisma-leitura-__VERSAO__", ESCALAS = [1, 1.15, 1.3, 1.5, 1.75];
  var raiz = document.documentElement, pref = {};
  try { pref = JSON.parse(localStorage.getItem(CHAVE)) || {}; } catch (e) { pref = {}; }
  function aplicar() {
    raiz.setAttribute("data-tema", pref.tema || "__TEMA__");
    raiz.style.setProperty("--escala", ESCALAS[pref.escala || 0]);
    document.getElementById("tema").value = pref.tema || "__TEMA__";
    document.getElementById("letra-menor").disabled = !(pref.escala > 0);
    document.getElementById("letra-maior").disabled = (pref.escala || 0) >= ESCALAS.length - 1;
  }
  function salvar() { try { localStorage.setItem(CHAVE, JSON.stringify(pref)); } catch (e) { /* segue sem salvar */ } aplicar(); }
  document.getElementById("tema").addEventListener("change", function (e) { pref.tema = e.target.value; salvar(); });
  document.getElementById("letra-maior").addEventListener("click", function () { pref.escala = Math.min((pref.escala || 0) + 1, ESCALAS.length - 1); salvar(); });
  document.getElementById("letra-menor").addEventListener("click", function () { pref.escala = Math.max((pref.escala || 0) - 1, 0); salvar(); });
  var pdf = document.getElementById("salvar-pdf");
  if (pdf) pdf.addEventListener("click", function () { window.print(); });
  // Libras (04/11): o mesmo VLibras do site, só quando o aluno liga; a escolha vale para os próximos materiais
  var LIB = "prisma-libras", botaoLibras = document.getElementById("libras");
  function libras(ligar) {
    botaoLibras.setAttribute("aria-pressed", ligar ? "true" : "false");
    var caixa = document.querySelector("[vw]");
    mostrarVLibras(ligar);
    if (caixa) { if (ligar) abrirVLibras(); return; }
    if (!ligar) return;
    caixa = document.createElement("div"); caixa.setAttribute("vw", ""); caixa.className = "enabled";
    caixa.innerHTML = '<div vw-access-button class="active"></div><div vw-plugin-wrapper><div class="vw-plugin-top-wrapper"></div></div>';
    document.body.appendChild(caixa);
    var sc = document.createElement("script"); sc.src = "https://vlibras.gov.br/app/vlibras-plugin.js";
    sc.onload = function () { try { new window.VLibras.Widget("https://vlibras.gov.br/app"); window.dispatchEvent(new Event("load")); setTimeout(abrirVLibras, 800); } catch (e) { /* segue */ } };
    sc.onerror = function () { document.querySelector(".aviso-libras").textContent = "O VLibras precisa de internet."; };
    document.body.appendChild(sc);
  }
  var comLibras = false;
  try { comLibras = localStorage.getItem(LIB) === "1"; } catch (e) { /* segue */ }
  botaoLibras.addEventListener("click", function () {
    comLibras = !comLibras;
    try { localStorage.setItem(LIB, comLibras ? "1" : "0"); } catch (e) { /* segue */ }
    libras(comLibras);
  });
  if (comLibras) libras(true);
  aplicar();
})();
</script>"""


COLOFAO = ('<footer class="colofao"><img src="/assets/img/prisma-logo.svg" alt="" width="44" height="26" '
           'onerror="this.remove()"><p>Feito com a PRISMA: a mesma aula, em várias versões.</p></footer>')

SIGLAS = {"EM", "EF", "EJA", "ENEM", "IBGE", "SI", "PRISMA"}


def _sem_maiusculas(texto: str) -> str:
    """Rótulo todo em maiúsculas é mais difícil de ler (P2): "PRÉ-VESTIBULAR FÍSICA" → "Pré-vestibular física".
    Siglas conhecidas (EM, EF, IBGE) continuam como estão."""
    letras = [c for c in texto if c.isalpha()]
    if not letras or sum(c.isupper() for c in letras) < 0.8 * len(letras):
        return texto
    saida = []
    for k, palavra in enumerate(re.split(r"(\s+)", texto)):
        saida.append(palavra if palavra.strip(".,;:–—•·()") in SIGLAS else palavra.lower())
    junto = "".join(saida)
    return junto[:1].upper() + junto[1:]


def _capa(doc: Documento) -> str:
    """Topo da página: rótulo de cima (disciplina e série), título e a faixa do prisma (enfeite)."""
    rotulo = f'<p class="rotulo">{_esc(_sem_maiusculas(doc.rotulo))}</p>' if getattr(doc, "rotulo", "") else ""
    return (f'<header class="capa">{rotulo}<h1>{_html(doc.titulo)}</h1>'
            '<div class="espectro" aria-hidden="true"><span></span><span></span><span></span><span></span>'
            '<span></span><span></span></div></header>')


def _esc(t: str) -> str:
    return html.escape(t, quote=True)


def _html(t: str) -> str:
    """Texto do material para HTML: escapa tudo e transforma a marcação de fórmula em <sup>, <sub> ou MathML."""
    return leitor_pdf.para_html(t)


ITEM_LETRA = re.compile(r"^\(?[a-z][).]\s")

_MASCOTE: list[str] = []


def _mascote() -> str:
    """A preguiça (mascote do aluno) dentro da própria página, para a versão abrir até sem internet."""
    if not _MASCOTE:
        import base64
        arq = Path(__file__).resolve().parents[2] / "web" / "assets" / "img" / "aluno.png"
        try:
            _MASCOTE.append("data:image/png;base64," + base64.b64encode(arq.read_bytes()).decode())
        except OSError:
            _MASCOTE.append("")
    return _MASCOTE[0]


SEQ_LETRA = re.compile(r"^\(?([a-z])[).]\s")


def _juntar_sequencias(blocos: list) -> list:
    """Itens a), b), c)… soltos em parágrafos seguidos viram UMA lista (mesmo visual para todos). Uma sequência que
    passa do "e" não é alternativa de múltipla escolha: antes, a) a e) viravam caixas e f) a i) parágrafos (06/11)."""
    from .modelo import Bloco
    saida, k = [], 0
    while k < len(blocos):
        b = blocos[k]
        m = SEQ_LETRA.match(b.texto) if b.tipo == "paragrafo" else None
        if m and m.group(1) == "a":
            fim, letra = k + 1, "a"
            while fim < len(blocos) and blocos[fim].tipo == "paragrafo":
                m2 = SEQ_LETRA.match(blocos[fim].texto)
                if not m2 or ord(m2.group(1)) != ord(letra) + 1:
                    break
                letra, fim = m2.group(1), fim + 1
            if letra > "e":
                saida.append(Bloco("lista", itens=[x.texto for x in blocos[k:fim]]))
                k = fim
                continue
        saida.append(b)
        k += 1
    return saida


def _corpo(doc: Documento, audio: bool, pasta_imagens: Path | None, pasta_saida: Path | None,
           prefixo: str = "", alternar_cores: bool = False) -> tuple[str, list[str]]:
    """Miolo da página (seções, parágrafos, imagens) e as falas para o Ouvir.
    `prefixo` separa as falas quando duas versões dividem a mesma página (Do meu jeito).
    `alternar_cores`: a imagem leva as duas cópias (com e sem símbolos) e a página escolhe qual mostrar."""
    falas: list[str] = []

    def marca(fala: str) -> str:
        """Só na versão de áudio: liga o elemento ao trecho que será falado."""
        if not audio:
            return ""
        falas.append(_fala(fala))
        return f' data-fala="{prefixo}{len(falas) - 1}"'

    def marca_rotulos(i: int, grupo: dict) -> str:
        """Rótulos ao lado de uma figura: com descrição, não se leem (a descrição já diz); sem descrição, uma fala só."""
        if not audio or grupo["com_descricao"]:
            return ""
        if grupo["primeiro"] == i:
            falas.append(_fala("Rótulos do desenho: " + "; ".join(grupo["textos"]) + "."))
            grupo["fala"] = len(falas) - 1
        return f' data-fala="{prefixo}{grupo["fala"]}"' if "fala" in grupo else ""

    def marca_trecho(texto: str) -> str:
        """Parágrafo solto: se for ruído (eixo de gráfico, pedaço de fórmula), vários seguidos viram UM aviso."""
        if not audio or not ruido_falado(texto):
            return marca(texto)
        if not (falas and falas[-1] == RUIDO_FALADO):
            falas.append(RUIDO_FALADO)
        return f' data-fala="{prefixo}{len(falas) - 1}"'

    partes: list[str] = []
    abertura = False
    # Níveis de título sem pular degrau (h1 → h2 → h3): leitor de tela navega pelos títulos.
    # Se o material só usa os níveis 2 e 3, eles viram h2 e h3 (e não h3 e h4).
    usados = sorted({min(max(b.nivel, 1), 3) for b in doc.blocos if b.tipo == "titulo"})
    degrau = {nv: k + 2 for k, nv in enumerate(usados)}
    nivel_q = min(max(degrau.values(), default=1) + 1, 6)       # o título de cada questão
    # cartões de questão só quando o material é mesmo uma lista (duas questões numeradas ou mais)
    modo_lista = sum(1 for b in doc.blocos if b.tipo == "paragrafo" and tipografia.numero_de_questao(b.texto)) >= 2
    estado = {"questao": False, "n": 0, "palavras": 0, "enunciado": ""}
    alts: list[tuple[str, str]] = []
    vfs: list[str] = []

    def fechar_alternativas():
        if alts:
            curtas = all(len(leitor_pdf.para_texto_simples(t)) <= 18 for _, t in alts)
            falado = "Alternativas. " + " ".join(f"{l}) {t}." for l, t in alts)
            partes.append(f'<ol class="alternativas{" curtas" if curtas else ""}"{marca(falado)}>'
                          + "".join(f'<li><span class="letra">{_esc(l)}</span><span>{tipografia.realcar(t)}</span></li>'
                                    for l, t in alts) + "</ol>")
            alts.clear()
        if vfs:
            falado = " ".join(f"Espaço para marcar: {t}." for t in vfs)
            partes.append(f'<ul class="vf"{marca(falado)}>'
                          + "".join(f'<li><span class="marcar" role="img" aria-label="espaço para marcar"></span>'
                                    f'<span>{tipografia.realcar(t)}</span></li>' for t in vfs) + "</ul>")
            vfs.clear()

    def fechar_questao():
        fechar_alternativas()
        if estado["questao"]:
            partes.append("</article>")
            estado["questao"] = False

    sequencia = _juntar_sequencias(doc.blocos)
    rotulos = rotulos_de_figura(sequencia)
    for i, b in enumerate(sequencia):
        if i in rotulos:                   # rótulo de desenho (eixo, "Tempo (s)"): mostra, mas não lê um por um
            partes.append(f'<p class="rotulo-figura"{marca_rotulos(i, rotulos[i])}>{tipografia.realcar(b.texto)}</p>')
            continue
        if b.tipo == "titulo":
            fechar_questao()
        elif b.tipo not in ("paragrafo", "lista"):
            fechar_alternativas()
        if b.tipo == "titulo" and b.nivel <= 2:
            if abertura:
                partes.append("</section>")
            partes.append('<section class="pagina">')
            abertura = True
            estado["palavras"] = 0
        elif not abertura:
            partes.append('<section class="pagina">')
            abertura = True

        if b.tipo == "titulo":
            n = degrau[min(max(b.nivel, 1), 3)]  # h1 é o título do documento
            partes.append(f"<h{n}{marca(b.texto)}>{_html(b.texto)}</h{n}>")
        elif b.tipo == "paragrafo":
            questao = tipografia.numero_de_questao(b.texto) if modo_lista else None
            # texto corrido comprido, sem títulos nem questões: uma parte a cada ~300 palavras, entre parágrafos
            tamanho = len(leitor_pdf.para_texto_simples(b.texto).split())
            if (not questao and not estado["questao"] and estado["palavras"] and estado["palavras"] + tamanho > 320):
                fechar_alternativas()
                partes.append("</section>")
                partes.append('<section class="pagina">')
                estado["palavras"] = 0
            estado["palavras"] += tamanho
            alt = tipografia.alternativa(b.texto) if (estado["questao"] or modo_lista) else None
            vf = tipografia.PARENTESES_VAZIO.match(b.texto) if (estado["questao"] or modo_lista) else None
            cx = tipografia.caixa(b.texto)
            if questao:
                fechar_questao()
                # cada questão é uma parte do "um pedaço por vez" (antes, uma prova de 10 questões era "Parte 1 de 1")
                # instrução curta antes da 1ª questão ("As questões numéricas devem…") vai junto dela (06/12)
                if abertura and (estado["n"] or estado["palavras"] > 60):
                    partes.append("</section>")
                    partes.append('<section class="pagina">')
                    estado["palavras"] = 0
                estado["n"] += 1
                num, enunciado = questao
                estado["enunciado"] = enunciado
                rotulo = f"q-{prefixo}{estado['n']}"
                partes.append(f'<article class="questao" aria-labelledby="{rotulo}">'
                              f'<h{nivel_q} class="q-cab" id="{rotulo}"><span class="q-nome">Questão</span> '
                              f'<span class="selo">{_esc(num)}</span></h{nivel_q}>'
                              f'<p{marca(f"Questão {int(num)}. {enunciado}")}>{tipografia.realcar(enunciado)}</p>')
                estado["questao"] = True
            elif alt and not vfs:
                alts.extend(tipografia.alternativas_na_linha(b.texto) or [alt])   # "A) … B) … C)" na mesma linha
            elif vf and not alts:
                vfs.append(vf.group(2))
            else:
                fechar_alternativas()
                if cx:
                    tipo, nome, resto = cx
                    mascote = ' com-mascote' if tipo == "dica" and _mascote() else ""
                    img = (f'<img class="mascote" src="{_mascote()}" alt="" width="56" height="56">' if mascote else "")
                    partes.append(f'<aside class="caixa caixa-{tipo}{mascote}"{marca(nome + ". " + resto)}>{img}'
                                  f'<p class="rotulo-caixa">{_esc(nome)}</p><p>{tipografia.realcar(resto)}</p></aside>')
                elif tipografia.so_formula(b.texto):
                    formula = tipografia.realcar(b.texto.strip().rstrip(".;,")).replace(
                        '<math class="conta"', '<math class="conta" display="block"', 1)
                    partes.append(f'<div class="equacao"{marca_trecho(b.texto)}>{formula}</div>')
                else:
                    partes.append(f"<p{marca_trecho(b.texto)}>{tipografia.realcar(b.texto)}</p>")
        elif b.tipo == "resposta":
            fechar_alternativas()
            linhas = min(max(b.nivel, 1), 12)
            partes.append(f'<div class="resposta" role="img" aria-label="Espaço para escrever a resposta"'
                          f'{marca("Espaço para escrever a resposta.")} style="--linhas:{linhas}"></div>')
        elif b.tipo == "lista":
            fechar_alternativas()
            letras = all(ITEM_LETRA.match(x) for x in b.itens)
            # itens que já trazem o número ("1. O tempo total…"): sem a bolinha na frente, para não ter dois marcadores
            numerados = all(re.match(r"^\(?\d{1,2}[.)]\s", x) for x in b.itens)
            if letras and (estado["questao"] or modo_lista) and all(tipografia.alternativa(x) for x in b.itens) \
                    and not (estado["questao"] and tipografia.pede_itens(estado["enunciado"], b.itens)):
                alts.extend(tipografia.alternativa(x) for x in b.itens)
                fechar_alternativas()
            else:
                classe = ' class="itens"' if letras or numerados else ""   # fora da f-string: Python 3.10 e 3.11 não aceitam \ ali
                falado = ("" if letras else "Lista. ") + ". ".join(b.itens)
                partes.append(f"<ul{classe}{marca(falado)}>"
                              + "".join(f"<li>{tipografia.realcar(x)}</li>" for x in b.itens) + "</ul>")
        elif b.tipo == "etapas":
            falado = " ".join(f"Passo {k}. {x}." for k, x in enumerate(b.itens, 1))
            partes.append(f'<ol class="etapas"{marca(falado)}>' + "".join(f"<li>{tipografia.realcar(x)}</li>" for x in b.itens) + "</ol>")
        elif b.tipo == "tabela":
            linhas_t = [x.split("\t") for x in b.itens]
            cab = max(0, min(b.nivel, len(linhas_t) - 1))
            topo, resto = linhas_t[:cab], linhas_t[cab:]
            nomes = topo[-1] if topo else []
            # o Ouvir lê linha por linha, dizendo o nome da coluna: "Bioma: Amazônia; Clima: equatorial"
            falado = "Tabela. " + " ".join(
                "; ".join(f"{nomes[k] if k < len(nomes) and nomes[k] else ''}{': ' if k < len(nomes) and nomes[k] else ''}{c}"
                          for k, c in enumerate(lin) if c) + "." for lin in resto)
            html_t = ['<div class="tabela-rolar" tabindex="0" role="region" aria-label="Tabela (dá para rolar para o lado)">'
                      f'<table{marca(falado)}>']
            if topo:
                html_t.append("<thead>" + "".join("<tr>" + "".join(f'<th scope="col">{tipografia.realcar(c)}</th>' for c in lin)
                                                  + "</tr>" for lin in topo) + "</thead>")
            html_t.append("<tbody>" + "".join(
                "<tr>" + "".join((f'<th scope="row">{tipografia.realcar(c)}</th>' if k == 0 else f"<td>{tipografia.realcar(c)}</td>")
                                 for k, c in enumerate(lin)) + "</tr>" for lin in resto) + "</tbody></table></div>")
            partes.append("".join(html_t))
        elif b.tipo == "quadro":
            rotulo = f"quadro-{prefixo}{i}"
            partes.append(
                f'<aside class="quadro" aria-labelledby="{rotulo}"{marca(b.texto + ". " + ". ".join(b.itens))}><h2 id="{rotulo}">{_esc(b.texto)}</h2>'
                + "<ul>" + "".join(f"<li>{tipografia.realcar(x)}</li>" for x in b.itens) + "</ul></aside>"
            )
        elif b.tipo == "imagem":
            com_cores = bool(b.arquivo_cores and b.cores_imagem)
            fonte = b.arquivo_cores if com_cores else b.arquivo
            legenda, legenda_falada = "", ""
            if com_cores:
                from .transformacoes import SIMBOLOS
                legenda = ('<p class="legenda-cores"><strong>Na imagem, cada cor ganhou um símbolo preto:</strong> '
                           + " ".join(f'<span><span class="simbolo" aria-hidden="true">{SIMBOLOS.get(c, "▬")}</span> {c}</span>'
                                        for c in b.cores_imagem) + "</p>")
                legenda_falada = (" Na imagem, cada cor tem um símbolo preto por cima: "
                                  + "; ".join(f"{FALA_SIMBOLOS.get(SIMBOLOS.get(c, ''), 'barra')} sobre o {c}"
                                              for c in b.cores_imagem) + ".")
            original = ('<details class="sem-simbolos"><summary>Ver a imagem sem os símbolos</summary>'
                        f'<img src="{_esc(b.arquivo)}" alt=""></details>') if com_cores else ""
            if com_cores and alternar_cores:
                original = ""
                fonte_html = (f'<img class="img-cores" src="{_esc(b.arquivo_cores)}" alt="{_esc(b.alt or "")}">'
                              f'<img class="img-original" src="{_esc(b.arquivo)}" alt="{_esc(b.alt or "")}">')
            else:
                fonte_html = None
            if b.alt:
                imagem_html = fonte_html or f'<img src="{_esc(fonte)}" alt="{_esc(b.alt)}">'
                partes.append(f'<figure{marca("Imagem: " + b.alt + legenda_falada)}>{imagem_html}'
                              f"{legenda}<figcaption>{_esc(b.alt)}</figcaption>{original}</figure>")
            else:
                imagem_html = fonte_html or f'<img src="{_esc(fonte)}" alt="">'
                partes.append(f'<figure{marca("Imagem sem descrição." + legenda_falada)}>{imagem_html}'
                              f'{legenda}<p class="pendente">Descrição da imagem pendente: aguarda o professor.</p>{original}</figure>')
            if pasta_imagens and pasta_saida:
                for arq in ([b.arquivo, b.arquivo_cores] if com_cores else [b.arquivo]):
                    destino = pasta_saida / arq
                    destino.parent.mkdir(parents=True, exist_ok=True)
                    if (pasta_imagens / arq).exists():
                        shutil.copyfile(pasta_imagens / arq, destino)
    fechar_questao()
    if abertura:
        partes.append("</section>")

    return chr(10).join(partes), falas


def para_html(doc: Documento, estilo: str = "padrao", manual: dict | None = None,
              pasta_imagens: Path | None = None, pasta_saida: Path | None = None,
              audio: bool = False, versao: str = "") -> str:
    if manual is None:
        from .regras import carregar_manual
        manual = carregar_manual()
    params = parametros_p2(manual)
    corpo, falas = _corpo(doc, audio, pasta_imagens, pasta_saida)
    partes = [corpo]

    # o texto da aula entra dentro de <script>: o "<" é trocado por um código, para ninguém fechar a tag
    falas_json = json.dumps(falas, ensure_ascii=False).replace("<", chr(92) + "u003c")

    tema = "amarelo" if estilo == "ampliada" else "creme"
    return f"""<!doctype html>
<html lang="pt-BR" data-tema="{tema}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(doc.titulo)}</title>
<style>{_css(estilo, params)}{CSS_AUDIO if audio else ""}</style>
</head>
<body>
<a class="pular" href="#conteudo">Pular para o conteúdo</a>
<main id="conteudo">
{_barra_ajustes(estilo)}
{_capa(doc)}
{BARRA_AUDIO if audio else ""}
{chr(10).join(partes)}
{COLOFAO}
</main>
{SCRIPT_AJUSTES.replace("__VERSAO__", versao or estilo).replace("__TEMA__", tema)}
{SCRIPT_AUDIO.replace("__FALAS__", falas_json) if audio else ""}
</body>
</html>
"""


# ---------- "Do meu jeito": uma página que junta as versões (pedido do time, 02/11) ----------
# Quem tem baixa visão E TDAH, por exemplo, não precisa escolher entre "Letras grandes" e "um pedaço por vez":
# liga as duas coisas na mesma página. Os ajustes ficam guardados no aparelho e valem para os próximos materiais.

AJUSTES_MEU_JEITO = [
    ("direto", "Texto mais direto", "frases curtas e palavras do dia a dia"),
    ("ouvir", "Ouvir em voz alta", "o navegador lê o texto, até as fórmulas"),
    ("passos", "Um pedaço por vez", "mostra uma parte de cada vez, com o caminho até o fim"),
    ("espaco", "Mais espaço", "mais espaço entre linhas, palavras e letras"),
    ("simbolos", "Símbolos sobre as cores", "cada cor das imagens ganha um símbolo"),
    ("grande", "Letra grande", "aumenta a letra e deixa em negrito"),
    ("contraste", "Alto contraste", "amarelo no fundo preto"),
    ("libras", "Libras (VLibras)", "um avatar traduz o texto para Libras; precisa de internet"),
]

CSS_MEU_JEITO = """
.meu-jeito { border:3px solid var(--borda); background:var(--quadro); padding:.6rem 1rem; margin:0 0 1.2rem; }
.meu-jeito legend { font-weight:700; padding:0 .3rem; }
.meu-jeito .opcoes { display:flex; flex-wrap:wrap; gap:.5rem 1.2rem; }
.meu-jeito label { display:inline-flex; gap:.4rem; align-items:center; min-height:44px; font-size:max(14pt, .8em); cursor:pointer; }
.meu-jeito input { width:max(24px, 1.2em); height:max(24px, 1.2em); accent-color:var(--destaque); flex:none; }
.meu-jeito .explica { font-size:max(14pt, .7em); margin:.3rem 0 0; }
body.espaco { line-height:2.1; word-spacing:.2em; letter-spacing:.04em; }
body.espaco p, body.espaco li { margin:1em 0; }
body.grande { font-weight:700; }
body:not(.simbolos) .img-cores, body:not(.simbolos) .legenda-cores { display:none; }
body.simbolos .img-original { display:none; }
body.passos section.pagina { display:none; }
body.passos section.pagina.atual { display:block; }
.navegar { display:none; gap:.8rem; align-items:center; flex-wrap:wrap; margin:1.5rem 0; padding:.6rem .8rem; border:3px solid var(--borda); background:var(--quadro); }
body.passos .navegar { display:flex; }
.navegar button { font:inherit; font-weight:700; min-height:44px; padding:.3rem .9rem; color:var(--texto); background:var(--fundo); border:3px solid var(--borda); cursor:pointer; }
.navegar button:disabled { opacity:.45; cursor:default; }
.navegar progress { flex:1; min-width:8rem; height:1.1rem; accent-color:var(--destaque); }
/* celular (07/12): a barra das partes fica presa embaixo da tela, à mão, mesmo numa questão comprida */
body.passos .navegar { position:sticky; bottom:0; z-index:4; margin-bottom:0; box-shadow:0 -4px 0 var(--fundo); }
body.passos section.pagina.atual { scroll-margin-top:1rem; }
body.passos section.pagina.atual:focus { outline:none; }
@media (max-width: 30rem) {
  body.passos .navegar { gap:.3rem; padding:.4rem .3rem; flex-wrap:nowrap; }
  body.passos .navegar button { padding:.3rem .4rem; white-space:nowrap; flex:none; }
  body.passos .navegar progress { display:none; }
  body.passos .navegar #onde { flex:1 1 auto; min-width:0; text-align:center; white-space:nowrap; }
  body.passos .navegar .longo { display:none; }
}
@media (min-width: 30.01rem) { .navegar .curto { display:none; } }
body:not(.ouvir) .barra-audio { display:none; }
"""

SCRIPT_MEU_JEITO = r"""<script>
(function () {
  var CHAVE = "prisma-meu-jeito", ESCALAS = [1, 1.15, 1.3, 1.5, 1.75];
  var FALAS = __FALAS__;
  var tem = __TEM__;
  var corpo = document.body, raiz = document.documentElement;
  var pref = {};
  try { pref = JSON.parse(localStorage.getItem(CHAVE)) || {}; } catch (e) { pref = {}; }
  // o painel do aluno manda os ajustes sugeridos pelo perfil: #ajustes=direto,ouvir (só na primeira vez)
  var m = /ajustes=([a-z,]+)/.exec(location.hash);
  if (m && !pref.escolhido) m[1].split(",").forEach(function (a) { pref[a] = true; });
  var caixas = document.querySelectorAll(".meu-jeito input[type=checkbox]");
  var atualSecao = 0;

  // VLibras (governo federal, gratuito): só carrega quando o aluno liga. Sem internet, avisa e segue.
  function ligarLibras() {
    if (document.getElementById("vlibras-js")) return;
    var caixa = document.createElement("div");
    caixa.setAttribute("vw", ""); caixa.className = "enabled";
    caixa.innerHTML = '<div vw-access-button class="active"></div><div vw-plugin-wrapper><div class="vw-plugin-top-wrapper"></div></div>';
    document.body.appendChild(caixa);
    var s = document.createElement("script");
    s.id = "vlibras-js"; s.src = "https://vlibras.gov.br/app/vlibras-plugin.js";
    s.onload = function () { try { new window.VLibras.Widget("https://vlibras.gov.br/app"); window.dispatchEvent(new Event("load")); } catch (e) { /* segue */ } };
    s.onerror = function () { var a = document.getElementById("aviso-libras"); if (a) a.textContent = "O VLibras precisa de internet. Conecte e ligue de novo."; };
    document.body.appendChild(s);
  }

  function visivel() { return document.getElementById(pref.direto && tem.direto ? "v-direto" : "v-padrao"); }
  function secoes() { return visivel().querySelectorAll("section.pagina"); }
  function mostrarSecao(i) {
    var s = secoes();
    atualSecao = Math.max(0, Math.min(i, s.length - 1));
    s.forEach(function (e, k) { e.classList.toggle("atual", k === atualSecao); });
    document.getElementById("ant").disabled = atualSecao === 0;
    document.getElementById("prox").disabled = atualSecao >= s.length - 1;
    document.getElementById("onde").textContent = "Parte " + (atualSecao + 1) + " de " + s.length;
    var barra = document.getElementById("caminho"); barra.max = s.length; barra.value = atualSecao + 1;
  }
  function aplicar() {
    ["direto", "ouvir", "passos", "espaco", "simbolos", "grande"].forEach(function (a) { corpo.classList.toggle(a, !!pref[a]); });
    if (pref.libras) ligarLibras();
    mostrarVLibras(!!pref.libras);
    document.getElementById("v-padrao").hidden = !!(pref.direto && tem.direto);
    if (tem.direto) document.getElementById("v-direto").hidden = !pref.direto;
    raiz.setAttribute("data-tema", pref.contraste ? "amarelo" : (pref.tema || "creme"));
    document.getElementById("tema").value = raiz.getAttribute("data-tema");
    var escala = pref.escala != null ? pref.escala : (pref.grande ? 2 : 0);
    raiz.style.setProperty("--escala", ESCALAS[escala]);
    document.getElementById("letra-menor").disabled = !(escala > 0);
    document.getElementById("letra-maior").disabled = escala >= ESCALAS.length - 1;
    caixas.forEach(function (c) { c.checked = !!pref[c.value]; });
    if (pref.passos) mostrarSecao(atualSecao);
    parar();
  }
  function salvar() { pref.escolhido = true; try { localStorage.setItem(CHAVE, JSON.stringify(pref)); } catch (e) { /* segue */ } aplicar(); }
  caixas.forEach(function (c) { c.addEventListener("change", function () {
    pref[c.value] = c.checked;
    if (c.value === "grande") pref.escala = c.checked ? 2 : 0;
    if (c.value === "contraste") pref.tema = c.checked ? "amarelo" : "creme";
    if (c.value === "direto" || c.value === "passos") atualSecao = 0;
    salvar();
  }); });
  document.getElementById("tema").addEventListener("change", function (e) { pref.tema = e.target.value; pref.contraste = e.target.value === "amarelo"; salvar(); });
  document.getElementById("letra-maior").addEventListener("click", function () { var a = pref.escala != null ? pref.escala : 0; pref.escala = Math.min(a + 1, ESCALAS.length - 1); salvar(); });
  document.getElementById("letra-menor").addEventListener("click", function () { var a = pref.escala != null ? pref.escala : 0; pref.escala = Math.max(a - 1, 0); salvar(); });
  // trocar de parte leva ao COMEÇO DA PARTE, não ao topo da página: no celular o topo é o quadro "Do meu jeito" e a
  // questão ficava uma tela inteira abaixo (07/12). O foco vai para a parte, para o leitor de tela começar dela.
  function irParaParte(i) {
    mostrarSecao(i);
    var s = secoes()[atualSecao];
    if (!s) return;
    if (atualSecao === 0) { window.scrollTo(0, 0); } else { s.scrollIntoView({ block: "start" }); }
    s.setAttribute("tabindex", "-1");
    try { s.focus({ preventScroll: true }); } catch (e) { s.focus(); }
  }
  document.getElementById("ant").addEventListener("click", function () { irParaParte(atualSecao - 1); });
  document.getElementById("prox").addEventListener("click", function () { irParaParte(atualSecao + 1); });

  // ---- ouvir: lê só a versão que está na tela (e só a parte aberta, no modo um pedaço por vez) ----
  var aviso = document.getElementById("aviso-audio");
  var tocando = false, rodada = 0, fila = [], pos = 0;
  function parar() { tocando = false; rodada++; if (window.speechSynthesis) speechSynthesis.cancel(); document.querySelectorAll(".lendo").forEach(function (e) { e.classList.remove("lendo"); }); pos = 0; if (aviso) aviso.textContent = ""; }
  function montarFila() {
    var area = pref.passos ? secoes()[atualSecao] : visivel();
    var chave = pref.direto && tem.direto ? "d" : "p";
    return Array.prototype.map.call(area.querySelectorAll("[data-fala]"), function (e) { return [e, FALAS[chave][parseInt(e.getAttribute("data-fala").slice(1), 10)]]; });
  }
  function ler(i) {
    if (!tocando) return;
    if (i >= fila.length) { parar(); return; }
    var id = ++rodada; pos = i;
    document.querySelectorAll(".lendo").forEach(function (e) { e.classList.remove("lendo"); });
    fila[i][0].classList.add("lendo"); fila[i][0].scrollIntoView({ block: "center" });
    var u = new SpeechSynthesisUtterance(fila[i][1]);
    u.lang = "pt-BR"; u.rate = parseFloat(document.getElementById("vel").value);
    u.onend = function () { if (tocando && id === rodada) ler(i + 1); };
    speechSynthesis.speak(u);
  }
  if (!("speechSynthesis" in window)) { aviso.textContent = "Este navegador não sabe ler em voz alta. Tente o Chrome ou o Edge."; }
  else {
    document.getElementById("ouvir").addEventListener("click", function () {
      if (speechSynthesis.paused) { speechSynthesis.resume(); aviso.textContent = ""; return; }
      if (!tocando) { fila = montarFila(); tocando = true; aviso.textContent = "Lendo em voz alta…"; ler(pos); }
    });
    document.getElementById("pausar").addEventListener("click", function () { speechSynthesis.pause(); aviso.textContent = "Pausado."; });
    document.getElementById("parar").addEventListener("click", parar);
    window.addEventListener("pagehide", function () { speechSynthesis.cancel(); });
  }
  aplicar();
})();
</script>"""


def para_html_combinado(doc: Documento, doc_direto: Documento | None, manual: dict | None = None,
                        pasta_imagens: Path | None = None, pasta_saida: Path | None = None,
                        extras: str = "") -> str:
    """Versão "Do meu jeito": a mesma aula, e cada aluno liga o que ajuda (texto direto, ouvir, um pedaço por vez,
    mais espaço, símbolos, letra grande, contraste). `extras` entra no fim da página (ex.: Libras)."""
    if manual is None:
        from .regras import carregar_manual
        manual = carregar_manual()
    params = parametros_p2(manual)
    padrao, falas_p = _corpo(doc, True, pasta_imagens, pasta_saida, "p", alternar_cores=True)
    direto, falas_d = ("", [])
    if doc_direto is not None:
        direto, falas_d = _corpo(doc_direto, True, pasta_imagens, pasta_saida, "d", alternar_cores=True)
    tem = {"direto": doc_direto is not None,
           "simbolos": any(b.tipo == "imagem" and b.arquivo_cores and b.cores_imagem for b in doc.blocos)}
    opcoes = []
    for chave, nome, explica in AJUSTES_MEU_JEITO:
        if chave in ("direto", "simbolos") and not tem[chave]:
            continue
        opcoes.append(f'<label title="{_esc(explica)}"><input type="checkbox" value="{chave}"> {_esc(nome)}</label>')
    falas = json.dumps({"p": falas_p, "d": falas_d}, ensure_ascii=False).replace("<", chr(92) + "u003c")
    return f"""<!doctype html>
<html lang="pt-BR" data-tema="creme">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(doc.titulo)} · do meu jeito</title>
<style>{_css("padrao", params)}{CSS_AUDIO}{CSS_MEU_JEITO}</style>
</head>
<body>
<a class="pular" href="#conteudo">Pular para o conteúdo</a>
<main id="conteudo">
<fieldset class="meu-jeito"><legend>Do meu jeito: ligue o que ajuda você</legend>
<div class="opcoes">{"".join(opcoes)}</div>
<p class="explica">Pode ligar quantos quiser. A escolha fica guardada neste aparelho para os próximos materiais.</p>
<p class="explica" id="aviso-libras" role="status"></p>
</fieldset>
{_barra_ajustes("padrao", libras=False)}
{_capa(doc)}
{BARRA_AUDIO}
<div id="v-padrao">
{padrao}
</div>
{f'<div id="v-direto" hidden>{chr(10)}{direto}{chr(10)}</div>' if doc_direto is not None else ""}
<nav class="navegar" aria-label="Partes do material">
<button type="button" id="ant" aria-label="Parte anterior"><span class="longo">Parte anterior</span><span class="curto" aria-hidden="true">← Anterior</span></button>
<progress id="caminho" max="1" value="1" aria-label="Quanto já foi"></progress>
<span id="onde" role="status"></span>
<button type="button" id="prox" aria-label="Próxima parte"><span class="longo">Próxima parte</span><span class="curto" aria-hidden="true">Próxima →</span></button>
</nav>
{extras}
{COLOFAO}
</main>
{SCRIPT_MEU_JEITO.replace("__FALAS__", falas).replace("__TEM__", json.dumps(tem))}
</body>
</html>
"""


# VLibras 7 (2026): botão em #vlibras-access-wrapper e avatar em #vlibras-app-root, fora da caixa [vw] antiga.
# Desligar fecha o avatar e esconde tudo; ligar mostra de novo sem baixar outra vez (06/11).
_JS_VLIBRAS = r"""
function partesDoVLibras() { return Array.prototype.slice.call(document.querySelectorAll("[vw], #vlibras-access-wrapper, #vlibras-app-root")); }
function abrirVLibras() {
  var w = window.VLibrasWidget;
  if (w && typeof w.open === "function") { w.open(); return; }
  var b = document.querySelector("[vw-access-button]"); if (b) b.click();
}
function mostrarVLibras(ligar) {
  if (!ligar) {
    var app = document.getElementById("vlibras-app-root"); if (app) app.dataset.active = "false";
    try { localStorage.removeItem("@vlibras-widget"); } catch (e) { /* segue */ }
  }
  partesDoVLibras().forEach(function (p) {
    p.hidden = !ligar;
    if (ligar) p.style.removeProperty("display"); else p.style.setProperty("display", "none", "important");
  });
}
"""
SCRIPT_AJUSTES = SCRIPT_AJUSTES.replace("<script>", "<script>" + _JS_VLIBRAS, 1)
SCRIPT_MEU_JEITO = SCRIPT_MEU_JEITO.replace("<script>", "<script>" + _JS_VLIBRAS, 1)
