/* Administração da PRISMA: IA, códigos de piloto e "começar do zero" (com cópia guardada).
   Só funciona no computador que roda a PRISMA, ou com a senha de administração (PRISMA_ADMIN_SENHA). */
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
  // Um modelo para cada tarefa (10/12): escolhidos pelo banco de provas; trocar no backend/.env
  function papeis(p) {
    if (!p) return el("span");
    return el("p", { classe: "dica", texto: "Tarefas de volume (Leitura Fácil, imagens): " + p.rapida +
      ". Tarefas fortes (kit de estudo, criar material, conferência pedagógica): " + p.forte +
      ". Se a cota do forte acabar, a PRISMA usa o principal." + (p.juiz ? " Juiz dos trechos suspeitos: " + p.juiz + "." : "") });
  }

  // Cota grátis de hoje (10/12): cada modelo tem a sua; a que esgota volta de manhã cedo.
  function cotaDeHoje(cota) {
    var modelos = (cota && cota.modelos) || {};
    var nomes = Object.keys(modelos);
    var caixa = el("div", { classe: "campo" }, [el("h4", { texto: "Pedidos à IA hoje" })]);
    if (!nomes.length) {
      caixa.appendChild(el("p", { classe: "dica", texto: "Nenhum pedido à IA hoje." }));
      return caixa;
    }
    caixa.appendChild(el("ul", {}, nomes.map(function (n) {
      var m = modelos[n];
      var frase = n + ": " + m.pedidos + (m.pedidos === 1 ? " pedido" : " pedidos") +
        (m.limite ? " (limite grátis de " + m.limite + " por dia)." : ".");
      if (m.esgotado) frase += " A cota de hoje acabou. Volta de manhã cedo, por volta das 5 horas.";
      return el("li", { texto: frase });
    })));
    return caixa;
  }

  // Só o Gemini (decisão de 02/11): chave, modelo principal e modelos reserva para quando o Google estiver ocupado.
  function desenharIA(info) {
    var area = $("tarefas");
    area.textContent = "";
    var g = info.catalogo.gemini;
    var atual = (info.tarefas && info.tarefas.texto) || {};
    var chave = el("input", { type: "password", id: "chave-gemini", autocomplete: "off",
      placeholder: info.chaves.gemini ? "já guardada; cole outra só para trocar" : "cole a chave aqui" });
    var modelo = el("input", { type: "text", id: "modelo-gemini", list: "modelos-gemini", value: atual.modelo || "",
      placeholder: "padrão: " + g.modelo });
    var lista = el("datalist", { id: "modelos-gemini" });
    var reservas = el("input", { type: "text", id: "reservas-gemini", value: (info.modelos_reserva || []).join(", ") });
    var buscar = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno", texto: "Buscar modelos" });
    buscar.addEventListener("click", function () {
      buscar.disabled = true;
      status("Perguntando ao Google quais modelos a sua chave pode usar…");
      pedir("/api/admin/ia/modelos", { servico: "gemini", chave: chave.value.trim() }).then(function (r) {
        lista.textContent = "";
        r.modelos.filter(function (m) { return /gemini/.test(m); }).forEach(function (m) { lista.appendChild(el("option", { value: m })); });
        status(r.modelos.length + " modelos encontrados. Clique no campo Modelo para ver a lista.");
      }).catch(function (e) { status(e.message, true); }).then(function () { buscar.disabled = false; });
    });
    var passos = el("ol", {}, [
      el("li", {}, ["Abra ", el("a", { href: g.site, target: "_blank", rel: "noopener", texto: "aistudio.google.com/apikey" }), " e entre com uma conta Google."]),
      el("li", { texto: "Clique em \"Create API key\" e copie a chave (começa com AIza)." }),
      el("li", { texto: "Cole no campo Chave abaixo, clique em Salvar e depois em Testar agora." })
    ]);
    area.appendChild(el("div", { classe: "tarefa" }, [
      el("h3", { texto: "Google Gemini" }), passos,
      el("div", { classe: "campo" }, [el("label", { for: "chave-gemini", texto: "Chave" }), chave]),
      el("div", { classe: "linha" }, [
        el("div", {}, [el("label", { for: "modelo-gemini", texto: "Modelo principal (deixe vazio para o padrão)" }), modelo, lista]),
        el("div", { style: "flex:0" }, [buscar])
      ]),
      el("div", { classe: "campo" }, [el("label", { for: "reservas-gemini", texto: "Modelos reserva, separados por vírgula" }), reservas,
        el("p", { classe: "dica", texto: "Quando o principal estiver ocupado (erro 503), a PRISMA tenta estes, nesta ordem, e depois volta ao principal." })]),
      el("p", { classe: "dica aviso-treina", texto: "Atenção: o plano grátis do Gemini pode usar o conteúdo enviado para treinar. Nunca envie dados reais de alunos." }),
      papeis(info.por_tarefa),
      cotaDeHoje(info.cota)
    ]));
    if (!info.pode_gravar) {
      $("salvar-ia").disabled = true;
      area.appendChild(el("p", { classe: "erro", texto: "Neste site na nuvem, a chave fica nas variáveis de ambiente do projeto (GEMINI_API_KEY). Veja o DEPLOY.md." }));
    }
  }

  $("salvar-ia").addEventListener("click", function () {
    var c = $("chave-gemini").value.trim();
    status("Salvando…");
    pedir("/api/admin/ia", {
      tarefas: { texto: { servico: "gemini", modelo: $("modelo-gemini").value.trim() }, imagem: { servico: "" }, audio: { servico: "" } },
      chaves: c ? { gemini: c } : {}, reserva: "", modelos_reserva: $("reservas-gemini").value
    }).then(function (info) {
      estado.ia = info;
      desenharIA(info);
      status("Salvo. Vale a partir do próximo material. Clique em \"Testar agora\" para conferir.");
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

  /* ---------- diagnóstico (05/11) ---------- */
  var caixaModo = $("modo-time");
  try { caixaModo.checked = localStorage.getItem("prisma-modo-time") === "1"; } catch (e) { /* segue */ }
  caixaModo.addEventListener("change", function () {
    try { localStorage.setItem("prisma-modo-time", caixaModo.checked ? "1" : "0"); } catch (e) { /* segue */ }
    status(caixaModo.checked ? "Modo do time ligado neste navegador." : "Modo do time desligado neste navegador.");
  });
  function desenharErros(lista) {
    var area = $("lista-erros");
    area.textContent = "";
    if (!lista.length) { area.appendChild(el("p", { classe: "dica", texto: "Nenhum problema registrado." })); return; }
    var corpo = el("tbody");
    lista.forEach(function (e) {
      corpo.appendChild(el("tr", {}, [el("td", { texto: e.quando }), el("td", {}, [el("code", { texto: e.codigo || "-" })]),
        el("td", { texto: e.onde }), el("td", { texto: e.erro })]));
    });
    area.appendChild(el("table", {}, [el("thead", {}, [el("tr", {}, ["Quando", "Código", "Onde", "Erro"].map(function (t) { return el("th", { texto: t }); }))]), corpo]));
  }

  function desenharProfessores(lista) {
    var area = $("lista-professores");
    area.textContent = "";
    if (!lista.length) { area.appendChild(el("p", { classe: "dica", texto: "Nenhum professor ainda." })); return; }
    var corpo = el("tbody");
    lista.forEach(function (p) {
      var b = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno", texto: "Baixar relatório" });
      b.addEventListener("click", function () {
        var o = { headers: {} };
        if (senha) o.headers["X-Prisma-Admin"] = senha;
        fetch("/api/admin/relatorio/" + p.id + ".zip", o).then(function (r) {
          if (!r.ok) throw new Error("Não deu para gerar o relatório.");
          return r.blob();
        }).then(function (blob) {
          var a = document.createElement("a"); a.href = URL.createObjectURL(blob);
          a.download = "prisma-relatorio-" + p.nome.toLowerCase().replace(/[^a-z0-9]+/g, "-") + ".zip"; a.click();
        }).catch(function (e) { status(e.message, true); });
      });
      corpo.appendChild(el("tr", {}, [el("td", { texto: p.nome }), el("td", { texto: p.email }),
        el("td", { texto: String(p.materiais) }), el("td", {}, [b])]));
    });
    area.appendChild(el("table", {}, [el("thead", {}, [el("tr", {}, ["Professor", "E-mail", "Materiais", ""].map(function (t) { return el("th", { texto: t }); }))]), corpo]));
  }

  /* ---------- cópias de segurança (05/11) ---------- */
  function baixarComSenha(caminho, nome) {
    var o = { headers: {} };
    if (senha) o.headers["X-Prisma-Admin"] = senha;
    fetch(caminho, o).then(function (r) { if (!r.ok) throw new Error("Não deu para baixar."); return r.blob(); })
      .then(function (b) { var a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = nome; a.click(); })
      .catch(function (e) { status(e.message, true); });
  }
  function desenharCopias(r) {
    $("copias-onde").textContent = "Pasta: " + r.pasta + (r.fora_do_computador ? ". Também vai para a pasta da nuvem (PRISMA_COPIA_PASTA)."
      : ". Dica: para ter cópia fora do computador, aponte PRISMA_COPIA_PASTA para uma pasta do Google Drive ou do OneDrive.");
    var area = $("lista-copias"); area.textContent = "";
    if (!r.copias.length) { area.appendChild(el("p", { classe: "dica", texto: "Nenhuma cópia ainda." })); return; }
    var corpo = el("tbody");
    r.copias.forEach(function (c) {
      var b = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno", texto: "Baixar" });
      b.addEventListener("click", function () { baixarComSenha("/api/admin/copias/" + encodeURIComponent(c.nome), c.nome); });
      corpo.appendChild(el("tr", {}, [el("td", { texto: c.quando }), el("td", { texto: c.nome }), el("td", { texto: String(c.tamanho_mb).replace(".", ",") + " MB" }), el("td", {}, [b])]));
    });
    area.appendChild(el("table", {}, [el("thead", {}, [el("tr", {}, ["Quando", "Arquivo", "Tamanho", ""].map(function (t) { return el("th", { texto: t }); }))]), corpo]));
  }
  $("fazer-copia").addEventListener("click", function () {
    pedir("/api/admin/copias", {}).then(function (r) { status("Cópia feita: " + r.feita); carregarCopias(); })
      .catch(function (e) { status(e.message, true); });
  });
  function carregarCopias() { pedir("/api/admin/copias").then(desenharCopias).catch(function () { /* segue */ }); }
  $("restaurar-copia").addEventListener("click", function () {
    var arq = $("arquivo-copia").files[0];
    if (!arq) { status("Escolha o arquivo da cópia.", true); return; }
    var dados = new FormData(); dados.append("arquivo", arq);
    var o = { method: "POST", headers: { "X-Prisma": "1" }, body: dados };
    if (senha) o.headers["X-Prisma-Admin"] = senha;
    fetch("/api/admin/copias/restaurar", o).then(function (r) { return r.json().then(function (c) { if (!r.ok) throw new Error(c.detail || "Não deu para restaurar."); return c; }); })
      .then(function (r) { status("Cópia restaurada. O que existia antes ficou em " + r.copia_de_antes + "."); carregarCopias(); })
      .catch(function (e) { status(e.message, true); });
  });

  /* ---------- parceiros (04/11) ---------- */
  function desenharParceiros(lista) {
    var area = $("lista-parceiros");
    area.textContent = "";
    if (!lista.length) { area.appendChild(el("p", { classe: "dica", texto: "Nenhum parceiro ainda." })); return; }
    var corpo = el("tbody");
    lista.forEach(function (p) {
      var revogar = el("button", { type: "button", classe: "botao botao--secundario botao--pequeno", texto: "Revogar" });
      revogar.disabled = !p.ativo;
      revogar.addEventListener("click", function () {
        pedir("/api/admin/parceiros/" + p.id + "/revogar", {}).then(function (r) { desenharParceiros(r.parceiros); status("Chave de " + p.nome + " revogada."); })
          .catch(function (e) { status(e.message, true); });
      });
      corpo.appendChild(el("tr", {}, [el("td", { texto: p.nome }), el("td", {}, [el("code", { texto: p.dica })]),
        el("td", { texto: p.usos_mes + " de " + p.limite_mes }), el("td", { texto: p.ativo ? "ativa" : "revogada" }), el("td", {}, [revogar])]));
    });
    area.appendChild(el("table", {}, [el("thead", {}, [el("tr", {}, ["Parceiro", "Chave", "Usos no mês", "Situação", ""].map(function (t) { return el("th", { texto: t }); }))]), corpo]));
  }
  $("criar-parceiro").addEventListener("click", function () {
    var nome = $("nome-parceiro").value.trim();
    if (!nome) { status("Dê um nome ao parceiro.", true); return; }
    pedir("/api/admin/parceiros", { nome: nome, limite_mes: Number($("limite-parceiro").value) || 100 }).then(function (r) {
      desenharParceiros(r.parceiros);
      $("chave-nova").textContent = "Chave de " + r.novo.nome + " (aparece só agora): " + r.novo.chave;
      $("nome-parceiro").value = "";
    }).catch(function (e) { status(e.message, true); });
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
      .then(function (r) { desenharPilotos(r.pilotos); status(Prisma.n(r.codigos.length, "código criado", "códigos criados") + ": " + r.codigos.join(", ")); })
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
      .then(function (r) { $("confirmar").value = ""; status("Pronto. A cópia foi guardada como " + r.arquivo + ". A PRISMA está vazio, com as contas de demonstração novas."); return carregar(); })
      .catch(function (e) { status(e.message, true); }).then(function () { $("zerar").disabled = false; });
  });

  /* ---------- começo ---------- */
  function carregar() {
    return pedir("/api/admin/estado").then(function (r) {
      estado = r;
      $("senha-admin-caixa").hidden = true;
      ["caixa-dados", "caixa-ia", "caixa-recuperar", "caixa-piloto", "caixa-diagnostico", "caixa-copias", "caixa-parceiros", "caixa-zerar"].forEach(function (id) { $(id).hidden = false; });
      pedir("/api/admin/erros").then(function (r) { desenharErros(r.erros); }).catch(function () { /* segue */ });
      carregarCopias();
      pedir("/api/admin/professores").then(function (r) { desenharProfessores(r.professores); }).catch(function () { /* segue */ });
      pedir("/api/admin/parceiros").then(function (r) { desenharParceiros(r.parceiros); }).catch(function () { /* segue */ });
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
  // esqueci a senha (06/12)
  $("gerar-recuperacao").addEventListener("click", function () {
    var saida = $("rec-saida-admin");
    saida.textContent = "Gerando…";
    pedir("/api/admin/recuperacao", { email: $("rec-email-admin").value }).then(function (r) {
      saida.textContent = "Código: " + r.codigo + ". Vale por 24 horas e só uma vez. Passe ao professor por um canal seguro.";
    }).catch(function (e) { saida.textContent = e.message; });
  });
})();
