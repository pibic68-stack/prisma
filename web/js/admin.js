/* Administração do PRISMA: IA, códigos de piloto e "começar do zero" (com cópia guardada).
   Só funciona no computador que roda o PRISMA, ou com a senha de administração (PRISMA_ADMIN_SENHA). */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var TAREFAS = { texto: "Texto (Leitura Fácil e conceitos)", imagem: "Imagens (descrição)", audio: "Áudio e vídeo (transcrição)" };
  var estado = null;
  var senha = "";
  try { senha = sessionStorage.getItem("prisma-admin") || ""; } catch (e) { /* sem armazenamento */ }

  function el(tag, attrs, filhos) {
    var n = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "texto") n.textContent = attrs[k];
      else if (k === "classe") n.className = attrs[k];
      else n.setAttribute(k, attrs[k]);
    });
    (filhos || []).forEach(function (f) { if (f) n.appendChild(typeof f === "string" ? document.createTextNode(f) : f); });
    return n;
  }

  function pedir(caminho, corpo) {
    var o = { credentials: "same-origin", headers: { "X-Prisma": "1" } };
    if (senha) o.headers["X-Prisma-Admin"] = senha;
    if (corpo !== undefined) { o.method = "POST"; o.headers["Content-Type"] = "application/json"; o.body = JSON.stringify(corpo); }
    return fetch(caminho, o).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (c) {
        if (!r.ok) { var e = new Error((c.detail && (c.detail.erro || c.detail)) || "Erro " + r.status); e.status = r.status; throw e; }
        return c;
      });
    });
  }

  function status(texto, erro) {
    $("status").textContent = texto || "";
    $("status").className = erro ? "erro" : "dica";
  }

  function data(ts) { return ts ? new Date(ts * 1000).toLocaleDateString("pt-BR") : "sem prazo"; }

  /* ---------- números ---------- */
  function desenharNumeros(d) {
    var ul = $("numeros");
    ul.textContent = "";
    [["Escolas", d.escolas], ["Professores", d.professores], ["Turmas", d.turmas], ["Alunos", d.alunos],
     ["Materiais", d.materiais], ["Publicados", d.publicados], ["Avaliações", d.avaliacoes]].forEach(function (p) {
      ul.appendChild(el("li", {}, [el("strong", { texto: String(p[1]) }), p[0]]));
    });
  }

  /* ---------- IA ---------- */
  function desenharIA(info) {
    var area = $("tarefas");
    area.textContent = "";
    var cat = info.catalogo;
    Object.keys(TAREFAS).forEach(function (t) {
      var atual = info.tarefas[t] || {};
      var sel = el("select", { id: "servico-" + t });
      if (t !== "texto") sel.appendChild(el("option", { value: "", texto: "A mesma do texto" }));
      else sel.appendChild(el("option", { value: "", texto: "Nenhuma (só versões sem IA)" }));
      Object.keys(cat).forEach(function (k) {
        var pode = t === "texto" || (t === "imagem" ? cat[k].modelo_imagem : cat[k].modelo_audio);
        if (pode) sel.appendChild(el("option", { value: k, texto: cat[k].nome }));
      });
      var escolhido = t === "texto" ? (atual.servico || "") : (info.tarefas.texto && atual.servico === info.tarefas.texto.servico ? "" : (atual.servico || ""));
      sel.value = escolhido;
      var modelo = el("input", { type: "text", id: "modelo-" + t, list: "modelos-" + t, value: escolhido || t === "texto" ? (atual.modelo || "") : "", placeholder: "nome do modelo (deixe vazio para o padrão)" });
      var lista = el("datalist", { id: "modelos-" + t });
      var buscar = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno", texto: "Buscar modelos" });
      var chave = el("input", { type: "password", id: "chave-" + t, autocomplete: "off" });
      var nota = el("p", { classe: "dica" });
      var caixaChave = el("div", {}, [el("label", { for: "chave-" + t, texto: "Chave" }), chave]);
      function atualizar() {
        var s = sel.value || (t !== "texto" ? $("servico-texto").value : "");
        var c = cat[s];
        nota.textContent = "";
        caixaChave.hidden = !c || !c.variavel_chave;
        if (!c) return;
        chave.placeholder = info.chaves[s] ? "já guardada; cole outra só para trocar" : "cole a chave aqui";
        nota.appendChild(document.createTextNode(c.nota + " "));
        nota.appendChild(el("a", { href: c.site, target: "_blank", rel: "noopener", texto: "Onde criar a chave" }));
        if (c.treina) nota.appendChild(el("span", { classe: "aviso-treina", texto: " Atenção: o plano grátis pode usar o conteúdo para treinar. Nunca envie dados reais de alunos." }));
        if (!modelo.value) modelo.placeholder = "padrão: " + (t === "texto" ? c.modelo : c["modelo_" + t]);
      }
      sel.addEventListener("change", function () { modelo.value = ""; atualizar(); });
      buscar.addEventListener("click", function () {
        var s = sel.value || $("servico-texto").value;
        if (!s) { status("Escolha o serviço primeiro.", true); return; }
        buscar.disabled = true;
        status("Perguntando ao serviço quais modelos a sua chave pode usar…");
        pedir("/api/admin/ia/modelos", { servico: s, chave: chave.value.trim() }).then(function (r) {
          lista.textContent = "";
          r.modelos.forEach(function (m) { lista.appendChild(el("option", { value: m })); });
          status(r.modelos.length + " modelos encontrados. Clique no campo do modelo para ver a lista.");
        }).catch(function (e) { status(e.message, true); }).then(function () { buscar.disabled = false; });
      });
      area.appendChild(el("div", { classe: "tarefa" }, [
        el("h3", { texto: TAREFAS[t] }),
        el("div", { classe: "linha" }, [
          el("div", {}, [el("label", { for: "servico-" + t, texto: "Serviço" }), sel]),
          el("div", {}, [el("label", { for: "modelo-" + t, texto: "Modelo" }), modelo, lista]),
          el("div", { style: "flex:0" }, [buscar])
        ]),
        caixaChave, nota
      ]));
      atualizar();
    });
    // IA reserva: entra quando a principal falha (por exemplo, Gemini com erro 503)
    var selR = el("select", { id: "servico-reserva" }, [el("option", { value: "", texto: "Nenhuma" })]);
    Object.keys(cat).forEach(function (k) { selR.appendChild(el("option", { value: k, texto: cat[k].nome })); });
    selR.value = info.reserva || "";
    var chaveR = el("input", { type: "password", id: "chave-reserva", autocomplete: "off", placeholder: "cole a chave só se ainda não estiver guardada" });
    var notaR = el("p", { classe: "dica", texto: "Quando a IA principal não responder (erro 503, limite do dia), o PRISMA tenta esta. A chave dela precisa estar guardada." });
    area.appendChild(el("div", { classe: "tarefa" }, [
      el("h3", { texto: "IA reserva (opcional)" }),
      el("div", { classe: "linha" }, [
        el("div", {}, [el("label", { for: "servico-reserva", texto: "Serviço" }), selR]),
        el("div", {}, [el("label", { for: "chave-reserva", texto: "Chave" }), chaveR])
      ]), notaR
    ]));
    if (!info.pode_gravar) {
      $("salvar-ia").disabled = true;
      area.appendChild(el("p", { classe: "erro", texto: "Neste site na nuvem, a IA é escolhida nas variáveis de ambiente do projeto. Veja docs/ia/trocar-de-ia.md." }));
    }
  }

  $("salvar-ia").addEventListener("click", function () {
    var tarefas = {}, chaves = {};
    Object.keys(TAREFAS).forEach(function (t) {
      var s = $("servico-" + t).value;
      tarefas[t] = { servico: s, modelo: $("modelo-" + t).value.trim() };
      var c = $("chave-" + t).value.trim();
      var dono = s || $("servico-texto").value;
      if (c && dono) chaves[dono] = c;
    });
    status("Salvando…");
    var reserva = $("servico-reserva") ? $("servico-reserva").value : "";
    if (reserva && $("chave-reserva").value.trim()) chaves[reserva] = $("chave-reserva").value.trim();
    pedir("/api/admin/ia", { tarefas: tarefas, chaves: chaves, reserva: reserva }).then(function (info) {
      estado.ia = info;
      desenharIA(info);
      status("Escolha salva. Vale a partir do próximo material. Use \"Testar agora\" para conferir.");
    }).catch(function (e) { status(e.message, true); });
  });

  $("testar-ia").addEventListener("click", function () {
    var ul = $("resultado-teste"), b = $("testar-ia");
    ul.textContent = "";
    b.disabled = true;
    status("Testando: um trecho de Leitura Fácil e uma imagem pequena. Pode levar até um minuto.");
    pedir("/api/admin/ia/testar", {}).then(function (r) {
      status(r.ok ? "A IA respondeu." : "Algo não respondeu. Veja abaixo.", !r.ok);
      if (r.erro) ul.appendChild(el("li", { classe: "erro", texto: r.erro }));
      (r.partes || []).forEach(function (p) {
        var nome = TAREFAS[p.tarefa] || p.tarefa;
        if (!p.ok) { ul.appendChild(el("li", { classe: "erro", texto: "✗ " + nome + ": " + p.erro })); return; }
        var extra = p.tarefa === "texto" ? (p.conceito_mantido ? " Manteve o conceito \"condensação\"." : " Perdeu o conceito \"condensação\".") : "";
        ul.appendChild(el("li", {}, [el("strong", { texto: "✓ " + nome + " em " + String(p.segundos).replace(".", ",") + " s." }),
          extra + " Resposta: \"" + p.amostra + "\""]));
      });
    }).catch(function (e) { status(e.message, true); }).then(function () { b.disabled = false; });
  });

  /* ---------- pilotos ---------- */
  function desenharPilotos(lista) {
    var area = $("lista-pilotos");
    area.textContent = "";
    if (!lista.length) { area.appendChild(el("p", { classe: "dica", texto: "Nenhum código criado ainda." })); return; }
    var corpo = el("tbody");
    lista.forEach(function (p) {
      corpo.appendChild(el("tr", {}, [el("td", {}, [el("code", { texto: p.codigo })]), el("td", { texto: p.descricao || "" }),
        el("td", { texto: p.usos + " de " + p.limite }), el("td", { texto: data(p.valido_ate) })]));
    });
    area.appendChild(el("table", {}, [el("thead", {}, [el("tr", {}, ["Código", "Para quem", "Contas criadas", "Vale até"].map(function (t) { return el("th", { texto: t }); }))]), corpo]));
  }
  $("criar-piloto").addEventListener("click", function () {
    pedir("/api/admin/pilotos", { quantidade: Number($("qtd-piloto").value) || 1, descricao: $("desc-piloto").value.trim() })
      .then(function (r) { desenharPilotos(r.pilotos); status(r.codigos.length + " código(s) criado(s): " + r.codigos.join(", ")); })
      .catch(function (e) { status(e.message, true); });
  });

  $("baixar-dados").addEventListener("click", function () {
    var o = { credentials: "same-origin", headers: {} };
    if (senha) o.headers["X-Prisma-Admin"] = senha;
    fetch("/api/admin/dados-piloto.csv", o).then(function (r) {
      if (!r.ok) throw new Error("Não consegui gerar a planilha (erro " + r.status + ").");
      return r.blob();
    }).then(function (b) {
      var a = document.createElement("a");
      a.href = URL.createObjectURL(b); a.download = "prisma-dados-piloto.csv";
      document.body.appendChild(a); a.click(); a.remove();
    }).catch(function (e) { status(e.message, true); });
  });

  /* ---------- zerar e cópias ---------- */
  function desenharArquivos(lista) {
    var area = $("lista-arquivos");
    area.textContent = "";
    if (!lista.length) { area.appendChild(el("p", { classe: "dica", texto: "Nenhuma cópia ainda." })); return; }
    var corpo = el("tbody");
    lista.forEach(function (a) {
      var ver = el("button", { type: "button", classe: "link", texto: "Ver" });
      ver.addEventListener("click", function () { verArquivo(a.nome); });
      corpo.appendChild(el("tr", {}, [el("td", { texto: a.quando }), el("td", { texto: a.motivo || "" }),
        el("td", { texto: a.professores + " professores, " + a.alunos + " alunos, " + a.materiais + " materiais, " + a.avaliacoes + " avaliações" }),
        el("td", {}, [ver])]));
    });
    area.appendChild(el("table", {}, [el("thead", {}, [el("tr", {}, ["Quando", "Motivo", "O que tinha", ""].map(function (t) { return el("th", { texto: t }); }))]), corpo]));
  }
  function verArquivo(nome) {
    pedir("/api/admin/arquivo/" + encodeURIComponent(nome)).then(function (r) {
      var area = $("detalhe-arquivo");
      area.textContent = "";
      area.appendChild(el("h3", { texto: "Cópia de " + r.quando }));
      var profs = r.lista_professores || [];
      area.appendChild(el("p", { texto: profs.length ? "Professores que tinham conta:" : "Nenhum professor tinha conta." }));
      if (profs.length) area.appendChild(el("ul", {}, profs.map(function (p) {
        return el("li", { texto: p.nome + " (" + p.email + "), plano " + (p.plano || "da escola") + (p.piloto ? ", piloto " + p.piloto : "") + ", desde " + p.criado });
      })));
      var esc = r.lista_escolas || [];
      if (esc.length) area.appendChild(el("ul", {}, esc.map(function (e) { return el("li", { texto: "Escola: " + e.nome + " (" + e.email + "), plano " + e.plano + " " + e.periodo }); })));
    }).catch(function (e) { status(e.message, true); });
  }
  $("zerar").addEventListener("click", function () {
    if ($("confirmar").value.trim().toUpperCase() !== "ZERAR") { status("Escreva ZERAR no campo de confirmação.", true); $("confirmar").focus(); return; }
    $("zerar").disabled = true;
    status("Guardando a cópia e zerando…");
    pedir("/api/admin/zerar", { confirmar: "ZERAR", motivo: $("motivo").value.trim(), limpar_cache: $("limpar-cache").checked })
      .then(function (r) { $("confirmar").value = ""; status("Pronto. A cópia foi guardada como " + r.arquivo + ". O PRISMA está vazio, com as contas de demonstração novas."); return carregar(); })
      .catch(function (e) { status(e.message, true); }).then(function () { $("zerar").disabled = false; });
  });

  /* ---------- começo ---------- */
  function carregar() {
    return pedir("/api/admin/estado").then(function (r) {
      estado = r;
      $("senha-admin-caixa").hidden = true;
      ["caixa-dados", "caixa-ia", "caixa-piloto", "caixa-zerar"].forEach(function (id) { $(id).hidden = false; });
      desenharNumeros(r.dados);
      desenharIA(r.ia);
      desenharPilotos(r.pilotos);
      desenharArquivos(r.arquivos);
    }).catch(function (e) {
      if (e.status === 403) { $("senha-admin-caixa").hidden = false; status(e.message, true); }
      else status(e.message, true);
    });
  }
  $("usar-senha").addEventListener("click", function () {
    senha = $("senha-admin").value;
    try { sessionStorage.setItem("prisma-admin", senha); } catch (e) { /* sem armazenamento */ }
    carregar();
  });
  carregar();
})();
