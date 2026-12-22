/* Résultats du test sur le passé. */
(function () {
  "use strict";
  var E = DONNEES.essai, R = DONNEES.reglages;
  var NOMS = { macro: "Modèle macro", portage: "Portage", tendance: "Tendance", panier: "Panier contre dollar" };
  var COULEURS = { macro: "#c9921a", portage: "#5f86f0", tendance: "#d06a4a", panier: "#16a3a3" };
  var CLES = Object.keys(NOMS), ZONES = [["developpement", "Développement, 2005 à 2021"], ["verification", "Vérification, depuis 2022"], ["tout", "Tout"]];

  function verdict() {
    var m = E.mesures.macro, d = m.developpement, v = m.verification, p = E.mesures.portage.verification, brut = E.mesuresBrut.verification, h = E.hasard.verification.proportion;
    var gagne = v.sharpe_bas > 0, t = [];
    t.push(gagne ? "Le modèle gagne de l'argent après frais sur la période de vérification." : v.rendement > 0 ? "Le modèle est légèrement positif après frais sur la période de vérification, mais l'écart avec zéro n'est pas établi." : "Le modèle ne gagne pas d'argent.");
    t.push("Depuis 2022, période jamais utilisée pour le construire, il fait " + O.pct(v.rendement, 1) + " par an après frais (Sharpe " + O.n(v.sharpe, 2) + "), contre " + O.pct(d.rendement, 1) + " de 2005 à 2021.");
    t.push(brut.rendement > 0 ? "Avant frais, il serait à " + O.pct(brut.rendement, 1) + "." : "Même sans frais, il reste à " + O.pct(brut.rendement, 1) + ".");
    t.push("Un signal tiré au hasard fait aussi bien ou mieux " + O.n(100 * h, 0) + " fois sur 100" + (p.sharpe > v.sharpe ? ", et le simple portage fait mieux (Sharpe " + O.n(p.sharpe, 2) + ")." : "."));
    return t.join(" ");
  }
  function cumul(serie) { var c = 100; return serie.map(function (r) { c *= 1 + r / 1e4; return c; }); }

  function mesures() {
    var col = [{ t: "" }];
    [0, 1].forEach(function () { col.push({ t: "Par an", n: 1 }, { t: "Sharpe", n: 1 }, { t: "Intervalle 90 %", n: 1 }, { t: "Pire perte", n: 1 }); });
    col.push({ t: "Échanges par an", n: 1 });
    var t = O.table(col, CLES.map(function (k) {
      var l = [O.h("span", { style: { whiteSpace: "nowrap" } }, O.h("i", { class: "marqueur", style: { background: COULEURS[k] } }), k === "macro" ? O.h("b", {}, NOMS[k]) : NOMS[k])];
      ["developpement", "verification"].forEach(function (z) {
        var m = E.mesures[k][z];
        l.push({ classe: O.classe(m.rendement), t: O.pct(m.rendement, 1) }, O.h("b", {}, O.n(m.sharpe, 2)), O.n(m.sharpe_bas, 2) + " à " + O.n(m.sharpe_haut, 2), O.pct(m.perte_max, 0));
      });
      return { c: l.concat(["× " + O.n(E.mesures[k].tout.rotation, 0)]) };
    }));
    var haut = O.h("tr", {}, O.h("th", {}), O.h("th", { colspan: 4, scope: "colgroup", style: { textAlign: "center", color: "#a9bfc1" } }, "Développement, 2005 à 2021"), O.h("th", { colspan: 4, scope: "colgroup", style: { textAlign: "center", color: "#e4eeec", background: "#1b3139", borderRadius: "3px" } }, "Vérification, depuis 2022"), O.h("th", {}));
    t.tHead.insertBefore(haut, t.tHead.firstChild);
    return O.pan("c12", "Après frais, contre des stratégies simples", O.h("span", { class: "petit" }, "Sharpe : rendement divisé par le risque. Au-dessus de 0,5, c'est correct ; si l'intervalle contient zéro, rien n'est prouvé."), O.h("div", { class: "defile" }, t));
  }

  function sensibilite() {
    var lignes = [], max = .75;
    function bloc(titre, objet, cles, noms, base) {
      cles.forEach(function (k, i) {
        var q = objet[k];
        lignes.push({ c: [i ? "" : titre, k === base ? O.h("b", {}, noms[i]) : noms[i], O.reglette(q.developpement, max), O.n(q.developpement, 2), O.reglette(q.verification, max), O.n(q.verification, 2)] });
      });
    }
    bloc("Frais", E.frais, ["0", "1", "2", "3"], ["sans frais", "retenus", "doublés", "triplés"], "1");
    bloc("Atténuation", E.demiVies, ["0.5", "1", "2"], ["deux fois plus rapide", "retenue", "deux fois plus lente"], "1");
    bloc("Exécution", E.delais, ["1", "2", "5"], ["le lendemain", "2 jours après", "5 jours après"], "1");
    bloc("Un seul type", E.seuls, Object.keys(R.categories), Object.keys(R.categories).map(function (c) { return R.categories[c].toLowerCase(); }), "");
    return O.pan("c6", "Et si les réglages changeaient", O.h("span", { class: "petit" }, "Sharpe après frais. En gras, le réglage fixé avant le test."),
      O.table([{ t: "" }, { t: "" }, { t: "2005 à 2021" }, { t: "", n: 1 }, { t: "Depuis 2022" }, { t: "", n: 1 }], lignes),
      O.h("p", { class: "note", style: { marginTop: "9px" } }, conclusionReglages()));
  }

  /* L'explication n'est affichée que si les données la confirment encore. */
  function pourquoi() {
    var c = C.annonces.filter(function (a) { return a.r >= 0 && a.z !== null && (a.categorie === "inflation" || a.categorie === "emploi"); });
    var t = c.map(function (a) { return { a: a, t: C.trajectoire(a, "panier") }; }).filter(function (x) { return x.t && x.t[0] !== null && x.t[5] !== null; });
    var z = t.map(function (x) { return x.a.z; }), g = t.map(function (x) { return C.mois(x.a); });
    var j0 = C.pente(z, t.map(function (x) { return x.t[0]; }), g), apres = C.pente(z, t.map(function (x) { return x.t[5] - x.t[0]; }), g);
    if (!(j0.t > 2 && apres.t < 2)) return null;
    return O.h("p", { class: "note" }, "Pourquoi si peu de gain ? Pour l'inflation et l'emploi, la devise bouge bien le jour même (" + O.signe(j0.pente, 2) + " % par écart type, t = " + O.n(j0.t, 1) + "). Mais du lendemain à la cinquième séance, il n'y a plus rien à prendre (" + O.signe(apres.pente, 2) + " %, t = " + O.n(apres.t, 1) + "). Le marché a déjà réagi quand le modèle agit.");
  }
  function conclusionReglages() {
    var noms = Object.keys(E.seuls), bons = noms.filter(function (k) { return E.seuls[k].developpement > .3 && E.seuls[k].verification > .3; });
    var meilleur = noms.slice().sort(function (a, b) { return E.seuls[b].verification - E.seuls[a].verification; })[0], m = E.seuls[meilleur];
    if (bons.length) return "Seul type d'annonce solide sur les deux périodes : " + bons.map(function (k) { return R.categories[k].toLowerCase(); }).join(", ") + ".";
    return "Aucun type d'annonce n'est bon sur les deux périodes à la fois. Pris seul, le meilleur depuis 2022 est « " + R.categories[meilleur].toLowerCase() + " » (" + O.n(m.verification, 2) + "), mais il était à " + O.n(m.developpement, 2) + " avant : le retenir maintenant serait choisir après coup.";
  }

  function hasard() {
    var place = O.h("div"), zone = "verification";
    function peindre() {
      var h = E.hasard[zone], s = E.mesures.macro[zone].sharpe;
      place.textContent = "";
      O.ajouter(place, [G.histogramme({ hauteur: 190, valeurs: h.sharpes, repere: s, nomRepere: "modèle : " + O.n(s, 2), description: "Sharpe de 500 signaux décalés au hasard" }),
        O.h("p", { class: "note" }, "En gris, 500 versions du même signal, décalées au hasard dans le temps. " + O.n(100 * h.proportion, 0) + " % font aussi bien ou mieux que le vrai. Pour y croire, il faudrait moins de 5 %.")]);
    }
    peindre();
    return O.pan("", "Mieux que le hasard ?", O.choix([["developpement", "2005 à 2021"], ["verification", "Depuis 2022"]], zone, function (z) { zone = z; peindre(); }, "Période"), place);
  }

  window.PAGES = window.PAGES || {};
  PAGES.essai = { nom: "Test sur le passé", rendre: function (zone) {
    var series = CLES.slice().reverse().map(function (k) { return { nom: NOMS[k], etiquette: NOMS[k], couleur: COULEURS[k], epais: k === "macro" ? 2.6 : 1.5, y: cumul(E.net[k]) }; });
    var debut = O.iso(R.finDev) + 1, ic = E.classement["5"], par = E.parDevise;
    /* La pire séance, nommée : un professionnel la cherche tout de suite. */
    var pire = E.net.macro.indexOf(Math.min.apply(null, E.net.macro)), valeur = cumul(E.net.macro), franc = O.iso("2015-01-15");
    var note = { x: E.jours[pire], y: valeur[pire - 1], lignes: [O.jour(E.jours[pire]) + " : " + O.n(E.net.macro[pire] / 100, 1) + " % en une séance"].concat(E.jours[pire] === franc ? ["la Banque nationale suisse abandonne", "le cours plancher du franc"] : []) };
    O.ajouter(zone, O.h("div", { class: "pavage" },
      O.h("div", { class: "introduction" }, O.h("p", { class: "verdict" }, verdict())),
      O.pan("c12", "100 investis en 2005, après frais", O.h("span", { class: "petit" }, "Risque visé de " + O.n(100 * R.volCible, 0) + " % par an pour chaque stratégie, portage compris. Échelle logarithmique."),
        G.courbes({ hauteur: 340, x: E.jours, temps: true, log: true, margeDroite: 148, formatY: function (v) { return O.n(v, 0); }, zones: [{ de: debut, a: 99999, nom: "Vérification" }], notes: [note], series: series, description: "Valeur cumulée des quatre stratégies" })),
      mesures(), sensibilite(),
      O.h("div", { class: "c6", style: { display: "grid", gap: "4px", alignContent: "stretch", gridTemplateColumns: "minmax(0, 1fr)", gridTemplateRows: "auto 1fr" } }, hasard(),
        O.pan("", "Gain ou perte du modèle, année par année", null, G.barres({ hauteur: 200, formatY: function (v) { return O.signe(100 * v, 0) + " %"; }, pasNom: function (w) { return w < 700 ? 3 : 2; }, description: "Rendement annuel du modèle",
          barres: E.annees.map(function (a, i) { return { nom: String(a), v: E.annuel.macro[i], couleur: E.annuel.macro[i] >= 0 ? "#c9921a" : "#6d8cf2", tete: String(a), lignes: CLES.map(function (k) { return { v: O.pct(E.annuel[k][i], 1), t: NOMS[k], c: COULEURS[k] }; }) }; }) }))),
      O.pan("c7", "D'où viennent les gains, et la position du jour", O.h("span", { class: "petit" }, "contribution cumulée, avant frais"),
        O.table([{ t: "" }, { t: "2005 à 2021", n: 1 }, { t: "Depuis 2022", n: 1 }, { t: "Position au " + O.jourCourt(O.iso(E.position.jour)) }, { t: "", n: 1 }], R.devises.map(function (d) {
          var w = E.position.poids[d];
          return { c: [O.h("span", {}, O.h("span", { class: "sigle" }, d), " " + R.noms[d].toLowerCase()), { classe: O.classe(par.developpement[d]), t: O.pct(par.developpement[d], 1) }, { classe: O.classe(par.verification[d]), t: O.pct(par.verification[d], 1) }, O.reglette(w, 1), O.pct(w, 0)] };
        }))),
      O.pan("c5", "Comment lire ce test", null,
        O.h("p", { class: "note" }, "Chaque semaine, le modèle achète les devises au score élevé et vend les autres. Il décide au cours de midi à New York et n'exécute que le lendemain."),
        O.h("p", { class: "note" }, "Frais : de " + O.n(Math.min.apply(null, R.devises.map(function (d) { return R.fraisPb[d] || 9; })), 1) + " à " + O.n(Math.max.apply(null, R.devises.map(function (d) { return R.fraisPb[d] || 0; })), 1) + " points de base du montant échangé. Le modèle échange environ " + O.n(E.mesures.macro.tout.rotation, 0) + " fois son capital par an, ce qui fait passer son rendement de " + O.pct(E.mesuresBrut.tout.rendement, 1) + " à " + O.pct(E.mesures.macro.tout.rendement, 1) + " par an."),
        O.h("p", { class: "note" }, "Le classement des devises prévoit mal la semaine suivante : corrélation moyenne de " + O.n(ic.moyenne, 3) + " (t = " + O.n(ic.t, 1) + "). Il faudrait un t au-dessus de 2."),
        pourquoi(),
        O.h("p", { class: "note" }, "Les réglages ont été fixés avant de voir ces résultats, et n'ont pas été retouchés depuis."))));
  } };
})();
