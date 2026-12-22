/* Graphiques SVG : courbes avec réticule, bandes, histogramme, barres. Redessinés à chaque largeur. */
(function () {
  "use strict";
  var G = window.G = {}, s = O.s;

  G.dessiner = function (hauteur, dessin, description) {
    var boite = O.h("div", { class: "graphe", role: "img", "aria-label": description || "" }), large = 0;
    var obs = new ResizeObserver(function (e) {
      var w = Math.floor(e[0].contentRect.width);
      if (w < 40 || Math.abs(w - large) < 1) return;
      large = w;
      boite.textContent = "";
      dessin(boite, w, hauteur);
    });
    obs.observe(boite);
    return boite;
  };

  G.graduations = function (a, b, n) {
    if (!(b > a)) return [a];
    var brut = (b - a) / n, p = Math.pow(10, Math.floor(Math.log10(brut))), m = brut / p;
    var pas = (m < 1.5 ? 1 : m < 3.5 ? 2 : m < 7.5 ? 5 : 10) * p, t = [];
    for (var v = Math.ceil(a / pas - 1e-9) * pas; v <= b + pas * 1e-6; v += pas) t.push(Math.abs(v) < pas * 1e-6 ? 0 : v);
    return t;
  };
  function graduationsTemps(a, b, w) {
    var jours = b - a, t = [], d = new Date(a * 864e5), y = d.getUTCFullYear(), m = d.getUTCMonth();
    var mois = [1, 2, 3, 6, 12, 24, 36, 60, 120].find(function (k) { return jours / (k * 30.4) <= Math.max(3, w / 78); }) || 120;
    if (mois >= 12) { y = Math.ceil(y / (mois / 12)) * (mois / 12); m = 0; } else m = Math.ceil(m / mois) * mois;
    for (var i = 0; i < 80; i++) {
      var j = Date.UTC(y, m + i * mois, 1) / 864e5;
      if (j > b) break;
      if (j >= a) t.push([j, mois >= 12 ? O.annee(j) : O.moisAn(j)]);
    }
    return t;
  }

  /* o : {x, series:[{nom, y, couleur, epais, bande:{bas, haut}, etiquette}], temps, hauteur, formatY, formatX, zones, log,
          yMin, yMax, marques:[{x, z, tete, lignes}], pied, sansCurseur, description} */
  G.courbes = function (o) {
    return G.dessiner(o.hauteur || 240, function (boite, w, h) {
      var fy = o.formatY || function (v) { return O.n(v, 2); }, etiquettes = o.series.some(function (r) { return r.etiquette; });
      var m = { h: 10, d: etiquettes ? (o.margeDroite || 92) : 12, b: o.sansAxeX ? 8 : 24, g: o.margeGauche || 46 };
      var X = o.x, n = X.length, lo = Infinity, hi = -Infinity;
      function voir(v) { if (v !== null && isFinite(v)) { if (v < lo) lo = v; if (v > hi) hi = v; } }
      (o.muettes || []).forEach(function (r) { r.y.forEach(voir); });
      o.series.forEach(function (r) { r.y.forEach(voir); if (r.bande) { r.bande.bas.forEach(voir); r.bande.haut.forEach(voir); } });
      if (o.zero) { voir(0); }
      if (lo === Infinity) { boite.appendChild(O.h("p", { class: "note" }, "Pas de données sur cette période.")); return; }
      if (o.yMin !== undefined) lo = Math.min(lo, o.yMin); if (o.yMax !== undefined) hi = Math.max(hi, o.yMax);
      var tr = o.log ? Math.log : function (v) { return v; };
      var a = tr(lo), b = tr(hi), marge = (b - a) * .06 || Math.abs(a) * .01 || 1; a -= marge * ((o.marques || []).length ? 3 : 1); b += marge;
      var x0 = X[0], x1 = X[n - 1];
      function px(v) { return m.g + (v - x0) / (x1 - x0 || 1) * (w - m.g - m.d); }
      function py(v) { return m.h + (b - tr(v)) / (b - a) * (h - m.h - m.b); }
      var svg = s("svg", { width: w, height: h, viewBox: "0 0 " + w + " " + h });
      (o.zones || []).forEach(function (z) {
        var g = px(Math.max(z.de, x0)), d = px(Math.min(z.a, x1));
        svg.appendChild(s("rect", { x: g, y: m.h, width: Math.max(0, d - g), height: h - m.h - m.b, fill: z.couleur || "#1b3139" }));
        if (z.nom) svg.appendChild(s("text", { x: g + 7, y: m.h + 14 }, z.nom));
      });
      G.graduations(o.log ? lo : a, o.log ? hi : b, Math.max(2, Math.round(h / 58))).forEach(function (v) {
        var y = py(v); if (y < m.h - 1 || y > h - m.b + 1) return;
        svg.appendChild(s("line", { x1: m.g, x2: w - m.d, y1: y, y2: y, class: v === 0 ? "zero" : "axe", opacity: v === 0 ? 1 : .55 }));
        svg.appendChild(s("text", { x: m.g - 7, y: y + 4, "text-anchor": "end" }, fy(v)));
      });
      if (!o.sansAxeX) (o.temps ? graduationsTemps(x0, x1, w - m.g - m.d) : (o.graduationsX || G.graduations(x0, x1, Math.min(10, w / 60))).map(function (v) { return [v, o.formatX ? o.formatX(v) : v]; }))
        .forEach(function (t) {
          var x = px(t[0]);
          svg.appendChild(s("text", { x: Math.min(Math.max(x, m.g + 4), w - m.d - 2), y: h - 6, "text-anchor": "middle" }, t[1]));
        });
      function chemin(y) {
        var d = "", leve = true;
        for (var i = 0; i < n; i++) {
          if (y[i] === null || !isFinite(y[i])) { leve = true; continue; }
          d += (leve ? "M" : "L") + px(X[i]).toFixed(1) + " " + py(y[i]).toFixed(1); leve = false;
        }
        return d;
      }
      (o.muettes || []).forEach(function (r) { svg.appendChild(s("path", { d: chemin(r.y), fill: "none", stroke: r.couleur, "stroke-width": r.epais, opacity: r.opacite })); });
      o.series.forEach(function (r) {
        if (r.bande) {
          var haut = "", bas = "";
          for (var i = 0; i < n; i++) {
            if (r.bande.haut[i] === null || !isFinite(r.bande.haut[i])) continue;
            haut += (haut ? "L" : "M") + px(X[i]).toFixed(1) + " " + py(r.bande.haut[i]).toFixed(1);
            bas = "L" + px(X[i]).toFixed(1) + " " + py(r.bande.bas[i]).toFixed(1) + bas;
          }
          if (haut) svg.appendChild(s("path", { d: haut + bas + "Z", fill: r.couleur, opacity: .17 }));
        }
      });
      o.series.forEach(function (r) {
        svg.appendChild(s("path", { d: chemin(r.y), fill: "none", stroke: r.couleur, "stroke-width": r.epais || 2, "stroke-linejoin": "round", "stroke-linecap": "round", opacity: r.opacite || 1 }));
      });
      /* étiquettes au bout des courbes, écartées pour ne pas se chevaucher */
      if (etiquettes) {
        var e = o.series.filter(function (r) { return r.etiquette; }).map(function (r) {
          var i = n - 1; while (i > 0 && (r.y[i] === null || !isFinite(r.y[i]))) i--;
          return { r: r, y: py(r.y[i]), t: r.etiquette };
        }).sort(function (p, q) { return p.y - q.y; });
        for (var k = 1; k < e.length; k++) e[k].y = Math.max(e[k].y, e[k - 1].y + 15);
        var trop = e.length ? e[e.length - 1].y - (h - m.b) : 0;
        if (trop > 0) e.forEach(function (q) { q.y -= trop; });
        e.forEach(function (q) {
          svg.appendChild(s("line", { x1: w - m.d + 5, x2: w - m.d + 13, y1: q.y, y2: q.y, stroke: q.r.couleur, "stroke-width": 3, "stroke-linecap": "round" }));
          svg.appendChild(s("text", { x: w - m.d + 18, y: q.y + 4, class: "etiquette" }, q.t));
        });
      }
      (o.marques || []).forEach(function (q) {
        if (q.x < x0 || q.x > x1) return;
        var x = px(q.x), y = h - m.b - 5;
        svg.appendChild(s("line", { x1: x, x2: x, y1: y, y2: y - 5 - 5 * Math.min(3, Math.abs(q.z)), stroke: q.z > 0 ? "#f5cb62" : "#a3b7ff", "stroke-width": 2, "stroke-linecap": "round", opacity: .85 }));
      });
      (o.notes || []).forEach(function (q) {
        if (q.x < x0 || q.x > x1 || w < 640) return;
        var x = px(q.x), y = m.h + 34;
        svg.appendChild(s("line", { x1: x, x2: x, y1: y - 8, y2: py(q.y) - 6, stroke: "#a9bfc1", "stroke-width": 1 }));
        q.lignes.forEach(function (t, i) { svg.appendChild(s("text", { x: x + 6, y: y + i * 15, class: "etiquette" }, t)); });
      });
      if (!o.sansCurseur) {
        var fil = s("line", { y1: m.h, y2: h - m.b, stroke: "#a9bfc1", "stroke-width": 1, visibility: "hidden" }); svg.appendChild(fil);
        var points = o.series.map(function (r) { var c = s("circle", { r: 4, fill: r.couleur, stroke: "#12232a", "stroke-width": 2, visibility: "hidden" }); svg.appendChild(c); return c; });
        function placer(i) {
          if (i === null) { fil.setAttribute("visibility", "hidden"); points.forEach(function (c) { c.setAttribute("visibility", "hidden"); }); return; }
          var x = px(X[i]);
          fil.setAttribute("x1", x); fil.setAttribute("x2", x); fil.setAttribute("visibility", "visible");
          o.series.forEach(function (q, k) {
            var ok = q.y[i] !== null && isFinite(q.y[i]);
            points[k].setAttribute("visibility", ok ? "visible" : "hidden");
            if (ok) { points[k].setAttribute("cx", x); points[k].setAttribute("cy", py(q.y[i])); }
          });
        }
        var tous = o.lien || [];
        tous.push(placer);
        var couche = s("rect", { x: m.g, y: 0, width: Math.max(1, w - m.g - m.d), height: h, fill: "transparent" }); svg.appendChild(couche);
        couche.addEventListener("pointermove", function (ev) {
          var r = svg.getBoundingClientRect(), v = x0 + (ev.clientX - r.left - m.g) / (w - m.g - m.d) * (x1 - x0), g = 0, d = n - 1;
          while (d - g > 1) { var c = (g + d) >> 1; if (X[c] < v) g = c; else d = c; }
          var i = v - X[g] < X[d] - v ? g : d, lignes = [];
          tous.forEach(function (f) { f(i); });
          o.series.forEach(function (q) { if (q.y[i] !== null && isFinite(q.y[i])) lignes.push({ v: fy(q.y[i]), t: q.nom, c: q.couleur }); });
          if (o.enPlus) lignes = lignes.concat(o.enPlus(i));
          O.bulle(ev, o.temps ? O.jour(X[i]) : (o.formatX ? o.formatX(X[i], true) : X[i]), lignes, o.pied ? o.pied(i) : null);
        });
        couche.addEventListener("pointerleave", function () { O.sansBulle(); tous.forEach(function (f) { f(null); }); });
      }
      boite.appendChild(svg);
    }, o.description);
  };

  G.legende = function (elements) {
    return O.h("div", { class: "legende" }, elements.map(function (e) {
      return O.h("span", {}, O.h("i", { class: e[2] || "", style: { background: e[1] } }), e[0]);
    }));
  };

  /* o : {barres:[{nom, v, bas, haut, couleur, tete, lignes}], formatY, hauteur} */
  G.barres = function (o) {
    return G.dessiner(o.hauteur || 220, function (boite, w, h) {
      var m = { g: o.margeGauche || 56, d: 8, h: 10, b: 24 }, v = [0];
      o.barres.forEach(function (b) { [b.v, b.bas, b.haut].concat((b.groupe || []).map(function (q) { return q.v; })).forEach(function (x) { if (x !== undefined && isFinite(x)) v.push(x); }); });
      var lo = Math.min.apply(null, v), hi = Math.max.apply(null, v), marge = (hi - lo) * .08 || 1; lo -= marge; hi += marge;
      function py(x) { return m.h + (hi - x) / (hi - lo) * (h - m.h - m.b); }
      var svg = s("svg", { width: w, height: h }), pas = (w - m.g - m.d) / o.barres.length;
      G.graduations(lo, hi, Math.max(2, h / 55)).forEach(function (x) {
        svg.appendChild(s("line", { x1: m.g, x2: w - m.d, y1: py(x), y2: py(x), class: x === 0 ? "zero" : "axe", opacity: x === 0 ? 1 : .55 }));
        svg.appendChild(s("text", { x: m.g - 7, y: py(x) + 4, "text-anchor": "end" }, o.formatY(x)));
      });
      o.barres.forEach(function (b, i) {
        var c = m.g + pas * (i + .5), groupe = b.groupe || [{ v: b.v, couleur: b.couleur }], l = Math.min(b.groupe ? 14 : 34, pas * .8 / groupe.length), zone = s("g", {});
        groupe.forEach(function (q, k) {
          if (!isFinite(q.v)) return;
          var x = c + (k - groupe.length / 2) * l + 1, y0 = py(0), y1 = py(q.v), r = Math.min(3, Math.abs(y1 - y0), (l - 2) / 2), s1 = y1 < y0 ? 1 : -1, d = x + l - 2;
          zone.appendChild(s("path", { d: "M" + x + " " + y0 + "V" + (y1 + s1 * r) + "Q" + x + " " + y1 + " " + (x + r) + " " + y1 + "H" + (d - r) + "Q" + d + " " + y1 + " " + d + " " + (y1 + s1 * r) + "V" + y0 + "Z", fill: q.couleur }));
        });
        if (b.bas !== undefined && isFinite(b.bas)) zone.appendChild(s("line", { x1: c, x2: c, y1: py(b.bas), y2: py(b.haut), stroke: "#e4eeec", "stroke-width": 1.5 }));
        if (!o.pasNom || i % o.pasNom(w) === 0) zone.appendChild(s("text", { x: c, y: h - 6, "text-anchor": "middle" }, b.nom));
        zone.appendChild(s("rect", { x: m.g + pas * i, y: 0, width: pas, height: h, fill: "transparent" }));
        zone.addEventListener("pointermove", function (ev) { O.bulle(ev, b.tete || b.nom, b.lignes); });
        zone.addEventListener("pointerleave", O.sansBulle);
        svg.appendChild(zone);
      });
      boite.appendChild(svg);
    }, o.description);
  };

  G.histogramme = function (o) {
    return G.dessiner(o.hauteur || 170, function (boite, w, h) {
      var m = { g: 8, d: 8, h: 30, b: 22 }, lo = Math.min.apply(null, o.valeurs.concat(o.repere)), hi = Math.max.apply(null, o.valeurs.concat(o.repere));
      var pas = .1; lo = Math.floor(lo / pas) * pas; hi = Math.ceil(hi / pas) * pas;
      var n = Math.max(1, Math.round((hi - lo) / pas)), c = new Array(n).fill(0);
      o.valeurs.forEach(function (v) { c[Math.min(n - 1, Math.floor((v - lo) / pas))]++; });
      var max = Math.max.apply(null, c), l = (w - m.g - m.d) / n, svg = s("svg", { width: w, height: h });
      function px(v) { return m.g + (v - lo) / (hi - lo) * (w - m.g - m.d); }
      c.forEach(function (k, i) {
        var hb = k / max * (h - m.h - m.b), r = s("rect", { x: m.g + i * l + 1, y: h - m.b - hb, width: Math.max(1, l - 2), height: hb, rx: Math.min(3, l / 4), fill: "#4d6f79" });
        r.addEventListener("pointermove", function (ev) { O.bulle(ev, "Sharpe de " + O.n(lo + i * pas, 1) + " à " + O.n(lo + (i + 1) * pas, 1), [{ v: k, t: "tirages au hasard" }]); });
        r.addEventListener("pointerleave", O.sansBulle);
        svg.appendChild(r);
      });
      svg.appendChild(s("line", { x1: m.g, x2: w - m.d, y1: h - m.b, y2: h - m.b, class: "axe" }));
      G.graduations(lo, hi, 6).forEach(function (v) { svg.appendChild(s("text", { x: px(v), y: h - 6, "text-anchor": "middle" }, O.n(v, 1))); });
      var x = px(o.repere), droite = x > w * .6;
      svg.appendChild(s("line", { x1: x, x2: x, y1: 8, y2: h - m.b, stroke: "#e0a526", "stroke-width": 2.5 }));
      svg.appendChild(s("text", { x: x + (droite ? -8 : 8), y: 17, "text-anchor": droite ? "end" : "start", class: "etiquette" }, o.nomRepere));
      boite.appendChild(svg);
    }, o.description);
  };
})();
