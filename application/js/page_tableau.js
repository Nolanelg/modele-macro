/* Tableau de bord : l'écran de rémanence, le classement des paires, ce qui explique chaque score. */
(function () {
  "use strict";
  var R = DONNEES.reglages, S = DONNEES.scores, FENETRE = 130, TOTAL = 508, MIN = 48, MARGE = 5;

  function ecran(devises, choisir) {
    var j1 = C.dernier, j0 = j1 - FENETRE + 1, toile = O.h("canvas", { "aria-hidden": "true" });
    var boite = O.h("div", { class: "graphe", style: { height: TOTAL + "px", cursor: "crosshair" } }, toile);
    var parDevise = {};
    devises.forEach(function (d) { parDevise[d] = C.notees.filter(function (a) { return a.devise === d && a.entree <= j1 && a.entree > j0 - 260; }); });
    /* Même unité pour les huit lignes : une devise agitée reçoit une ligne plus haute, pas une autre échelle. */
    var bornes = devises.map(function (d) {
      var bas = -.4, haut = .4;
      for (var j = j0; j <= j1; j++) { var v = C.score(d, j); bas = Math.min(bas, v); haut = Math.max(haut, v); }
      parDevise[d].forEach(function (a) { var v = C.reste(a, Math.max(a.entree, j0)); bas = Math.min(bas, v); haut = Math.max(haut, v); });
      return [bas, haut];
    });
    function hauteurs(u) { return bornes.map(function (b) { return Math.max(MIN, Math.round((b[1] - b[0]) * u + 2 * MARGE)); }); }
    var u = 80, H;
    do { u -= .25; H = hauteurs(u); } while (H.reduce(function (x, y) { return x + y; }, 0) > TOTAL && u > 2);
    H[H.length - 1] += TOTAL - H.reduce(function (x, y) { return x + y; }, 0);
    var hauts = H.map(function (_, k) { return H.slice(0, k).reduce(function (x, y) { return x + y; }, 0); });
    var zeros = bornes.map(function (b, k) { return hauts[k] + H[k] / 2 + (b[1] + b[0]) / 2 * u; });
    function ligne(y) { var k = 0; while (k < H.length - 1 && y >= hauts[k + 1]) k++; return k; }
    boite.lignes = H.map(function (h) { return h + "px"; }).join(" ");
    var large = 0, survol = null;
    function px(j) { return (j - j0 + .5) / FENETRE * large; }
    function dessiner() {
      var r = Math.min(3, window.devicePixelRatio || 1), h = TOTAL, c = toile.getContext("2d");
      toile.width = large * r; toile.height = h * r; toile.style.height = h + "px";
      c.setTransform(r, 0, 0, r, 0, 0);
      c.fillStyle = "#0a1519"; c.fillRect(0, 0, large, h);
      devises.forEach(function (d, k) {
        var base = Math.round(zeros[k]);
        c.save(); c.beginPath(); c.rect(0, hauts[k] + 1, large, H[k] - 2); c.clip();
        c.strokeStyle = "#1d3740"; c.lineWidth = 1; c.beginPath(); c.moveTo(0, base + .5); c.lineTo(large, base + .5); c.stroke();
        c.globalCompositeOperation = "lighter";
        parDevise[d].forEach(function (a) {
          var debut = Math.max(a.entree, j0), v = C.reste(a, debut), n = Math.min(j1, debut + 110), p = a.z > 0;
          var x0 = px(debut), x1 = px(n), g = c.createLinearGradient(x0, 0, Math.max(x1, x0 + 1), 0), force = Math.min(1, Math.abs(v) / 1.5);
          var ton = p ? "224,165,38," : "98,130,245,";
          g.addColorStop(0, "rgba(" + ton + (.3 + .5 * force) + ")"); g.addColorStop(.35, "rgba(" + ton + (.16 + .26 * force) + ")"); g.addColorStop(1, "rgba(" + ton + "0)");
          c.fillStyle = g; c.beginPath(); c.moveTo(x0, base);
          for (var j = debut; j <= n; j++) c.lineTo(px(j), base - C.reste(a, j) * u);
          c.lineTo(x1, base); c.closePath(); c.fill();
          if (a.entree >= j0) {   /* l'éclair, au moment de l'annonce */
            c.strokeStyle = "rgba(240,250,255," + (.25 + .7 * Math.min(1, Math.abs(a.z) / 2.2)) + ")"; c.lineWidth = 1.6;
            c.beginPath(); c.moveTo(x0, base); c.lineTo(x0, base - v * u); c.stroke();
          }
        });
        c.globalCompositeOperation = "source-over";
        c.strokeStyle = "#f2f8f6"; c.lineWidth = 1.5; c.lineJoin = "round"; c.beginPath();
        for (var j = j0; j <= j1; j++) { var y = base - C.score(d, j) * u; j === j0 ? c.moveTo(px(j), y) : c.lineTo(px(j), y); }
        c.stroke(); c.restore();
        if (k) { c.fillStyle = "#12232a"; c.fillRect(0, hauts[k] - 1, large, 2); }
      });
      if (survol !== null) { c.strokeStyle = "rgba(200,220,222,.55)"; c.lineWidth = 1; c.beginPath(); c.moveTo(Math.round(px(survol)) + .5, 0); c.lineTo(Math.round(px(survol)) + .5, h); c.stroke(); }
    }
    new ResizeObserver(function (e) { var w = Math.floor(e[0].contentRect.width); if (w > 20 && w !== large) { large = w; dessiner(); } }).observe(boite);
    boite.addEventListener("pointermove", function (ev) {
      var r = boite.getBoundingClientRect(), j = Math.max(j0, Math.min(j1, j0 + Math.floor((ev.clientX - r.left) / r.width * FENETRE)));
      var d = devises[ligne(ev.clientY - r.top)];
      if (j !== survol) { survol = j; dessiner(); }
      var proches = parDevise[d].filter(function (a) { return Math.abs(a.entree - j) <= 1; });
      O.bulle(ev, O.jour(S.jours[j]), [{ v: O.signe(C.score(d, j), 2), t: "score " + d, c: "#f2f8f6" }].concat(proches.map(function (a) {
        return { v: O.signe(a.z, 1), t: a.ind.nom + (O.periode(a.periode) ? ", " + O.periode(a.periode) : ""), c: a.z > 0 ? "#e0a526" : "#6d8cf2" };
      })));
    });
    boite.addEventListener("pointerleave", function () { survol = null; dessiner(); O.sansBulle(); });
    boite.addEventListener("click", function (ev) {
      choisir(devises[ligne(ev.clientY - boite.getBoundingClientRect().top)]);
    });
    return boite;
  }

  function axe() {
    var j1 = C.dernier, j0 = j1 - FENETRE + 1;
    return G.dessiner(20, function (b, w, h) {
      var svg = O.s("svg", { width: w, height: h }), vu = -99;
      for (var j = j0; j <= j1; j++) {
        var d = new Date(S.jours[j] * 864e5), avant = new Date(S.jours[j - 1] * 864e5), x = (j - j0 + .5) / FENETRE * w;
        if (d.getUTCMonth() !== avant.getUTCMonth() && x - vu > 60 && x < w - 40) { vu = x; svg.appendChild(O.s("text", { x: x, y: 14 }, O.moisAn(S.jours[j]))); }
      }
      b.appendChild(svg);
    });
  }

  function detail(d) {
    var j = C.dernier, contributions = C.contributions(d, j).slice(0, 9), cat = C.parCategorie(d, j);
    var p = O.pan("c8", "Ce qui fait le score " + (d === "USD" || d === "CAD" || d === "AUD" || d === "NZD" ? "du " : d === "GBP" ? "de la " : d === "EUR" ? "de l'" : "du ") + R.noms[d].toLowerCase(),
      O.h("span", { class: "petit" }, "Effet restant au " + O.jour(S.jours[j])));
    p.appendChild(O.h("div", { class: "chiffres", style: { margin: "0 0 10px" } }, Object.keys(R.categories).map(function (c) {
      return O.h("div", { class: "chiffre" }, O.h("b", { class: O.classe(Math.round(cat[c] * 100)), style: { fontSize: "18px" } }, O.signe(cat[c], 2)), O.h("span", {}, R.categories[c]));
    })));
    var max = Math.max.apply(null, contributions.map(function (x) { return Math.abs(x.reste); }).concat(.3));
    p.appendChild(O.h("div", { class: "defile" }, O.table(
      [{ t: "Annonce" }, { t: "Publiée le" }, { t: "Publié", n: 1 }, { t: "Attendu", n: 1 }, { t: "Surprise", n: 1 }, { t: "Effet restant" }, { t: "", n: 1 }],
      contributions.map(function (x) {
        var a = x.a;
        return { c: [a.ind.nom + (O.periode(a.periode) ? ", " + O.periode(a.periode) : ""), O.datePub(a), O.valeur(a, a.valeur),
          O.h("span", { title: O.origine(a) }, O.valeur(a, a.attendu)), { classe: O.classe(a.z), t: O.signe(a.z, 1) + " σ" },
          O.h("div", { style: { minWidth: "110px" } }, O.reglette(x.reste, max)), O.signe(x.reste, 2)] };
      }))));
    return p;
  }

  /* Variation du score en cinq jours : surprises nouvelles d'un côté, effets qui s'éteignent de l'autre. */
  function mouvements() {
    var j = C.dernier, lignes = [];
    R.devises.forEach(function (d) {
      var neuf = 0, noms = [];
      C.contributions(d, j).forEach(function (x) { if (x.a.entree > j - 5) { neuf += x.reste; noms.push(x.a.ind.nom.replace(/ \(.*\)|, première estimation|, estimation rapide.*| de la Fed de Philadelphie/g, "")); } });
      lignes.push({ d: d, total: C.score(d, j) - C.score(d, j - 5), neuf: neuf, noms: noms });
    });
    lignes.sort(function (a, b) { return Math.abs(b.total) - Math.abs(a.total); });
    return O.pan("c4", "Ce qui a bougé en cinq jours", null,
      O.table([{ t: "" }, { t: "Score", n: 1 }, { t: "dont nouvelles", n: 1 }, { t: "Annonces entrées dans le score" }], lignes.map(function (l) {
        return { c: [O.h("span", { class: "sigle" }, l.d), { classe: O.classe(Math.round(l.total * 100)), t: O.signe(l.total, 2) }, l.noms.length ? O.signe(l.neuf, 2) : "–",
          l.noms.length ? l.noms.join(", ") : O.h("span", { class: "petit" }, "aucune, les effets s'atténuent")] };
      })),
      O.h("p", { class: "petit", style: { margin: "9px 0 0" } }, "Le reste de la variation vient des effets anciens qui s'éteignent."));
  }

  function dernieres() {
    var j = C.dernier, liste = C.annonces.filter(function (a) { return a.z !== null && a.qDate < 2; }).slice(-11).reverse();
    return O.pan("c12", "Dernières annonces", O.h("a", { href: "#carte", class: "petit" }, "Voir toutes les surprises"),
      O.h("div", { class: "defile" }, O.table([{ t: "" }, { t: "Annonce" }, { t: "Publiée le (heure de Paris)" }, { t: "Publié", n: 1 }, { t: "Attendu", n: 1 }, { t: "Avant", n: 1 }, { t: "Surprise", n: 1 }, { t: "Devise, jour même", n: 1 }, { t: "Valeur attendue d'après" }],
        liste.map(function (a) {
          var t = C.trajectoire(a, "panier"), r = t && t[0] !== null ? t[0] : null;
          return { c: [O.h("span", { class: "sigle" }, a.devise), a.ind.nom + (O.periode(a.periode) ? ", " + O.periode(a.periode) : ""), O.datePub(a, true), O.valeur(a, a.valeur), O.valeur(a, a.attendu),
            a.categorie === "taux" ? O.n(a.precedent, 2) + "\u00a0%" : O.valeur(a, a.precedent), { classe: O.classe(a.z), t: O.signe(a.z, 1) + " σ" },
            r === null ? { classe: "petit", t: "pas encore coté" } : { classe: O.classe(r), t: O.signe(r, 2) + "\u00a0%" }, O.origine(a)], lien: function () { location.hash = "simulateur/" + a.ind.code + "/" + a.z.toFixed(1); } };
        }))));
  }

  window.PAGES = window.PAGES || {};
  PAGES.tableau = { nom: "Tableau de bord", rendre: function (zone, args) {
    var j = C.dernier, devises = R.devises.slice().sort(function (a, b) { return C.score(b, j) - C.score(a, j); });
    var choisie = R.devises.indexOf(args[0]) >= 0 ? args[0] : devises.slice().sort(function (a, b) { return Math.abs(C.score(b, j)) - Math.abs(C.score(a, j)); })[0];
    var gauche = O.h("div", { class: "lignes" }), droite = O.h("div", { class: "lignes" }), place = O.h("div", { class: "c8", style: { display: "contents" } });
    function choisir(d) {
      choisie = d;
      Array.prototype.forEach.call(gauche.children, function (b) { b.setAttribute("aria-pressed", String(b.dataset.d === d)); });
      place.textContent = ""; place.appendChild(detail(d));
    }
    devises.forEach(function (d) {
      var v = C.score(d, j), b = O.h("button", { class: "devise", type: "button", "data-d": d, onclick: function () { choisir(d); } }, O.h("b", {}, d), O.h("span", {}, R.noms[d]));
      gauche.appendChild(b);
      droite.appendChild(O.h("div", { class: "valeur" }, O.h("b", { class: O.classe(Math.round(v * 100)) }, O.signe(v, 2)), O.h("span", {}, O.signe(v - C.score(d, j - 5), 2) + " en 5 j")));
    });
    var paires = R.paires.map(function (p) { return { p: p, v: C.scorePaire(p, j) }; }).sort(function (a, b) { return b.v - a.v; });
    var max = Math.max.apply(null, paires.map(function (x) { return Math.abs(x.v); }));
    var V = DONNEES.essai.mesures.macro;
    var radar = ecran(devises, choisir);
    gauche.style.gridTemplateRows = droite.style.gridTemplateRows = radar.lignes;
    O.ajouter(zone, O.h("div", { class: "pavage" },
      O.pan("c8", "Score macro par devise, six derniers mois", O.h("span", { class: "petit" }, "Calculé au " + O.jour(S.jours[j]) + ", midi à New York"),
        G.legende([["Surprise favorable à la devise", "#e0a526", "plein"], ["Surprise défavorable", "#6d8cf2", "plein"], ["Score (somme des effets restants)", "#f2f8f6"]]),
        O.h("div", { class: "ecran" }, gauche, radar, droite, O.h("span"), axe(), O.h("span"))),
      O.pan("c4", "Classement des paires", O.h("span", { class: "petit" }, "écart de score, première devise moins seconde"),
        O.h("div", {}, paires.map(function (x) {
          return O.h("a", { class: "rang", href: "#paire/" + x.p }, O.h("b", {}, x.p), O.reglette(x.v, max), O.h("span", { class: O.classe(Math.round(x.v * 100)) }, O.signe(x.v, 2)));
        })),
        O.h("p", { class: "note", style: { marginTop: "9px" } }, "Ce classement décrit la situation macro. Ce n'est pas un signal d'achat : suivi à la lettre depuis 2022, il aurait rapporté " + O.pct(V.verification.rendement, 1) + " par an après frais. ", O.h("a", { href: "#essai" }, "Voir le test")),
        O.h("p", { class: "petit", style: { margin: "5px 0 0" } }, "Un score de 1 est un niveau habituel pour la devise, 2 est rare.")),
      place, mouvements(), dernieres()));
    choisir(choisie);
  } };
})();
