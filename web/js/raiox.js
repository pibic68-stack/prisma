/* Página do Raio-x (04/11). Fala com /api/raio-x/pagina e /api/raio-x/material.
   ?selo=CHAVE mostra o último raio-x de um site (quem clica no selo cai aqui). */
(function () {
  var $ = function (id) { return document.getElementById(id); };
  var estado = $("estado");

  // ---- abas (setas do teclado trocam, como o padrão de abas da WAI-ARIA) ----
  var abas = [$("aba-pagina"), $("aba-material")];
  function escolher(i, focar) {
    abas.forEach(function (a, k) {
      a.setAttribute("aria-selected", k === i ? "true" : "false");
      a.tabIndex = k === i ? 0 : -1;
      $(a.getAttribute("aria-controls")).hidden = k !== i;
    });
    if (focar) abas[i].focus();
  }
  abas.forEach(function (a, i) {
    a.addEventListener("click", function () { escolher(i, false); });
    a.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight" || e.key === "ArrowLeft") { escolher(i === 0 ? 1 : 0, true); e.preventDefault(); }
    });
  });

  function esc(t) { var d = document.createElement("div"); d.textContent = t == null ? "" : String(t); return d.innerHTML; }

  function erroDe(r, corpo) {
    if (r.status === 429) return (corpo && corpo.detail) || "Limite de hoje atingido. Volte amanhã.";
    if (r.status === 413) return "Arquivo grande demais.";
    return (corpo && corpo.detail) || "Não deu certo. Tente de novo.";
  }

  function pedir(caminho, opcoes) {
    if (location.protocol === "file:") {
      return Promise.reject(new Error("O raio-x precisa do servidor da PRISMA. Abra pelo publicar.bat ou pelo site."));
    }
    return fetch(caminho, opcoes).then(function (r) {
      return r.json().catch(function () { return null; }).then(function (corpo) {
        if (!r.ok) throw new Error(erroDe(r, corpo));
        return corpo;
      });
    });
  }

  function item(i) {
    // exemplo que já está dito no detalhe ("Informação em cor: laranja." + exemplo "laranja") não se repete;
    // até 3 exemplos curtos aparecem direto na frase; só lista longa vai para "Ver exemplos" (05/11)
    var exemplos = (i.exemplos || []).filter(function (e) { return (i.detalhe || "").indexOf(e) < 0; });
    var curtos = exemplos.length <= 3 && exemplos.every(function (e) { return String(e).length <= 40; });
    var ex = !exemplos.length ? "" : curtos
      ? "<p>Exemplos: " + exemplos.map(esc).join("; ") + ".</p>"
      : "<details><summary>Ver exemplos (" + exemplos.length + ")</summary><ul>" +
        exemplos.map(function (e) { return "<li>" + esc(e) + "</li>"; }).join("") + "</ul></details>";
    var marca = i.ok ? '<span class="marca-ok" aria-hidden="true">✓</span>' : '<span class="marca-falha" aria-hidden="true">✗</span>';
    return '<li class="' + (i.ok ? "ok" : "falha") + '">' + marca + "<div><strong>" + esc(i.titulo) + "</strong>" +
      '<span class="sr">' + (i.ok ? " (está bom)" : " (corrigir)") + "</span>" +
      '<p class="codigos">Manual ' + esc(i.criterio) + (i.wcag ? " · WCAG " + esc(i.wcag) : "") + "</p>" +
      "<p>" + esc(i.detalhe) + "</p>" + (i.ok ? "" : '<p class="como"><strong>Como corrigir:</strong> ' + esc(i.como_corrigir) + "</p>") +
      ex + "</div></li>";
  }

  function mostrar(r) {
    var validos = r.itens.filter(function (i) { return !i.nao_se_aplica; });
    var falhas = validos.filter(function (i) { return !i.ok; }).sort(function (a, b) { return b.peso - a.peso; });
    var acertos = validos.filter(function (i) { return i.ok; });
    $("nota").textContent = r.nota;
    $("nota").className = "nota faixa-" + r.faixa;
    var faixa = { boa: "boa", media: "média", baixa: "baixa" }[r.faixa];
    $("resumo").innerHTML = "<strong>Nota " + r.nota + " de 100 (" + faixa + ").</strong> " +
      (falhas.length ? Prisma.n(falhas.length, "ponto", "pontos") + " para corrigir." : "Nenhuma barreira encontrada nos itens conferidos.");
    $("sobre").textContent = (r.tipo === "pagina" ? "Página: " + (r.titulo || r.url) : "Material: " + (r.titulo || r.origem)) +
      " · " + r.data.split("-").reverse().join("/");
    $("falhas").innerHTML = falhas.length ? falhas.map(item).join("") : "<li class='ok'>Nada a corrigir nos itens conferidos. 🎉</li>";
    $("acertos").innerHTML = acertos.map(item).join("");
    $("n-ok").textContent = acertos.length;
    $("nao-conferido").innerHTML = (r.nao_conferido || []).map(function (t) { return "<li>" + esc(t) + "</li>"; }).join("");
    var caixa = $("selo-caixa");
    caixa.hidden = !(r.selo && r.chave);
    if (!caixa.hidden) {
      var base = location.origin;
      var img = base + "/api/selo/" + r.chave + ".svg", link = base + "/raio-x.html?selo=" + r.chave;
      $("selo-img").src = img;
      $("selo-img").alt = "Selo do raio-x PRISMA: " + r.nota + " de 100";
      $("selo-codigo").value = '<a href="' + link + '"><img src="' + img + '" alt="Raio-x de acessibilidade PRISMA: ' +
        r.nota + ' de 100" width="196" height="40"></a>';
    }
    $("resultado").hidden = false;
    $("resultado").focus();
  }

  function rodando(t) { estado.textContent = t; estado.classList.remove("erro"); }
  function falhou(e) { estado.textContent = e.message; estado.classList.add("erro"); }

  $("painel-pagina").addEventListener("submit", function (e) {
    e.preventDefault();
    rodando("Abrindo a página e conferindo… (até 15 segundos)");
    pedir("/api/raio-x/pagina", { method: "POST", headers: { "Content-Type": "application/json", "X-Prisma": "1" },
      body: JSON.stringify({ url: $("url").value }) })
      .then(function (r) { rodando(""); mostrar(r); }, falhou);
  });
  $("painel-material").addEventListener("submit", function (e) {
    e.preventDefault();
    var arq = $("arquivo").files[0];
    if (!arq) return;
    if (arq.size > 15 * 1024 * 1024) { falhou(new Error("O arquivo passa de 15 MB.")); return; }
    var dados = new FormData(); dados.append("arquivo", arq);
    rodando("Lendo o material… (PDF grande pode levar meio minuto)");
    pedir("/api/raio-x/material", { method: "POST", headers: { "X-Prisma": "1" }, body: dados })
      .then(function (r) { rodando(""); mostrar(r); }, falhou);
  });
  $("copiar-selo").addEventListener("click", function () {
    var t = $("selo-codigo");
    t.select();
    (navigator.clipboard ? navigator.clipboard.writeText(t.value) : Promise.reject())
      .then(function () { $("selo-copiado").textContent = "Código copiado."; },
            function () { document.execCommand("copy"); $("selo-copiado").textContent = "Código copiado."; });
  });

  // quem clicou num selo: mostra o raio-x guardado daquele site
  // páginas de teste do Cursinho Exemplo (?exemplo=ruim ou ?exemplo=boa)
  function exemplo(nome) {
    rodando("Fazendo o raio-x da página de exemplo…");
    pedir("/api/raio-x/exemplo/" + nome, { method: "POST", headers: { "X-Prisma": "1" } })
      .then(function (r) { rodando(""); mostrar(r); }, falhou);
  }
  document.querySelectorAll("[data-exemplo]").forEach(function (b) {
    b.addEventListener("click", function () { exemplo(b.getAttribute("data-exemplo")); });
  });
  var ex = new URLSearchParams(location.search).get("exemplo");
  if (ex === "ruim" || ex === "boa") exemplo(ex);
  var selo = new URLSearchParams(location.search).get("selo");
  var url = new URLSearchParams(location.search).get("u");
  if (url) $("url").value = url;
  if (selo && /^[0-9a-f]{16}$/.test(selo)) {
    pedir("/api/raio-x/" + selo).then(function (r) {
      rodando("Último raio-x de " + r.url + ": nota " + r.nota + " de 100, em " + r.data.split("-").reverse().join("/") +
        ". Para ver os detalhes, faça o raio-x de novo.");
      $("url").value = r.url;
    }, falhou);
  }
})();
