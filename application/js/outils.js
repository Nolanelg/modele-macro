/* Petits outils : création d'éléments, formats français, bulle d'aide. */
(function () {
  "use strict";
  var O = window.O = {};
  O.h = function (balise, attributs) {
    var e = document.createElement(balise), i;
    for (var k in attributs || {}) {
      var v = attributs[k];
      if (v === null || v === undefined || v === false) continue;
      if (k === "style" && typeof v === "object") Object.assign(e.style, v);
      else if (k.slice(0, 2) === "on") e.addEventListener(k.slice(2), v);
      else e.setAttribute(k, v === true ? "" : v);
    }
    for (i = 2; i < arguments.length; i++) O.ajouter(e, arguments[i]);
    return e;
  };
  O.ajouter = function (e, x) {
    if (x === null || x === undefined || x === false) return;
    if (Array.isArray(x)) x.forEach(function (y) { O.ajouter(e, y); });
    else e.appendChild(x instanceof Node ? x : document.createTextNode(String(x).replace(/ ([;:?!%»])/g, "\u00a0$1").replace(/« /g, "«\u00a0")));
  };
  O.s = function (balise, attributs, texte) {
    var e = document.createElementNS("http://www.w3.org/2000/svg", balise);
    for (var k in attributs || {}) if (attributs[k] !== null && attributs[k] !== undefined) e.setAttribute(k, attributs[k]);
    if (texte !== undefined) e.textContent = texte;
    return e;
  };

  var formats = {};
  O.n = function (x, d) {
    if (x === null || x === undefined || !isFinite(x)) return "–";
    d = d === undefined ? 2 : d;
    var f = formats[d] || (formats[d] = new Intl.NumberFormat("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d }));
    var t = f.format(Math.abs(x)), zero = !/[1-9]/.test(t);
    return (x < 0 && !zero ? "\u2212" : "") + t;
  };
  O.signe = function (x, d) {
    var t = O.n(x, d);
    return x > 0 && /[1-9]/.test(t) ? "+" + t : t;
  };
  O.pct = function (x, d) { return O.signe(100 * x, d === undefined ? 1 : d) + "\u00a0%"; };
  var UN_JOUR = 864e5;
  function date(options) { var f = new Intl.DateTimeFormat("fr-FR", Object.assign({ timeZone: "UTC" }, options)); return function (j) { return f.format(new Date(j * UN_JOUR)); }; }
  O.jour = date({ day: "numeric", month: "short", year: "numeric" });
  O.jourCourt = date({ day: "numeric", month: "short" });
  O.moisAn = date({ month: "short", year: "numeric" });
  O.annee = date({ year: "numeric" });
  var fp = new Intl.DateTimeFormat("fr-FR", { timeZone: "Europe/Paris", day: "numeric", month: "short", year: "numeric" });
  var fh = new Intl.DateTimeFormat("fr-FR", { timeZone: "Europe/Paris", hour: "2-digit", minute: "2-digit" });
  O.datePub = function (a, heure) {
    var d = new Date(a.publie * 6e4);
    return fp.format(d) + (heure && a.qDate < 2 ? " à " + fh.format(d).replace(":", " h ") : "");
  };
  O.iso = function (t) { return Math.round(Date.parse(t.slice(0, 10) + "T00:00:00Z") / UN_JOUR); };
  var MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
  O.periode = function (p) {
    var m;
    if ((m = /^(\d{4})Q(\d)$/.exec(p))) return "T" + m[2] + " " + m[1];
    if ((m = /^(\d{4})-(\d\d)$/.exec(p))) return MOIS[+m[2] - 1] + " " + m[1];
    return "";
  };
  O.valeur = function (a, x) {
    if (x === null || x === undefined) return "–";
    var i = a.ind;
    if (i.mode === "taux") return O.signe(x, 2) + " pt";
    if (i.unite === "milliers") return O.n(x, 0) + " k";
    return O.n(x, i.decimales) + (i.unite.charAt(0) === "%" ? "\u00a0%" : "");
  };
  O.classe = function (x) { return x > 0 ? "haut" : x < 0 ? "bas" : ""; };

  /* Couleur divergente : jaune = favorable à la devise, bleu = défavorable, gris-vert = neutre. */
  function hex(c) { return [1, 3, 5].map(function (i) { return parseInt(c.slice(i, i + 2), 16); }); }
  var NEUTRE = hex("#2b4149"), PLUS = hex("#e0a526"), MOINS = hex("#6d8cf2");
  O.couleur = function (x, max) {
    if (x === null || !isFinite(x)) return "transparent";
    var t = Math.pow(Math.min(1, Math.abs(x) / max), .8), p = x > 0 ? PLUS : MOINS;
    return "rgb(" + NEUTRE.map(function (n, i) { return Math.round(n + (p[i] - n) * t); }).join(",") + ")";
  };
  /* Encre claire ou foncée : celle qui contraste le mieux avec la case. */
  function lum(c) { return c.reduce(function (t, v, i) { v /= 255; return t + [.2126, .7152, .0722][i] * (v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4)); }, 0); }
  O.encre = function (x, max) {
    var c = O.couleur(x, max).match(/\d+/g);
    if (!c) return "#e4eeec";
    var l = lum(c.map(Number));
    return (l + .05) / .055 > .9 / (l + .05) ? "#050d10" : "#ffffff";
  };
  O.reglette = function (x, max) {
    var l = Math.min(50, 50 * Math.abs(x) / max) + "%";
    return O.h("div", { class: "reglette", "aria-hidden": "true" }, O.h("i", { class: x >= 0 ? "p" : "m", style: { width: l } }));
  };

  /* Bulle d'aide partagée. lignes = [{v: valeur, t: libellé, c: couleur}] */
  O.bulle = function (ev, tete, lignes, pied) {
    var b = document.getElementById("bulle");
    b.textContent = "";
    if (tete) O.ajouter(b, O.h("div", { class: "tete" }, tete));
    (lignes || []).forEach(function (l) {
      O.ajouter(b, O.h("div", { class: "l" }, l.c ? O.h("i", { style: { background: l.c } }) : null, O.h("b", {}, l.v), O.h("span", {}, l.t)));
    });
    if (pied) O.ajouter(b, O.h("div", { class: "tete", style: { margin: "4px 0 0" } }, pied));
    b.hidden = false;
    var r = b.getBoundingClientRect(), x = ev.clientX, y = ev.clientY;
    if (x === undefined || (!x && !y)) { var c = ev.target.getBoundingClientRect(); x = c.right; y = c.top; }
    b.style.left = Math.max(4, x + 16 + r.width > innerWidth ? x - r.width - 14 : x + 16) + "px";
    b.style.top = Math.max(4, Math.min(y + 14, innerHeight - r.height - 6)) + "px";
  };
  O.sansBulle = function () { document.getElementById("bulle").hidden = true; };
  O.aide = function (e, contenu) {
    e.addEventListener("pointermove", function (ev) { var c = contenu(); O.bulle(ev, c[0], c[1], c[2]); });
    e.addEventListener("focus", function (ev) { if (e.matches(":focus-visible")) { var c = contenu(); O.bulle(ev, c[0], c[1], c[2]); } });
    ["pointerleave", "blur"].forEach(function (n) { e.addEventListener(n, O.sansBulle); });
    return e;
  };

  O.choix = function (options, actuel, change, nom) {
    var g = O.h("div", { class: "choix", role: "group", "aria-label": nom });
    options.forEach(function (o) {
      g.appendChild(O.h("button", { type: "button", "aria-pressed": String(o[0] === actuel), onclick: function () {
        Array.prototype.forEach.call(g.children, function (b) { b.setAttribute("aria-pressed", String(b === this)); }, this);
        change(o[0]);
      } }, o[1]));
    });
    return g;
  };
  O.liste = function (options, actuel, change, id) {
    var l = O.h("select", { id: id, onchange: function () { change(l.value); } });
    options.forEach(function (o) {
      if (o.groupe) {
        var g = O.h("optgroup", { label: o.groupe });
        o.options.forEach(function (p) { g.appendChild(O.h("option", { value: p[0], selected: p[0] === actuel }, p[1])); });
        l.appendChild(g);
      } else l.appendChild(O.h("option", { value: o[0], selected: o[0] === actuel }, o[1]));
    });
    return l;
  };
  O.champ = function (nom, controle) {
    return O.h("div", { class: "champ" }, controle.id ? O.h("label", { for: controle.id }, nom) : O.h("span", {}, nom), controle);
  };
  O.pan = function (classe, titre, aCote) {
    var p = O.h("section", { class: "pan " + classe });
    if (titre) p.appendChild(O.h("div", { class: "titre" }, O.h("h2", {}, titre), aCote || null));
    for (var i = 3; i < arguments.length; i++) O.ajouter(p, arguments[i]);
    return p;
  };
  O.table = function (colonnes, lignes, classe) {
    return O.h("table", { class: classe || "" },
      O.h("thead", {}, O.h("tr", {}, colonnes.map(function (c) { return O.h("th", { class: c.n ? "n" : "", scope: "col" }, c.t); }))),
      O.h("tbody", {}, lignes.map(function (l) {
        var tr = O.h("tr", { class: l.lien ? "lien" : "" }, l.c.map(function (x, i) {
          return O.h("td", { class: (colonnes[i].n ? "n " : "") + ((x && x.classe) || "") }, x && x.classe !== undefined ? x.t : x);
        }));
        if (l.lien) tr.addEventListener("click", l.lien);
        return tr;
      })));
  };
  O.puceDate = function (a) {
    var t = [["sur", "date exacte"], ["", "date calculée"], ["moyen", "date plafond"]][a.qDate];
    return O.h("span", { class: "puce " + t[0] }, t[1]);
  };
  O.origine = function (a) {
    if (!a.externe) return "prévision du modèle";
    return a.ind.code === "USD.pib" ? "prévision GDPNow" : "prévision Fed de Cleveland";
  };
})();
