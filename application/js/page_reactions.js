/* Réaction moyenne des marchés, du jour même à J+20. */
(function () {
  "use strict";
  var R = DONNEES.reglages;
  var PERIODES = { tout: ["Depuis 2005", 2005, 2100], avant: ["2005 à 2014", 2005, 2015], milieu: ["2015 à 2021", 2015, 2022], recent: ["Depuis 2022", 2022, 2100] };
  function cas(f) {
    var p = PERIODES[f.periode], a = Date.UTC(p[1], 0, 1) / 6e4, b = Date.UTC(p[2], 0, 1) / 6e4;
    return C.annonces.filter(function (x) {
      return x.r >= 0 && x.z !== null && x.publie >= a && x.publie < b && (f.devise === "toutes" || x.devise === f.devise) &&
        (f.type === "toutes" || x.categorie === f.type || x.ind.code === f.type);
    });
  }
  function pas() { return Array.from({ length: R.horizon + 1 }, function (_, i) { return i; }); }
  function jourX(v, long) { return long ? (v === 0 ? "Premier cours après l'annonce (J0)" : v + " séances plus tard") : "J" + (v ? "+" + v : "0"); }

  function phrase(p, m) {
    var a = p[0], b = p[R.horizon], u = C.marches[m];
    if (!isFinite(a.pente)) return "Pas assez de cas datés pour mesurer une réaction. Élargis la sélection.";
    var sur = Math.abs(a.t) >= 2, t = "Le jour même, une surprise favorable d'un écart type s'accompagne de " + O.signe(a.pente, u.decimales) + " " + u.unite + " sur " + (m === "taux" ? "le taux à 2 ans" : "la devise") + " en moyenne. ";
    if (!sur) return t + "C'est trop faible pour être distingué du hasard.";
    if (Math.abs(b.t) < 2) return t + "Ce mouvement est net. Vingt séances plus tard, il n'est plus distinguable des autres variations du marché.";
    return t + "Vingt séances plus tard, l'écart est de " + O.signe(b.pente, u.decimales) + " " + u.unite + " : le mouvement " + (Math.abs(b.pente) > Math.abs(a.pente) * 1.3 ? "a continué." : "a tenu.");
  }

  window.PAGES = window.PAGES || {};
  PAGES.reactions = { nom: "Réactions", rendre: function (zone, args) {
    var f = { devise: "toutes", type: "emploi", marche: "panier", periode: "tout" };
    if (args[0] && C.parCode[args[0]]) { f.type = args[0]; f.devise = C.parCode[args[0]].devise; }
    var corps = O.h("div", { style: { display: "contents" } }), placeType = O.h("div");
    function listeTypes() {
      var o = [{ groupe: "Types d'annonce", options: [["toutes", "Toutes les annonces"]].concat(Object.keys(R.categories).map(function (c) { return [c, R.categories[c]]; })) }];
      R.devises.filter(function (d) { return f.devise === "toutes" || d === f.devise; }).forEach(function (d) {
        var l = R.indicateurs.filter(function (i) { return i.devise === d && C.annonces.some(function (a) { return a.ind === i && a.r >= 0; }); });
        if (l.length) o.push({ groupe: R.noms[d], options: l.map(function (i) { return [i.code, i.nom]; }) });
      });
      placeType.textContent = "";
      placeType.appendChild(O.champ("Annonce", O.liste(o, f.type, function (v) { f.type = v; peindre(); }, "r-type")));
    }
    function peindre() {
      corps.textContent = "";
      if (f.marche === "dollar" && f.devise === "USD") f.marche = "panier";
      var c = cas(f), p = C.pentes(c, f.marche), u = C.marches[f.marche], x = pas(), fy = function (v) { return O.signe(v, u.decimales) + " " + u.unite; };
      var haut = c.filter(function (a) { return a.z >= .5; }), bas = c.filter(function (a) { return a.z <= -.5; }), mh = C.moyennes(haut, f.marche), mb = C.moyennes(bas, f.marche);
      var vide = !p.some(function (q) { return isFinite(q.pente); });
      O.ajouter(corps, [
        O.h("div", { class: "introduction" }, O.h("p", { class: "verdict" }, phrase(p, f.marche))),
        O.pan("c7", "Réaction pour une surprise d'un écart type", O.h("span", { class: "petit" }, O.n(p[0].n, 0) + " annonces, cumul depuis le dernier cours d'avant"),
          vide ? O.h("p", { class: "note" }, "Moins de dix cas datés avec un cours disponible.") :
          G.courbes({ hauteur: 330, x: x, graduationsX: [0, 5, 10, 15, 20], formatX: jourX, formatY: fy, zero: true, margeGauche: 72, series: [{ nom: "réaction moyenne", couleur: "#e0a526", epais: 2.5, y: p.map(function (q) { return q.pente; }),
            bande: { bas: p.map(function (q) { return q.pente - 1.645 * q.erreur; }), haut: p.map(function (q) { return q.pente + 1.645 * q.erreur; }) } }],
            pied: function (i) { return "Intervalle à 90 % : " + O.signe(p[i].pente - 1.645 * p[i].erreur, u.decimales) + " à " + O.signe(p[i].pente + 1.645 * p[i].erreur, u.decimales) + ", " + p[i].n + " cas"; }, description: "Réaction cumulée de J0 à J+20" }),
          O.h("p", { class: "petit", style: { margin: "6px 0 0" } }, "La bande est l'intervalle à 90 %. Quand elle contient zéro, la réaction n'est pas établie.")),
        O.pan("c5", "Bonnes et mauvaises surprises", O.h("span", { class: "petit" }, "au-delà d'un demi-écart type"),
          G.courbes({ hauteur: 300, x: x, graduationsX: [0, 5, 10, 15, 20], formatX: jourX, formatY: fy, zero: true, margeGauche: 72, series: [
            { nom: "après une surprise favorable (" + (mh[0].n || 0) + " cas)", couleur: "#e0a526", y: mh.map(function (q) { return q.moyenne; }) },
            { nom: "après une surprise défavorable (" + (mb[0].n || 0) + " cas)", couleur: "#6d8cf2", y: mb.map(function (q) { return q.moyenne; }) }], description: "Moyenne des trajectoires selon le sens de la surprise" }),
          G.legende([["Favorable à la devise, " + (mh[0].n || 0) + " cas", "#e0a526"], ["Défavorable, " + (mb[0].n || 0) + " cas", "#6d8cf2"]])),
        tableau()]);
    }
    function tableau() {
      var u = C.marches[f.marche], lignes = [], J = [0, 1, 5, 10, 20];
      function ligne(nom, g, forte, lien) {
        var p = C.pentes(cas(g), g.marche);
        if (!isFinite(p[0].pente)) return;
        lignes.push({ c: [forte ? O.h("b", {}, nom) : O.h("span", { style: { paddingLeft: "12px" } }, nom), O.n(p[0].n, 0)].concat(J.map(function (j) {
          var q = p[j], net = Math.abs(q.t) >= 2;
          return { classe: net ? O.classe(q.pente) + " fort" : "", t: O.h("span", { style: { opacity: net ? 1 : .62 }, title: "t = " + O.n(q.t, 1) }, O.signe(q.pente, u.decimales)) };
        })).concat([O.n(p[0].t, 1)]), lien: lien });
      }
      Object.keys(R.categories).forEach(function (c) {
        ligne(R.categories[c], { devise: f.devise, type: c, marche: f.marche, periode: f.periode }, true, function () { f.type = c; listeTypes(); peindre(); });
        if (f.devise !== "toutes") R.indicateurs.filter(function (i) { return i.devise === f.devise && i.categorie === c; }).forEach(function (i) {
          ligne(i.nom, { devise: f.devise, type: i.code, marche: f.marche, periode: f.periode }, false, function () { f.type = i.code; listeTypes(); peindre(); });
        });
      });
      return O.pan("c12", "Comparer les annonces", O.h("span", { class: "petit" }, C.marches[f.marche].nom + ", en " + u.unite + " pour une surprise d'un écart type. En couleur : distinct du hasard (|t| au-dessus de 2)."),
        O.h("div", { class: "defile" }, O.table([{ t: "Annonce" }, { t: "Cas", n: 1 }].concat(J.map(function (j) { return { t: jourX(j), n: 1 }; })).concat([{ t: "t à J0", n: 1 }]), lignes)),
        O.h("p", { class: "petit", style: { margin: "8px 0 0" } }, "Environ une case sur vingt se colore par simple hasard. Une couleur isolée, sans rien autour, ne prouve pas grand-chose."));
    }
    O.ajouter(zone, O.h("div", { class: "pavage" }, O.h("div", { class: "commandes" },
      O.champ("Devise", O.liste([["toutes", "Toutes les devises"]].concat(R.devises.map(function (d) { return [d, d + ", " + R.noms[d].toLowerCase()]; })), f.devise, function (v) { f.devise = v; if (C.parCode[f.type] && C.parCode[f.type].devise !== v) f.type = C.parCode[f.type].categorie; listeTypes(); peindre(); }, "r-dev")),
      placeType,
      O.champ("Marché observé", O.choix([["panier", "Contre le panier"], ["dollar", "Contre dollar"], ["taux", "Taux à 2 ans"]], f.marche, function (v) { f.marche = v; peindre(); }, "Marché observé")),
      O.champ("Période", O.choix(Object.keys(PERIODES).map(function (k) { return [k, PERIODES[k][0]]; }), f.periode, function (v) { f.periode = v; peindre(); }, "Période"))), corps));
    listeTypes(); peindre();
  } };
})();
