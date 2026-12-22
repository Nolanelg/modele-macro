/* Navigation entre écrans, état des données, mise à jour. */
(function () {
  "use strict";
  var ordre = ["tableau", "carte", "reactions", "paire", "simulateur", "essai", "methode"], R = DONNEES.reglages;
  var menu = document.querySelector(".menu"), zone = document.getElementById("contenu");
  ordre.filter(function (p) { return window.PAGES[p]; }).forEach(function (p) { menu.appendChild(O.h("a", { href: "#" + p, "data-p": p }, PAGES[p].nom)); });

  // séries que rien n'a encore pu fournir : le dire partout, car scores et test en dépendent
  var noms = {}, S = DONNEES.controle.sources, manque = null;
  R.indicateurs.forEach(function (i) { noms[i.code] = i.nom + " (" + i.devise + ")"; });
  var absentes = ["annonces", "prix"].reduce(function (l, g) { return l.concat(Object.keys(S[g]).filter(function (k) { return S[g][k].etat === "absente"; }).map(function (k) { return noms[k] || k.replace("2a_", "taux à 2 ans, "); })); }, []);
  if (absentes.length) manque = O.h("p", { class: "alerte manque", role: "status" }, (absentes.length > 1 ? absentes.length + " séries n'ont pas pu être téléchargées" : "Une série n'a pas pu être téléchargée") + " : " + absentes.slice(0, 5).join(", ") + (absentes.length > 5 ? " et " + (absentes.length - 5) + " de plus" : "") + ". Les scores et le test sont donc incomplets. Clique sur « Mettre à jour » pour réessayer.");

  function aller() {
    var m = decodeURIComponent(location.hash.slice(1)).split("/"), p = PAGES[m[0]] ? m[0] : "tableau";
    Array.prototype.forEach.call(menu.children, function (a) { a.dataset.p === p ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"); });
    document.title = PAGES[p].nom + ", Rémanence";
    O.sansBulle(); zone.textContent = ""; window.scrollTo(0, 0);
    PAGES[p].rendre(zone, m.slice(1));
    if (manque) zone.insertBefore(manque, zone.firstChild);
  }
  window.addEventListener("hashchange", aller);

  var etat = document.getElementById("etat"), texte = O.h("span", { class: "detail" }, "Données du " + O.jour(O.iso(R.calculeAu)) + ", derniers cours le " + O.jourCourt(O.iso(R.dernierPrix)));
  function dire(t) { texte.textContent = texte.title = t; }
  etat.appendChild(texte);
  if (/^http/.test(location.protocol)) {
    fetch("api/etat").then(function (r) { return r.ok ? r.json() : Promise.reject(); }).then(function () {
      var b = O.h("button", { class: "bouton", type: "button" }, "Mettre à jour");
      function suivre() {
        fetch("api/etat").then(function (r) { return r.json(); }).then(function (e) {
          if (e.en_cours) { dire(e.message || "Mise à jour en cours"); setTimeout(suivre, 1200); }
          else if (e.erreur) { dire("Mise à jour impossible : " + e.erreur); b.disabled = false; b.textContent = "Réessayer"; }
          else location.reload();
        });
      }
      b.addEventListener("click", function () {
        b.disabled = true; b.textContent = "Mise à jour…";
        fetch("api/actualiser", { method: "POST", headers: { "X-Remanence": "1" } }).then(suivre, function () { dire("Le serveur local ne répond plus."); });
      });
      etat.appendChild(b);
    }, function () { });
  }
  aller();
})();
