/* Área do professor: turmas e alunos (fictícios), envio de material, revisão e aprovação.
   Fluxo do Manual: nada chega ao aluno sem aprovação (P10.1); imagem sem descrição bloqueia (P4.1);
   perfil por necessidades de uma lista fechada, nunca diagnóstico (P10.2).
   Todo texto vindo do servidor entra com textContent (nunca innerHTML). */
(function () {
  var FIGURAS = {
    coracao: ["Coração", "heart"], sol: ["Sol", "sun"], lua: ["Lua", "moon"], raio: ["Raio", "zap"],
    trofeu: ["Troféu", "trophy"], livro: ["Livro", "book-open"], lampada: ["Lâmpada", "lightbulb"],
    carinha: ["Carinha feliz", "mood-happy"], casa: ["Casa", "home"]
  };
  var ESTADOS = { rascunho: ["etiqueta--sol", "Esperando a sua aprovação"], publicado: ["etiqueta--ok", "Publicado para a turma"],
    processando: ["etiqueta--sol", "Produzindo…"], falhou: ["etiqueta--erro", "Deu errado"] };
  var opcoes = { necessidades: {}, preferencias: {} };
  var turmas = [];
  var aviso, listaTurmas, listaMateriais, seletorTurma, estaOcupado = false, limiteMb = 0;
  // Modo do time (05/11): só o time vê os detalhes da IA (ocupada, tentativas, modelo). Para quem usa, a produção
  // mostra a etapa e uma frase calma; o detalhe fica no diário (Administração, "Últimos problemas").
  var modoTime = false;
  try { modoTime = localStorage.getItem("prisma-modo-time") === "1"; } catch (e) { /* segue */ }
  Prisma.api.saude().then(function (s) {
    if (s.detalhes_tecnicos) modoTime = true;
    if (modoTime) document.querySelectorAll(".so-time").forEach(function (n) { n.hidden = false; });
    limiteMb = s.limite_envio_mb || 0;
    var dica = document.getElementById("dica-arquivo");
    if (dica && limiteMb && limiteMb < 10) dica.textContent += " Neste site público, cada arquivo pode ter até " + String(limiteMb).replace(".", ",") + " MB.";
  }).catch(function () { /* sem limite conhecido */ });

  function el(tag, attrs, filhos) {
    var n = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "texto") n.textContent = attrs[k];
      else if (k === "classe") n.className = attrs[k];
      else if (k.indexOf("on") === 0) n.addEventListener(k.slice(2), attrs[k]);
      else n.setAttribute(k, attrs[k]);
    });
    (filhos || []).forEach(function (f) { if (f) n.appendChild(typeof f === "string" ? document.createTextNode(f) : f); });
    return n;
  }
  // window.icone() devolve o SVG pronto (texto fixo do próprio site, não vem do servidor)
  function icone(nome) { var s = document.createElement("span"); s.innerHTML = window.icone(nome); return s; }

  function avisar(texto, tipo) {
    aviso.textContent = "";
    if (texto) aviso.appendChild(el("p", { classe: tipo === "erro" ? "erro" : "dica", texto: texto }));
  }

  var contador = 0;
  function caixas(nome, mapa, marcadas) {
    return Object.keys(mapa).map(function (chave) {
      var id = "c" + (++contador);
      var input = el("input", { type: "checkbox", id: id, name: nome, value: chave });
      input.checked = (marcadas || []).indexOf(chave) >= 0;
      return el("div", { classe: "lembrar" }, [input, el("label", { for: id, texto: mapa[chave] })]);
    });
  }
  function marcadas(form, nome) {
    return Array.prototype.map.call(form.querySelectorAll('input[name="' + nome + '"]:checked'), function (i) { return i.value; });
  }
  function rotulos(lista, mapa) {
    return lista.length ? lista.map(function (k) { return mapa[k] || k; }).join(", ") : "nenhuma marcada";
  }

  /* ---------------- turmas e alunos ---------------- */

  function cartaoAluno(a) {
    var figuras = el("ol", { classe: "figuras-cartao", "aria-label": "Senha de figurinhas, em ordem" },
      a.figuras.map(function (f, i) {
        var info = FIGURAS[f] || [f, "heart"];
        return el("li", {}, [icone(info[1]), el("span", { texto: (i + 1) + "ª " + info[0] })]);
      }));
    var editar = el("details", {}, [el("summary", { texto: "Mudar necessidades" })]);
    var form = el("form", { classe: "form-aluno-editar" },
      caixas("necessidade", opcoes.necessidades, a.necessidades).concat(caixas("preferencia", opcoes.preferencias, a.preferencias)));
    form.appendChild(el("button", { type: "submit", classe: "botao botao--secundario botao--pequeno", texto: "Salvar" }));
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      Prisma.api.mudarAluno(a.id, { necessidades: marcadas(form, "necessidade"), preferencias: marcadas(form, "preferencia") })
        .then(function () { avisar("Necessidades de " + a.apelido + " salvas."); return carregarTurmas(); })
        .catch(function (e) { avisar(e.message, "erro"); });
    });
    editar.appendChild(form);
    var remover = el("button", { type: "button", classe: "botao botao--fantasma botao--pequeno", texto: "Remover aluno" });
    remover.addEventListener("click", function () {
      if (!confirm("Remover " + a.apelido + "? O cartão e o código da família deixam de funcionar.")) return;
      Prisma.api.apagarAluno(a.id).then(function () { avisar(a.apelido + " foi removido."); return carregarTurmas(); })
        .catch(function (e) { avisar(e.message, "erro"); });
    });
    return el("li", { classe: "cartao cartao-aluno" }, [
      el("h4", { texto: a.apelido }),
      el("p", {}, [el("strong", { texto: "Aprende melhor com: " }), rotulos(a.necessidades.concat(a.preferencias),
        Object.assign({}, opcoes.necessidades, opcoes.preferencias))]),
      el("p", { texto: "Senha de figurinhas do aluno:" }), figuras,
      el("p", {}, [el("strong", { texto: "Código da família: " }), el("span", { classe: "codigo", texto: a.codigo_familia })]),
      editar, remover
    ]);
  }

  function formNovoAluno(t) {
    var id = "apelido-" + t.id;
    var form = el("form", { classe: "form-novo-aluno" }, [
      el("div", { classe: "campo" }, [
        el("label", { for: id, texto: "Apelido fictício do aluno" }),
        el("p", { classe: "dica", texto: "Nunca use o nome real. Por exemplo: Aluno A." }),
        el("input", { type: "text", id: id, maxlength: "30", autocomplete: "off" })
      ]),
      el("fieldset", { classe: "campo" }, [el("legend", { texto: "Como ele aprende melhor" })]
        .concat(caixas("necessidade", opcoes.necessidades)).concat(caixas("preferencia", opcoes.preferencias))),
      el("button", { type: "submit", classe: "botao botao--secundario" }, [icone("plus"), " Adicionar aluno"])
    ]);
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var apelido = form.querySelector("#" + id).value.trim();
      Prisma.api.novoAluno(t.id, { apelido: apelido, necessidades: marcadas(form, "necessidade"), preferencias: marcadas(form, "preferencia") })
        .then(function (a) { avisar(a.apelido + " entrou na turma. Entregue o cartão com a senha e o código."); return carregarTurmas(); })
        .catch(function (e) { avisar(e.message, "erro"); });
    });
    return form;
  }

  // Muitas figurinhas erradas trancam a turma por 15 minutos (proteção da senha curta). O professor destrava (10/12).
  function botaoDestravar(t) {
    var b = el("button", { type: "button", classe: "botao botao--secundario" }, ["Destravar a entrada da turma"]);
    b.addEventListener("click", function () {
      b.disabled = true;
      Prisma.api.destravarTurma(t.id)
        .then(function () { avisar("Pronto. Os alunos de " + t.nome + " já podem entrar de novo."); },
              function (e) { avisar(e.message || "Não deu para destravar agora. Tente de novo.", "erro"); })
        .then(function () { b.disabled = false; });
    });
    return el("p", {}, [b]);
  }

  function desenharTurmas() {
    listaTurmas.textContent = "";
    if (!turmas.length) listaTurmas.appendChild(el("li", { classe: "dica", texto: "Você ainda não tem turmas. Crie a primeira abaixo." }));
    turmas.forEach(function (t) {
      listaTurmas.appendChild(el("li", { classe: "cartao turma" }, [
        el("h3", { texto: t.nome }),
        el("p", {}, [el("strong", { texto: "Código da turma: " }), el("span", { classe: "codigo", texto: t.codigo })]),
        el("p", { classe: "dica", texto: "O aluno entra com este código e com a senha de figurinhas dele." }),
        botaoDestravar(t),
        el("ul", { classe: "lista-alunos" }, t.alunos.map(cartaoAluno)),
        el("details", {}, [el("summary", { texto: "Adicionar aluno nesta turma" }), formNovoAluno(t)])
      ]));
    });
    // seletor de turma do envio de material
    var escolhida = seletorTurma.value;          // a escolha não se perde quando a lista é redesenhada (07/12)
    seletorTurma.textContent = "";
    if (!turmas.length) seletorTurma.appendChild(el("option", { value: "", texto: "Crie uma turma primeiro" }));
    turmas.forEach(function (t) { seletorTurma.appendChild(el("option", { value: String(t.id), texto: t.nome + " (" + t.alunos.length + (t.alunos.length === 1 ? " aluno)" : " alunos)") })); });
    if (escolhida && turmas.some(function (t) { return String(t.id) === escolhida; })) seletorTurma.value = escolhida;
  }

  function carregarTurmas() {
    return Prisma.api.turmas().then(function (lista) {
      turmas = lista; desenharTurmas();
      // avisa quem mostra turmas fora daqui (Avaliar e criar): turma nova, renomeada ou apagada aparece sem recarregar (07/12)
      document.dispatchEvent(new CustomEvent("prisma:turmas", { detail: lista }));
    })
      .catch(function (e) { avisar(e.message, "erro"); });
  }

  function montarTurmas(area) {
    listaTurmas = el("ul", { classe: "lista-turmas" });
    var nomeId = "nome_turma";
    var form = el("form", { classe: "cartao form-nova-turma" }, [
      el("div", { classe: "campo" }, [el("label", { for: nomeId, texto: "Nome da nova turma" }),
        el("input", { type: "text", id: nomeId, maxlength: "60", placeholder: "5º ano A" })]),
      el("button", { type: "submit", classe: "botao botao--secundario" }, [icone("plus"), " Criar turma"])
    ]);
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      Prisma.api.novaTurma(form.querySelector("#" + nomeId).value).then(function (t) {
        form.reset();
        avisar("Turma criada. O código dela é " + t.codigo + ".");
        return carregarTurmas();
      }).catch(function (e) { avisar(e.message, "erro"); });
    });
    area.appendChild(el("h2", { texto: "Minhas turmas" }));
    area.appendChild(listaTurmas);
    area.appendChild(form);
  }

  /* ---------------- acompanhar a produção (ao vivo) ---------------- */
  // Enquanto o servidor trabalha, pergunta a cada segundo em que etapa está, quanto a IA demorou
  // e se ela precisou tentar de novo. Assim, na apresentação, ninguém fica olhando para um botão parado.
  var producao;           // <section> única, reaproveitada a cada envio

  function caixaProducao() {
    if (producao) return producao;
    producao = el("section", { classe: "cartao producao", "aria-labelledby": "titulo-producao", hidden: "" });
    producao.appendChild(el("h3", { id: "titulo-producao", texto: "Acompanhar a produção" }));
    producao.appendChild(el("p", { classe: "producao-etapa", role: "status", "aria-live": "polite" }));
    producao.appendChild(el("progress", { max: "1", value: "0", "aria-labelledby": "titulo-producao" }));
    producao.appendChild(el("p", { classe: "producao-numeros dica" }));
    producao.appendChild(el("p", { classe: "producao-alerta", hidden: "" }));
    var d = el("details", { open: "" }, [el("summary", { texto: "O que aconteceu até agora" }), el("ol", { classe: "producao-diario" })]);
    producao.appendChild(d);
    if (!modoTime) { producao.querySelector(".producao-numeros").hidden = true; d.hidden = true; }
    return producao;
  }

  // Para quem usa: nada de "erro 503", "falhou", "modelo reserva". A produção continua sozinha.
  function etapaAmigavel(t) {
    if (modoTime || !t) return t;
    if (/falhou|ocupad|erro|reserva|tentativa|não respondeu/i.test(t)) return "Ainda trabalhando no material. Falta pouco.";
    return t.replace(/\s*\d+ pedido\(s\) à IA/, "").replace(/: pedido \d+ de \d+ pronto\./, "…");
  }

  function segundos(s) { s = Math.round(s || 0); return s < 60 ? s + " s" : Math.floor(s / 60) + " min " + (s % 60) + " s"; }
  function decimal(n) { return String(n).replace(".", ","); }

  function desenharProducao(p) {
    var c = caixaProducao();
    var etapa = p.terminou && !p.erro ? "Pronto em " + segundos(p.segundos) + "."
      : etapaAmigavel(p.etapa) + (p.passos && !p.terminou ? " (" + Math.min(p.passo, p.passos) + " de " + p.passos + ")" : "");
    var alvo = c.querySelector(".producao-etapa");
    if (alvo.textContent !== etapa) alvo.textContent = etapa;
    var barra = c.querySelector("progress");
    if (p.terminou) { barra.max = 1; barra.value = 1; }
    else if (p.passos) { barra.max = p.passos; barra.value = Math.min(p.passo, p.passos); }
    else barra.removeAttribute("value");           // sem passos: barra "andando"
    var ia = p.ia || {}, partes = ["Tempo: " + segundos(p.segundos)];
    if (ia.pedidos) partes.push("IA: " + Prisma.n(ia.pedidos, "pedido", "pedidos") + ", média de " + decimal(ia.media) + " s cada");
    if (ia.guardadas) partes.push(Prisma.n(ia.guardadas, "resposta", "respostas") + " da IA já estavam guardadas (sem esperar)");
    if (ia.tentativas_extras) partes.push(Prisma.n(ia.tentativas_extras, "nova tentativa", "novas tentativas") + " porque o Google estava ocupado");
    if (ia.falhas) partes.push(Prisma.n(ia.falhas, "pedido", "pedidos") + " sem resposta");
    if (ia.modelo) partes.push("modelo " + ia.modelo);
    c.querySelector(".producao-numeros").textContent = partes.join(". ") + ".";
    var lista = c.querySelector(".producao-diario");
    lista.textContent = "";
    (p.diario || []).forEach(function (d) {
      lista.appendChild(el("li", { classe: "diario--" + d.tipo }, [el("span", { classe: "diario-tempo", texto: segundos(d.s) }), " " + d.texto]));
    });
    lista.scrollTop = lista.scrollHeight;        // o mais recente sempre à vista
    var ultimo = (p.diario || []).length ? p.diario[p.diario.length - 1].s : 0;
    var alerta = c.querySelector(".producao-alerta");
    var parado = !p.terminou && p.segundos - ultimo > 40;
    alerta.hidden = !parado;
    alerta.classList.toggle("calmo", !modoTime);
    if (parado) alerta.textContent = modoTime
      ? "A IA está demorando para responder. Isso acontece quando o Google está ocupado. A PRISMA tenta de novo sozinha."
      : "Ainda trabalhando. Materiais com muitas páginas ou imagens levam alguns minutos. Pode seguir com outra coisa: o material aparece em Seus materiais quando ficar pronto.";
  }

  // Liga o acompanhamento para uma chamada da API. `fazer(codigo)` devolve a Promise da chamada.
  function acompanhar(titulo, fazer) {
    var codigo = "p" + Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
    var c = caixaProducao();
    c.hidden = false;
    c.querySelector("h3").textContent = titulo;
    desenharProducao({ etapa: "Enviando…", passo: 0, passos: 0, segundos: 0, diario: [], ia: {} });
    var inicio = Date.now(), ativo = true;
    function perguntar() {
      if (!ativo) return;
      Prisma.api.progresso(codigo).then(function (p) {
        if (!ativo) return;
        if (!p.segundos) p.segundos = (Date.now() - inicio) / 1000;
        desenharProducao(p);
      }).catch(function () { /* segue tentando */ }).then(function () { if (ativo) setTimeout(perguntar, 1000); });
    }
    setTimeout(perguntar, 600);
    // O servidor pode responder na hora ("processando") e seguir em segundo plano: aí esperamos o fim pelo progresso.
    function esperarFim(id) {
      return new Promise(function (ok, falha) {
        var limite = Date.now() + 40 * 60 * 1000;
        (function ver() {
          Prisma.api.progresso(codigo).then(function (p) {
            if (p.terminou) {
              ativo = false;
              desenharProducao(p);
              if (p.erro) falha(new Error(p.erro)); else ok(Prisma.api.material(id));
            } else if (Date.now() > limite) {
              ativo = false;
              falha(new Error("A produção passou de 40 minutos. Atualize a página: o material aparece em Seus materiais quando ficar pronto."));
            } else setTimeout(ver, 1500);
          }).catch(function () { setTimeout(ver, 3000); });
        })();
      });
    }
    return fazer(codigo).then(function (r) {
      if (r && r.processando) {
        if (r.id) recarregar(r.id);                  // o cartão aparece já, marcado "Produzindo"
        return esperarFim(r.id);
      }
      ativo = false;
      return Prisma.api.progresso(codigo).then(function (p) { desenharProducao(p); return r; }, function () { return r; });
    }, function (e) {
      ativo = false;
      return Prisma.api.progresso(codigo).catch(function () { return null; }).then(function (p) {
        if (p && p.terminou && p.erro) desenharProducao(p);
        else desenharProducao({ etapa: "Deu errado: " + e.message, terminou: true, erro: e.message,
                                segundos: (Date.now() - inicio) / 1000, diario: (p && p.diario) || [], ia: (p && p.ia) || {} });
        throw e;
      });
    });
  }

  function testeIA() {
    var resultado = el("p", { classe: "dica", role: "status", "aria-live": "polite" });
    var b = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno" }, [icone("zap"), " Testar a IA agora"]);
    b.addEventListener("click", function () {
      b.disabled = true;
      resultado.textContent = "Perguntando à IA…";
      Prisma.api.testarIA().then(function (r) {
        resultado.textContent = r.ok
          ? "A IA respondeu em " + decimal(r.segundos) + " s (modelo " + r.modelo + "). Pode enviar."
          : "A IA não respondeu: " + r.erro;
        resultado.className = r.ok ? "dica" : "erro";
      }).catch(function (e) { resultado.textContent = e.message; resultado.className = "erro"; })
        .then(function () { b.disabled = false; });
    });
    return el("div", { classe: "teste-ia" }, [b, resultado]);
  }

  /* ---------------- envio de material ---------------- */

  function formulario() {
    var arq = el("input", { type: "file", id: "arquivo", required: "", multiple: "", accept: ".pdf,.pptx,.txt,.md,.jpg,.jpeg,.png,.webp,.mp4,.mov,.mkv,.webm,.mp3,.wav,.m4a,.ogg", "aria-describedby": "dica-arquivo" });
    // envio em lote (04/11): a fila mostra cada arquivo; a produção é um de cada vez (protege a cota da IA)
    var fila = el("ol", { classe: "fila-envio", "aria-label": "Fila de materiais" });
    fila.hidden = true;
    seletorTurma = el("select", { id: "turma-envio", "aria-describedby": "dica-turma-envio" });
    var gabEnvio = el("input", { type: "file", id: "gabarito-envio", accept: ".pdf,.txt,.md,.png,.jpg,.jpeg", "aria-describedby": "dica-gabarito-envio" });
    var conceitos = el("input", { type: "text", id: "conceitos-envio", "aria-describedby": "dica-conceitos", maxlength: "400",
      placeholder: "Exemplo: evaporação, condensação, lençóis freáticos" });
    var botao = el("button", { type: "submit", classe: "botao" }, [icone("upload"), " Adaptar material"]);
    var f = el("form", { classe: "cartao form-envio", novalidate: "" }, [
      el("div", { classe: "campo" }, [
        el("label", { for: "arquivo", texto: "Material da aula (pode escolher vários)" }), arq,
        el("p", { id: "dica-arquivo", classe: "dica", texto: "Pode ser PDF, PowerPoint, texto, foto (caderno, lousa), vídeo ou áudio. Use só materiais sem dados reais de alunos. Com vários arquivos, a PRISMA faz um de cada vez." }),
        fila
      ]),
      el("div", { classe: "campo" }, [
        el("label", { for: "turma-envio", texto: "Para qual turma" }), seletorTurma,
        el("p", { id: "dica-turma-envio", classe: "dica", texto: "As versões saem conforme as necessidades dos alunos dessa turma." })
      ]),
      el("div", { classe: "campo" }, [
        el("label", { for: "gabarito-envio", texto: "Gabarito em outro arquivo (opcional)" }), gabEnvio,
        el("p", { id: "dica-gabarito-envio", classe: "dica", texto: "Se o gabarito veio separado, envie aqui. Enviando vários arquivos juntos, o que tiver \"gabarito\" no nome se junta sozinho à lista de mesmo nome." })
      ]),
      el("div", { classe: "campo" }, [
        el("label", { for: "conceitos-envio", texto: "Palavras que não podem sumir (opcional)" }), conceitos,
        el("p", { id: "dica-conceitos", classe: "dica", texto: "Separe com vírgula. A PRISMA também acha os conceitos-chave sozinha e confere se cada um continua no texto mais direto." })
      ]),
      botao
    ]);
    f.addEventListener("submit", function (ev) {
      ev.preventDefault();
      if (estaOcupado) return;
      if (!arq.files.length) { avisar("Escolha o arquivo da aula primeiro.", "erro"); arq.focus(); return; }
      if (!seletorTurma.value) { avisar("Crie uma turma antes de enviar o material.", "erro"); return; }
      var arquivos = Array.prototype.slice.call(arq.files);
      var grandes = arquivos.filter(function (a) { return limiteMb && a.size / (1024 * 1024) > limiteMb; });
      if (grandes.length) {
        avisar((grandes.length === 1 ? "O arquivo " + grandes[0].name + " tem " : grandes.length + " arquivos têm ") +
          "mais de " + String(limiteMb).replace(".", ",") + " MB, o limite aqui. Envie arquivos menores (um trecho do vídeo, por exemplo) " +
          "ou use a PRISMA no computador do time.", "erro");
        return;
      }
      var turma = seletorTurma.value, palavras = conceitos.value.trim();
      // gabaritos à parte (07/12): "fisica_1em_gabarito.pdf" se junta a "fisica_1em_lista.pdf"
      var eGabarito = function (a) { return /gabarito|respostas|resolu[cç]/i.test(a.name); };
      var raiz = function (a) { return a.name.toLowerCase().replace(/\.[a-z0-9]+$/, "").replace(/gabarito|respostas|resolu[cç][aã]o|lista|exerc[ií]cios?|atividade/g, "").replace(/[^a-z0-9]+/g, ""); };
      var gabs = arquivos.filter(eGabarito), materiais = arquivos.filter(function (a) { return !eGabarito(a); });
      if (!materiais.length) { materiais = arquivos; gabs = []; }      // só gabaritos: trata como material comum
      var itens = materiais.map(function (a) {
        var par = gabs.filter(function (g) { return raiz(g) === raiz(a); })[0] || (materiais.length === 1 && gabs.length === 1 ? gabs[0] : null);
        if (materiais.length === 1 && gabEnvio.files.length) par = gabEnvio.files[0];
        var li = el("li", {}, [el("span", { texto: a.name + (par ? " + gabarito " + par.name : "") }), " ", el("span", { classe: "fila-estado", texto: "na fila" })]);
        return { arquivo: a, gabarito: par, li: li };
      });
      arquivos = materiais;
      fila.textContent = "";
      itens.forEach(function (i) { fila.appendChild(i.li); });
      fila.hidden = arquivos.length < 2;
      ocupar(botao, true, arquivos.length > 1
        ? "Adaptando " + arquivos.length + " materiais, um de cada vez. Acompanhe a fila e cada etapa logo abaixo."
        : "Adaptando… Acompanhe logo abaixo cada etapa e o tempo da IA.");
      var certos = 0, ultimo = null;
      itens.reduce(function (antes, item, k) {
        return antes.then(function () {
          item.li.querySelector(".fila-estado").textContent = "adaptando…";
          var titulo = "Acompanhar a produção: " + item.arquivo.name + (itens.length > 1 ? " (" + (k + 1) + " de " + itens.length + ")" : "");
          return acompanhar(titulo, function (codigo) {
            return Prisma.api.adaptar(item.arquivo, turma, null, codigo, palavras);
          }).then(function (m) {
            if (!item.gabarito || !m || !m.id) return m;
            item.li.querySelector(".fila-estado").textContent = "lendo o gabarito…";
            return Prisma.api.gabaritoArquivo(m.id, item.gabarito).then(function () { return m; }, function (e) {
              avisar("O material saiu, mas o gabarito não foi lido: " + e.message + " Escreva na caixa do gabarito.", "erro"); return m; });
          }).then(function (m) {
            certos++; ultimo = m;
            item.li.querySelector(".fila-estado").textContent = "✓ pronto para revisar";
          }, function (e) {
            item.li.querySelector(".fila-estado").textContent = "✗ " + e.message;
          });
        });
      }, Promise.resolve()).then(function () {
        f.reset();
        if (certos === itens.length) avisar(itens.length > 1 ? "Pronto! Os " + certos + " materiais estão em Seus materiais, esperando a sua revisão."
          : "Pronto! O material está em Seus materiais, esperando a sua revisão.");
        else avisar(certos + " de " + itens.length + " materiais ficaram prontos. Veja na fila o que deu errado.", "erro");
        return recarregar(ultimo && ultimo.id);
      }).catch(function (e) { avisar(e.message, "erro"); })
        .then(function () { ocupar(botao, false); });
    });
    return f;
  }

  function ocupar(botao, sim, msg) {
    estaOcupado = sim;
    botao.disabled = sim;
    botao.setAttribute("aria-busy", sim ? "true" : "false");
    if (sim) avisar(msg);
  }

  /* ---------------- revisão ---------------- */

  // Conceitos-chave (pedido da banca): cada termo, em cada versão com texto mais direto, conferido pela PRISMA.
  // O professor muda o que a IA fez (05/11): um pedido para refazer e/ou o trecho reescrito à mão.
  // Guia para a família (P10.4, 06/12): a IA propõe, o professor confere e pode reescrever
  function caixaGuiaFamilia(m, gf) {
    var publicado = m.estado === "publicado";
    var origem = gf.origem === "professor" ? "escrito por você" : (gf.origem === "ia" ? "proposto pela IA, confira" : "vazio");
    var texto = el("textarea", { id: "guia-familia-" + m.id, rows: "4", maxlength: "900",
      placeholder: "Exemplo: hoje a turma estudou o ciclo da água. Em casa, observem juntos uma panela com água fervendo." });
    texto.value = gf.texto || "";
    if (publicado) texto.setAttribute("readonly", "");
    var filhos = [el("summary", { texto: "Guia para a família (" + origem + ")" }),
      el("p", { classe: "dica", texto: "A família vê este texto junto com o material. Sem texto, a família vê só o material." }),
      el("label", { "for": "guia-familia-" + m.id, texto: "Como ajudar em casa" }), texto];
    if (!publicado) {
      var salvar = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno", texto: "Salvar o guia" });
      salvar.addEventListener("click", function () {
        salvar.disabled = true;
        acompanhar("Salvando o guia para a família: " + (m.titulo || m.material), function (codigo) {
          return Prisma.api.ajustes(m.id, { guia_familia: texto.value.trim() }, codigo);
        }).then(function () { avisar("Pronto. O guia para a família foi salvo."); return recarregar(m.id); })
          .catch(function (e) { avisar(e.message, "erro"); salvar.disabled = false; });
      });
      filhos.push(salvar);
    }
    return el("details", { classe: "caixa-guia-familia" }, filhos);
  }

  // Respostas, gabarito e estudo (06/12): o professor sempre tem o gabarito; os alunos só conferem ou veem o PDF se ele
  // liberar. Separar o gabarito tira dele só os blocos do gabarito (a prévia mostra exatamente o que sai).
  // "Criar a partir deste" (M3): leva o material para "Avaliar e criar", com um pedido pronto que o professor muda
  var A_PARTIR = [
    ["revisao", "material", "Ficha de revisão", "Uma ficha de revisão deste material, com um resumo curto e 3 questões."],
    ["parecidas", "material", "5 questões parecidas", "5 questões parecidas com as deste material, do mesmo assunto e nível, com gabarito."],
    ["video", "video", "Vídeo desta aula", "Um vídeo curto explicando a ideia principal deste material."],
    ["livre", "material", "Outro (escrevo eu)", ""]];
  function criarAPartir(m) {
    var id = "a-partir-" + m.id;
    var sel = el("select", { id: id });
    A_PARTIR.forEach(function (o) { sel.appendChild(el("option", { value: o[0], texto: o[2] })); });
    var b = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno", texto: "Criar a partir deste" });
    b.addEventListener("click", function () {
      var o = A_PARTIR.filter(function (x) { return x[0] === sel.value; })[0];
      document.dispatchEvent(new CustomEvent("prisma:criar-a-partir", { detail: { id: m.id, titulo: m.titulo || m.material, tipo: o[1], pedido: o[3] } }));
    });
    return el("span", { classe: "criar-a-partir" }, [el("label", { "for": id, classe: "so-leitor", texto: "O que criar a partir de " + (m.titulo || m.material) }), sel, " ", b]);
  }

  function caixaAtividade(m) {
    var g = m.gabarito || {}, achado = m.gabarito_encontrado, esc = m.escolhas || {};
    var publicado = m.estado === "publicado";
    var temQuestoes = !!(g.questoes || achado);     // sem questões: só kit de estudo e glossário (07/12)
    var alunos = esc.gabarito_alunos || {};
    var id = function (s) { return s + "-" + m.id; };
    function marca(nome, texto, ligado, dica) {
      var c = el("input", { type: "checkbox", id: id(nome) });
      c.checked = !!ligado; if (publicado) c.disabled = true;
      return el("div", { classe: "campo campo--marca" }, [c, el("label", { "for": id(nome), texto: texto }),
        dica ? el("p", { classe: "dica", texto: dica }) : null].filter(Boolean));
    }
    var filhos = [el("summary", { texto: "Respostas, gabarito e estudo" }),
      temQuestoes ? el("p", { classe: "dica", texto: "Cada questão já tem onde o aluno responder na tela (a resposta fica só no aparelho dele). No PDF, saem linhas e ( )." }) : null].filter(Boolean);
    if (achado) {
      filhos.push(el("p", {}, [el("strong", { texto: "O arquivo tem gabarito. " }),
        m.gabarito_separado ? "Ele foi tirado das versões dos alunos." : "Hoje ele aparece para os alunos, junto do material."]));
      filhos.push(el("p", { classe: "dica" }, ["O que sai, se você separar: ", el("q", { texto: achado.previa })]));
      filhos.push(marca("sep", "Tirar o gabarito das versões dos alunos", esc.separar_gabarito,
        "Só esses trechos saem. Todo o resto do material continua igual."));
    }
    var respostas = temQuestoes ? (g.respostas || []) : [];
    var campos = respostas.map(function (r) {
      var c = el("input", { type: "text", id: id("gab-" + r.numero), value: r.resposta, maxlength: "300" });
      if (publicado) c.setAttribute("readonly", "");
      return el("div", { classe: "campo" }, [el("label", { "for": id("gab-" + r.numero), texto: "Questão " + r.numero }), c]);
    });
    var origem = { professor: "escrito por você", arquivo: "veio do arquivo", "arquivo enviado": "do arquivo de gabarito que você enviou", "criação": "proposto pela IA ao criar, confira", IA: "proposto pela IA, confira" }[g.origem] || "";
    if (!temQuestoes) { /* sem questões: pula gabarito */ } else if (campos.length) {
      filhos.push(el("h4", { texto: "Gabarito (" + origem + ")" }));
      filhos = filhos.concat(campos);
      filhos.push(el("p", { classe: "dica", texto: "Você sempre vê o gabarito, na versão Gabarito e no PDF. Para questão de marcar, escreva só a letra." }));
    } else {
      filhos.push(el("p", { classe: "dica", texto: Prisma.n(g.questoes, "questão", "questões") + " sem gabarito. Ligue o kit de estudo para a IA propor um, ou escreva aqui depois." }));
    }
    if (!publicado && temQuestoes) {           // gabarito em arquivo à parte (07/12)
      var arqGab = el("input", { type: "file", id: id("gabarq"), accept: ".pdf,.txt,.docx,.png,.jpg,.jpeg" });
      arqGab.addEventListener("change", function () {
        if (!arqGab.files[0]) return;
        acompanhar("Lendo o gabarito: " + (m.titulo || m.material), function (codigo) {
          return Prisma.api.gabaritoArquivo(m.id, arqGab.files[0], codigo);
        }).then(function () { avisar("Gabarito lido. Confira as respostas antes de aprovar."); return recarregar(m.id); })
          .catch(function (e) { avisar(e.message, "erro"); });
      });
      filhos.push(el("div", { classe: "campo" }, [el("label", { "for": id("gabarq"), texto: "O gabarito está em outro arquivo? Envie aqui" }), arqGab,
        el("p", { classe: "dica", texto: "PDF, texto ou foto. A PRISMA lê as respostas numeradas (01, 02…) e preenche os campos acima." })]));
    }
    if (temQuestoes) filhos.push(marca("conf", "Os alunos podem conferir as respostas na tela", alunos.conferir,
      "Errou, tenta de novo uma vez; depois a resposta aparece. Questão aberta mostra a resposta esperada, sem nota."));
    if (temQuestoes) filhos.push(marca("pdf", "Os alunos e as famílias podem abrir o gabarito", alunos.pdf, ""));
    filhos.push(marca("kit", "Gerar o kit de estudo (cartões, mapa de conceitos, resumo para ouvir, a mesma questão de 3 jeitos)", esc.kit_estudo,
      "Usa a IA uma vez. Você confere antes de aprovar."));
    filhos.push(marca("glos", "Glossário: \"Palavras da aula\" no fim das versões", esc.glossario,
      "A PRISMA escolhe as palavras difíceis e a IA explica cada uma. Você confere e pode reescrever abaixo."));
    var gl = m.glossario || {};
    var textoGl = el("textarea", { id: id("glostexto"), rows: "5" });
    textoGl.value = (gl.itens || []).map(function (x) { return x.palavra + ": " + x.explicacao; }).join("\n");
    if (publicado) textoGl.setAttribute("readonly", "");
    filhos.push(el("div", { classe: "campo" }, [el("label", { "for": id("glostexto"), texto: "Palavras da aula (uma por linha: palavra: explicação)" }), textoGl,
      (gl.sugeridas || []).length ? el("p", { classe: "dica", texto: "Palavras que a PRISMA achou difíceis: " + gl.sugeridas.join(", ") + "." }) : null].filter(Boolean)));
    if (temQuestoes) filhos.push(marca("falar", "Os alunos podem responder falando (microfone)", esc.responder_falando,
      "Ajuda quem tem dificuldade de escrever. Atenção: o navegador manda a voz para o serviço dele (no Chrome, o Google). Ligue só com o acordo da escola."));
    var nota = m.nota_raiox;
    filhos.push(marca("selo", "Mostrar o selo \"Revisado com a PRISMA\" no fim das versões", esc.selo,
      nota == null ? "" : (nota >= 90 ? "Nota de hoje: " + nota + " de 100." : "Nota de hoje: " + nota + ". O selo só aparece com 90 ou mais.")));
    if (!publicado) {
      var salvar = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno", texto: "Salvar e gerar de novo" });
      salvar.addEventListener("click", function () {
        var v = function (n) { var c = document.getElementById(id(n)); return !!(c && c.checked); };
        var gab = {};
        respostas.forEach(function (r) { var c = document.getElementById(id("gab-" + r.numero)); if (c && c.value.trim()) gab[r.numero] = c.value.trim(); });
        var dados = { gabarito_alunos: { conferir: v("conf"), pdf: v("pdf") }, kit_estudo: v("kit"), selo: v("selo"),
          glossario: v("glos"), responder_falando: v("falar") };
        var antesGl = (gl.itens || []).map(function (x) { return x.palavra + ": " + x.explicacao; }).join("\n");
        if (textoGl.value.trim() !== antesGl.trim()) dados.glossario_professor = textoGl.value;
        if (achado) dados.separar_gabarito = v("sep");
        var mudou = respostas.some(function (r) { return gab[r.numero] !== r.resposta; });
        if (mudou) dados.gabarito = gab;
        salvar.disabled = true;
        acompanhar("Salvando respostas e gabarito: " + (m.titulo || m.material), function (codigo) {
          return Prisma.api.ajustes(m.id, dados, codigo);
        }).then(function () { avisar("Pronto. As versões foram geradas de novo com as suas escolhas."); return recarregar(m.id); })
          .catch(function (e) { avisar(e.message, "erro"); salvar.disabled = false; });
      });
      filhos.push(salvar);
    }
    var attrs = { classe: "caixa-atividade" };
    if (achado && !esc.separar_gabarito && !publicado) attrs.open = "";   // gabarito à vista dos alunos: abre para o professor decidir
    return el("details", attrs, filhos);
  }

  function caixaAjustes(m) {
    var trechos = m.trechos || {};
    var versao = trechos.lf2 && trechos.lf2.length ? "lf2" : (trechos.lf1 && trechos.lf1.length ? "lf1" : "");
    if (!versao) return null;
    var nomeVersao = (m.versoes[versao] || {}).nome || "Texto mais direto";
    var pedido = el("textarea", { id: "pedido-" + m.id, rows: "2", maxlength: "400",
      placeholder: "Exemplo: use exemplos do dia a dia de cozinha; não troque a palavra soluto." });
    pedido.value = m.pedido_ia || "";
    var refazer = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno" }, [icone("reload"), " Refazer com este pedido"]);
    refazer.addEventListener("click", function () {
      refazer.disabled = true;
      acompanhar("Refazendo o texto mais direto: " + (m.titulo || m.material), function (codigo) {
        return Prisma.api.ajustes(m.id, { pedido_ia: pedido.value.trim() }, codigo);
      }).then(function () { avisar("Pronto. O texto mais direto foi refeito com o seu pedido."); return recarregar(m.id); })
        .catch(function (e) { avisar(e.message, "erro"); refazer.disabled = false; });
    });
    var campos = trechos[versao].slice(0, 60).map(function (t, k) {
      var id = "trecho-" + m.id + "-" + k;
      var area = el("textarea", { id: id, rows: "3", "data-original": t.original });
      area.value = t.adaptado;
      area.defaultValue = t.adaptado;
      return el("div", { classe: "campo trecho" }, [
        el("p", { classe: "trecho-original" }, [el("strong", { texto: "Original: " }), t.original]),
        el("label", { for: id, texto: "Texto mais direto" + (t.professor ? " (escrito por você)" : " (da IA)") }), area]);
    });
    var salvar = el("button", { type: "button", classe: "botao botao--pequeno", texto: "Salvar os trechos que mudei" });
    salvar.addEventListener("click", function () {
      var mapa = {}, n = 0;
      campos.forEach(function (c) {
        var a = c.querySelector("textarea");
        if (a.value !== a.defaultValue) { mapa[a.getAttribute("data-original")] = a.value; n++; }
      });
      if (!n) { avisar("Nenhum trecho mudou."); return; }
      salvar.disabled = true;
      var dados = { trechos: {} }; dados.trechos[versao] = mapa;
      acompanhar("Salvando " + Prisma.n(n, "trecho", "trechos") + ": " + (m.titulo || m.material), function (codigo) {
        return Prisma.api.ajustes(m.id, dados, codigo);
      }).then(function () { avisar("Pronto. Os seus trechos ficam guardados, mesmo se gerar as versões de novo."); return recarregar(m.id); })
        .catch(function (e) { avisar(e.message, "erro"); salvar.disabled = false; });
    });
    return el("details", { classe: "ajustes-ia" }, [
      el("summary", { texto: "Mudar o " + nomeVersao.toLowerCase() + " (" + trechos[versao].length + " trechos)" }),
      el("p", { classe: "dica", texto: "A IA sugere; quem decide é você. Peça uma mudança para a IA refazer, ou reescreva um trecho à mão." }),
      el("div", { classe: "campo" }, [el("label", { for: "pedido-" + m.id, texto: "Pedido para a IA (opcional)" }), pedido, refazer]),
      el("h4", { texto: "Trecho por trecho" })
    ].concat(campos, [salvar]));
  }

  function caixaConceitos(m, cc) {
    var nomes = {};
    Object.keys(m.versoes).forEach(function (k) { nomes[k] = m.versoes[k].nome; });
    var linhas = (cc.conferencia || []).map(function (c) {
      var vs = Object.keys(c.versoes || {});
      var tudoOk = vs.every(function (v) { return c.versoes[v]; });
      return el("li", { classe: tudoOk ? "conceito--ok" : "conceito--faltou" }, [
        el("span", { "aria-hidden": "true", texto: tudoOk ? "✓ " : "✗ " }),
        el("strong", { texto: c.termo }),
        tudoOk ? " continua no texto." : " sumiu em: " + vs.filter(function (v) { return !c.versoes[v]; }).map(function (v) { return nomes[v] || v; }).join(", ") + "."
      ]);
    });
    var campo = el("input", { type: "text", id: "conceitos-" + m.id, value: (cc.lista || []).join(", "), maxlength: "400" });
    var b = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno" }, [icone("reload"), " Conferir de novo com esta lista"]);
    b.addEventListener("click", function () {
      var lista = campo.value.split(/[,;\n]+/).map(function (t) { return t.trim(); }).filter(Boolean);
      b.disabled = true;
      acompanhar("Gerando de novo com os conceitos: " + (m.titulo || m.material), function (codigo) {
        return Prisma.api.conceitos(m.id, lista, codigo);
      }).then(function () { avisar("Pronto. Os conceitos foram conferidos de novo."); return recarregar(m.id); })
        .catch(function (e) { avisar(e.message, "erro"); b.disabled = false; });
    });
    var origem = cc.origem ? " Vieram de: " + cc.origem + "." : "";
    // Sinais em Libras: o professor (ou o intérprete) cola o link do vídeo do sinal de cada conceito
    var sinais = m.sinais || {};
    var camposSinal = (cc.lista || []).slice(0, 15).map(function (t, k) {
      var id = "sinal-" + m.id + "-" + k;
      return el("div", { classe: "campo" }, [el("label", { for: id, texto: t }),
        el("input", { type: "url", id: id, "data-termo": t, value: sinais[t] || "", placeholder: "https://… (vídeo do sinal)" })]);
    });
    var salvarSinais = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno", texto: "Salvar os sinais" });
    salvarSinais.addEventListener("click", function () {
      var mapa = {};
      camposSinal.forEach(function (c) { var i = c.querySelector("input"); if (i.value.trim()) mapa[i.getAttribute("data-termo")] = i.value.trim(); });
      salvarSinais.disabled = true;
      Prisma.api.sinais(m.id, mapa).then(function () { avisar("Sinais salvos. Eles aparecem no fim da versão Do meu jeito."); return recarregar(m.id); })
        .catch(function (e) { avisar(e.message, "erro"); salvarSinais.disabled = false; });
    });
    var caixaSinais = camposSinal.length && m.estado !== "publicado" ? el("details", {}, [
      el("summary", { texto: "Sinais em Libras para estes conceitos (opcional)" }),
      el("p", { classe: "dica", texto: "Os sinais mudam de região para região. Cole o link do vídeo que a sua escola ou o intérprete usa (sinalário, dicionário do INES, vídeo da turma)." })
    ].concat(camposSinal, [salvarSinais])) : null;
    return el("details", { open: "", classe: "conceitos" }, [
      el("summary", { texto: "Conceitos-chave conferidos (" + (cc.conferencia || []).length + ")" }),
      el("p", { classe: "dica", texto: "A PRISMA confere se cada conceito continua no texto mais direto. Se algum sumir, ele pede de novo à IA; se ainda faltar, avisa aqui." + origem }),
      linhas.length ? el("ul", {}, linhas) : el("p", { texto: "Nenhum conceito foi conferido nesta versão." }),
      m.estado !== "publicado" ? el("div", { classe: "campo" }, [
        el("label", { for: "conceitos-" + m.id, texto: "Ajustar a lista (separe com vírgula)" }), campo, b]) : null,
      caixaSinais
    ].filter(Boolean));
  }

  function cartaoMaterial(m) {
    var est = ESTADOS[m.estado] || ["", m.estado];
    var titulo = el("h3", { tabindex: "-1", texto: m.titulo || m.material });
    var versoes = Object.keys(m.versoes).map(function (k) {
      var v = m.versoes[k];
      if (v.status === "pendente_ia") return el("li", {}, [el("strong", { texto: v.nome + ": " }),
        "precisa da IA, e nenhuma IA foi escolhida. No computador da PRISMA, abra a página Administração, escolha a IA e use \"Gerar as versões de novo\"."]);
      if (v.status === "falhou") return el("li", {}, [el("strong", { texto: v.nome + ": " }), "não saiu. " + (v.motivo || "")]);
      if (k === m.destaque) return el("li", { classe: "versao-destaque" }, [el("a", { classe: "botao", href: Prisma.api.url(v.url), target: "_blank", rel: "noopener",
        texto: "▶ Assistir ao vídeo (o principal deste material)" }), " As outras versões trazem o mesmo conteúdo em texto."]);
      return el("li", {}, [el("a", { href: Prisma.api.url(v.url), target: "_blank", rel: "noopener", texto: "Abrir a versão " + v.nome }), " (abre em outra aba)"]);
    });
    var partes = [
      el("div", { classe: "painel-cab" }, [titulo, el("span", { classe: "etiqueta " + est[0], texto: est[1] })]),
      el("p", { classe: "dica", texto: "Arquivo: " + m.material + (m.turma ? ". Turma: " + m.turma + "." : ".") }),
      el("ul", {}, versoes)
    ];
    if (m.estado === "processando") partes.push(el("p", { classe: "dica", texto: "As versões estão sendo produzidas. Acompanhe no quadro de produção; este cartão se atualiza no fim." }));
    if (m.estado === "falhou" && m.erro) partes.push(el("p", { classe: "erro", texto: "O que deu errado: " + m.erro + " Você pode gerar de novo ou apagar o material." }));
    // ---- "Antes de aprovar" em passos (07/12, decisão do Gabriel): cada caixa vira um passo numerado que diz o
    // que falta ("2 para descrever") ou ✓. O professor vê de uma vez o que precisa fazer e abre só o passo.
    var rascunho = m.estado !== "publicado" && m.estado !== "processando";
    var passos = [];
    function conteudoDe(no) {                      // a caixa já é um <details>: o passo usa o miolo dela
      if (!no) return [];
      if (no.tagName === "DETAILS") return [].slice.call(no.childNodes).filter(function (c) { return c.tagName !== "SUMMARY"; });
      return [no];
    }
    function passo(titulo, situacao, ok, conteudo) {
      if (!conteudo.length) return;
      passos.push({ titulo: titulo, situacao: situacao, ok: ok, conteudo: conteudo });
    }
    var semDescricao = (m.imagens || []).filter(function (i) { return !i.alt; }).length;
    var daIA = (m.imagens || []).filter(function (i) { return i.alt && i.origem === "ia"; }).length;
    var imagens = (m.imagens || []).filter(function (i) { return !i.alt || i.origem === "ia"; });
    if (imagens.length && rascunho) {
      passo("Imagens", semDescricao ? semDescricao + " sem descrição (obrigatório)" : Prisma.n(daIA, "descrita", "descritas") + " pela IA: confira", false,
        [formularioImagens(m, imagens)]);
    }
    var textosIA = [];
    if (rascunho) textosIA = textosIA.concat(conteudoDe(caixaAjustes(m)));
    var cc = m.conceitos || {};
    if ((cc.conferencia || []).length || (cc.lista || []).length) textosIA = textosIA.concat(conteudoDe(caixaConceitos(m, cc)));
    if ((m.desafios || []).length) {
      textosIA.push(el("h4", { texto: "Desafios para ir além, propostos pela IA (" + m.desafios.length + ")" }));
      textosIA.push(el("ul", {}, m.desafios.map(function (d) { return el("li", {}, [el("strong", { texto: d.titulo + ": " }), d.proposta]); })));
    }
    passo("Textos da IA", "opcional: mude o que a IA escreveu", true, textosIA);
    var g = m.gabarito || {};
    var cat = m.estado !== "processando" ? caixaAtividade(m) : null;
    if (cat) {
      var gabIA = g.origem === "IA" || g.origem === "criação";
      var decidir = m.gabarito_encontrado && !(m.escolhas || {}).separar_gabarito;
      if (!g.questoes && !m.gabarito_encontrado) passo("Estudo e glossário", "opcional: kit de estudo e palavras da aula", true, conteudoDe(cat));
      else passo("Respostas e gabarito", gabIA ? "gabarito proposto pela IA: confira" : decidir ? "o arquivo tem gabarito: decida se separa" :
        (g.respostas || []).length ? Prisma.n(g.respostas.length, "resposta", "respostas") : "sem gabarito", !(gabIA || decidir), conteudoDe(cat));
    }
    var gf = m.guia_familia || {};
    if (gf.texto || rascunho) passo("Guia para a família", gf.origem === "ia" ? "proposto pela IA: confira" : gf.texto ? "pronto" : "vazio (opcional: escreva se quiser)",
      gf.origem !== "ia" && !!gf.texto, conteudoDe(caixaGuiaFamilia(m, gf)));
    var avisos = [];
    var pend = (m.pendencias_para_o_professor || []);
    if (pend.length) avisos = avisos.concat(avisosPorAssunto(pend));
    if ((m.transformacoes_aplicadas || []).length) {
      avisos.push(el("h4", { texto: "O que a PRISMA mudou (" + m.transformacoes_aplicadas.length + ")" }));
      avisos = avisos.concat(avisosPorAssunto(m.transformacoes_aplicadas));
    }
    passo("Avisos e mudanças", pend.length ? Prisma.n(pend.length, "aviso", "avisos") + " para ler" : "só informação", !pend.length, avisos);
    if (passos.length) {
      var faltam = passos.filter(function (p) { return !p.ok; }).length;
      partes.push(el("h4", { classe: "passos-titulo", texto: rascunho ? "Antes de aprovar" + (faltam ? " (" + faltam + " para conferir)" : " (tudo certo)") : "Detalhes" }));
      partes.push(el("ol", { classe: "passos-aprovar" }, passos.map(function (p, k) {
        return el("li", { classe: "passo" + (p.ok ? " passo--ok" : "") }, [el("details", {}, [
          el("summary", {}, [el("span", { classe: "passo-num", texto: p.ok ? "✓" : String(k + 1) }),
            el("span", { classe: "passo-nome", texto: p.titulo }), el("span", { classe: "passo-situacao", texto: p.situacao })])
        ].concat(p.conteudo))]);
      })));
    }
    var acoes = el("div", { classe: "acoes-material" });
    if (m.estado === "rascunho") acoes.appendChild(botaoAprovar(m));
    partes.push(acoes);
    // ---- "Mais opções": criar a partir deste, gerar de novo, apagar
    var mais = [];
    var faltou = m.estado === "falhou" || Object.keys(m.versoes).some(function (k) { return m.versoes[k].status === "pendente_ia" || m.versoes[k].status === "falhou"; });
    if (faltou && m.estado !== "publicado") {
      var refazer = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno" }, [icone("reload"), " Gerar as versões de novo"]);
      refazer.addEventListener("click", function () {
        refazer.disabled = true;
        avisar("Gerando as versões de novo. Pode levar um minuto.");
        if (producao) producao.scrollIntoView({ block: "center" });
        acompanhar("Gerando de novo: " + (m.titulo || m.material), function (codigo) { return Prisma.api.refazer(m.id, codigo); })
          .then(function () { avisar("Versões geradas de novo."); return recarregar(m.id); })
          .catch(function (e) { avisar(e.message, "erro"); refazer.disabled = false; });
      });
      acoes.appendChild(refazer);                    // falhou: o botão fica à vista, não escondido em "Mais opções"
    }
    if (m.versoes && m.versoes.universal && m.versoes.universal.status === "gerada") mais.push(criarAPartir(m));
    var apagar = el("button", { type: "button", classe: "botao botao--fantasma botao--pequeno", texto: "Apagar material" });
    apagar.addEventListener("click", function () {
      if (!confirm("Apagar " + (m.titulo || m.material) + "? A turma deixa de ver este material.")) return;
      Prisma.api.apagarMaterial(m.id).then(function () { avisar("Material apagado."); return recarregar(); })
        .catch(function (e) { avisar(e.message, "erro"); });
    });
    mais.push(apagar);
    partes.push(el("details", { classe: "mais-opcoes" }, [el("summary", { texto: "Mais opções" })].concat(mais)));
    return el("li", { classe: "cartao", "data-id": m.id }, partes);
  }

  // Avisos e mudanças agrupados por assunto, sem o código do Manual na frente ("P4.2:") (06/11).
  // O código fica no title, para quem quiser achar o critério no Manual.
  var ASSUNTOS = [
    ["P4", "Imagens"], ["P3", "Texto mais direto"], ["P1", "Cores"], ["P2", "Letra e espaço"],
    ["P5", "Versões"], ["P6", "Organização da aula"], ["P10", "Seus ajustes"]
  ];
  function assuntoDoAviso(t) {
    var cod = /^(P\d+)(\.\d+)?(\s[^:(]*)?(\s\(([^)]*)\))?:\s*/.exec(t);
    if (cod) {
      var nome = "Outros";
      ASSUNTOS.forEach(function (a) { if (a[0] === cod[1]) nome = a[1]; });
      var versao = (cod[5] || "").replace(/^Leitura Fácil I$/, "nível I").replace(/^Leitura Fácil II$/, "");
      return { assunto: nome + (versao && nome === "Texto mais direto" ? " (" + versao + ")" : ""),
               codigo: cod[1] + (cod[2] || ""), texto: t.slice(cod[0].length) };
    }
    var antes = /^(Braille|Desafios para ir além|PDF escaneado):\s*/.exec(t);
    if (antes) return { assunto: antes[1], codigo: "", texto: t.slice(antes[0].length) };
    return { assunto: "Outros", codigo: "", texto: t };
  }
  function avisosPorAssunto(textos) {
    var grupos = [], porNome = {};
    textos.forEach(function (t) {
      var a = assuntoDoAviso(t);
      if (!porNome[a.assunto]) { porNome[a.assunto] = []; grupos.push(a.assunto); }
      porNome[a.assunto].push(a);
    });
    if (grupos.length === 1 && grupos[0] === "Outros") {
      return [el("ul", { classe: "avisos" }, textos.map(function (t) { return el("li", { texto: t }); }))];
    }
    return grupos.map(function (g) {
      return el("div", { classe: "avisos-grupo" }, [
        el("p", { classe: "avisos-assunto", texto: g }),
        el("ul", { classe: "avisos" }, porNome[g].map(function (a) {
          var texto = a.texto.charAt(0).toUpperCase() + a.texto.slice(1);
          return el("li", a.codigo ? { texto: texto, title: "Manual PRISMA, critério " + a.codigo } : { texto: texto });
        }))
      ]);
    });
  }

  function formularioImagens(m, imagens) {
    var campos = imagens.map(function (img, i) {
      var id = "d-" + m.id + "-" + i;
      var area = el("textarea", { id: id, rows: "3", "data-imagem": img.arquivo });
      area.value = img.alt || "";
      var rotulo = img.origem === "ia"
        ? "Imagem " + (i + 1) + ": a IA escreveu esta descrição. Confira e corrija se precisar."
        : "Imagem " + (i + 1) + ": descreva para quem não consegue ver.";
      return el("div", { classe: "campo" }, [
        el("img", { src: Prisma.api.url("/api/previa/" + m.id + "/" + img.arquivo), alt: "", classe: "miniatura" }),
        el("label", { for: id, texto: rotulo }), area
      ]);
    });
    var salvar = el("button", { type: "submit", classe: "botao botao--secundario" }, ["Salvar descrições"]);
    var f = el("form", { classe: "descricoes" }, [
      el("h4", { texto: "Descrições das imagens" }),
      el("p", { classe: "dica", texto: "Toda imagem precisa de descrição para o material ser publicado. Salvar confirma o texto." })
    ].concat(campos, [salvar]));
    f.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var mapa = {};
      Array.prototype.forEach.call(f.querySelectorAll("textarea"), function (t) { if (t.value.trim()) mapa[t.dataset.imagem] = t.value.trim(); });
      if (!Object.keys(mapa).length) { avisar("Escreva pelo menos uma descrição.", "erro"); return; }
      salvar.disabled = true;
      acompanhar("Salvando as descrições: " + (m.titulo || m.material), function (codigo) { return Prisma.api.descrever(m.id, mapa, codigo); })
        .then(function () { avisar("Descrições salvas."); return recarregar(m.id); })
        .catch(function (e) { avisar(e.message, "erro"); salvar.disabled = false; });
    });
    return f;
  }

  function botaoAprovar(m) {
    var b = el("button", { type: "button", classe: "botao" }, [icone("check-double"), " Aprovar e publicar"]);
    var nota = el("p", { classe: "dica", id: "nota-" + m.id, texto: m.pode_publicar
      ? "Ao aprovar, os alunos e as famílias da turma passam a ver este material."
      : "Ainda não dá para publicar. Descreva todas as imagens primeiro." });
    if (!m.pode_publicar) { b.disabled = true; b.setAttribute("aria-describedby", nota.id); }
    b.addEventListener("click", function () {
      b.disabled = true;
      Prisma.api.aprovar(m.id).then(function () { avisar("Material publicado para a turma."); return recarregar(m.id); })
        .catch(function (e) { avisar(e.message, "erro"); b.disabled = false; });
    });
    return el("div", {}, [b, nota]);
  }

  function recarregar(focoId) {
    return Prisma.api.materiais().then(function (resumos) {
      return Promise.all(resumos.map(function (r) { return Prisma.api.material(r.id); }));
    }).then(function (todos) {
      // a lista é redesenhada: guarda as caixas abertas e o que o professor estava escrevendo (05/11)
      var abertas = {}, rascunhos = {};
      listaMateriais.querySelectorAll("[data-id] details[open] > summary").forEach(function (su) {
        abertas[su.closest("[data-id]").getAttribute("data-id") + "|" + su.textContent.replace(/\(\d+.*$/, "")] = true;
      });
      listaMateriais.querySelectorAll("textarea[id], input[type=text][id], input[type=url][id]").forEach(function (c) {
        if (c.value !== c.defaultValue) rascunhos[c.id] = c.value;
      });
      listaMateriais.textContent = "";
      document.dispatchEvent(new CustomEvent("prisma:materiais", { detail: todos }));   // a fila "Precisa de você" (07/12)
      if (!todos.length) { listaMateriais.appendChild(el("li", { classe: "dica", texto: "Nenhum material enviado ainda." })); return; }
      todos.forEach(function (m) { listaMateriais.appendChild(cartaoMaterial(m)); });
      listaMateriais.querySelectorAll("[data-id] details > summary").forEach(function (su) {
        if (abertas[su.closest("[data-id]").getAttribute("data-id") + "|" + su.textContent.replace(/\(\d+.*$/, "")]) su.parentNode.open = true;
      });
      Object.keys(rascunhos).forEach(function (id) { var c = document.getElementById(id); if (c) c.value = rascunhos[id]; });
      if (focoId) {
        var c = listaMateriais.querySelector('[data-id="' + focoId + '"] h3');
        if (c) { c.scrollIntoView({ block: "center" }); c.focus(); }
      }
    }).catch(function (e) { avisar(e.message, "erro"); });
  }

  /* ---------------- feedbacks dos alunos ---------------- */

  var NOMES_VERSAO = { universal: "Padrão", combinada: "Do meu jeito", ampliada: "Letras grandes", lf2: "Texto mais direto",
    lf1: "Pouco texto", audio: "Ouvir", braille: "Braille" };

  function estrelasTexto(media) {
    var cheias = Math.round(media || 0), s = "";
    for (var i = 1; i <= 5; i++) s += i <= cheias ? "★" : "☆";
    return s;
  }

  function montarFeedbacks(area) {
    var lista = el("ul", { classe: "lista-feedbacks" });
    var estado = el("div", { role: "status", "aria-live": "polite" });
    var atualizar = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno" }, [icone("reload"), " Atualizar"]);
    area.appendChild(el("div", { classe: "painel-cab" }, [el("h2", { texto: "Feedbacks dos alunos" }), atualizar]));
    area.appendChild(el("p", { classe: "dica", texto: "Cada aluno pode dar de 1 a 5 estrelas e deixar uma sugestão. As duas são opcionais. Quem pulou não aparece." }));
    area.appendChild(estado);
    area.appendChild(lista);
    function carregar() {
      estado.textContent = "";
      return Prisma.api.feedbacks().then(function (mats) {
        lista.textContent = "";
        var publicados = mats.filter(function (m) { return m.estado === "publicado"; });
        if (!publicados.length) { lista.appendChild(el("li", { classe: "dica", texto: "Quando você publicar um material, as avaliações da turma aparecem aqui." })); return; }
        var baixos = publicados.filter(function (m) { return m.alerta; });
        if (baixos.length) {
          lista.appendChild(el("li", { classe: "cartao alerta-estrelas", role: "status" }, [
            el("h3", { texto: baixos.length === 1 ? "Um material pede a sua atenção" : baixos.length + " materiais pedem a sua atenção" }),
            el("p", { texto: "A média ficou abaixo de 3 estrelas. Leia as sugestões e veja se vale ajustar o material." }),
            el("ul", {}, baixos.map(function (m) { return el("li", { texto: m.titulo + " (média " + String(m.media).replace(".", ",") + ")" }); }))
          ]));
        }
        publicados.forEach(function (m) {
          var corpo = m.total
            ? el("ul", { classe: "avaliacoes-alunos" }, m.avaliacoes.map(function (a) {
                return el("li", {}, [
                  el("span", { classe: "quem", texto: a.aluno }),
                  a.estrelas ? el("span", { classe: "media-estrelas", "aria-label": a.estrelas + " de 5 estrelas" }, [" " + estrelasTexto(a.estrelas)]) : el("span", { classe: "dica", texto: " sem estrelas" }),
                  a.sugestao ? el("blockquote", { texto: a.sugestao }) : null
                ]);
              }))
            : el("p", { classe: "dica", texto: "Ninguém avaliou ainda." });
          lista.appendChild(el("li", { classe: "cartao" + (m.alerta ? " com-alerta" : "") }, [
            el("h3", { texto: m.titulo }),
            m.alerta ? el("p", { classe: "aviso-estrelas", texto: "Atenção: média abaixo de 3 estrelas." }) : null,
            el("p", { classe: "dica", texto: (m.turma ? "Turma " + m.turma + ". " : "") + m.total + (m.total === 1 ? " avaliação." : " avaliações.") }),
            Object.keys(m.aberturas || {}).length ? el("p", { classe: "dica", texto: "Versões que os alunos abriram: " +
              Object.keys(m.aberturas).map(function (k) { var a = m.aberturas[k]; return (NOMES_VERSAO[k] || k) + " (" + a.alunos + (a.alunos === 1 ? " aluno)" : " alunos)"); }).join(", ") + "." }) : null,
            m.media ? el("p", { classe: "media-estrelas", "aria-label": "Média " + String(m.media).replace(".", ",") + " de 5" },
              [estrelasTexto(m.media), el("strong", { texto: "média " + String(m.media).replace(".", ",") + " de 5" })]) : null,
            corpo
          ]));
        });
      }).catch(function (e) { estado.appendChild(el("p", { classe: "erro", texto: e.message })); });
    }
    atualizar.addEventListener("click", carregar);
    carregar();
  }

  document.addEventListener("prisma:painel", function (ev) {
    if (ev.detail.perfil !== "professor") return;
    var areaTurmas = document.getElementById("area-turmas");
    var area = document.getElementById("area-professor");
    aviso = el("div", { role: "status", "aria-live": "polite", classe: "aviso-fixo" });
    listaMateriais = el("ul", { classe: "lista-materiais" });
    var plano = ev.detail.plano;
    if (plano && plano.plano !== "escola") {
      area.appendChild(el("p", { classe: "dica plano-atual" }, [el("strong", { texto: "Seu plano: " + plano.nome + "." }),
        " " + plano.resumo.charAt(0).toUpperCase() + plano.resumo.slice(1) + "." +
        (plano.pagamento === "em breve" ? " O pagamento ainda não está ligado: avisamos antes de cobrar." : "")]));
    }
    area.appendChild(el("h2", { texto: "Enviar material" }));
    area.appendChild(formulario());
    // "Testar a IA agora" é ferramenta do time: o professor não precisa saber de IA (05/11)
    var teste = testeIA();
    teste.hidden = !modoTime;
    teste.classList.add("so-time");
    area.appendChild(teste);
    area.appendChild(caixaProducao());
    var baixar = el("a", { classe: "botao botao--secundario botao--pequeno", href: Prisma.api.url("/api/relatorio.zip"),
      download: "" }, [icone("file"), " Baixar o meu relatório (resumo, planilha e versões)"]);
    area.appendChild(el("div", { classe: "painel-cab" }, [el("h2", { texto: "Seus materiais" }), baixar]));
    area.appendChild(listaMateriais);
    document.getElementById("painel").insertBefore(aviso, areaTurmas);
    montarFeedbacks(document.getElementById("area-feedbacks"));

    Prisma.api.opcoes().then(function (o) {
      opcoes = o;
      montarTurmas(areaTurmas);
      return carregarTurmas();
    }).then(function () { return recarregar(); });
  });
})();
