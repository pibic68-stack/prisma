/* Plural certo, sem parênteses ("1 imagem", "3 imagens"): o Manual (P3) não aceita "imagem(ns)" (07/12).
   Fica aqui porque toda página carrega este arquivo primeiro. */
window.Prisma = window.Prisma || {};
window.Prisma.n = function (n, um, varios) { return n + " " + (n === 1 ? um : varios); };

/* Barra de acessibilidade do site.
   Carregar no <head> (sem defer): aplica as preferências salvas antes de desenhar a página.
   Coloque <div id="barra-acessibilidade"></div> logo no começo do <body>. */
(function () {
  var raiz = document.documentElement;
  var CHAVE = "prisma-acessibilidade";
  var ESCALAS = [1, 1.15, 1.3, 1.5];

  function ler() {
    try { return JSON.parse(localStorage.getItem(CHAVE)) || {}; } catch (e) { return {}; }
  }
  function salvar(p) {
    try { localStorage.setItem(CHAVE, JSON.stringify(p)); } catch (e) { /* navegador sem armazenamento: segue sem salvar */ }
  }

  var pref = ler();
  var sistemaReduz = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  var NOMES_SIM = { protanopia: "protanopia (não vê o vermelho)", deuteranopia: "deuteranopia (não vê o verde)",
    tritanopia: "tritanopia (confunde azul e amarelo)", acromatopsia: "acromatopsia (não vê cores)" };
  var MATRIZES = { // Machado et al., 2009 (as mesmas da demonstração da página inicial)
    protanopia: "0.152286 1.052583 -0.204868 0 0  0.114503 0.786281 0.099216 0 0  -0.003882 -0.048116 1.051998 0 0  0 0 0 1 0",
    deuteranopia: "0.367322 0.860646 -0.227968 0 0  0.280085 0.672501 0.047413 0 0  -0.011820 0.042940 0.968881 0 0  0 0 0 1 0",
    tritanopia: "1.255528 -0.076749 -0.178779 0 0  -0.078411 0.930809 0.147602 0 0  0.004733 0.691367 0.303900 0 0  0 0 0 1 0" };
  function avisoSimulacao(tipo) {
    if (!document.body) { document.addEventListener("DOMContentLoaded", function () { avisoSimulacao(tipo); }); return; }
    if (!document.getElementById("prisma-filtros-sim")) {
      var svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      svg.id = "prisma-filtros-sim"; svg.setAttribute("aria-hidden", "true"); svg.setAttribute("focusable", "false");
      svg.style.cssText = "position:absolute;width:0;height:0;overflow:hidden";
      svg.innerHTML = Object.keys(MATRIZES).map(function (k) {
        return '<filter id="prisma-sim-' + k + '"><feColorMatrix type="matrix" values="' + MATRIZES[k] + '"/></filter>';
      }).join("") + '<filter id="prisma-sim-acromatopsia"><feColorMatrix type="saturate" values="0"/></filter>';
      document.body.appendChild(svg);
    }
    var aviso = document.getElementById("aviso-simulacao");
    if (!tipo) { if (aviso) aviso.remove(); return; }
    if (!aviso) {
      aviso = document.createElement("div");
      aviso.id = "aviso-simulacao"; aviso.setAttribute("role", "status");
      document.body.insertBefore(aviso, document.body.firstChild);
    }
    aviso.innerHTML = "";
    var p = document.createElement("p");
    p.textContent = "Você está vendo a página como uma pessoa com " + NOMES_SIM[tipo] + " vê. " +
      "Isto serve para entender a barreira. Para quem é daltônico, use \u201cCores com sinais\u201d.";
    var b = document.createElement("button"); b.type = "button"; b.className = "botao"; b.textContent = "Voltar às cores normais";
    b.addEventListener("click", function () {
      pref.daltonismo = undefined; salvar(pref); aplicar();
      var sel = document.querySelector('[data-acao="daltonismo"]'); if (sel) sel.value = "";
    });
    aviso.appendChild(p); aviso.appendChild(b);
  }

  function aplicar() {
    raiz.style.setProperty("--escala", ESCALAS[pref.escala || 0]);
    pref.contraste ? raiz.setAttribute("data-contraste", "alto") : raiz.removeAttribute("data-contraste");
    pref.dislexia ? raiz.setAttribute("data-fonte", "dislexia") : raiz.removeAttribute("data-fonte");
    // 06/12: os 4 modos que trocavam poucas cores viraram "Cores com sinais" (ajuda quem é daltônico)
    // e "Ver como…" (simulador, para quem NÃO é daltônico entender). Preferência antiga vira "sinais".
    if (pref.daltonismo && pref.daltonismo !== "sinais" && pref.daltonismo.indexOf("simular-") !== 0) pref.daltonismo = "sinais";
    var simular = pref.daltonismo && pref.daltonismo.indexOf("simular-") === 0 ? pref.daltonismo.slice(8) : "";
    pref.daltonismo === "sinais" ? raiz.setAttribute("data-daltonismo", "sinais") : raiz.removeAttribute("data-daltonismo");
    simular ? raiz.setAttribute("data-simular", simular) : raiz.removeAttribute("data-simular");
    avisoSimulacao(simular);
    var reduzir = pref.movimento === undefined ? sistemaReduz : pref.movimento;
    reduzir ? raiz.setAttribute("data-movimento", "reduzido") : raiz.removeAttribute("data-movimento");
    document.dispatchEvent(new CustomEvent("prisma:movimento", { detail: { reduzido: reduzir } }));
  }
  aplicar();

  /* outros scripts perguntam aqui se devem animar */
  window.prismaMovimentoReduzido = function () {
    return raiz.getAttribute("data-movimento") === "reduzido";
  };

  function montar() {
    var alvo = document.getElementById("barra-acessibilidade");
    if (!alvo) return;
    alvo.outerHTML =
      '<section class="barra-acess" aria-label="Acessibilidade">' +
      '<div class="conteiner">' +
      '<p class="titulo-barra"><span data-icone="human"></span> Acessibilidade</p>' +
      '<div class="grupo" role="group" aria-label="Tamanho da letra">' +
      '<button type="button" data-acao="menor" aria-label="Diminuir letra">A−</button>' +
      '<button type="button" data-acao="maior" aria-label="Aumentar letra">A+</button>' +
      "</div>" +
      '<div class="grupo">' +
      '<button type="button" data-acao="contraste" aria-pressed="false" aria-label="Alto contraste"><span data-icone="invert"></span> <span class="longo">Alto contraste</span><span class="curto">Contraste</span></button>' +
      '<button type="button" data-acao="dislexia" aria-pressed="false" aria-label="Fonte para dislexia"><span data-icone="text-add"></span> <span class="longo">Fonte para dislexia</span><span class="curto">Dislexia</span></button>' +
      '<label class="cores"><span data-icone="colors-swatch"></span> <span class="longo">Cores</span><span class="curto">Cores</span>' +
      '<select data-acao="daltonismo" aria-label="Cores: sinais para daltonismo ou simulador">' +
      '<option value="">Cores padrão</option>' +
      '<option value="sinais">Cores com sinais (daltonismo)</option>' +
      '<optgroup label="Ver como um daltônico vê">' +
      '<option value="simular-protanopia">Ver como: protanopia</option>' +
      '<option value="simular-deuteranopia">Ver como: deuteranopia</option>' +
      '<option value="simular-tritanopia">Ver como: tritanopia</option>' +
      '<option value="simular-acromatopsia">Ver como: acromatopsia</option>' +
      "</optgroup></select></label>" +
      '<button type="button" data-acao="movimento" aria-pressed="false" aria-label="Pausar animações"><span data-icone="pause"></span> <span class="longo">Pausar animações</span><span class="curto">Pausar</span></button>' +
      '<button type="button" data-acao="libras" aria-pressed="false" aria-label="Libras: o VLibras traduz o site"><span data-icone="human-handsup"></span> <span class="longo">Libras</span><span class="curto">Libras</span></button>' +
      "</div></div></section>";
    var barra = document.querySelector(".barra-acess");
    if (window.aplicarIcones) window.aplicarIcones(barra);

    function sincronizar() {
      barra.querySelector('[data-acao="contraste"]').setAttribute("aria-pressed", !!pref.contraste);
      barra.querySelector('[data-acao="dislexia"]').setAttribute("aria-pressed", !!pref.dislexia);
      barra.querySelector('[data-acao="movimento"]').setAttribute("aria-pressed", window.prismaMovimentoReduzido());
      barra.querySelector('[data-acao="daltonismo"]').value = pref.daltonismo || "";
      barra.querySelector('[data-acao="libras"]').setAttribute("aria-pressed", !!pref.libras);
      barra.querySelector('[data-acao="menor"]').disabled = !(pref.escala > 0);
      barra.querySelector('[data-acao="maior"]').disabled = (pref.escala || 0) >= ESCALAS.length - 1;
    }

    barra.addEventListener("click", function (e) {
      var b = e.target.closest("button[data-acao]");
      if (!b) return;
      var acao = b.dataset.acao;
      if (acao === "maior") pref.escala = Math.min((pref.escala || 0) + 1, ESCALAS.length - 1);
      if (acao === "menor") pref.escala = Math.max((pref.escala || 0) - 1, 0);
      if (acao === "contraste") pref.contraste = !pref.contraste;
      if (acao === "dislexia") pref.dislexia = !pref.dislexia;
      if (acao === "movimento") pref.movimento = !window.prismaMovimentoReduzido();
      if (acao === "libras") pref.libras = !pref.libras;
      salvar(pref); aplicar(); sincronizar();
      if (acao === "libras") libras(pref.libras, true);
      anunciar(b);
    });
    barra.querySelector('[data-acao="daltonismo"]').addEventListener("change", function (e) {
      pref.daltonismo = e.target.value || undefined;
      salvar(pref); aplicar(); sincronizar();
      var opcao = e.target.selectedOptions[0];
      anunciarTexto("Cores: " + opcao.textContent);
      // na página inicial, a demonstração mostra a ficha para o mesmo tipo
      if (pref.daltonismo && pref.daltonismo.indexOf("simular-") === 0 && window.Prisma && Prisma.escolherNecessidade) Prisma.escolherNecessidade(pref.daltonismo.slice(8));
    });
    sincronizar();
    if (pref.libras) libras(true, false);
    // "Pausar animações" só aparece onde há o que pausar (pedido do time, 06/11)
    var botaoMov = barra.querySelector('[data-acao="movimento"]');
    function conferirAnimacao() { botaoMov.hidden = !temAnimacao(); }
    conferirAnimacao();
    window.addEventListener("load", function () { conferirAnimacao(); setTimeout(conferirAnimacao, 1500); });
  }

  /* A página tem animação? Olha a cena animada e o que tem animation no estilo. Com as animações pausadas, o
     estilo diz "none" para tudo; por isso a conta é feita um instante sem a pausa (a tela não chega a mudar). */
  function temAnimacao() {
    if (document.querySelector(".cena, [data-anima], .prisma-animado, canvas, video[autoplay]")) return true;
    if (document.getAnimations && document.getAnimations().length) return true;
    var pausado = raiz.getAttribute("data-movimento");
    if (pausado) raiz.removeAttribute("data-movimento");
    var achou = false, todos = document.body.getElementsByTagName("*");
    for (var i = 0; i < todos.length && !achou; i++) {
      if (todos[i].closest(".barra-acess")) continue;
      var nome = getComputedStyle(todos[i]).animationName;
      achou = !!nome && nome !== "none";
    }
    if (pausado) raiz.setAttribute("data-movimento", pausado);
    return achou;
  }

  /* Libras em todo o site (pedido do time, 04/11). O VLibras é do governo federal, gratuito, e traduz o texto da
     página para Libras com um avatar. Só carrega quando a pessoa liga (ninguém paga o peso do avatar sem usar), e a
     escolha vale para as próximas páginas. Sem internet, avisa e segue. Os sinais variam por região: o avatar
     ajuda, mas não substitui intérprete nem vídeo gravado por pessoa surda. */
  /* O VLibras 7 (2026) põe o botão em #vlibras-access-wrapper e o avatar em #vlibras-app-root, fora da caixa [vw]
     da versão antiga. Desligar fecha o avatar e esconde tudo; ligar de novo mostra sem baixar outra vez (06/11). */
  function partesDoVLibras() {
    return Array.prototype.slice.call(document.querySelectorAll("[vw], #vlibras-access-wrapper, #vlibras-app-root"));
  }
  function abrirVLibras() {
    var w = window.VLibrasWidget;
    if (w && typeof w.open === "function") { w.open(); return; }
    var b = document.querySelector("[vw-access-button]"); if (b) b.click();
  }
  function libras(ligar, abrir) {
    var caixa = document.querySelector("[vw]");
    if (!ligar) {
      var app = document.getElementById("vlibras-app-root");
      if (app) app.dataset.active = "false";
      try { localStorage.removeItem("@vlibras-widget"); } catch (e) { /* sem armazenamento: segue */ }
      partesDoVLibras().forEach(function (p) { p.hidden = true; p.style.setProperty("display", "none", "important"); });
      return;
    }
    if (caixa) {
      partesDoVLibras().forEach(function (p) { p.hidden = false; p.style.removeProperty("display"); });
      if (abrir) abrirVLibras();
      return;
    }
    caixa = document.createElement("div");
    caixa.setAttribute("vw", ""); caixa.className = "enabled";
    caixa.innerHTML = '<div vw-access-button class="active"></div><div vw-plugin-wrapper><div class="vw-plugin-top-wrapper"></div></div>';
    document.body.appendChild(caixa);
    var s = document.createElement("script");
    s.src = "https://vlibras.gov.br/app/vlibras-plugin.js";
    s.onload = function () {
      try {
        new window.VLibras.Widget("https://vlibras.gov.br/app");
        // o VLibras espera o "load" da página; aqui a página já carregou, então avisamos de novo
        if (document.readyState === "complete") window.dispatchEvent(new Event("load"));
        if (abrir) setTimeout(abrirVLibras, 800);
      } catch (e) { anunciarTexto("Não deu para abrir o VLibras agora."); }
    };
    s.onerror = function () { anunciarTexto("O VLibras precisa de internet. Conecte e ligue de novo."); };
    document.body.appendChild(s);
  }

  /* avisa o leitor de tela do que mudou */
  function anunciar(botao) {
    var estado = botao.hasAttribute("aria-pressed") ? (botao.getAttribute("aria-pressed") === "true" ? " ligado" : " desligado") : "";
    anunciarTexto((botao.getAttribute("aria-label") || botao.textContent.trim()) + estado);
  }
  function anunciarTexto(texto) {
    var vivo = document.getElementById("anuncio-acess");
    if (!vivo) {
      vivo = document.createElement("p");
      vivo.id = "anuncio-acess"; vivo.className = "so-leitor"; vivo.setAttribute("aria-live", "polite");
      document.body.appendChild(vivo);
    }
    vivo.textContent = texto;
  }

  /* menu do celular */
  function menuCelular() {
    var botao = document.querySelector(".menu-botao");
    var menu = document.getElementById("menu");
    if (!botao || !menu) return;
    botao.addEventListener("click", function () {
      var aberto = menu.classList.toggle("aberto");
      botao.setAttribute("aria-expanded", aberto);
    });
    menu.addEventListener("click", function (e) {
      if (e.target.closest("a")) { menu.classList.remove("aberto"); botao.setAttribute("aria-expanded", "false"); }
    });
    // Com letra grande ou fonte para dislexia, o menu não cabe ao lado da logo e passava por cima dela.
    // Mede de verdade: se não couber, usa o mesmo menu recolhido do celular.
    var topo = document.querySelector(".topo"), marca = topo && topo.querySelector(".marca");
    if (!topo || !marca) return;
    function ajustar() {
      topo.classList.remove("menu-compacto");
      var cab = topo.querySelector(".conteiner");
      if (getComputedStyle(botao).display !== "none") return;          // já está no modo celular
      var m = marca.getBoundingClientRect(), n = menu.getBoundingClientRect();
      if (cab.scrollWidth > cab.clientWidth + 1 || n.left < m.right + 8 || n.height > 80) topo.classList.add("menu-compacto");
    }
    ajustar();
    if ("ResizeObserver" in window) new ResizeObserver(ajustar).observe(topo);
    new MutationObserver(function () { requestAnimationFrame(ajustar); })
      .observe(raiz, { attributes: true, attributeFilter: ["style", "data-fonte"] });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(ajustar);
  }

  document.addEventListener("DOMContentLoaded", function () { montar(); menuCelular(); });
})();
