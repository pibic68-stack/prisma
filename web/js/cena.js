/* Cena da página inicial (proposta de 05/11).
   Pausa todas as animações da cena quando ela sai da tela (e volta de onde parou): economiza bateria.
   O voo do carcará e o balão de fala foram tirados em 05/11 (o voo está guardado em docs/design/voo-do-carcara/). */
(function () {
  var hero = document.querySelector(".hero");
  if (!hero || !("IntersectionObserver" in window)) return;
  new IntersectionObserver(function (e) {
    hero.classList.toggle("cena-pausada", !e[0].isIntersecting);
  }).observe(hero);
})();
