/* Início e abas do painel do professor (07/12, decisão do Gabriel: "Início + abas").
   Antes: uma coluna só com quase 5 mil pixels, turmas no topo e "Avaliar e criar" no fim. Agora:
   - "Precisa de você": a fila do que falta conferir (rascunhos, imagens sem descrição, gabarito ou guia da IA,
     versões que não saíram), cada item com um botão que leva ao material;
   - 4 botões grandes: Enviar material, Criar com a PRISMA, Avaliar antes de entregar, Minhas turmas;
   - abas Materiais | Criar e avaliar | Turmas | Feedbacks: só a aba escolhida aparece.
   Este arquivo só ORGANIZA as áreas que professor.js e professor-criar.js já montam: não muda o que elas fazem. */
(function () {
  "use strict";
  function el(tag, attrs, filhos) {
    var n = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "texto") n.textContent = attrs[k];
      else if (k === "classe") n.className = attrs[k];
      else if (attrs[k] !== null && attrs[k] !== undefined) n.setAttribute(k, attrs[k]);
    });
    (filhos || []).forEach(function (f) { if (f) n.appendChild(typeof f === "string" ? document.createTextNode(f) : f); });
    return n;
  }

  var ABAS = [
    ["materiais", "Materiais", ["area-professor"]],
    ["criar", "Criar e avaliar", ["area-criar"]],
    ["turmas", "Turmas e alunos", ["area-turmas"]],
    ["feedbacks", "Feedbacks", ["area-feedbacks"]]
  ];
  var botoesAba = {}, paineis = {};

  function mostrar(id, foco) {
    ABAS.forEach(function (a) {
      var ativo = a[0] === id;
      botoesAba[a[0]].setAttribute("aria-selected", ativo ? "true" : "false");
      botoesAba[a[0]].tabIndex = ativo ? 0 : -1;
      paineis[a[0]].hidden = !ativo;
    });
    try { sessionStorage.setItem("prisma-aba-professor", id); } catch (e) { /* sem armazenamento: tudo bem */ }
    if (history.replaceState) history.replaceState(null, "", "#" + id);
    if (foco) botoesAba[id].focus();
  }

  function irPara(aba, depois) {
    mostrar(aba);
    paineis[aba].scrollIntoView({ block: "start" });
    if (depois) setTimeout(depois, 50);
  }

  // ---------- "Precisa de você" (a fila do que falta conferir)
  var caixaPrecisa;
  function itensPendentes(m) {
    var itens = [];
    var nome = m.titulo || m.material;
    if (m.estado === "processando") return itens;
    if (m.estado === "falhou") itens.push(nome + ": não saiu. Gere de novo ou apague.");
    var semAlt = (m.imagens || []).filter(function (i) { return !i.alt; }).length;
    if (m.estado === "rascunho" && semAlt) itens.push(nome + ": " + Prisma.n(semAlt, "imagem", "imagens") + " sem descrição.");
    var daIA = (m.imagens || []).filter(function (i) { return i.alt && i.origem === "ia"; }).length;
    if (m.estado === "rascunho" && daIA) itens.push(nome + ": " + Prisma.n(daIA, "descrição", "descrições") + " da IA para conferir.");
    var g = m.gabarito || {};
    if (m.estado === "rascunho" && (g.origem === "IA" || g.origem === "criação")) itens.push(nome + ": gabarito proposto pela IA para conferir.");
    if (m.estado === "rascunho" && m.gabarito_encontrado && !(m.escolhas || {}).separar_gabarito) itens.push(nome + ": o arquivo tem gabarito. Separar ou deixar?");
    if (m.estado === "rascunho" && (m.guia_familia || {}).origem === "ia") itens.push(nome + ": guia da família escrito pela IA.");
    if (m.estado === "rascunho" && (m.versoes || {}).estudo) itens.push(nome + ": kit de estudo para conferir.");
    var falhas = Object.keys(m.versoes || {}).filter(function (k) { var s = m.versoes[k].status; return s === "falhou" || s === "pendente_ia"; });
    if (falhas.length && m.estado !== "falhou") itens.push(nome + ": " + (falhas.length === 1 ? "1 versão não saiu." : falhas.length + " versões não saíram."));
    if (m.estado === "rascunho" && !itens.length) itens.push(nome + ": pronto para aprovar.");
    return itens;
  }
  function atualizarPrecisa(todos) {
    if (!caixaPrecisa) return;
    var grupos = todos.map(function (m) { return { m: m, itens: itensPendentes(m) }; }).filter(function (x) { return x.itens.length; });
    caixaPrecisa.textContent = "";
    var total = grupos.reduce(function (s, x) { return s + x.itens.length; }, 0);
    caixaPrecisa.appendChild(el("h2", { texto: total ? "Precisa de você (" + total + ")" : "Precisa de você" }));
    if (!grupos.length) {
      caixaPrecisa.appendChild(el("p", { texto: "Nada pendente. Os materiais publicados já estão com a turma." }));
      return;
    }
    caixaPrecisa.appendChild(el("ul", { classe: "lista-precisa" }, grupos.slice(0, 8).map(function (x) {
      var b = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno", texto: "Abrir" });
      b.addEventListener("click", function () {
        irPara("materiais", function () {
          var c = document.querySelector('[data-id="' + x.m.id + '"]');
          if (!c) return;
          var primeiro = c.querySelector(".passo:not(.passo--ok) details") || c.querySelector(".passo details");
          if (primeiro) primeiro.open = true;
          c.scrollIntoView({ block: "start" });
          var h = c.querySelector("h3"); if (h) h.focus();
        });
      });
      return el("li", {}, [el("ul", {}, x.itens.map(function (t) { return el("li", { texto: t }); })), b]);
    })));
    if (grupos.length > 8) caixaPrecisa.appendChild(el("p", { classe: "dica", texto: "E mais " + (grupos.length - 8) + " material(is) na aba Materiais." }));
  }

  document.addEventListener("prisma:materiais", function (ev) { atualizarPrecisa(ev.detail || []); });

  document.addEventListener("prisma:painel", function (ev) {
    if (ev.detail.perfil !== "professor") return;
    var painel = document.getElementById("painel");
    // a área de criar ganha o seu lugar (antes professor-criar.js punha no fim da página)
    if (!document.getElementById("area-criar")) painel.appendChild(el("section", { id: "area-criar", classe: "area-painel" }));
    var primeira = document.getElementById("area-turmas");

    caixaPrecisa = el("section", { classe: "precisa-de-voce cartao", "aria-live": "polite" }, [el("h2", { texto: "Precisa de você" }),
      el("p", { classe: "dica", texto: "Carregando os seus materiais…" })]);

    function atalho(icone, texto, dica, aba, depois) {
      var b = el("button", { type: "button", classe: "atalho" }, [el("span", { classe: "atalho-icone", "aria-hidden": "true", texto: icone }),
        el("span", { classe: "atalho-texto" }, [el("strong", { texto: texto }), el("span", { texto: dica })])]);
      b.addEventListener("click", function () { irPara(aba, depois); });
      return el("li", {}, [b]);
    }
    var atalhos = el("ul", { classe: "atalhos" }, [
      atalho("⇪", "Enviar material", "PDF, slides, texto, áudio ou vídeo", "materiais", function () {
        var a = document.getElementById("arquivo"); if (a) { a.scrollIntoView({ block: "center" }); a.focus(); } }),
      atalho("✎", "Criar com a PRISMA", "material ou vídeo curto, a partir de um pedido", "criar", function () {
        var d = document.getElementById("criar-material"); if (d) { d.open = true; d.scrollIntoView({ block: "start" }); var t = d.querySelector("textarea"); if (t) t.focus(); } }),
      atalho("✓", "Avaliar antes de entregar", "nota, mapa da página, tempo e gabarito", "criar", function () {
        var d = document.getElementById("avaliar-material"); if (d) { d.open = true; d.scrollIntoView({ block: "start" }); } }),
      atalho("☺", "Minhas turmas", "alunos, códigos e necessidades", "turmas")
    ]);

    var lista = el("div", { classe: "abas", role: "tablist", "aria-label": "Partes do painel" });
    ABAS.forEach(function (a, k) {
      var b = el("button", { type: "button", role: "tab", id: "aba-" + a[0], "aria-controls": "painel-" + a[0], classe: "aba", texto: a[1] });
      b.addEventListener("click", function () { mostrar(a[0]); });
      b.addEventListener("keydown", function (e) {            // setas mudam de aba (padrão de abas acessíveis)
        var i = k + (e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0);
        if (e.key === "Home") i = 0;
        if (e.key === "End") i = ABAS.length - 1;
        if (i !== k) { e.preventDefault(); mostrar(ABAS[(i + ABAS.length) % ABAS.length][0], true); }
      });
      botoesAba[a[0]] = b;
      lista.appendChild(b);
      var p = el("div", { role: "tabpanel", id: "painel-" + a[0], "aria-labelledby": "aba-" + a[0], classe: "painel-aba", tabindex: "-1" });
      a[2].forEach(function (id) { var area = document.getElementById(id); if (area) p.appendChild(area); });
      paineis[a[0]] = p;
    });
    var inicio = el("section", { classe: "inicio-professor", "aria-label": "Início" }, [caixaPrecisa, atalhos]);
    painel.insertBefore(inicio, primeira && primeira.parentNode === painel ? primeira : null);
    painel.appendChild(lista);
    ABAS.forEach(function (a) { painel.appendChild(paineis[a[0]]); });
    var pedida = (location.hash || "").slice(1), guardada = "";
    try { guardada = sessionStorage.getItem("prisma-aba-professor") || ""; } catch (e) { /* tudo bem */ }
    var valida = function (x) { return ABAS.some(function (a) { return a[0] === x; }); };
    mostrar(valida(pedida) ? pedida : valida(guardada) ? guardada : "materiais");
    // 07/12: link para "#criar" ou o botão voltar do navegador trocam só o endereço, sem recarregar a página
    window.addEventListener("hashchange", function () {
      var x = (location.hash || "").slice(1);
      if (valida(x)) mostrar(x);
    });
  });
})();
