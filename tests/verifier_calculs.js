// Appelé par test_application.py : charge les vrais fichiers de l'application et renvoie ses calculs en JSON.
const path = require("path");
const app = path.join(__dirname, "..", "application");
global.window = global;
for (const f of ["reglages", "scores", "evenements", "reactions", "prix"]) require(path.join(app, "donnees", f + ".js"));
const C = require(path.join(app, "js", "calculs.js"));
const R = global.DONNEES.reglages, S = global.DONNEES.scores;

const scores = [];
for (let j = 300; j <= C.dernier; j += 271) for (const d of R.devises) {
  const somme = C.notees.filter(a => a.devise === d && a.entree <= j).reduce((t, a) => t + C.reste(a, j), 0);
  scores.push({ d, j, jour: S.jours[j], somme, score: C.score(d, j) });
}
const cibles = [-3, -2, -1.5, -0.7, -0.25, -0.1, 0, 0.1, 0.25, 0.6, 1.5, 1.9, 2, 3];
const grille = Array.from({ length: 121 }, (_, i) => (i - 60) / 20);
const comparables = cibles.map(c => ({ c, garde: grille.map(z => C.comparable(z, c)) }));
const pentes = {};
for (const code of ["USD.nfp", "USD.cpi", "EUR.cpi", "CAD.chomage", "GBP.taux"]) {
  const cas = C.annonces.filter(a => a.ind.code === code && a.r >= 0 && a.z !== null);
  pentes[code] = C.pentes(cas, "panier").filter((_, k) => [0, 5, 20].includes(k));
}
console.log(JSON.stringify({ scores, grille, comparables, pentes }));
