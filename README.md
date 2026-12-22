# Rémanence

Un modèle macro des devises : quand un chiffre économique surprend, une devise bouge, puis l'effet s'éteint.
Rémanence mesure chaque surprise, la rend comparable aux autres, la fait diminuer avec le temps et en tire
un score quotidien pour huit devises et 28 paires. Tout est affiché dans une application locale en français.

Devises : dollar américain, euro, livre, yen, franc suisse, dollars canadien, australien et néo-zélandais.

![Tableau de bord : score des huit devises et classement des paires](docs/images/tableau-de-bord.jpg)

| Simulateur | Test sur le passé |
| --- | --- |
| ![Simulateur : réaction passée du dollar à une surprise sur l'emploi](docs/images/simulateur.jpg) | ![Test sur le passé contre trois stratégies simples](docs/images/test-sur-le-passe.jpg) |

## Lancer

**Windows** : double-clique sur `Lancer Remanence.bat`. La première fois, il installe le nécessaire dans le
dossier `.venv` (il faut [Python 3.10 ou plus récent](https://www.python.org/downloads/)). Ensuite l'application
s'ouvre dans le navigateur. Le bouton « Mettre à jour », en haut à droite, va chercher les derniers chiffres.

Sans Python, le même fichier ouvre l'application en lecture seule avec les données enregistrées.
Tu peux aussi ouvrir directement `application/index.html`.

**macOS ou Linux** :

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

```bash
.venv/bin/python -m remanence
```

Aucune clé n'est nécessaire.

## Ce que montre l'application

| Écran | Contenu |
|---|---|
| Tableau de bord | score des huit devises sur six mois, annonces qui l'expliquent, classement des 28 paires |
| Surprises | carte de chaleur par pays et par type d'annonce, puis vingt ans d'historique |
| Réactions | mouvement moyen du jour même à 20 séances, avec intervalle à 90 % |
| Paires | cours, score, écart de taux et annonces pour chaque paire |
| Simulateur | une annonce, une surprise, et ce qui s'est passé dans les cas comparables, avec leur nombre |
| Test sur le passé | résultat après frais, contre le portage, la tendance, un panier et le hasard |
| Comment ça marche | la méthode, la qualité de chaque série, les limites |

## Ce que dit le test

**Suivi comme une stratégie, le modèle ne gagne pas d'argent.** Les chiffres à jour sont dans l'écran
« Test sur le passé ». Au 22 décembre 2026, après frais :

| | Développement 2005-2021 | Vérification depuis 2022 |
|---|---|---|
| Rendement par an | -0,5 % | -2,3 % |
| Sharpe | 0,00 | -0,27 |
| Sharpe du portage simple | 0,24 | 0,57 |

La réaction du jour même est pourtant nette pour l'inflation et l'emploi. Mais elle est déjà faite quand
on peut agir : du lendemain à la cinquième séance, il ne reste rien de mesurable. Rémanence sert à lire la situation macro
et l'effet passé des annonces, pas à donner des ordres d'achat.

Les réglages ont été fixés et enregistrés dans git avant le premier calcul de performance
(`docs/METHODE.md`, `remanence/parametres.py`). Ils n'ont pas été retouchés depuis.

## Données

Toutes les données viennent de sources publiques et gratuites. Rien n'est inventé : si une source ne répond
pas, la dernière copie reste en place et l'application le signale.

| Donnée | Source |
|---|---|
| Changes, midi à New York | Réserve fédérale, H.10 |
| Fixing de 14 h 15, contrôle seulement | Banque centrale européenne |
| Taux directeurs | Banque des règlements internationaux, BCE, RBA |
| Taux d'État à 2 ans | Trésor américain, BCE, Banque d'Angleterre, ministère des Finances du Japon, BNS, Banque du Canada, RBA |
| Premières publications américaines | Fed de Philadelphie, de Cleveland et d'Atlanta |
| Premières publications des autres pays | OCDE (millésimes mensuels), Eurostat (communiqués), ONS |
| Dates et heures | calendriers des banques centrales et des instituts statistiques |

**ALFRED n'est pas utilisé.** Les conditions de la Fed de Saint-Louis interdisent de stocker ou d'archiver ses
données. Les données en temps réel de la Fed de Philadelphie jouent le même
rôle : le chiffre tel qu'il a été publié, avant révision.

**Pas de consensus.** Celui de Bloomberg ou de Reuters est payant et non redistribuable. La valeur attendue
vient de la Fed de Cleveland (inflation américaine) et de GDPNow (PIB américain), publiés avant
l'annonce. Partout ailleurs, c'est une prévision calculée avec les seuls chiffres déjà publiés. L'application
indique chaque fois laquelle est utilisée.

**Qualité signalée.** Chaque série indique si le chiffre est une première publication ou une version
actuelle, et si la date est exacte, calculée ou plafond. Une date plafond place l'annonce trop tard, jamais
trop tôt, et l'écarte des réactions et du simulateur.

## Limites

* Une prévision calculée n'est pas un consensus : une partie des surprises était sans doute déjà dans les cours.
* Un seul cours par jour : la réaction des premières minutes est mêlée au reste de la séance.
* Canada et Nouvelle-Zélande : seules les décisions qui changent le taux sont connues, car leurs banques
  centrales refusent la lecture automatique de leur site.
* Pas de taux à 2 ans gratuit et quotidien pour la Nouvelle-Zélande. Celui de la Suisse s'arrête en juillet 2025.
* Certaines sources publient avec quelques semaines de retard : la dernière annonce peut manquer.
* Ceci n'est pas un conseil d'investissement.

## Technique

```
remanence/      collecte, modèle, test sur le passé, serveur local (Python)
application/    interface, sans dépendance ni étape de construction
donnees/        données traitées livrées avec le projet
docs/           méthode
tests/          vérifications automatiques
```

| Commande | Effet |
|---|---|
| `python -m remanence` | ouvre l'application |
| `python -m remanence collecter` | va chercher les nouveaux chiffres (`--complet` pour tout reprendre) |
| `python -m remanence calculer` | refait les calculs à partir des données enregistrées |

Les tests :

```bash
pip install -r requirements-tests.txt && python -m pytest
```

`tests/test_causalite.py` prouve qu'aucune information future n'entre dans le modèle : il détruit toutes les
données postérieures à une date et vérifie que les scores d'avant ne changent pas.
Le serveur n'écoute que sur ta machine (127.0.0.1) et refuse les requêtes venues d'autres sites.

## Inspiration

L'idée de départ vient de
[elsm-macro-surprise-engine](https://github.com/OptiWealthSolutions/elsm-macro-surprise-engine), d'OptiWealthSolutions.
Aucun code ni texte n'en a été repris.

Police : [Archivo](https://github.com/Omnibus-Type/Archivo), licence SIL Open Font (`application/polices/LICENCE-OFL.txt`).
