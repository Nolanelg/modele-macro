/* Point d'entrée : ouvre l'application si les données sont là, sinon accompagne le premier lancement. */
(function () {
  "use strict";
  var FICHIERS = ["reglages", "scores", "evenements", "reactions", "prix", "essai", "controle"];
  var SCRIPTS = ["calculs", "outils", "graphes", "page_tableau", "page_carte", "page_reactions", "page_paire", "page_simulateur", "page_essai", "page_methode", "application"];
  var D = window.DONNEES || {};
  if (FICHIERS.every(function (f) { return D[f]; })) {
    SCRIPTS.forEach(function (n) { var s = document.createElement("script"); s.src = "js/" + n + ".js"; s.async = false; document.body.appendChild(s); });
    return;
  }

  var zone = document.getElementById("contenu");
  function bloc(balise, classe, texte) { var e = document.createElement(balise); if (classe) e.className = classe; if (texte) e.textContent = texte; return e; }
  function ecran(titre, textes) {
    var s = bloc("section", "premier");
    s.appendChild(bloc("h1", "", titre));
    textes.forEach(function (t) { s.appendChild(bloc("p", "", t)); });
    zone.textContent = ""; zone.appendChild(s);
    return s;
  }
  document.title = "Premier lancement, Rémanence";

  function sansServeur() {
    var s = ecran("Les données ne sont pas encore là", [
      "Certains organismes interdisent de redistribuer leurs chiffres. Rémanence les télécharge donc chez eux au premier lancement, et ils restent sur ton ordinateur.",
      "Pour cela, il faut Python 3.10 ou plus récent. Sous Windows, installe-le puis double-clique sur « Lancer Remanence.bat ». Sous macOS ou Linux, suis les deux commandes du fichier README.md."]);
    var a = bloc("a", "bouton", "Télécharger Python"); a.href = "https://www.python.org/downloads/"; a.target = "_blank"; a.rel = "noreferrer";
    s.appendChild(a);
  }

  function avecServeur() {
    var s = ecran("Premier lancement", [
      "Rémanence télécharge les données chez chaque organisme, puis calcule le modèle et le test sur le passé. Compte quelques minutes, une seule fois.",
      "Les données restent sur ton ordinateur."]);
    var barre = bloc("div", "avancee"), etat = bloc("p", "suivi", "Connexion aux sources"), bouton = bloc("button", "bouton", "Réessayer");
    barre.appendChild(bloc("i")); etat.setAttribute("role", "status"); bouton.type = "button"; bouton.hidden = true;
    s.appendChild(barre); s.appendChild(etat); s.appendChild(bouton);
    function echec(texte) { etat.textContent = texte; barre.classList.add("arret"); bouton.hidden = false; }
    function suivre() {
      fetch("api/etat").then(function (r) { return r.json(); }).then(function (e) {
        if (e.en_cours) { etat.textContent = e.message.replace("Mise à jour : ", ""); setTimeout(suivre, 1000); }
        else if (e.erreur) echec("Le téléchargement n'a pas abouti : " + e.erreur + ".");
        else location.reload();
      }, function () { echec("Le serveur local ne répond plus. Relance l'application."); });
    }
    function lancer() {
      bouton.hidden = true; barre.classList.remove("arret"); etat.textContent = "Connexion aux sources";
      fetch("api/actualiser", { method: "POST", headers: { "X-Remanence": "1" } }).then(suivre, function () { echec("Le serveur local ne répond plus. Relance l'application."); });
    }
    bouton.addEventListener("click", lancer);
    lancer();
  }

  if (!/^http/.test(location.protocol)) sansServeur();
  else fetch("api/etat").then(function (r) { if (!r.ok) throw 0; avecServeur(); }).catch(sansServeur);
})();
