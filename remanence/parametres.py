"""Tous les réglages du modèle, au même endroit.

Ils ont été écrits avant le premier calcul de performance, à partir de principes
et non des résultats. Voir docs/METHODE.md. Le test sur le passé montre aussi ce
qui se passe quand on les double ou qu'on les divise par deux.
"""
import pandas as pd

DEVISES = ["USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD"]

# Ordre de priorité du marché pour écrire une paire (EURUSD, USDJPY, etc.).
PRIORITE = ["EUR", "GBP", "AUD", "NZD", "USD", "CAD", "CHF", "JPY"]
PAIRES = [a + b for i, a in enumerate(PRIORITE) for b in PRIORITE[i + 1:]]

CATEGORIES = {
    "taux": "Décisions de taux",
    "inflation": "Inflation",
    "emploi": "Emploi",
    "croissance": "Croissance",
    "enquetes": "Enquêtes de confiance",
}

# Demi-vie de l'effet d'une surprise, en jours ouvrés. Une décision de taux engage la
# banque centrale jusqu'à la suivante ; un PIB décrit un trimestre déjà passé.
DEMI_VIES = {"taux": 30, "inflation": 20, "emploi": 15, "enquetes": 10, "croissance": 10}

# Chaque type d'annonce pèse autant : aucun poids n'est estimé sur les rendements.
POIDS = {c: 1.0 for c in CATEGORIES}

PLAFOND_Z = 3.0                                   # une surprise ne compte jamais plus de 3 écarts types
HISTORIQUE_MIN = {"M": 12, "Q": 8, "R": 12}       # surprises passées exigées avant d'en noter une
OBS_MIN_PREVISION = {"M": 24, "Q": 12, "R": 16}   # observations exigées avant de prévoir
RETARDS_PREVISION = 3                             # la prévision regarde les 3 dernières valeurs
CRETE = 4.0                                       # freine les coefficients (régression « ridge »)

DEBUT_TEST = pd.Timestamp("2005-01-03")
FIN_DEVELOPPEMENT = pd.Timestamp("2021-12-31")    # ensuite : période gardée pour la vérification finale
JOURS_AN = 252
VOL_CIBLE = 0.10
LEVIER_MAX = 3.0
FENETRE_VOL = 63
PAS_REEQUILIBRAGE = 5                             # hebdomadaire
DELAI_EXECUTION = 1                               # décidé au prix de midi, exécuté le lendemain midi

# Demi-écart achat-vente plus glissement, en points de base du montant échangé contre dollar.
FRAIS_PB = {"USD": 0.0, "EUR": 1.0, "JPY": 1.0, "GBP": 1.5, "AUD": 1.5, "CAD": 1.5, "CHF": 2.0, "NZD": 2.5}

HORIZON = 20                                      # réaction suivie de J0 à J+20
GRAINE = 20260101
