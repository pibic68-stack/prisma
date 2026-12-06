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

  function seletorTurma(id) {
    var s = el("select", { id: id });
    turmas.forEach(function (t) { s.appendChild(el("option", { value: String(t.id), texto: t.nome })); });
    return el("p", {}, [el("label", { "for": id, texto: "Turma " }), s]);
  }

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
    return el("details", { classe: "cartao ferramenta", open: "" }, [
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
    } else if (r.pedagogica_erro) {
      saida.appendChild(el("p", { classe: "dica", texto: "A conferência pedagógica não saiu agora (" + r.pedagogica_erro + "). O resto do relatório vale." }));
    }
    if (r.historico && r.historico.length > 1) {
      saida.appendChild(el("h4", { texto: "Histórico deste material" }));
      saida.appendChild(el("ul", {}, r.historico.map(function (h) {
        return el("li", { texto: h.data + ": nota " + h.nota + (h.nota_depois != null ? " (com a PRISMA: " + h.nota_depois + ")" : "") });
      })));
    }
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
      Prisma.api.criarPedido(tipo, texto.value).then(function (r) { revisar(tipo, etapa2, r); })
        .catch(function (e) { etapa2.textContent = e.message; }).then(function () { completar.disabled = false; });
    });
    return el("details", { classe: "cartao ferramenta" }, [
      el("summary", { texto: tipo === "video" ? "Criar um vídeo curto com a PRISMA" : "Criar um material com a PRISMA" }),
      el("p", { classe: "dica", texto: tipo === "video" ?
        "Até 60 segundos, em cartões com desenho, narração e legenda. O roteiro também vira texto, nas versões de sempre." :
        "Até 2 páginas, com desenhos simples. A PRISMA confere com o próprio raio-x antes de entregar (nota 90 ou mais)." }),
      el("label", { "for": pref + "-texto", texto: "O que você quer? Escreva do seu jeito." }), texto, completar, etapa2]);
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
      saida.textContent = tipo === "video" ? "Escrevendo o roteiro e montando o vídeo…" : "Escrevendo, desenhando e conferindo com o raio-x… (até 2 minutos)";
      gerar.disabled = true;
      Prisma.api.criarGerar(tipo, pedido, parseInt(document.getElementById(pref + "turma").value, 10)).then(function (res) {
        var c = res.conferencia;
        saida.innerHTML = "";
        saida.appendChild(el("p", { role: "status" }, [el("strong", { texto: "Pronto: o rascunho está em “Seus materiais”. " }),
          "Nota no raio-x da PRISMA: " + c.nota + " de 100" + (c.tentativas && c.tentativas.length > 1 ? " (" + c.tentativas.length + " tentativas)." : ".")]));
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
    var area = el("section", { classe: "area-criar", "aria-labelledby": "titulo-criar" }, [
      el("h2", { id: "titulo-criar", texto: "Avaliar e criar" }), avaliador(), criador("material"), criador("video")]);
    Prisma.api.turmas().then(function (t) { turmas = t || []; }).catch(function () {});
    setTimeout(function () { painel.appendChild(area); }, 0);
  });
})();
