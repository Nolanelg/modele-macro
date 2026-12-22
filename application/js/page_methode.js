/* Comment ça marche : court, avec les preuves utiles. */
(function () {
  "use strict";
  var R = DONNEES.reglages, K = DONNEES.controle;
  function exemple() {
    var l = C.annonces.filter(function (a) { return a.ind.code === "USD.cpi" && a.z !== null; });
    return l[l.length - 1];
  }
  function decroissance() {
    var x = Array.from({ length: 61 }, function (_, i) { return i; }), dv = R.demiVies;
    var s = [["Décisions de taux", dv.taux, "#c9921a"], ["Inflation", dv.inflation, "#5f86f0"], ["Emploi", dv.emploi, "#d06a4a"], ["Croissance et enquêtes", dv.croissance, "#16a3a3"]];
    return [G.courbes({ hauteur: 230, x: x, graduationsX: [0, 10, 20, 30, 40, 50, 60], formatX: function (v, long) { return long ? v + " jours ouvrés plus tard" : v; }, formatY: function (v) { return O.n(v, 0) + " %"; }, zero: true, description: "Effet restant selon le type d'annonce",
      series: s.map(function (q) { return { nom: q[0], couleur: q[2], y: x.map(function (t) { return 100 * Math.pow(.5, t / q[1]); }) }; }) }),
    G.legende(s.map(function (q) { return [q[0] + ", moitié en " + q[1] + " jours", q[2]]; }))];
  }
  function heure() {
    var h = K.bce.h10, b = K.bce.bce;
    function barre(nom, q, c) { return { nom: nom, v: q.pente, bas: q.pente - 1.645 * q.erreur, haut: q.pente + 1.645 * q.erreur, couleur: c, tete: nom, lignes: [{ v: O.signe(q.pente, 3) + " %", t: "par écart type de surprise" }, { v: O.n(q.t, 1), t: "t" }, { v: q.n, t: "annonces" }] }; }
    return G.barres({ hauteur: 210, formatY: function (v) { return O.signe(v, 2) + " %"; }, description: "Réaction du dollar selon l'heure du cours",
      barres: [barre("Fed, jour même", h[0], "#c9921a"), barre("Fed, lendemain", h[1], "#c9921a"), barre("BCE, jour même", b[0], "#5f86f0"), barre("BCE, lendemain", b[1], "#5f86f0")] });
  }
  function qualite() {
    var u = 0, tot = 0, ex = 0;
    C.annonces.forEach(function (a) { tot++; if (a.qDate === 0) ex++; if (a.qValeur === 2) u++; });
    var lignes = R.indicateurs.map(function (i) {
      var q = K.qualite[i.code];
      if (!q) return null;
      var v = q.premieres > .9 ? ["sur", "première publication"] : q.nonRevisees > .9 ? ["", "jamais révisé"] : q.premieres + q.nonRevisees > .5 ? ["", "surtout première"] : ["moyen", "version actuelle"];
      var d = q.exactes > .8 ? ["sur", "exacte"] : q.exactes + q.calculees > .5 ? ["", "exacte ou calculée"] : q.exactes > .1 ? ["moyen", "exacte à " + O.n(100 * q.exactes, 0) + " %"] : ["moyen", "date plafond"];
      return { c: [O.h("span", { class: "sigle" }, i.devise), i.nom, O.h("a", { href: i.lien, target: "_blank", rel: "noreferrer" }, i.source), O.h("span", { class: "puce " + v[0] }, v[1]), O.h("span", { class: "puce " + d[0] }, d[1]), q.institution > .05 ? "institution à " + O.n(100 * q.institution, 0) + " %" : "modèle", q.debut ? q.debut.slice(0, 4) : "–", O.n(q.notees, 0), O.jour(O.iso(q.dernierePublication))] };
    }).filter(Boolean);
    return O.pan("c12", "Les " + lignes.length + " séries et leur qualité", O.h("span", { class: "petit" }, O.n(tot, 0) + " annonces depuis 2003, dont " + O.n(100 * ex / tot, 0) + " % à la date exacte et " + O.n(100 * u / tot, 0) + " % connues seulement dans leur version actuelle"),
      O.h("p", { class: "note", style: { marginBottom: "8px" } }, "Une date plafond est la fin du délai habituel de publication : l'annonce entre dans le score trop tard, jamais trop tôt. Ces annonces sont exclues des réactions et du simulateur."),
      O.h("div", { class: "defile", style: { maxHeight: "460px" } }, O.table([{ t: "" }, { t: "Annonce" }, { t: "Source" }, { t: "Chiffre utilisé" }, { t: "Date de publication" }, { t: "Valeur attendue" }, { t: "Depuis", n: 1 }, { t: "Surprises", n: 1 }, { t: "Dernière", n: 1 }], lignes, "collant")));
  }
  var PRIX = { changes_h10: "Cours de change de midi, Réserve fédérale (H.10)", changes_bce: "Fixing de 14 h 15, BCE (contrôle)", taux_directeurs: "Taux directeurs, BRI", "2a_USD": "Taux à 2 ans, Trésor américain", "2a_EUR": "Taux à 2 ans, BCE (États notés AAA)", "2a_GBP": "Taux à 2 ans, Banque d'Angleterre", "2a_JPY": "Taux à 2 ans, ministère des Finances du Japon", "2a_CHF": "Taux à 2 ans, Banque nationale suisse", "2a_CAD": "Taux à 2 ans, Banque du Canada", "2a_AUD": "Taux à 2 ans, Reserve Bank of Australia" };
  function prix() {
    return O.pan("c6", "Cours et taux", null, O.table([{ t: "Série" }, { t: "Dernière valeur", n: 1 }, { t: "État", n: 1 }], Object.keys(PRIX).filter(function (k) { return K.sources.prix[k] && K.sources.prix[k].derniere; }).map(function (k) {
      var q = K.sources.prix[k], vieux = O.iso(R.calculeAu) - O.iso(q.derniere) > 60;
      return { c: [PRIX[k], O.jour(O.iso(q.derniere)), O.h("span", { class: "puce " + (vieux || q.etat !== "a_jour" ? "moyen" : "sur") }, q.etat !== "a_jour" ? "ancienne copie" : vieux ? "série arrêtée" : "à jour")] };
    })));
  }
  function droits() {
    return O.pan("c12", "Sources, droits et mentions", O.h("span", { class: "petit" }, "les données appartiennent à leurs organismes, pas à Rémanence"),
      O.h("p", { class: "note", style: { marginBottom: "8px" } }, "Le dépôt public ne contient que les données librement republiables. Les autres sont téléchargées chez l'organisme au premier lancement et restent sur cet ordinateur : ne les republie pas."),
      O.h("div", { class: "defile" }, O.table([{ t: "Organisme" }, { t: "Utilisé pour" }, { t: "Conditions" }, { t: "Dans le dépôt" }, { t: "Mention" }], R.sources.map(function (s) {
        return { c: [O.h("b", {}, s.nom), s.usage, O.h("a", { href: s.lien, target: "_blank", rel: "noreferrer" }, s.conditions), O.h("span", { class: "puce " + (s.livree ? "sur" : "moyen") }, s.livree ? "oui" : "non, téléchargé ici"), O.h("span", { class: "petit" }, s.mention)] };
      }), "collant")));
  }
  function puces(l) { return O.h("ul", {}, l.map(function (t) { return O.h("li", {}, t); })); }

  window.PAGES = window.PAGES || {};
  PAGES.methode = { nom: "Comment ça marche", rendre: function (zone) {
    var a = exemple(), b = K.bce;
    O.ajouter(zone, O.h("div", { class: "methode", style: { marginTop: "0" } },
      O.h("div", { class: "introduction" }, O.h("p", { class: "verdict" }, "Un chiffre qui surprend fait bouger une devise, puis le marché l'oublie. Rémanence mesure cette surprise, la compare aux autres, et suit ce qu'il en reste jour après jour.")),
      O.pan("c3", "1. La surprise", null, O.h("p", {}, "Le chiffre publié ce jour-là, moins le chiffre attendu."),
        a ? O.h("p", {}, "Exemple : inflation sous-jacente américaine, " + O.periode(a.periode) + ". Publié ", O.h("b", {}, O.valeur(a, a.valeur)), ", attendu ", O.h("b", {}, O.valeur(a, a.attendu)), ".") : null,
        O.h("p", {}, "Le consensus des économistes est payant. La valeur attendue vient donc de la Fed de Cleveland et de GDPNow pour l'inflation et le PIB américains, et partout ailleurs d'une prévision calculée avec les seuls chiffres déjà publiés.")),
      O.pan("c3", "2. Une échelle commune", null, O.h("p", {}, "La surprise est divisée par la taille habituelle des surprises passées du même chiffre."),
        a ? O.h("p", {}, "Dans l'exemple, une surprise habituelle vaut " + O.n(a.amplitude, 2) + " pt. Celle-ci vaut donc ", O.h("b", { class: O.classe(a.z) }, O.signe(a.z, 1) + " écart type"), ".") : null,
        O.h("p", {}, "Le signe + veut toujours dire favorable à la devise. Un chômage plus haut que prévu donne un signe −.")),
      O.pan("c3", "3. L'effet qui s'atténue", null, O.h("p", {}, "Chaque surprise perd la moitié de son effet après un délai propre à son type : " + R.demiVies.taux + " jours ouvrés pour une décision de taux, " + R.demiVies.inflation + " pour l'inflation, " + R.demiVies.emploi + " pour l'emploi, " + R.demiVies.croissance + " pour la croissance et les enquêtes."),
        O.h("p", {}, "Ces délais ont été choisis pour leur logique économique, avant tout test. Ils ne sont pas optimisés.")),
      O.pan("c3", "4. Le score", null, O.h("p", {}, "Le score d'une devise additionne les effets encore présents. Les cinq types d'annonces pèsent autant."),
        O.h("p", {}, "Le total est ramené à son amplitude habituelle : 1 est courant, 2 est rare. Le score d'une paire est l'écart entre ses deux devises.")),
      O.pan("c6", "Ce qu'il reste d'une surprise", O.h("span", { class: "petit" }, "selon les jours ouvrés écoulés"), decroissance()),
      O.pan("c6", "L'heure du cours change tout", O.h("span", { class: "petit" }, "mouvement du dollar pour une surprise américaine d'un écart type"), heure(),
        O.h("p", { style: { margin: "8px 0 0" } }, "Le fixing de la BCE est relevé vers 14 h 15, un quart d'heure avant les chiffres américains de 14 h 30 : il ne voit presque rien le jour même et rattrape le lendemain. Le modèle utilise donc le cours de la Réserve fédérale, relevé à midi à New York. Mesuré sur " + b.h10[0].n + " annonces.")),
      O.pan("c6", "Aucune information du futur", null, O.h("p", {}, "Des tests automatiques le vérifient :"),
        puces(["on détruit toutes les données postérieures à une date : les scores d'avant doivent rester identiques ;", "on recalcule tout comme si l'on était à une date passée : on doit retrouver le même score ;", "aucune annonce n'entre dans un cours relevé avant son heure de publication ;", "les chiffres sont ceux du jour de l'annonce quand ils existent, pas les versions révisées."])),
      O.pan("c6", "Mettre à jour", null, O.h("p", {}, "Lancée par le fichier Windows, l'application affiche un bouton « Mettre à jour » en haut à droite. Il interroge les sources officielles puis refait tous les calculs."),
        O.h("p", {}, "Si une source ne répond pas, la dernière copie reste en place et c'est signalé plus bas. Aucun chiffre n'est inventé pour boucher un trou."), O.h("p", {}, "Aucune clé n'est nécessaire.")),
      qualite(), prix(),
      O.pan("c6", "Les limites", null, puces(["Une prévision calculée n'est pas un consensus. Une partie des surprises était sans doute déjà dans les cours.", "Les cours sont relevés une fois par jour. La réaction des premières minutes est mêlée au reste de la journée.",
        "ALFRED (Fed de Saint-Louis) n'est pas utilisé : ses conditions interdisent de stocker les données. Les premières publications américaines viennent des Fed de Philadelphie, de Cleveland et d'Atlanta, et de l'OCDE.",
        "Pour le Canada et la Nouvelle-Zélande, seules les décisions qui changent le taux sont connues : leurs banques centrales refusent la lecture automatique de leur site.", "Le Japon, la Suisse et les dollars canadien, australien et néo-zélandais ont moins de dates exactes que les États-Unis et l'Europe.", "Ce n'est pas un conseil d'investissement."])),
      droits()));
  } };
})();
