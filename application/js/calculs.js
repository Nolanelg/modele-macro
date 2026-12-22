/* Calculs refaits dans le navigateur : mêmes formules que remanence/modele.py et reactions.py.
   tests/test_application.py vérifie que les deux donnent les mêmes chiffres. */
(function (racine) {
  "use strict";
  var D = racine.DONNEES, C = {};
  var R = D.reglages, S = D.scores, V = D.evenements;

  C.indicateurs = R.indicateurs;
  C.parCode = {};
  R.indicateurs.forEach(function (i) { C.parCode[i.code] = i; });
  C.annonces = V.ind.map(function (k, i) {
    var ind = R.indicateurs[k];
    return { i: i, ind: ind, devise: ind.devise, categorie: ind.categorie, periode: V.periode[i], publie: V.publie[i],
      valeur: V.valeur[i], precedent: V.precedent[i], attendu: V.attendu[i], amplitude: V.amplitude[i], z: V.z[i],
      externe: V.externe[i], qDate: V.qDate[i], qValeur: V.qValeur[i], entree: V.entree[i], poids: V.poids[i], r: -1 };
  });
  D.reactions.ev.forEach(function (i, k) { C.annonces[i].r = k; });
  C.notees = C.annonces.filter(function (a) { return a.z !== null && a.entree !== null; });
  C.dernier = S.jours.length - 1;

  C.score = function (dev, j) { var v = S.score[dev][j]; return v === null ? null : v / 100; };
  C.scorePaire = function (p, j) {
    var a = C.score(p.slice(0, 3), j), b = C.score(p.slice(3), j);
    return a === null || b === null ? null : a - b;
  };
  /* Ce qui reste d'une annonce au jour j, en unités de score. */
  C.reste = function (a, j) {
    if (a.entree === null || a.entree > j) return 0;
    return a.z * a.poids * Math.pow(0.5, (j - a.entree) / R.demiVies[a.categorie]) / (S.amplitude[a.devise][j] / 1000);
  };
  C.contributions = function (dev, j) {
    return C.notees.filter(function (a) { return a.devise === dev && a.entree <= j && j - a.entree < 400; })
      .map(function (a) { return { a: a, reste: C.reste(a, j) }; })
      .sort(function (x, y) { return Math.abs(y.reste) - Math.abs(x.reste); });
  };
  C.parCategorie = function (dev, j) {
    var t = {};
    Object.keys(R.categories).forEach(function (c) { t[c] = 0; });
    C.contributions(dev, j).forEach(function (x) { t[x.a.categorie] += x.reste; });
    return t;
  };

  /* --- statistiques --- */
  C.moyenne = function (x) { return x.length ? x.reduce(function (a, b) { return a + b; }, 0) / x.length : NaN; };
  C.quantile = function (x, q) {
    if (!x.length) return NaN;
    var s = x.slice().sort(function (a, b) { return a - b; }), p = (s.length - 1) * q, k = Math.floor(p);
    return k + 1 < s.length ? s[k] + (p - k) * (s[k + 1] - s[k]) : s[k];
  };
  /* Moyenne et erreur type, avec les cas d'un même mois regroupés : ils ne sont pas indépendants. */
  C.moyenneGroupee = function (r, grappe) {
    var m = C.moyenne(r), sommes = {}, n = r.length;
    r.forEach(function (v, i) { sommes[grappe[i]] = (sommes[grappe[i]] || 0) + v - m; });
    var k = Object.keys(sommes), g = k.length;
    return { moyenne: m, erreur: g > 1 ? Math.sqrt(k.reduce(function (a, c) { return a + sommes[c] * sommes[c]; }, 0) * g / (g - 1)) / n : NaN };
  };
  C.pente = function (z, r, grappe) {
    var n = z.length;
    if (n < 10) return { n: n, pente: NaN, erreur: NaN, t: NaN };
    var mz = C.moyenne(z), mr = C.moyenne(r), sxx = 0, sxy = 0, i;
    for (i = 0; i < n; i++) { sxx += (z[i] - mz) * (z[i] - mz); sxy += (z[i] - mz) * r[i]; }
    if (sxx < 1e-12) return { n: n, pente: NaN, erreur: NaN, t: NaN };
    var b = sxy / sxx, sommes = {};
    for (i = 0; i < n; i++) sommes[grappe[i]] = (sommes[grappe[i]] || 0) + (z[i] - mz) * (r[i] - mr - b * (z[i] - mz));
    var cles = Object.keys(sommes), g = cles.length;
    var v = cles.reduce(function (a, k) { return a + sommes[k] * sommes[k]; }, 0);
    var e = g > 1 ? Math.sqrt(v) / sxx * Math.sqrt(g / (g - 1) * (n - 1) / (n - 2)) : NaN;
    return { n: n, pente: b, erreur: e, t: b / e };
  };

  /* --- réactions --- */
  C.marches = {
    panier: { nom: "Devise contre les sept autres", court: "contre le panier", unite: "%", echelle: 100, decimales: 2 },
    dollar: { nom: "Devise contre dollar", court: "contre dollar", unite: "%", echelle: 100, decimales: 2 },
    taux: { nom: "Taux d'État à 2 ans du pays", court: "taux à 2 ans", unite: "pb", echelle: 10, decimales: 1 }
  };
  C.trajectoire = function (a, marche) {
    if (a.r < 0) return null;
    var t = D.reactions[marche][a.r];
    return t ? t.map(function (v) { return v === null ? null : v / C.marches[marche].echelle; }) : null;
  };
  C.mois = function (a) { var d = new Date(a.publie * 6e4); return d.getUTCFullYear() * 12 + d.getUTCMonth(); };
  C.pentes = function (cas, marche) {
    var t = cas.map(function (a) { return { a: a, t: C.trajectoire(a, marche) }; }).filter(function (x) { return x.t; });
    var sortie = [];
    for (var k = 0; k <= R.horizon; k++) {
      var u = t.filter(function (x) { return x.t[k] !== null; });
      sortie.push(C.pente(u.map(function (x) { return x.a.z; }), u.map(function (x) { return x.t[k]; }), u.map(function (x) { return C.mois(x.a); })));
    }
    return sortie;
  };
  C.moyennes = function (cas, marche) {
    var t = cas.map(function (a) { return C.trajectoire(a, marche); }).filter(Boolean), s = [];
    for (var k = 0; k <= R.horizon; k++) {
      var u = t.map(function (x) { return x[k]; }).filter(function (v) { return v !== null; });
      s.push({ n: u.length, moyenne: C.moyenne(u), mediane: C.quantile(u, .5), q1: C.quantile(u, .25), q3: C.quantile(u, .75),
        hausse: u.length ? u.filter(function (v) { return v > 0; }).length / u.length : NaN });
    }
    return s;
  };
  /* Même règle que reactions.comparables : même sens, entre 0,5 et 1,5 fois l'ampleur choisie. */
  C.comparable = function (z, cible) {
    var a = Math.abs(cible);
    if (a < 0.25) return Math.abs(z) <= 0.25;
    return Math.sign(z) === Math.sign(cible) && Math.abs(z) >= 0.5 * a && (a >= 2 || Math.abs(z) <= 1.5 * a);
  };

  racine.C = C;
  if (typeof module !== "undefined") module.exports = C;
})(typeof window !== "undefined" ? window : globalThis);
