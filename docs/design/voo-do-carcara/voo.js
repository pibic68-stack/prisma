/* VOO DO CARCARÁ: guardado em 05/11, NÃO está no site (o time quer pensar melhor no voo).
   Era a parte de voo do web/js/cena.js. Para religar, veja o LEIA-ME.md desta pasta.

   Quatro vezes em cada dia da cena (de tarde, no pôr do sol, à noite e no amanhecer) o carcará sai do galho e
   dá uma volta grande: passa alto por cima da escola, some atrás da placa do texto, reaparece voando baixo
   embaixo dela, sai pela esquerda, atravessa tudo de volta e pousa no mesmo galho (15 a 20 segundos).
   Precisa: no HTML, o pássaro separado do galho (.mascote-poleiro com img.galho + img.passaro) e o css de voo.css.
   Com "Pausar animações" ele nunca voa; se estiver voando, pousa na hora. No celular (< 700 px) não voa. */
(function () {
  var hero = document.querySelector(".hero");
  var mascote = hero && hero.querySelector(".hero-mascote");
  var passaro = mascote && mascote.querySelector(".passaro");
  if (!hero || !passaro) return;

  var visivel = true;
  function reduzido() { return window.prismaMovimentoReduzido && window.prismaMovimentoReduzido(); }

  if ("IntersectionObserver" in window) {
    new IntersectionObserver(function (e) {
      visivel = e[0].isIntersecting;
      hero.classList.toggle("cena-pausada", !visivel);
    }).observe(hero);
  }

  var voador = document.createElement("div");
  voador.className = "carcara-voando";
  voador.setAttribute("aria-hidden", "true");
  hero.appendChild(voador);

  var QUADRO = { cima: 0, meio: 1, baixo: 2, plano: 3 };
  var BATER = ["cima", "meio", "baixo", "meio"];
  var VELOCIDADE = 210;   // pixels por segundo, mais ou menos
  var voo = null;
  var MARCAS = [.03, .28, .53, .78];   // momentos do dia (0 a 1) em que ele voa
  var sol = hero.querySelector(".cena .sol"), faseAntes = null;

  function faseDoDia() { // 0 a 1, lida da animação do sol (a mesma de todo o céu)
    var a = sol && sol.getAnimations ? sol.getAnimations().filter(function (x) { return x.animationName === "cena-sol"; })[0] : null;
    if (!a || a.currentTime == null) return null;
    var d = a.effect.getTiming().duration;
    return (a.currentTime % d) / d;
  }
  function vigiar() {
    var f = faseDoDia();
    if (f === null || reduzido()) { faseAntes = null; return; }
    if (faseAntes !== null && !voo && visivel && !document.hidden && hero.clientWidth >= 700) {
      MARCAS.forEach(function (m) {
        var passou = faseAntes <= f ? (faseAntes < m && m <= f) : (faseAntes < m || m <= f);
        if (passou && !voo) decolar();
      });
    }
    faseAntes = f;
  }

  // Catmull-Rom: curva suave que passa por todos os pontos
  function curva(p, t) {
    var n = p.length - 1, s = Math.min(n - 1e-6, t * n), i = Math.floor(s), u = s - i;
    var a = p[Math.max(0, i - 1)], b = p[i], c = p[i + 1], d = p[Math.min(n, i + 2)];
    function f(k) {
      return 0.5 * ((2 * b[k]) + (-a[k] + c[k]) * u + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * u * u +
        (-a[k] + 3 * b[k] - 3 * c[k] + d[k]) * u * u * u);
    }
    return [f(0), f(1)];
  }
  // tempo → ponto da curva com velocidade quase constante, um pouco mais devagar na decolagem e no pouso
  function tabela(p) {
    var amostras = [], total = 0, ant = curva(p, 0);
    for (var i = 0; i <= 400; i++) {
      var q = curva(p, i / 400);
      total += Math.hypot(q[0] - ant[0], q[1] - ant[1]);
      amostras.push(total);
      ant = q;
    }
    var ponto = function (t) {
      var alvo = (t - Math.sin(2 * Math.PI * t) * 0.3 / (2 * Math.PI)) * total;
      var a = 0, b = 400;
      while (a < b) { var m = (a + b) >> 1; if (amostras[m] < alvo) a = m + 1; else b = m; }
      return curva(p, a / 400);
    };
    ponto.total = total;
    return ponto;
  }

  function decolar() {
    var h = hero.getBoundingClientRect(), r = passaro.getBoundingClientRect();
    var px = r.width / 78;                         // tamanho de um pixel do sprite na tela
    var W = h.width, H = h.height;
    var p0 = [r.left - h.left + 40 * px, r.top - h.top + 40 * px];   // centro do corpo do pássaro pousado
    // a placa do texto fica na frente do pássaro: as viradas acontecem escondidas atrás dela ou fora da tela
    var placa = hero.querySelector(".hero-placa").getBoundingClientRect();
    var borda = placa.right - h.left, livre = W - borda, asa = 84 * px;
    var fundoPlaca = placa.bottom - h.top, centroPlaca = (placa.left + placa.right) / 2 - h.left;
    var baixo = fundoPlaca + (H - fundoPlaca) * .45;            // faixa do jardim, embaixo da placa
    var pontos = [p0,
      [p0[0] - livre * .25, p0[1] - H * .30],                  // sobe para a esquerda
      [borda + livre * .35, H * .10],                           // passa alto, por cima da escola
      [borda - asa * .6, H * .20]];                             // entra atrás da borda da placa
    if (H - fundoPlaca > 56 * px * 1.3) {
      pontos.push(
        [centroPlaca, (fundoPlaca + baixo) / 2],                // desce escondido atrás da placa
        [placa.left - h.left + asa * 1.5, baixo],               // reaparece voando baixo, embaixo da placa
        [-asa * 1.5, baixo - H * .06],                          // sai pela esquerda e vira fora da tela
        [W * .28, baixo - H * .03],                             // volta baixo sobre o jardim
        [borda + livre * .2, H * .30]);                         // sobe pela frente da escola
    } else {
      pontos.push(                                              // sem jardim à vista: duas voltas pelo céu
        [borda + livre * .6, H * .05],
        [W + asa, H * .16],
        [borda + livre * .3, H * .30],
        [borda - asa * .6, H * .12],
        [borda + livre * .45, H * .07]);
    }
    pontos.push(
      [W + asa, p0[1] - H * .40],                               // sai pela direita e vira fora da tela
      [p0[0] + livre * .12, p0[1] - H * .12],
      p0);
    voador.style.setProperty("--px", px);
    var ponto = tabela(pontos);
    var duracao = Math.min(20000, Math.max(15000, ponto.total / VELOCIDADE * 1000));
    voo = { ponto: ponto, duracao: duracao, px: px, inicio: performance.now(), frente: -1, ultimo: p0 };
    mascote.classList.add("voando");
    passaro.classList.add("longe");
    voador.classList.add("ativo");
    requestAnimationFrame(passo);
  }

  function pousar() {
    voador.classList.remove("ativo");
    passaro.classList.remove("longe");
    mascote.classList.remove("voando");
    voo = null;
  }

  function passo(agora) {
    if (!voo) return;
    if (reduzido()) return pousar();
    var passou = agora - voo.inicio, t = passou / voo.duracao;
    if (t >= 1) return pousar();
    var pos = voo.ponto(t);
    var vx = pos[0] - voo.ultimo[0], vy = pos[1] - voo.ultimo[1];
    if (Math.abs(vx) > 0.4) voo.frente = vx < 0 ? -1 : 1;   // -1 = olhando para a esquerda (como no galho)
    voo.ultimo = pos;
    var nome;
    if (voo.duracao - passou < 700) nome = "cima";                  // freia para pousar
    else if (vy > 0.3 && passou > 2000) nome = "plano";             // descendo: plana
    else nome = BATER[Math.floor(passou / 110) % 4];                // subindo ou reto: bate as asas
    var px = voo.px;
    voador.style.backgroundPositionX = (-QUADRO[nome] * 84 * px) + "px";
    var x = Math.round((pos[0] - 39 * px) / px) * px, y = Math.round((pos[1] - 25 * px) / px) * px;
    voador.style.transform = "translate(" + x + "px," + y + "px)" + (voo.frente > 0 ? " scaleX(-1)" : "");
    requestAnimationFrame(passo);
  }

  document.addEventListener("prisma:movimento", function (e) { if (e.detail && e.detail.reduzido && voo) pousar(); });
  setInterval(vigiar, 1000);
  window.prismaVoarAgora = function () { if (!voo && !reduzido()) decolar(); }; // para testar
})();
