/* Simulateur : une annonce, une surprise, et ce qui s'est passé dans les cas comparables. */
(function () {
  "use strict";
  var R = DONNEES.reglages, MIN = 10;
  /* Un point par cas réel, à J0, J+5 et J+20. */
  function points(cas, m, jours) {
    return O.h("div", { style: { margin: "14px 0 4px" } }, O.h("h3", {}, "Répartition des cas"), G.dessiner(150, function (boite, w, h) {
      var svg = O.s("svg", { width: w, height: h }), t = cas.map(function (a) { return { a: a, t: C.trajectoire(a, marcheActuelle) }; }), max = 0;
      jours.forEach(function (k) { t.forEach(function (x) { if (x.t[k] !== null) max = Math.max(max, Math.abs(x.t[k])); }); });
      function px(v) { return 40 + (v / max + 1) / 2 * (w - 52); }
      svg.appendChild(O.s("line", { x1: px(0), x2: px(0), y1: 6, y2: h - 22, class: "zero" }));
      jours.forEach(function (k, i) {
        var y = 24 + i * 40, vus = {};
        svg.appendChild(O.s("line", { x1: 40, x2: w - 12, y1: y, y2: y, class: "axe" })); svg.appendChild(O.s("text", { x: 0, y: y + 4 }, k ? "J+" + k : "J0"));
        t.forEach(function (x) {
          var v = x.t[k]; if (v === null) return;
          var c = Math.round(px(v) / 7), e = vus[c] = (vus[c] || 0) + 1, dy = Math.min(14, Math.floor(e / 2) * 4) * (e % 2 ? 1 : -1);
          var p = O.s("circle", { cx: px(v), cy: y + dy, r: cas.length > 150 ? 2.5 : 4, fill: v > 0 ? "#e0a526" : "#6d8cf2", opacity: cas.length > 150 ? .5 : .8 });
          p.addEventListener("pointermove", function (ev) { O.bulle(ev, x.a.devise + ", " + x.a.ind.nom + ", " + O.datePub(x.a), [{ v: O.signe(v, m.decimales) + " " + m.unite, t: k ? "à J+" + k : "le jour même" }, { v: O.signe(x.a.z, 1) + " σ", t: "surprise" }]); });
          p.addEventListener("pointerleave", O.sansBulle);
          svg.appendChild(p);
        });
      });
      [-max, 0, max].forEach(function (v, i) { svg.appendChild(O.s("text", { x: px(v), y: h - 5, "text-anchor": ["start", "middle", "end"][i] }, O.signe(v, m.decimales) + (i === 2 ? " " + m.unite : ""))); });
      boite.appendChild(svg);
    }, "Répartition des cas"));
  }
  var marcheActuelle = "panier";

  window.PAGES = window.PAGES || {};
  PAGES.simulateur = { nom: "Simulateur", rendre: function (zone, args) {
    var code = C.parCode[args[0]] ? args[0] : "USD.nfp", z = args[1] && isFinite(+args[1]) ? Math.max(-3, Math.min(3, +args[1])) : 1.5, marche = "panier", large = false;
    if (!C.parCode[code]) code = R.indicateurs[0].code;
    var res = O.h("div", { style: { display: "contents" } }), sortie = O.h("output", { class: "grand" }), traduit = O.h("div", { class: "note" }), curseur, attente = 0;
    /* Sans date exacte, aucune réaction n'est mesurable : l'annonce reste dans la liste, et l'écran dit pourquoi. */
    function mesurable(i) { return C.annonces.some(function (a) { return a.ind === i && a.r >= 0 && a.z !== null; }); }
    var options = R.devises.map(function (d) { return { groupe: R.noms[d], options: R.indicateurs.filter(function (i) { return i.devise === d; }).map(function (i) { return [i.code, d + ", " + i.nom + (mesurable(i) ? "" : " (sans date exacte)")]; }) }; });

    function derniere() { var l = C.annonces.filter(function (a) { return a.ind.code === code && a.z !== null; }); return l[l.length - 1]; }
    function traduire() {
      var i = C.parCode[code], a = derniere();
      sortie.textContent = O.signe(z, 1) + " σ"; sortie.className = "grand " + O.classe(z);
      traduit.textContent = "";
      if (!a || !a.amplitude) return;
      var ecart = z * a.amplitude * i.signe, taux = i.mode === "taux";
      var unite = taux ? " pt de taux" : i.unite === "milliers" ? " 000 emplois" : i.unite.charAt(0) === "%" ? " pt" : " pt d'indice";
      var dec = i.unite === "milliers" ? 0 : taux ? 2 : Math.max(1, i.decimales);
      O.ajouter(traduit, ["Soit un chiffre ", O.h("b", {}, O.n(Math.abs(ecart), dec) + unite), ecart === 0 ? "" : ecart > 0 ? " au-dessus" : " au-dessous", " de l'attendu. ", z > 0 ? "Favorable à la devise." : z < 0 ? "Défavorable à la devise." : "Conforme à l'attendu."]);
    }
    function calculer() {
      marcheActuelle = marche;
      var i = C.parCode[code], m = C.marches[marche], tout = C.annonces.filter(function (a) { return a.r >= 0 && a.z !== null && (large ? a.categorie === i.categorie : a.ind.code === code); });
      var cas = tout.filter(function (a) { return C.comparable(a.z, z) && C.trajectoire(a, marche); }), s = C.moyennes(cas, marche), n = cas.length;
      var x = s.map(function (_, k) { return k; }), fy = function (v) { return O.signe(v, m.decimales) + " " + m.unite; }, u = [0, 5, 20];
      res.textContent = "";
      var bornes = Math.abs(z) < .25 ? "entre −0,25 et +0,25 σ" : Math.abs(z) >= 2 ? "d'au moins " + O.n(Math.abs(z) / 2, 2) + " σ dans le même sens" : "de " + O.n(Math.abs(z) / 2, 2) + " à " + O.n(Math.abs(z) * 1.5, 2) + " σ dans le même sens";
      var gauche = O.pan("c8", "Ce qui s'est passé après, " + m.court, O.h("span", { class: "petit" }, "chaque ligne grise est un cas réel"));
      if (n < 1) O.ajouter(gauche, O.h("p", { class: "note" }, marche === "taux" && !DONNEES.prix.taux2a[i.devise] ? "Aucun taux à 2 ans gratuit et quotidien pour cette devise. Choisis un autre marché." : !large && !mesurable(i) ? "Le jour de publication exact de cette annonce n'est pas connu gratuitement. Elle compte dans le score, à une date volontairement tardive, mais mesurer une réaction n'aurait pas de sens. Choisis une autre annonce, ou élargis à toutes celles du même type." : "Aucun cas comparable. Rapproche la surprise de zéro ou élargis aux annonces du même type."));
      else {
        var fond = cas.slice(-60).map(function (a) { return { nom: "", couleur: "#5d7f89", epais: 1, opacite: Math.min(.6, 8 / Math.min(60, n) + .12), y: C.trajectoire(a, marche) }; });
        var g = G.courbes({ hauteur: 360, x: x, graduationsX: [0, 5, 10, 15, 20], formatX: function (v, long) { return long ? (v ? v + " séances plus tard" : "Premier cours après l'annonce") : "J" + (v ? "+" + v : "0"); }, formatY: fy, zero: true, margeGauche: 76,
          muettes: fond, series: [{ nom: "moyenne", couleur: "#e0a526", epais: 3, y: s.map(function (q) { return q.moyenne; }), bande: n >= MIN ? { bas: s.map(function (q) { return q.q1; }), haut: s.map(function (q) { return q.q3; }) } : null }, { nom: "médiane", couleur: "#16a3a3", y: s.map(function (q) { return q.mediane; }) }],
          enPlus: function (k) { return [{ v: O.n(100 * s[k].hausse, 0) + " %", t: "des cas en hausse, sur " + s[k].n }]; }, description: "Trajectoires des cas comparables" });
        O.ajouter(gauche, [G.legende([["Moyenne", "#e0a526"], ["Médiane", "#16a3a3"], ["Cas réels" + (n > 60 ? " (60 derniers)" : ""), "#5d7f89"]].concat(n >= MIN ? [["Moitié centrale des cas", "#4a431f", "plein"]] : [])), g]);
      }
      var droite = O.pan("c4", null);
      O.ajouter(droite, [O.h("div", { class: "chiffre", style: { marginBottom: "10px" } }, O.h("b", { style: { fontSize: "44px" } }, n), O.h("span", {}, "cas comparables sur " + tout.length + " annonces : surprises " + bornes))]);
      if (n < MIN) droite.appendChild(O.h("p", { class: "alerte" }, "Moins de " + MIN + " cas : c'est une collection d'anecdotes, pas une moyenne fiable. " + (large ? "" : "Tu peux élargir aux annonces du même type.")));
      if (n) {
        droite.appendChild(O.h("div", { class: "jours" }, u.map(function (k) { return O.h("div", {}, O.h("b", { class: O.classe(s[k].moyenne) }, O.signe(s[k].moyenne, m.decimales)), O.h("span", { class: "petit" }, (k ? "J+" + k : "J0") + ", en " + m.unite), O.h("div", { class: "petit" }, O.n(100 * s[k].hausse, 0) + " % en hausse")); })));
        var dates = cas.filter(function (a) { return C.trajectoire(a, marche)[0] !== null; }), g0 = C.moyenneGroupee(dates.map(function (a) { return C.trajectoire(a, marche)[0]; }), dates.map(C.mois)), mo = g0.moyenne, et = g0.erreur;
        if (n >= MIN) droite.appendChild(O.h("p", { class: "note" }, "Le jour même, la moyenne est de " + fy(mo) + " avec un intervalle à 90 % de " + O.signe(mo - 1.645 * et, m.decimales) + " à " + O.signe(mo + 1.645 * et, m.decimales) + ". " + (Math.abs(mo) > 1.645 * et ? "Elle est distincte de zéro." : "Elle n'est pas distincte de zéro : ces cas ne permettent pas de prévoir un sens.")));
        droite.appendChild(points(cas, m, u));
        droite.appendChild(O.h("p", { class: "petit", style: { margin: "8px 0 0" } }, "Des cas passés, pas une prévision. " + (derniere() && !derniere().externe ? "La valeur attendue est calculée par le modèle, pas par un consensus d'économistes." : "La valeur attendue vient d'une prévision publiée avant l'annonce.")));
      }
      O.ajouter(res, [gauche, droite]);
      if (n) O.ajouter(res, O.pan("c12", "Les cas comparables", O.h("span", { class: "petit" }, n > 40 ? "les 40 plus récents sur " + n : n + " cas, du plus récent au plus ancien"), O.h("div", { class: "defile", style: { maxHeight: "420px" } }, O.table(
        (large ? [{ t: "" }] : []).concat([{ t: "Annonce" }, { t: "Publiée le" }, { t: "Publié", n: 1 }, { t: "Attendu", n: 1 }, { t: "Surprise", n: 1 }, { t: "J0", n: 1 }, { t: "J+5", n: 1 }, { t: "J+20", n: 1 }, { t: "Valeur attendue d'après" }]),
        cas.slice(-40).reverse().map(function (a) {
          var t = C.trajectoire(a, marche);
          return { c: (large ? [O.h("span", { class: "sigle" }, a.devise)] : []).concat([a.ind.nom + (O.periode(a.periode) ? ", " + O.periode(a.periode) : ""), O.datePub(a), O.valeur(a, a.valeur), O.valeur(a, a.attendu), O.signe(a.z, 1) + " σ"], u.map(function (k) { return { classe: O.classe(t[k]), t: t[k] === null ? "–" : O.signe(t[k], m.decimales) }; }), [O.origine(a)]) };
        }), "collant"))));
    }
    curseur = O.h("input", { type: "range", min: -3, max: 3, step: .1, value: z, class: "curseur", id: "s-z", "aria-label": "Surprise en écarts types", oninput: function () { z = +curseur.value; traduire(); cancelAnimationFrame(attente); attente = requestAnimationFrame(calculer); } });
    var cGauche = O.h("div", { class: "cadran" }, O.champ("Annonce", O.liste(options, code, function (v) { code = v; traduire(); calculer(); }, "s-code")),
      O.champ("Cas retenus", O.choix([[false, "Cette annonce"], [true, "Toutes celles du même type"]], large, function (v) { large = v; calculer(); }, "Cas retenus")));
    O.ajouter(zone, O.h("div", { class: "pavage" }, O.h("div", { class: "simu" }, cGauche,
      O.h("div", { class: "cadran" }, O.h("label", { class: "petit", for: "s-z" }, "Surprise, en écarts types des surprises passées"), curseur, O.h("div", { class: "ligne" }, O.h("span", {}, "−3 très défavorable"), O.h("span", {}, "0"), O.h("span", {}, "+3 très favorable")),
        O.champ("Marché observé", O.choix([["panier", "Contre le panier"], ["dollar", "Contre dollar"], ["taux", "Taux à 2 ans"]], marche, function (v) { marche = v; calculer(); }, "Marché observé"))),
      O.h("div", {}, sortie, traduit)), res));
    traduire(); calculer();
  } };
})();
