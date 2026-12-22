/* Navigation entre écrans, état des données, mise à jour. */
(function () {
  "use strict";
  var ordre = ["tableau", "carte", "reactions", "paire", "simulateur", "essai", "methode"], R = DONNEES.reglages;
  var menu = document.querySelector(".menu"), zone = document.getElementById("contenu");
  ordre.filter(function (p) { return window.PAGES[p]; }).forEach(function (p) { menu.appendChild(O.h("a", { href: "#" + p, "data-p": p }, PAGES[p].nom)); });

  function aller() {
    var m = decodeURIComponent(location.hash.slice(1)).split("/"), p = PAGES[m[0]] ? m[0] : "tableau";
    Array.prototype.forEach.call(menu.children, function (a) { a.dataset.p === p ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"); });
    var actif = menu.querySelector("[aria-current]");
    if (actif) menu.scrollLeft = actif.offsetLeft - menu.offsetLeft - 40;
    document.title = PAGES[p].nom + ", Rémanence";
    O.sansBulle(); zone.textContent = ""; window.scrollTo(0, 0);
    PAGES[p].rendre(zone, m.slice(1));
  }
  window.addEventListener("hashchange", aller);

  var etat = document.getElementById("etat"), texte = O.h("span", { class: "detail" }, "Données du " + O.jour(O.iso(R.calculeAu)) + ", derniers cours le " + O.jourCourt(O.iso(R.dernierPrix)));
  etat.appendChild(texte);
  if (/^http/.test(location.protocol)) {
    fetch("api/etat").then(function (r) { return r.ok ? r.json() : Promise.reject(); }).then(function () {
      var b = O.h("button", { class: "bouton", type: "button" }, "Mettre à jour");
      function suivre() {
        fetch("api/etat").then(function (r) { return r.json(); }).then(function (e) {
          if (e.en_cours) { texte.textContent = e.message || "Mise à jour en cours"; setTimeout(suivre, 1200); }
          else if (e.erreur) { texte.textContent = "Mise à jour impossible : " + e.erreur; b.disabled = false; b.textContent = "Réessayer"; }
          else location.reload();
        });
      }
      b.addEventListener("click", function () {
        b.disabled = true; b.textContent = "Mise à jour…";
        fetch("api/actualiser", { method: "POST", headers: { "X-Remanence": "1" } }).then(suivre, function () { texte.textContent = "Le serveur local ne répond plus."; });
      });
      etat.appendChild(b);
    }, function () { });
  }
  aller();
})();
