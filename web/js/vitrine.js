/* "É isso que fazemos": liga a animação do prisma quando a seção aparece na tela (uma vez só).
   Sem IntersectionObserver (navegador antigo), mostra tudo pronto. */
(function () {
  var grade = document.getElementById("vitrine"), cena = document.getElementById("prisma-cena");
  if (!grade || !cena) return;
  function ligar() { grade.classList.add("ativo"); cena.classList.add("ativo"); }
  if (!("IntersectionObserver" in window)) { ligar(); return; }
  var obs = new IntersectionObserver(function (itens) {
    if (itens.some(function (i) { return i.isIntersecting; })) { ligar(); obs.disconnect(); }
  }, { threshold: 0.35 });
  obs.observe(grade);
})();
