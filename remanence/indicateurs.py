"""Registre des annonces suivies : ce qu'on mesure, d'où ça vient, comment on le prévoit.

mode de prévision :
  glissement  inflation sur un an : dernier chiffre + mois attendu (saison) - mois sortant
  variation   chômage, enquêtes : dernier chiffre + variation attendue
  niveau      PIB, production, emplois créés : valeur attendue directement
  taux        décision : mouvement attendu d'après le taux à 2 ans de la veille
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Indicateur:
    code: str
    devise: str
    categorie: str
    nom: str
    unite: str
    mode: str
    frequence: str      # M, Q ou R (réunion)
    signe: int          # +1 si un chiffre plus haut soutient la devise
    heure: str          # heure locale habituelle, pour l'affichage
    source: str
    lien: str
    decimales: int = 1


_OCDE = "OCDE, millésimes mensuels (STES revisions)"
_L_OCDE = "https://data-explorer.oecd.org/"
_CS = "OCDE, enquêtes auprès des ménages"
_BTS = "OCDE, enquêtes auprès des entreprises"

_LISTE = [
    # États-Unis
    ("USD.cpi", "USD", "inflation", "Inflation sous-jacente (CPI)", "% sur un mois", "niveau", "M", 1, "8 h 30",
     "Fed de Cleveland ; avant 2013, millésimes de la Fed de Philadelphie",
     "https://www.clevelandfed.org/indicators-and-data/inflation-nowcasting", 2),
    ("USD.nfp", "USD", "emploi", "Créations d'emplois (NFP)", "milliers", "niveau", "M", 1, "8 h 30",
     "Fed de Philadelphie, millésimes EMPLOY", "https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/employ", 0),
    ("USD.chomage", "USD", "emploi", "Taux de chômage", "%", "variation", "M", -1, "8 h 30", _OCDE, _L_OCDE, 1),
    ("USD.pib", "USD", "croissance", "PIB, première estimation", "% annualisé", "niveau", "Q", 1, "8 h 30",
     "Fed d'Atlanta (GDPNow) ; avant 2011, millésimes de l'OCDE", "https://www.atlantafed.org/cqer/research/gdpnow", 1),
    ("USD.production", "USD", "croissance", "Production industrielle", "% sur un mois", "niveau", "M", 1, "9 h 15",
     "Fed de Philadelphie, millésimes IPT", "https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/ipt", 1),
    ("USD.philly", "USD", "enquetes", "Enquête industrielle de la Fed de Philadelphie", "indice", "variation", "M", 1, "8 h 30",
     "Fed de Philadelphie, enquête MBOS", "https://www.philadelphiafed.org/surveys-and-data/regional-economic-analysis/manufacturing-business-outlook-survey", 1),
    ("USD.taux", "USD", "taux", "Décision de la Fed", "pt", "taux", "R", 1, "14 h",
     "Réserve fédérale (dates), BRI (niveau)", "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm", 2),
    # Zone euro
    ("EUR.cpi", "EUR", "inflation", "Inflation, estimation rapide (IPCH)", "% sur un an", "glissement", "M", 1, "11 h",
     "Eurostat, communiqués Euro-indicateurs", "https://ec.europa.eu/eurostat/news/euro-indicators", 1),
    ("EUR.chomage", "EUR", "emploi", "Taux de chômage", "%", "variation", "M", -1, "11 h",
     "Eurostat, communiqués Euro-indicateurs", "https://ec.europa.eu/eurostat/news/euro-indicators", 1),
    ("EUR.pib", "EUR", "croissance", "PIB, première estimation", "% sur un trimestre", "niveau", "Q", 1, "11 h",
     "Eurostat, communiqués Euro-indicateurs", "https://ec.europa.eu/eurostat/news/euro-indicators", 1),
    ("EUR.production", "EUR", "croissance", "Production industrielle", "% sur un mois", "niveau", "M", 1, "11 h",
     "Eurostat, communiqués Euro-indicateurs", "https://ec.europa.eu/eurostat/news/euro-indicators", 1),
    ("EUR.ventes", "EUR", "croissance", "Ventes au détail", "% sur un mois", "niveau", "M", 1, "11 h",
     "Eurostat, communiqués Euro-indicateurs", "https://ec.europa.eu/eurostat/news/euro-indicators", 1),
    ("EUR.confiance", "EUR", "enquetes", "Confiance des ménages", "solde", "variation", "M", 1, "11 h", _CS, _L_OCDE, 1),
    ("EUR.taux", "EUR", "taux", "Décision de la BCE", "pt", "taux", "R", 1, "14 h 15",
     "Banque centrale européenne", "https://www.ecb.europa.eu/press/govcdec/mopo/html/index.en.html", 2),
    # Royaume-Uni
    ("GBP.cpi", "GBP", "inflation", "Inflation (CPI)", "% sur un an", "glissement", "M", 1, "7 h",
     "ONS, indice D7BT (non révisé)", "https://www.ons.gov.uk/releasecalendar", 1),
    ("GBP.chomage", "GBP", "emploi", "Taux de chômage", "%", "variation", "M", -1, "7 h",
     _OCDE + " ; dates : ONS", "https://www.ons.gov.uk/releasecalendar", 1),
    ("GBP.pib", "GBP", "croissance", "PIB, première estimation", "% sur un trimestre", "niveau", "Q", 1, "7 h",
     _OCDE + " ; dates : ONS", "https://www.ons.gov.uk/releasecalendar", 1),
    ("GBP.confiance", "GBP", "enquetes", "Confiance des ménages", "solde", "variation", "M", 1, "0 h 01", _CS, _L_OCDE, 1),
    ("GBP.taux", "GBP", "taux", "Décision de la Banque d'Angleterre", "pt", "taux", "R", 1, "12 h",
     "Banque d'Angleterre", "https://www.bankofengland.co.uk/monetary-policy", 2),
    # Japon
    ("JPY.cpi", "JPY", "inflation", "Inflation hors alimentation et énergie", "% sur un an", "glissement", "M", 1, "8 h 30",
     "OCDE, prix à la consommation ; dates : règle du Bureau des statistiques", "https://www.stat.go.jp/english/data/cpi/", 1),
    ("JPY.chomage", "JPY", "emploi", "Taux de chômage", "%", "variation", "M", -1, "8 h 30", _OCDE, _L_OCDE, 1),
    ("JPY.pib", "JPY", "croissance", "PIB, première estimation", "% sur un trimestre", "niveau", "Q", 1, "8 h 50",
     _OCDE + " ; dates : Cabinet Office", "https://www.esri.cao.go.jp/en/sna/sokuhou/sokuhou_top.html", 1),
    ("JPY.tankan", "JPY", "enquetes", "Enquête Tankan, industrie", "solde", "variation", "Q", 1, "8 h 50",
     _BTS + " ; dates : Banque du Japon", "https://www.boj.or.jp/en/statistics/tk/", 1),
    ("JPY.taux", "JPY", "taux", "Décision de la Banque du Japon", "pt", "taux", "R", 1, "vers 12 h",
     "Banque du Japon (dates), BRI (niveau)", "https://www.boj.or.jp/en/mopo/mpmdeci/", 2),
    # Suisse
    ("CHF.cpi", "CHF", "inflation", "Inflation (IPC)", "% sur un an", "glissement", "M", 1, "8 h 30",
     _OCDE + " ; dates : OFS", "https://www.bfs.admin.ch/", 1),
    ("CHF.pib", "CHF", "croissance", "PIB, première estimation", "% sur un trimestre", "niveau", "Q", 1, "9 h", _OCDE, _L_OCDE, 1),
    ("CHF.kof", "CHF", "enquetes", "Climat des affaires dans l'industrie", "solde", "variation", "M", 1, "9 h", _BTS, _L_OCDE, 1),
    ("CHF.taux", "CHF", "taux", "Décision de la BNS", "pt", "taux", "R", 1, "9 h 30",
     "Banque nationale suisse (dates), BRI (niveau)", "https://www.snb.ch/en/the-snb/mandates-goals/monetary-policy/decisions", 2),
    # Canada
    ("CAD.cpi", "CAD", "inflation", "Inflation (IPC)", "% sur un an", "glissement", "M", 1, "8 h 30",
     _OCDE + " ; dates : Statistique Canada", "https://www150.statcan.gc.ca/", 1),
    ("CAD.chomage", "CAD", "emploi", "Taux de chômage", "%", "variation", "M", -1, "8 h 30",
     _OCDE + " ; dates : Statistique Canada", "https://www150.statcan.gc.ca/", 1),
    ("CAD.pib", "CAD", "croissance", "PIB, première estimation", "% sur un trimestre", "niveau", "Q", 1, "8 h 30",
     _OCDE + " ; dates : Statistique Canada", "https://www150.statcan.gc.ca/", 1),
    ("CAD.affaires", "CAD", "enquetes", "Climat des affaires dans l'industrie", "solde", "variation", "Q", 1, "8 h 30", _BTS, _L_OCDE, 1),
    ("CAD.taux", "CAD", "taux", "Décision de la Banque du Canada", "pt", "taux", "R", 1, "9 h 45",
     "BRI : seules les décisions qui changent le taux", "https://data.bis.org/topics/CBPOL", 2),
    # Australie
    ("AUD.cpi", "AUD", "inflation", "Inflation (CPI)", "% sur un an", "glissement", "Q", 1, "11 h 30",
     _OCDE + " ; dates : ABS", "https://www.abs.gov.au/", 1),
    ("AUD.chomage", "AUD", "emploi", "Taux de chômage", "%", "variation", "M", -1, "11 h 30",
     _OCDE + " ; dates : ABS", "https://www.abs.gov.au/", 1),
    ("AUD.pib", "AUD", "croissance", "PIB, première estimation", "% sur un trimestre", "niveau", "Q", 1, "11 h 30",
     _OCDE + " ; dates : ABS", "https://www.abs.gov.au/", 1),
    ("AUD.confiance", "AUD", "enquetes", "Confiance des ménages", "solde", "variation", "M", 1, "10 h 30", _CS, _L_OCDE, 1),
    ("AUD.taux", "AUD", "taux", "Décision de la RBA", "pt", "taux", "R", 1, "14 h 30",
     "Reserve Bank of Australia", "https://www.rba.gov.au/statistics/cash-rate/", 2),
    # Nouvelle-Zélande
    ("NZD.cpi", "NZD", "inflation", "Inflation (CPI)", "% sur un an", "glissement", "Q", 1, "10 h 45",
     _OCDE + " ; dates : Stats NZ", "https://www.stats.govt.nz/", 1),
    ("NZD.chomage", "NZD", "emploi", "Taux de chômage", "%", "variation", "Q", -1, "10 h 45",
     _OCDE + " ; dates : Stats NZ", "https://www.stats.govt.nz/", 1),
    ("NZD.pib", "NZD", "croissance", "PIB, première estimation", "% sur un trimestre", "niveau", "Q", 1, "10 h 45",
     _OCDE + " ; dates : Stats NZ", "https://www.stats.govt.nz/", 1),
    ("NZD.affaires", "NZD", "enquetes", "Climat des affaires dans l'industrie", "solde", "variation", "Q", 1, "10 h", _BTS, _L_OCDE, 1),
    ("NZD.taux", "NZD", "taux", "Décision de la RBNZ", "pt", "taux", "R", 1, "14 h",
     "BRI : seules les décisions qui changent le taux", "https://data.bis.org/topics/CBPOL", 2),
]

INDICATEURS = {x[0]: Indicateur(*x) for x in _LISTE}
