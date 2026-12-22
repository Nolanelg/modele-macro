/* Fiche d'une paire de devises. */
(function () {
  "use strict";
  var R = DONNEES.reglages, S = DONNEES.scores, P = DONNEES.prix;
  var DUREES = { "6m": ["6 mois", 183], "1a": ["1 an", 366], "3a": ["3 ans", 1096], "10a": ["10 ans", 3653], tout: ["Depuis 2005", 99999] };
  var rang = {};
  S.jours.forEach(function (j, i) { rang[j] = i; });

  function cours(p) {
    var a = P.changes[p.slice(0, 3)], b = P.changes[p.slice(3)];
    return P.jours.map(function (_, i) { var x = a ? a[i] : 1, y = b ? b[i] : 1; return x === null || y === null ? null : x / y; });
  }
  function decimales(p) { return p.slice(3) === "JPY" ? 2 : 4; }
  function nonNul(v) { var i = v.length - 1; while (i > 0 && v[i] === null) i--; return i; }

  /* Dernier taux connu, à condition qu'il ait moins de six séances. */
  function recent(t, i) { for (var k = i; k >= 0 && k > i - 6; k--) if (t[k] !== null) return t[k]; return null; }
  function directeur(d, j) {
    var t = P.directeurs[d], v = null;
    for (var i = 0; i < t.length && t[i][0] <= j; i++) v = t[i][1];
    return v;
  }

  /* Rendement de la paire sur les 20 séances suivantes, selon le score du moment. Exécution le lendemain. */
  function quintiles(p, c) {
    var cas = [];
    for (var i = 0; i + 21 < P.jours.length; i += 5) {
      var k = rang[P.jours[i]];
      if (k === undefined || c[i + 1] === null || c[i + 21] === null) continue;
      var s = C.scorePaire(p, k);
      if (s !== null) cas.push([s, 100 * (c[i + 21] / c[i + 1] - 1)]);
    }
    cas.sort(function (x, y) { return x[0] - y[0]; });
    var n = cas.length, q = [];
    for (var g = 0; g < 5; g++) {
      var t = cas.slice(Math.floor(n * g / 5), Math.floor(n * (g + 1) / 5)), r = t.map(function (x) { return x[1]; }), m = C.moyenne(r);
      var e = Math.sqrt(C.moyenne(r.map(function (v) { return (v - m) * (v - m); })) / Math.max(1, r.length / 4));   /* fenêtres de 20 jours tous les 5 jours : un quart de cas indépendants */
      q.push({ de: t[0][0], a: t[t.length - 1][0], n: r.length, m: m, bas: m - 1.645 * e, haut: m + 1.645 * e });
    }
    return q;
  }

  window.PAGES = window.PAGES || {};
  PAGES.paire = { nom: "Paires", rendre: function (zone, args) {
    var p = R.paires.indexOf(args[0]) >= 0 ? args[0] : "EURUSD", A = p.slice(0, 3), B = p.slice(3), duree = "1a", c = cours(p), d = decimales(p);
    var jS = C.dernier, iP = nonNul(c), score = C.scorePaire(p, jS), corps = O.h("div", { style: { display: "contents" } });
    var classement = R.paires.slice().sort(function (x, y) { return C.scorePaire(y, jS) - C.scorePaire(x, jS); });
    function chiffre(v, t, cl) { return O.h("div", { class: "chiffre" }, O.h("b", { class: cl || "" }, v), O.h("span", {}, t)); }
    function evolution(n) { var x = c[iP] / c[iP - n] - 1; return [O.pct(x, 1), O.classe(x)]; }
    var liste = O.liste(R.paires.slice().sort().map(function (x) { return [x, x]; }), p, function (v) { location.hash = "paire/" + v; }, "p-paire");
    var e1 = evolution(5), e2 = evolution(21), e3 = evolution(252);

    function graphiques() {
      corps.textContent = "";
      var fin = P.jours[iP], debut = Math.max(P.jours[0], fin - DUREES[duree][1]), i0 = P.jours.findIndex(function (j) { return j >= debut; });
      var x = P.jours.slice(i0, iP + 1), lien = [], seuil = x.length > 900 ? 2 : 1;
      var marques = C.notees.filter(function (a) { return (a.devise === A || a.devise === B) && a.entree <= jS && Math.abs(a.z) >= seuil && S.jours[a.entree] >= x[0]; })
        .map(function (a) { return { x: S.jours[a.entree], z: a.devise === A ? a.z : -a.z, a: a }; });
      var parJour = {};
      marques.forEach(function (m) { (parJour[m.x] = parJour[m.x] || []).push(m); });
      O.ajouter(corps, O.pan("c8", "Cours et score macro", O.choix(Object.keys(DUREES).map(function (k) { return [k, DUREES[k][0]]; }), duree, function (v) { duree = v; graphiques(); }, "Durée"),
        G.legende([["Annonce favorable à " + A, "#f5cb62"], ["Annonce favorable à " + B, "#a3b7ff"], ["Hauteur du trait : ampleur de la surprise (au moins " + seuil + " σ)", "transparent"]]),
        G.courbes({ hauteur: 375, x: x, temps: true, lien: lien, log: x.length > 900, sansAxeX: true, margeGauche: 58, formatY: function (v) { return O.n(v, d); },
          series: [{ nom: p, couleur: "#e4eeec", epais: 1.7, y: c.slice(i0, iP + 1) }], marques: marques,
          enPlus: function (i) { return (parJour[x[i]] || []).slice(0, 5).map(function (m) { return { v: O.signe(m.a.z, 1) + " σ", t: m.a.devise + ", " + m.a.ind.nom, c: m.z > 0 ? "#f5cb62" : "#a3b7ff" }; }); }, description: "Cours de " + p }),
        G.courbes({ hauteur: 190, x: x, temps: true, lien: lien, zero: true, margeGauche: 58, formatY: function (v) { return O.signe(v, 1); },
          series: [{ nom: "score de la paire", couleur: "#e0a526", y: x.map(function (j) { return rang[j] === undefined ? null : C.scorePaire(p, rang[j]); }) }], description: "Score macro de la paire" })));

      var contributions = C.contributions(A, jS).map(function (k) { return { a: k.a, reste: k.reste }; }).concat(C.contributions(B, jS).map(function (k) { return { a: k.a, reste: -k.reste }; }))
        .sort(function (u, v) { return Math.abs(v.reste) - Math.abs(u.reste); }).slice(0, 13), max = Math.max.apply(null, contributions.map(function (k) { return Math.abs(k.reste); }).concat(.3));
      O.ajouter(corps, O.pan("c4", "Ce qui fait le score aujourd'hui", O.h("span", { class: "petit" }, "+ pousse vers " + A + ", − vers " + B),
        O.table([{ t: "" }, { t: "Annonce" }, { t: "" }, { t: "Effet restant", n: 1 }], contributions.map(function (k) {
          return { c: [O.h("span", { class: "sigle" }, k.a.devise), O.h("div", {}, k.a.ind.nom, O.h("div", { class: "petit" }, O.datePub(k.a) + ", surprise " + O.signe(k.a.z, 1) + " σ")), O.h("div", { style: { width: "64px" } }, O.reglette(k.reste, max)), { classe: O.classe(k.reste), t: O.signe(k.reste, 2) }] };
        }))));

      var q = quintiles(p, c), noms = ["score le plus bas", "bas", "moyen", "haut", "score le plus haut"];
      O.ajouter(corps, O.pan("c4", "Rendement des 20 séances suivantes, selon le score", null,
        G.barres({ hauteur: 230, formatY: function (v) { return O.signe(v, 1) + " %"; }, description: "Rendement moyen selon le score",
          barres: q.map(function (g, i) { return { nom: String(i + 1), v: g.m, bas: g.bas, haut: g.haut, couleur: "#4f8f9c", tete: "Groupe " + (i + 1) + ", " + noms[i], lignes: [{ v: O.signe(g.m, 2) + " %", t: "rendement moyen" }, { v: O.signe(g.bas, 1) + " à " + O.signe(g.haut, 1), t: "intervalle à 90 %" }, { v: O.signe(g.de, 1) + " à " + O.signe(g.a, 1), t: "score" }, { v: g.n, t: "semaines" }] }; }) }),
        O.h("p", { class: "petit", style: { margin: "6px 0 0" } }, "Du score le plus bas (1) au plus haut (5), depuis 2005, hors portage et hors frais. Trait clair : intervalle à 90 %. Un modèle qui prévoit donnerait un escalier montant.")));

      var tA = P.taux2a[A], tB = P.taux2a[B], xt = P.joursTaux, it = xt.findIndex(function (j) { return j >= debut; }), ecart = null, X = xt.slice(it);
      if (tA && tB) ecart = X.map(function (_, i) { var u = recent(tA, it + i), v = recent(tB, it + i); return u === null || v === null ? null : (u - v) / 1000; });
      if (ecart && !ecart.some(function (v) { return v !== null; })) ecart = null;
      var arret = [A, B].filter(function (q) { return P.taux2a[q] && nonNul(P.taux2a[q]) < xt.length - 30; })[0];
      var series = [{ nom: "écart de taux directeurs", couleur: "#16a3a3", etiquette: "directeur", y: X.map(function (j) { var u = directeur(A, j), v = directeur(B, j); return u === null || v === null ? null : u - v; }) }];
      if (ecart) series.unshift({ nom: "écart de taux à 2 ans", couleur: "#d06a4a", etiquette: "à 2 ans", y: ecart });
      O.ajouter(corps, O.pan("c8", "Écart de taux " + A + " moins " + B, O.h("span", { class: "petit" }, arret ? "les taux à 2 ans gratuits pour " + arret + " s'arrêtent le " + O.jour(xt[nonNul(P.taux2a[arret])]) : ecart ? "en points de pourcentage" : "pas de taux à 2 ans gratuit et quotidien pour " + (tA ? B : A)),
        G.courbes({ hauteur: 250, x: X, temps: true, zero: true, margeGauche: 58, margeDroite: 78, formatY: function (v) { return O.signe(v, 2); }, series: series, description: "Écart de taux" })));

      var ev = C.notees.filter(function (a) { return a.devise === A || a.devise === B; }).slice(-12).reverse();
      O.ajouter(corps, O.pan("c12", "Dernières annonces des deux devises", null, O.h("div", { class: "defile" }, O.table([{ t: "" }, { t: "Annonce" }, { t: "Publiée le (heure de Paris)" }, { t: "Publié", n: 1 }, { t: "Attendu", n: 1 }, { t: "Surprise", n: 1 }, { t: "Pour " + p, n: 1 }, { t: "Date" }],
        ev.map(function (a) {
          var z = a.devise === A ? a.z : -a.z;
          return { c: [O.h("span", { class: "sigle" }, a.devise), a.ind.nom + (O.periode(a.periode) ? ", " + O.periode(a.periode) : ""), O.datePub(a, true), O.valeur(a, a.valeur), O.valeur(a, a.attendu), O.signe(a.z, 1) + " σ", { classe: O.classe(z), t: z > 0 ? "pousse à la hausse" : "pousse à la baisse" }, O.puceDate(a)] };
        })))));
    }
    O.ajouter(zone, O.h("div", { class: "pavage" }, O.h("div", { class: "entete-paire" },
      O.champ("Paire", liste), chiffre(O.n(c[iP], d), "cours du " + O.jourCourt(P.jours[iP])), chiffre(e1[0], "en 5 séances", e1[1]), chiffre(e2[0], "en un mois", e2[1]), chiffre(e3[0], "en un an", e3[1]),
      chiffre(O.signe(score, 2), "score macro de la paire", O.classe(score)), chiffre(O.signe(C.score(A, jS), 2), "score " + A, O.classe(C.score(A, jS))), chiffre(O.signe(C.score(B, jS), 2), "score " + B, O.classe(C.score(B, jS))),
      chiffre((classement.indexOf(p) ? classement.indexOf(p) + 1 + "e" : "1re") + " sur 28", "rang de la paire")), corps));
    graphiques();
  } };
})();
