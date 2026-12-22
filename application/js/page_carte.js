/* Carte de chaleur des surprises : par pays et par type d'annonce, puis dans le temps. */
(function () {
  "use strict";
  var R = DONNEES.reglages, S = DONNEES.scores, cats = ["inflation", "emploi", "croissance", "enquetes", "taux"];

  /* Une « salve » : les annonces d'un même type entrées le même jour, comptées une fois. */
  function salves(d, c) {
    var g = {};
    C.notees.forEach(function (a) { if (a.devise === d && a.categorie === c && a.entree <= C.dernier) (g[a.entree] = g[a.entree] || []).push(a); });
    return Object.keys(g).map(Number).sort(function (a, b) { return a - b; }).map(function (e) {
      return { entree: e, z: C.moyenne(g[e].map(function (a) { return a.z; })), a: g[e] };
    });
  }
  var MODES = {
    derniere: { nom: "Dernière surprise", max: 2.5, f: function (s) { return s[s.length - 1].z; }, unite: "en écarts types" },
    trimestre: { nom: "Moyenne des 3 dernières", max: 1.8, f: function (s) { return C.moyenne(s.slice(-3).map(function (x) { return x.z; })); }, unite: "en écarts types" },
    reste: { nom: "Effet encore présent", max: 1.6, f: function (s, d) { return s.reduce(function (t, x) { return t + x.a.reduce(function (u, a) { return u + C.reste(a, C.dernier); }, 0); }, 0); }, unite: "en points de score" }
  };

  function detail(d, c) {
    var liste = salves(d, c).slice(-14).reverse();
    var lignes = [];
    liste.forEach(function (s) { s.a.forEach(function (a) { lignes.push(a); }); });
    return O.pan("c4", R.categories[c] + ", " + R.noms[d].toLowerCase(), O.h("a", { class: "petit", href: "#simulateur/" + (lignes[0] ? lignes[0].ind.code : "") }, "Ouvrir dans le simulateur"),
      O.h("div", { class: "defile", style: { maxHeight: "560px" } }, O.table([{ t: "Annonce" }, { t: "Publié", n: 1 }, { t: "Attendu", n: 1 }, { t: "Surprise", n: 1 }],
        lignes.slice(0, 18).map(function (a) {
          var nom = O.h("div", {}, a.ind.nom, O.h("div", { class: "petit" }, (O.periode(a.periode) ? O.periode(a.periode) + ", publié le " : "") + O.datePub(a)));
          return { c: [nom, O.valeur(a, a.valeur), O.valeur(a, a.attendu), { classe: O.classe(a.z), t: O.signe(a.z, 1) + " σ" }] };
        }), "collant")));
  }

  function frise(categorie) {
    /* moyenne glissante sur trois mois des surprises, mois par mois */
    var debut = 2005 * 12, jMax = new Date(S.jours[C.dernier] * 864e5), fin = jMax.getUTCFullYear() * 12 + jMax.getUTCMonth(), n = fin - debut + 1;
    var t = {};
    R.devises.forEach(function (d) { t[d] = Array.from({ length: n }, function () { return []; }); });
    C.notees.forEach(function (a) { if (categorie !== "toutes" && a.categorie !== categorie) return; var k = C.mois(a) - debut; if (k >= 0 && k < n) t[a.devise][k].push(a.z); });
    function valeur(d, k) { var x = t[d][k].concat(t[d][k - 1] || [], t[d][k - 2] || []); return x.length ? C.moyenne(x) : null; }
    return G.dessiner(8 * 24 + 26, function (boite, w, h) {
      var g = 46, l = (w - g) / n, r = Math.min(3, devicePixelRatio || 1), toile = O.h("canvas", { style: { height: h + "px" } });
      toile.width = w * r; toile.height = h * r;
      var c = toile.getContext("2d"); c.scale(r, r); c.font = "600 13px Archivo, sans-serif"; c.textBaseline = "middle";
      function peindre(survol) {
        c.clearRect(0, 0, w, h);
        R.devises.forEach(function (d, i) {
          c.fillStyle = "#e4eeec"; c.font = "600 13px Archivo, sans-serif"; c.fillText(d, 0, i * 24 + 11);
          for (var k = 0; k < n; k++) { var v = valeur(d, k); c.fillStyle = v === null ? "#16292f" : O.couleur(v, 1.5); c.fillRect(g + k * l, i * 24, l + .6, 22); }
        });
        c.fillStyle = "#83a0a5"; c.font = "400 12px Archivo, sans-serif";
        for (var a = 2006; a * 12 <= fin; a += w > 900 ? 2 : 4) c.fillText(a, g + (a * 12 - debut) * l, 8 * 24 + 12);
        if (survol) { c.strokeStyle = "#f2f8f6"; c.lineWidth = 1.5; c.strokeRect(g + survol.k * l - 1, survol.i * 24 - .5, Math.max(l, 3) + 2, 23); }
      }
      peindre();
      toile.addEventListener("pointermove", function (ev) {
        var b = toile.getBoundingClientRect(), k = Math.floor((ev.clientX - b.left - g) / l), i = Math.floor((ev.clientY - b.top) / 24);
        if (k < 0 || k >= n || i < 0 || i > 7) { O.sansBulle(); peindre(); return; }
        var v = valeur(R.devises[i], k), j = Date.UTC(2005, k, 1) / 864e5; peindre({ k: k, i: i });
        O.bulle(ev, R.noms[R.devises[i]] + ", " + O.moisAn(j), [{ v: v === null ? "–" : O.signe(v, 2), t: "surprise moyenne sur trois mois", c: v === null ? null : v > 0 ? "#e0a526" : "#6d8cf2" }]);
      });
      toile.addEventListener("pointerleave", function () { O.sansBulle(); peindre(); });
      boite.appendChild(toile);
    }, "Surprises moyennes par devise et par mois depuis 2005");
  }

  window.PAGES = window.PAGES || {};
  PAGES.carte = { nom: "Surprises", rendre: function (zone) {
    var mode = "derniere", choix = ["EUR", "inflation"], grille = O.h("div", { class: "carte" }), cote = O.h("div", { style: { display: "contents" } }), tout = {};
    R.devises.forEach(function (d) { cats.forEach(function (c) { tout[d + c] = salves(d, c); }); });
    var echelleUnite = O.h("span");
    function peindre() {
      var M = MODES[mode];
      echelleUnite.textContent = M.unite;
      grille.textContent = "";
      grille.appendChild(O.h("span"));
      cats.forEach(function (c) { grille.appendChild(O.h("div", { class: "col" }, R.categories[c])); });
      R.devises.forEach(function (d) {
        grille.appendChild(O.h("div", { class: "lig" }, O.h("b", {}, d), O.h("span", {}, R.noms[d])));
        cats.forEach(function (c) {
          var s = tout[d + c];
          if (!s.length) { grille.appendChild(O.h("div", { class: "case vide" }, O.h("span", { class: "petit" }, "pas de donnée datée"))); return; }
          var v = M.f(s, d), dernier = s[s.length - 1], b = O.h("button", { class: "case", type: "button", "aria-pressed": String(choix[0] === d && choix[1] === c),
            style: { background: O.couleur(v, M.max), color: O.encre(v, M.max) }, "aria-label": d + ", " + R.categories[c] + " : " + O.signe(v, 1) },
            O.h("div", { class: "z" }, O.signe(v, 1), O.h("small", {}, dernier.a[0].ind.categorie === "taux" ? O.jourCourt(S.jours[dernier.entree]) : O.periode(dernier.a[0].periode))),
            O.h("div", { class: "frise" }, s.slice(-12).map(function (x) { return O.h("i", { style: { background: O.couleur(x.z, 2.5) } }); })));
          O.aide(b, function () {
            return [R.noms[d] + ", " + R.categories[c].toLowerCase(), dernier.a.map(function (a) { return { v: O.signe(a.z, 1) + " σ", t: a.ind.nom + " : " + O.valeur(a, a.valeur) + " publié, " + O.valeur(a, a.attendu) + " attendu", c: a.z > 0 ? "#e0a526" : "#6d8cf2" }; }), "Publié le " + O.datePub(dernier.a[0])];
          });
          b.addEventListener("click", function () { choix = [d, c]; Array.prototype.forEach.call(grille.querySelectorAll(".case"), function (x) { x.setAttribute("aria-pressed", "false"); }); b.setAttribute("aria-pressed", "true"); montrer(); });
          grille.appendChild(b);
        });
      });
    }
    function montrer() { cote.textContent = ""; cote.appendChild(detail(choix[0], choix[1])); }
    var degrade = "linear-gradient(90deg,#6d8cf2,#2b4149,#e0a526)", placeFrise = O.h("div");
    function peindreFrise(c) { placeFrise.textContent = ""; placeFrise.appendChild(frise(c)); }
    O.ajouter(zone, O.h("div", { class: "pavage" },
      O.pan("c8", "Surprises par pays et par type d'annonce", O.choix(Object.keys(MODES).map(function (k) { return [k, MODES[k].nom]; }), mode, function (m) { mode = m; peindre(); }, "Mesure affichée"),
        O.h("div", { class: "echelle", style: { marginBottom: "9px" } }, O.h("span", {}, "défavorable à la devise"), O.h("i", { style: { background: degrade } }), O.h("span", {}, "favorable,"), echelleUnite, O.h("span", { style: { marginLeft: "12px" } }, "Sous chaque chiffre : les douze dernières surprises, la plus récente à droite.")),
        grille),
      cote,
      O.pan("c12", "Vingt ans de surprises, moyenne sur trois mois", O.choix([["toutes", "Toutes"]].concat(cats.map(function (c) { return [c, R.categories[c]]; })), "inflation", peindreFrise, "Type d'annonce"), placeFrise)));
    peindre(); montrer(); peindreFrise("inflation");
  } };
})();
