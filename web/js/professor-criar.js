/* Avaliar e criar (06/12): avaliador de materiais do professor, criar material e criar vídeo com a PRISMA.
   Tudo passa pelo professor: o pedido volta completo para ele revisar; o que a PRISMA cria entra como rascunho. */
(function () {
  "use strict";
  function el(tag, attrs, filhos) {
    var n = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "texto") n.textContent = attrs[k]; else if (k === "classe") n.className = attrs[k]; else n.setAttribute(k, attrs[k]);
    });
    (filhos || []).forEach(function (f) { if (f) n.appendChild(typeof f === "string" ? document.createTextNode(f) : f); });
    return n;
  }
  function virgula(n) { return String(n).replace(".", ","); }
  var turmas = [];

  // Seletor de turma que se atualiza sozinho (07/12): antes a lista era lida uma vez ao abrir o painel e a turma
  // criada depois só aparecia recarregando a página. Agora cada seletor escuta "prisma:turmas".
  function preencher(s) {
    var antes = s.value;
    while (s.firstChild) s.removeChild(s.firstChild);
    if (!turmas.length) s.appendChild(el("option", { value: "", texto: "Crie uma turma primeiro" }));
    turmas.forEach(function (t) { s.appendChild(el("option", { value: String(t.id), texto: t.nome })); });
    if (antes && turmas.some(function (t) { return String(t.id) === antes; })) s.value = antes;
  }
  function seletorTurma(id) {
    var s = el("select", { id: id, classe: "seletor-turma-criar" });
    preencher(s);
    return el("p", {}, [el("label", { "for": id, texto: "Turma " }), s]);
  }
  document.addEventListener("prisma:turmas", function (ev) {
    turmas = ev.detail || [];
    [].forEach.call(document.querySelectorAll(".seletor-turma-criar"), preencher);
  });

  // ---------- avaliador
  function avaliador() {
    var arq = el("input", { type: "file", id: "avaliar-arquivo", accept: ".pdf,.pptx,.txt,.md" });
    var ped = el("input", { type: "checkbox", id: "avaliar-ped", checked: "" });
    var botao = el("button", { type: "button", classe: "botao", texto: "Avaliar" });
    var saida = el("div", { classe: "resultado-avaliacao", "aria-live": "polite" });
    botao.addEventListener("click", function () {
      if (!arq.files.length) { saida.textContent = "Escolha um arquivo primeiro."; return; }
      saida.textContent = "Avaliando… (leva até um minuto com a conferência pedagógica)";
      botao.disabled = true;
      Prisma.api.avaliarMaterial(arq.files[0], ped.checked).then(function (r) { mostrarAvaliacao(saida, r, arq.files[0]); })
        .catch(function (e) { saida.textContent = e.message; }).then(function () { botao.disabled = false; });
    });
    return el("details", { classe: "cartao ferramenta", id: "avaliar-material", open: "" }, [
      el("summary", { texto: "Avaliar um material (antes de entregar)" }),
      el("p", { classe: "dica", texto: "O raio-x de material da PRISMA, sem limite, com nível de leitura, conferência pedagógica e histórico." }),
      el("label", { "for": "avaliar-arquivo", texto: "Material (PDF, PowerPoint ou texto)" }), arq,
      el("p", {}, [ped, el("label", { "for": "avaliar-ped", texto: " Conferência pedagógica com a IA (questão ambígua, resposta no enunciado)" })]),
      botao, saida]);
  }

  function mostrarAvaliacao(saida, r, arquivo) {
    saida.innerHTML = "";
    var rx = r.raiox;
    saida.appendChild(el("p", { classe: "nota-avaliacao" }, [el("strong", { texto: "Nota do material: " + rx.nota + " de 100." }),
      r.depois ? " Com as versões da PRISMA: " + r.depois.nota + " de 100." : ""]));
    if (r.depois && r.depois.nota > rx.nota) {
      var consertar = el("button", { type: "button", classe: "botao", texto: "Consertar com um clique: gerar as versões da PRISMA" });
      consertar.addEventListener("click", function () {
        var campo = document.getElementById("arquivo");
        if (campo && window.DataTransfer) {
          var dt = new DataTransfer(); dt.items.add(arquivo); campo.files = dt.files;
          campo.dispatchEvent(new Event("change", { bubbles: true }));
          campo.scrollIntoView({ block: "center" }); campo.focus();
          saida.appendChild(el("p", { role: "status", texto: "Pronto: o arquivo está em “Enviar material”. Escolha a turma e envie." }));
        }
      });
      saida.appendChild(consertar);
    }
    if (r.gabarito) saida.appendChild(el("p", { classe: "aviso" }, [el("strong", { texto: "Gabarito no material. " }), r.gabarito.aviso,
      el("br"), el("span", { classe: "dica", texto: "O que a PRISMA reconheceu como gabarito: " + r.gabarito.previa })]));
    if (r.comparacao) {
      var cp = r.comparacao;
      saida.appendChild(el("h4", { texto: "Desde a avaliação de " + cp.data_anterior + " (nota " + cp.nota_anterior + " → " + cp.nota + ")" }));
      saida.appendChild(el("ul", {}, [
        cp.resolvidos.length ? el("li", { texto: "✓ Resolvido: " + cp.resolvidos.join("; ") + "." }) : null,
        cp.novos.length ? el("li", { texto: "✗ Apareceu agora: " + cp.novos.join("; ") + "." }) : null,
        cp.continuam.length ? el("li", { texto: "Ainda falta: " + cp.continuam.join("; ") + "." }) : null,
        !cp.resolvidos.length && !cp.novos.length && !cp.continuam.length ? el("li", { texto: "Nada a corrigir nas duas avaliações." }) : null]));
    }
    if (r.tempo && r.tempo.questoes) saida.appendChild(el("p", {}, [el("strong", { texto: "Tempo para fazer: cerca de " + r.tempo.minutos + " minutos. " }), r.tempo.explicacao]));
    var ruins = rx.itens.filter(function (i) { return !i.ok && !i.nao_se_aplica; });
    if (ruins.length) {
      saida.appendChild(el("h4", { texto: "O que melhorar" }));
      saida.appendChild(el("ul", {}, ruins.map(function (i) {
        return el("li", {}, [el("strong", { texto: i.titulo + ": " }), i.detalhe + " ", el("em", { texto: i.como_corrigir })]);
      })));
    }
    var l = r.leitura || {};
    saida.appendChild(el("h4", { texto: "Nível de leitura" }));
    saida.appendChild(el("p", { texto: l.indice == null ? "Texto curto demais para medir." :
      "Índice " + l.indice + " de 100: " + l.faixa + ". Média de " + virgula(l.palavras_por_frase) + " palavras por frase." }));
    if (l.dificeis && l.dificeis.length) saida.appendChild(el("p", { texto: "Palavras que pedem explicação (glossário sugerido): " + l.dificeis.join(", ") + "." }));
    var p = r.pedagogica;
    if (p) {
      saida.appendChild(el("h4", { texto: "Conferência pedagógica (IA, confira)" }));
      if (p.objetivo) saida.appendChild(el("p", { texto: "Objetivo que a IA entendeu: " + p.objetivo }));
      saida.appendChild(p.achados.length ? el("ul", {}, p.achados.map(function (a) {
        return el("li", {}, [el("strong", { texto: a.tipo + ": " }), "“" + a.trecho + "”. " + a.sugestao]);
      })) : el("p", { texto: "Nenhum problema pedagógico encontrado." }));
      var b = p.bloom || {};
      if ((b.questoes || []).length) {
        var cont = b.contagem || {};
        var partes = Object.keys(cont).filter(function (k) { return cont[k]; }).map(function (k) { return cont[k] + " " + k; });
        saida.appendChild(el("p", {}, [el("strong", { texto: "Equilíbrio das questões (Bloom): " }), partes.join(", ") + ".",
          b.so_lembrar ? " Todas pedem lembrar ou entender: que tal uma questão de aplicar ou de criar?" : ""]));
      }
      if ((p.bncc || []).length) {
        saida.appendChild(el("p", {}, [el("strong", { texto: "Habilidades da BNCC sugeridas (confira no documento da BNCC): " })]));
        saida.appendChild(el("ul", {}, p.bncc.map(function (h) { return el("li", { texto: (h.codigo ? h.codigo + ": " : "(código a conferir) ") + h.descricao }); })));
      }
      if (p.atividade_concreta) saida.appendChild(el("p", {}, [el("strong", { texto: "Faça com as mãos (sugestão): " }), p.atividade_concreta]));
    } else if (r.pedagogica_erro) {
      saida.appendChild(el("p", { classe: "dica", texto: "A conferência pedagógica não saiu agora (" + r.pedagogica_erro + "). O resto do relatório vale." }));
    }
    if ((r.paginas || []).length) saida.appendChild(mapaPaginas(r.paginas));
    if (r.ordem && (r.ordem.prisma || []).length) saida.appendChild(ordemLeitura(r.ordem));
    if (r.historico && r.historico.length > 1) {
      saida.appendChild(el("h4", { texto: "Histórico deste material" }));
      saida.appendChild(el("ul", {}, r.historico.map(function (h) {
        return el("li", { texto: h.data + ": nota " + h.nota + (h.nota_depois != null ? " (com a PRISMA: " + h.nota_depois + ")" : "") });
      })));
    }
  }

  // V1: cada página com as marcas por cima; clicar mostra a dica. V2: ver como daltônico (filtros de cor).
  var FILTROS = { normal: "", protanopia: "0.567 0.433 0 0 0 0.558 0.442 0 0 0 0 0.242 0.758 0 0 0 0 0 1 0",
    deuteranopia: "0.625 0.375 0 0 0 0.7 0.3 0 0 0 0 0.3 0.7 0 0 0 0 0 1 0", tritanopia: "0.95 0.05 0 0 0 0 0.433 0.567 0 0 0 0.475 0.525 0 0 0 0 0 1 0",
    acromatopsia: "0.299 0.587 0.114 0 0 0.299 0.587 0.114 0 0 0.299 0.587 0.114 0 0 0 0 0 1 0" };
  function filtrosSvg() {
    if (document.getElementById("filtros-daltonismo-avaliador")) return null;
    var ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg");
    svg.setAttribute("id", "filtros-daltonismo-avaliador"); svg.setAttribute("aria-hidden", "true"); svg.setAttribute("width", "0"); svg.setAttribute("height", "0");
    svg.style.position = "absolute";
    Object.keys(FILTROS).forEach(function (k) {
      if (!FILTROS[k]) return;
      var f = document.createElementNS(ns, "filter"); f.setAttribute("id", "sim-" + k);
      var m = document.createElementNS(ns, "feColorMatrix"); m.setAttribute("type", "matrix"); m.setAttribute("values", FILTROS[k]);
      f.appendChild(m); svg.appendChild(f);
    });
    return svg;
  }
  function mapaPaginas(paginas) {
    var total = paginas.reduce(function (s, p) { return s + p.marcas.length; }, 0);
    var dica = el("p", { classe: "dica-mapa", role: "status", "aria-live": "polite", texto: "Toque numa marca para ver a dica." });
    var sel = el("select", { id: "sim-daltonismo" });
    [["normal", "Cores normais"], ["protanopia", "Protanopia (vermelho)"], ["deuteranopia", "Deuteranopia (verde)"],
     ["tritanopia", "Tritanopia (azul)"], ["acromatopsia", "Acromatopsia (sem cores)"]].forEach(function (o) {
      sel.appendChild(el("option", { value: o[0], texto: o[1] })); });
    var folhas = paginas.map(function (p) {
      var img = el("img", { src: p.imagem, alt: "Página " + p.pagina + " do material", classe: "pagina-mapa" });
      var marcas = p.marcas.map(function (m, k) {
        var b = el("button", { type: "button", classe: "marca-mapa marca--" + m.tipo, "aria-label": "Página " + p.pagina + ", marca " + (k + 1) + ": " + m.titulo,
          style: "left:" + m.x + "%;top:" + m.y + "%;width:" + Math.max(m.l, 3) + "%;height:" + Math.max(m.a, 2) + "%" });
        b.addEventListener("click", function () { dica.textContent = "Página " + p.pagina + ": " + m.titulo + ". " + m.dica; });
        return b;
      });
      return el("figure", { classe: "folha-mapa" }, [el("div", { classe: "folha-palco" }, [img].concat(marcas)),
        el("figcaption", { texto: "Página " + p.pagina + ": " + (p.marcas.length ? Prisma.n(p.marcas.length, "marca", "marcas") : "nada marcado") })]);
    });
    sel.addEventListener("change", function () {
      folhas.forEach(function (f) { f.querySelector("img").style.filter = sel.value === "normal" ? "" : "url(#sim-" + sel.value + ")"; });
    });
    return el("details", { classe: "mapa-paginas" }, [el("summary", { texto: "Mapa da página (" + Prisma.n(total, "marca", "marcas") + ")" }), filtrosSvg(),
      el("p", { classe: "dica", texto: "Laranja: letra pequena ou maiúsculas. Vermelho: pouco contraste. Azul: imagem para descrever. Feito sem IA." }),
      el("p", {}, [el("label", { "for": "sim-daltonismo", texto: "Ver como uma pessoa daltônica vê " }), sel]),
      dica].concat(folhas));
  }
  function ouvir(texto, botao) {
    if (!window.speechSynthesis) return;
    if (speechSynthesis.speaking) { speechSynthesis.cancel(); return; }
    var u = new SpeechSynthesisUtterance(texto.slice(0, 1500)); u.lang = "pt-BR"; speechSynthesis.speak(u);
  }
  function ordemLeitura(o) {
    var b1 = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno", texto: "Ouvir como o leitor de tela lê o arquivo" });
    var b2 = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno", texto: "Ouvir na ordem da PRISMA" });
    b1.addEventListener("click", function () { ouvir(o.crua); });
    b2.addEventListener("click", function () { ouvir(o.prisma.map(function (x) { return x.texto; }).join(". ")); });
    var fora = o.prisma.filter(function (x) { return x.fora_de_ordem; });
    return el("details", {}, [el("summary", { texto: "Ordem de leitura" + (o.fora_de_ordem ? " (" + Prisma.n(o.fora_de_ordem, "trecho", "trechos") + " fora do lugar)" : " (sem problema)") }),
      el("p", { classe: "dica", texto: "Quem usa leitor de tela ouve o arquivo na ordem em que ele foi gravado, que nem sempre é a ordem da página (colunas, caixas). Clique de novo para parar." }),
      el("p", {}, [b1, " ", b2]),
      fora.length ? el("ul", {}, fora.map(function (x) { return el("li", { texto: "Fora do lugar no arquivo: “" + x.texto + "”" }); }))
        : el("p", { texto: "A ordem do arquivo bate com a ordem da página." })]);
  }

  // ---------- criar material e criar vídeo
  var CAMPOS = [["assunto", "Assunto"], ["serie", "Série"], ["objetivo", "Objetivo da aula"], ["conceitos", "Conceitos que precisam aparecer (separe com vírgula)"],
    ["tamanho", "Tamanho"], ["formato", "Formato"], ["observacoes", "Observações"]];

  function criador(tipo) {
    var pref = "criar-" + tipo;
    var texto = el("textarea", { id: pref + "-texto", rows: "3",
      placeholder: tipo === "video" ? "Exemplo: um vídeo curto explicando como a chuva se forma, para o 5º ano." :
        "Exemplo: uma ficha sobre frações com pizza, para o 4º ano, com 3 questões." });
    var completar = el("button", { type: "button", classe: "botao", texto: "Completar o pedido" });
    var etapa2 = el("div", { "aria-live": "polite" });
    completar.addEventListener("click", function () {
      etapa2.textContent = "A PRISMA está completando o seu pedido…";
      completar.disabled = true;
      Prisma.api.criarPedido(tipo, texto.value, area.dataset.base || "").then(function (r) { revisar(tipo, etapa2, r); })
        .catch(function (e) { etapa2.textContent = e.message; }).then(function () { completar.disabled = false; });
    });
    var base = el("p", { classe: "aviso base-criar", hidden: "" });
    var area = el("details", { classe: "cartao ferramenta", id: pref }, [
      el("summary", { texto: tipo === "video" ? "Criar um vídeo curto com a PRISMA" : "Criar um material com a PRISMA" }), base,
      el("p", { classe: "dica", texto: tipo === "video" ?
        "Até 60 segundos, em cartões com desenho, narração e legenda. O roteiro também vira texto, nas versões de sempre." :
        "Até 2 páginas, com desenhos simples. A PRISMA confere com o próprio raio-x antes de entregar (nota 90 ou mais)." }),
      el("label", { "for": pref + "-texto", texto: "O que você quer? Escreva do seu jeito." }), texto, completar, etapa2]);
    area.usarBase = function (id, titulo, pedido) {        // "Criar a partir deste" (M3)
      area.dataset.base = id; base.hidden = false;
      base.textContent = "";
      base.appendChild(document.createTextNode("A partir do material: " + titulo + ". "));
      var tirar = el("button", { type: "button", classe: "botao botao--fantasma botao--pequeno", texto: "Não usar este material" });
      tirar.addEventListener("click", function () { delete area.dataset.base; base.hidden = true; });
      base.appendChild(tirar);
      texto.value = pedido; area.open = true; texto.focus();
    };
    return area;
  }

  function revisar(tipo, alvo, r) {
    alvo.innerHTML = "";
    var pref = "rev-" + tipo + "-";
    alvo.appendChild(el("h4", { texto: "Confira o pedido completo (você pode mudar tudo)" }));
    CAMPOS.forEach(function (c) {
      var v = r.pedido[c[0]];
      var campo = el("input", { id: pref + c[0], value: Array.isArray(v) ? v.join(", ") : (v || "") });
      alvo.appendChild(el("p", {}, [el("label", { "for": pref + c[0], texto: c[1] }), campo]));
    });
    // Faça com as mãos (M2, P7): sugerido no fundamental, o professor confirma
    var maos = el("input", { type: "checkbox", id: pref + "maos" });
    maos.checked = !!r.pedido.faca_com_as_maos;
    var ativ = el("input", { id: pref + "ativ", value: r.pedido.atividade_concreta || "" });
    if (tipo === "material") {
      alvo.appendChild(el("p", {}, [maos, el("label", { "for": pref + "maos", texto: " Incluir uma atividade com as mãos (material concreto)" })]));
      alvo.appendChild(el("p", {}, [el("label", { "for": pref + "ativ", texto: "Atividade sugerida (pode mudar)" }), ativ]));
    }
    if (r.supus.length) alvo.appendChild(el("p", { classe: "dica", texto: "A PRISMA supôs: " + r.supus.join("; ") + ". Confira." }));
    if (r.perguntas.length) alvo.appendChild(el("ul", { classe: "dica" }, r.perguntas.map(function (q) { return el("li", { texto: q }); })));
    if (r.nao_da.length) {
      alvo.appendChild(el("p", { classe: "aviso", texto: "Isto a PRISMA não faz: " + r.nao_da.join("; ") + "." }));
    }
    alvo.appendChild(seletorTurma(pref + "turma"));
    var gerar = el("button", { type: "button", classe: "botao", texto: "Confirmar e criar o rascunho" });
    var saida = el("div", { "aria-live": "polite" });
    gerar.addEventListener("click", function () {
      var pedido = {};
      CAMPOS.forEach(function (c) {
        var v = document.getElementById(pref + c[0]).value.trim();
        pedido[c[0]] = c[0] === "conceitos" ? v.split(",").map(function (x) { return x.trim(); }).filter(Boolean) : v;
      });
      if (tipo === "material") { pedido.faca_com_as_maos = maos.checked; pedido.atividade_concreta = maos.checked ? ativ.value.trim() : ""; }
      if (r.pedido.material_base) pedido.material_base = r.pedido.material_base;
      var turmaId = parseInt(document.getElementById(pref + "turma").value, 10);
      if (!turmaId) { saida.textContent = "Escolha uma turma (ou crie uma em Turmas e alunos)."; return; }
      saida.textContent = tipo === "video" ? "Escrevendo o roteiro e montando o vídeo…" : "Escrevendo, desenhando e conferindo com o raio-x… (até 2 minutos)";
      gerar.disabled = true;
      Prisma.api.criarGerar(tipo, pedido, turmaId).then(function (res) {
        var c = res.conferencia;
        saida.innerHTML = "";
        saida.appendChild(el("p", { role: "status" }, [el("strong", { texto: "Pronto: o rascunho está em “Seus materiais”. " }),
          "Nota no raio-x da PRISMA: " + c.nota + " de 100" + (c.tentativas && c.tentativas.length > 1 ? " (" + c.tentativas.length + " tentativas)." : ".")]));
        if ((c.libras_avisos || []).length) saida.appendChild(el("div", { classe: "aviso" }, [
          el("p", { texto: "A legenda pode ficar difícil para o avatar de Libras. Confira estas cenas antes de aprovar:" }),
          el("ul", {}, c.libras_avisos.map(function (a) { return el("li", { texto: a }); }))]));
        if ((c.cena_avisos || []).length) saida.appendChild(el("div", { classe: "aviso" }, [
          el("p", { texto: "A PRISMA consertou estas cenas sozinha. Assista e confira:" }),
          el("ul", {}, c.cena_avisos.map(function (a) { return el("li", { texto: a }); }))]));
        var ver = el("button", { type: "button", classe: "botao botao--secundario", texto: "Atualizar a lista de materiais" });
        ver.addEventListener("click", function () { location.reload(); });
        saida.appendChild(ver);
      }).catch(function (e) { saida.textContent = e.message; gerar.disabled = false; });
    });
    alvo.appendChild(gerar);
    alvo.appendChild(saida);
  }

  document.addEventListener("prisma:painel", function (ev) {
    if (!ev.detail || ev.detail.perfil !== "professor") return;
    var painel = document.getElementById("painel");
    var mat = criador("material"), vid = criador("video");
    var area = el("section", { classe: "area-criar", "aria-labelledby": "titulo-criar" }, [
      el("h2", { id: "titulo-criar", texto: "Avaliar e criar" }), avaliador(), mat, vid]);
    // "Criar a partir deste" no cartão de cada material (M3)
    document.addEventListener("prisma:criar-a-partir", function (e) {
      var d = e.detail || {}, alvo = d.tipo === "video" ? vid : mat;
      alvo.usarBase(d.id, d.titulo, d.pedido || "");
      alvo.scrollIntoView({ block: "start" });
    });
    Prisma.api.turmas().then(function (t) {
      turmas = t || [];
      [].forEach.call(document.querySelectorAll(".seletor-turma-criar"), preencher);
    }).catch(function () {});
    // dentro da aba "Criar e avaliar" (07/12); sem ela (outra página), no fim do painel como antes
    setTimeout(function () { (document.getElementById("area-criar") || painel).appendChild(area); }, 0);
  });
})();
