# Rémanence · Macro surprise model

🇫🇷 [Français](#français) · 🇬🇧 [English](#english)

> ⚠️ **Projet expérimental. Pas un conseil en investissement.**
> ⚠️ **Experimental project. Not investment advice.**

---

## Français

Un modèle macro des devises : quand un chiffre économique surprend, une devise bouge, puis l'effet s'éteint.
Rémanence mesure chaque surprise, la rend comparable aux autres, la fait diminuer avec le temps et en tire
un score quotidien pour huit devises et 28 paires. Tout est affiché dans une application locale en français.

Devises : dollar américain, euro, livre, yen, franc suisse, dollars canadien, australien et néo-zélandais.

![Tableau de bord : score des huit devises et classement des paires](docs/images/tableau-de-bord.jpg)

| Simulateur | Test sur le passé |
| --- | --- |
| ![Simulateur : réaction passée du dollar à une surprise sur l'emploi](docs/images/simulateur.jpg) | ![Test sur le passé contre trois stratégies simples](docs/images/test-sur-le-passe.jpg) |

### Lancer

**Windows** : double-clique sur `Lancer Remanence.bat`. La première fois, il installe le nécessaire dans le
dossier `.venv` (il faut [Python 3.10 ou plus récent](https://www.python.org/downloads/)). Ensuite l'application
s'ouvre dans le navigateur. Le bouton « Mettre à jour », en haut à droite, va chercher les derniers chiffres.

**Au premier lancement, l'application télécharge une partie des données chez les organismes officiels.** Compte deux à
cinq minutes avec une connexion Internet. Leurs conditions ne permettent pas de les livrer ici.

**macOS ou Linux** :

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

```bash
.venv/bin/python -m remanence
```

Aucune clé n'est nécessaire.

### Ce que montre l'application

| Écran | Contenu |
|---|---|
| Tableau de bord | score des huit devises sur six mois, annonces qui l'expliquent, classement des 28 paires |
| Surprises | carte de chaleur par pays et par type d'annonce, puis vingt ans d'historique |
| Réactions | mouvement moyen du jour même à 20 séances, avec intervalle à 90 % |
| Paires | cours, score, écart de taux et annonces pour chaque paire |
| Simulateur | une annonce, une surprise, et ce qui s'est passé dans les cas comparables, avec leur nombre |
| Test sur le passé | résultat après frais, contre le portage, la tendance, un panier et le hasard |
| Comment ça marche | la méthode, la qualité de chaque série, les limites |

### Ce que dit le test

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

### Données

Toutes les données viennent de sources publiques et gratuites. Rien n'est inventé : si une source ne répond
pas, la dernière copie reste en place et l'application le signale.

| Donnée | Source | Dans le dépôt |
|---|---|---|
| Changes, midi à New York | Réserve fédérale, H.10 | oui |
| Fixing de 14 h 15, contrôle seulement | Banque centrale européenne | oui |
| Taux directeurs | Banque des règlements internationaux, BCE, RBA | oui |
| Taux d'État à 2 ans | Réserve fédérale (H.15), BCE, ministère des Finances du Japon, RBA | oui |
| | Banque d'Angleterre, Banque nationale suisse, Banque du Canada (CanDeal) | non |
| Premières publications américaines | Fed de Philadelphie, de Cleveland et d'Atlanta | non |
| Premières publications des autres pays | OCDE (millésimes mensuels), Eurostat, ONS | oui |
| Enquêtes de confiance | OCDE, d'après les instituts nationaux | non |
| Dates et heures | Fed, BCE, RBA, ONS, Statistique Canada, ABS, Stats NZ, OFS suisse, Cabinet Office du Japon | oui |
| | Banque d'Angleterre, Banque du Japon, Banque nationale suisse, Fed d'Atlanta | non |

« Non » veut dire que l'organisme interdit la republication, la limite à un usage non commercial ou ne l'autorise pas
clairement. Ton ordinateur va alors chercher ces données au premier lancement et les garde pour lui : ne les republie
pas. Conditions officielles et mentions demandées : [donnees/SOURCES.md](donnees/SOURCES.md).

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

### Limites

* Une prévision calculée n'est pas un consensus : une partie des surprises était sans doute déjà dans les cours.
* Un seul cours par jour : la réaction des premières minutes est mêlée au reste de la séance.
* Canada et Nouvelle-Zélande : seules les décisions qui changent le taux sont connues, car leurs banques
  centrales refusent la lecture automatique de leur site.
* Pas de taux à 2 ans gratuit et quotidien pour la Nouvelle-Zélande. Celui de la Suisse s'arrête en juillet 2025.
* Certaines sources publient avec quelques semaines de retard : la dernière annonce peut manquer.
* Ceci n'est pas un conseil d'investissement.

### Technique

```
remanence/      collecte, modèle, test sur le passé, serveur local (Python)
application/    interface, sans dépendance ni étape de construction
donnees/        données librement republiables, plus la copie complète créée sur ton ordinateur (hors git)
docs/           méthode
tests/          vérifications automatiques
```

| Commande | Effet |
|---|---|
| `python -m remanence` | ouvre l'application |
| `python -m remanence collecter` | va chercher les nouveaux chiffres (`--complet` pour tout reprendre) |
| `python -m remanence calculer` | refait les calculs à partir des données enregistrées |
| `python -m remanence livrer` | régénère `donnees/livrees/` et `donnees/SOURCES.md` avec les seules données republiables |

Les tests, après un premier lancement :

```bash
pip install -r requirements-tests.txt && python -m pytest
```

`tests/test_causalite.py` prouve qu'aucune information future n'entre dans le modèle : il détruit toutes les
données postérieures à une date et vérifie que les scores d'avant ne changent pas.
Le serveur n'écoute que sur ta machine (127.0.0.1) et refuse les requêtes venues d'autres sites.

### Inspiration

L'idée de départ vient de
[elsm-macro-surprise-engine](https://github.com/OptiWealthSolutions/elsm-macro-surprise-engine), d'OptiWealthSolutions.
Aucun code ni texte n'en a été repris.

### Licence

Code sous licence [MIT](LICENSE) © 2026 Nolan El Gaouzi. Elle ne couvre ni les données, qui restent la propriété de
leurs organismes ([donnees/SOURCES.md](donnees/SOURCES.md)), ni la police
[Archivo](https://github.com/Omnibus-Type/Archivo), sous licence SIL Open Font
([texte](application/polices/LICENCE-OFL.txt)).

---

## English

**Rémanence is a macro model for currencies: when an economic release surprises, a currency moves, then the effect
fades. It measures each surprise, makes it comparable with the others, lets it decay, and turns the total into a daily
score for eight currencies and 28 pairs.** It runs as a local app on your computer. The interface is in French.

![Dashboard: score of the eight currencies and ranking of the pairs](docs/images/tableau-de-bord.jpg)

| Simulator | Backtest |
| --- | --- |
| ![Simulator: past dollar reaction to a jobs surprise](docs/images/simulateur.jpg) | ![Backtest against three simple strategies](docs/images/test-sur-le-passe.jpg) |

### Run

You need [Python 3.10+](https://www.python.org/downloads/) and an Internet connection. No key is required.

- **Windows**: double-click `Lancer Remanence.bat`.
- **macOS / Linux**:
  ```bash
  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
  ```
  ```bash
  .venv/bin/python -m remanence
  ```

The first start downloads part of the data from the official providers. Allow two to five minutes.

### What the test says

**Followed as a strategy, the model does not make money.** After costs, as of 22 December 2026:

| | Development 2005-2021 | Final check since 2022 |
|---|---|---|
| Return per year | -0.5% | -2.3% |
| Sharpe | 0.00 | -0.27 |
| Sharpe of simple carry | 0.24 | 0.57 |

The same-day reaction to inflation and jobs surprises is clear, but it is over by the time you can trade. Rémanence
helps read the macro picture, it does not give trading signals. The settings were fixed before the first backtest and
have not been changed since ([method, in French](docs/METHODE.md)).

### Before you rely on it

- **No consensus**: the market consensus is paid data. Expected values come from the Cleveland Fed (US inflation), GDPNow
  (US GDP) and, everywhere else, from a forecast that only uses numbers already published.
- **First releases when they exist**: the app flags every series that only exists in revised form.
- **No look-ahead**: an automatic test destroys all data after a date and checks that earlier scores do not change.
- **One price a day** (noon in New York): the first minutes after a release are mixed with the rest of the session.

### Data and licence

The repository only ships data that can be freely republished. The rest is downloaded by your computer from each
provider and must not be republished. Sources, official terms and credits: [donnees/SOURCES.md](donnees/SOURCES.md).

Code under the [MIT License](LICENSE) © 2026 Nolan El Gaouzi. It covers neither the data, which belongs to its providers,
nor the [Archivo](https://github.com/Omnibus-Type/Archivo) font (SIL Open Font License).

Inspired by
[elsm-macro-surprise-engine](https://github.com/OptiWealthSolutions/elsm-macro-surprise-engine) by OptiWealthSolutions.
No code or text was reused.
