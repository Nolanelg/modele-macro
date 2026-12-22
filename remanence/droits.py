"""Qui possède quoi : ce que le dépôt peut contenir et ce que chacun doit télécharger lui-même.

Le dépôt ne livre que les séries dont toutes les sources autorisent la republication, y compris
commerciale. Les autres sont téléchargées chez l'organisme au premier lancement et restent sur
l'ordinateur. Détails et liens : donnees/SOURCES.md.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Source:
    nom: str
    usage: str
    republiable: bool
    conditions: str
    lien: str
    mention: str


SOURCES = {
    "fed": Source(
        "Réserve fédérale (Board of Governors)", "changes H.10, taux à 2 ans H.15, dates des réunions", True,
        "domaine public, source à citer", "https://www.federalreserve.gov/disclaimer.htm",
        "Source: Board of Governors of the Federal Reserve System."),
    "bce": Source(
        "Banque centrale européenne", "fixing de 14 h 15, courbe des taux AAA, taux de dépôt, dates des réunions", True,
        "réutilisation libre, source à citer, modifications à signaler",
        "https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html",
        "Source : Banque centrale européenne. Cours convertis en dollars par unité de devise."),
    "eurostat": Source(
        "Eurostat", "chiffres et dates de la zone euro", True, "CC BY 4.0",
        "https://ec.europa.eu/eurostat/help/copyright-notice",
        "Source : Eurostat, communiqués Euro-indicateurs et jeu prc_hicp_minr. Données retraitées, Eurostat n'en est pas responsable."),
    "ons": Source(
        "Office for National Statistics", "inflation, chômage et dates britanniques", True, "Open Government Licence v3.0",
        "https://www.ons.gov.uk/help/terms-conditions",
        "Source: Office for National Statistics licensed under the Open Government Licence v3.0."),
    "ocde": Source(
        "OCDE", "premières publications de sept pays, indices de prix", True, "réutilisation libre, source à citer, droits de tiers réservés",
        "https://www.oecd.org/en/about/terms-conditions.html",
        "OECD (2026), Short-term economic statistics revisions and Consumer price indices (COICOP 2018), https://sdmx.oecd.org "
        "(accessed on 22 December 2026). Adapted."),
    "bri": Source(
        "Banque des règlements internationaux", "taux directeurs", True, "réutilisation libre, BRI et banque centrale à citer, sans supplément de prix dans un produit payant",
        "https://data.bis.org/help/legal",
        "Source: BIS, Central bank policy rates (no endorsement by the BIS); national sources: Federal Reserve, ECB, Bank of England, Bank of Japan, "
        "Swiss National Bank, Bank of Canada, Reserve Bank of Australia, Reserve Bank of New Zealand."),
    "mof": Source(
        "Ministère des Finances du Japon", "taux à 2 ans", True, "Public Data License 1.0, compatible CC BY 4.0",
        "https://www.mof.go.jp/english/about_mof/notice/index.html",
        "Created by editing Interest Rate (Ministry of Finance, Japan)."),
    "rba": Source(
        "Reserve Bank of Australia", "taux à 2 ans, taux directeur et dates", True, "réutilisation libre, source à citer",
        "https://www.rba.gov.au/copyright/", "Source: Reserve Bank of Australia 2026."),
    "statcan": Source(
        "Statistique Canada", "dates de publication", True, "Licence ouverte de Statistique Canada",
        "https://www.statcan.gc.ca/en/terms-conditions/open-licence",
        "Adapted from Statistics Canada, release times of tables 18-10-0004, 14-10-0287 and 36-10-0434, December 2026. "
        "This does not constitute an endorsement by Statistics Canada of this product."),
    "abs": Source(
        "Australian Bureau of Statistics", "dates de publication", True, "CC BY 4.0",
        "https://www.abs.gov.au/website-privacy-copyright-and-disclaimer", "Based on Australian Bureau of Statistics data."),
    "stats_nz": Source(
        "Stats NZ", "dates de publication", True, "CC BY 4.0", "https://www.stats.govt.nz/about-us/copyright/",
        "This work includes Stats NZ's data which are licensed by Stats NZ for reuse under the Creative Commons "
        "Attribution 4.0 International licence."),
    "ofs": Source(
        "Office fédéral de la statistique (Suisse)", "dates de publication", True, "utilisation libre, source obligatoire",
        "https://www.bfs.admin.ch/de/nutzungsbedingungen",
        "Source : Office fédéral de la statistique (OFS), indice suisse des prix à la consommation."),
    "esri": Source(
        "Cabinet Office du Japon (ESRI)", "dates de publication", True, "réutilisation libre, compatible CC BY 4.0",
        "https://www.cao.go.jp/en/notice-e.html", "Created by editing Quarterly Estimates of GDP (ESRI, Cabinet Office, Japan)."),
    # --- jamais dans le dépôt
    "philadelphie": Source(
        "Fed de Philadelphie", "emploi, production, inflation avant 2013, enquête industrielle", False,
        "information, éducation et recherche seulement ; republication non prévue",
        "https://www.philadelphiafed.org/about-us/privacy-notice", "Source: Federal Reserve Bank of Philadelphia."),
    "cleveland": Source(
        "Fed de Cleveland", "inflation américaine et sa prévision", False, "usage non commercial, personnel ou éducatif",
        "https://www.clevelandfed.org/privacy", "Source: Federal Reserve Bank of Cleveland, Inflation Nowcasting."),
    "atlanta": Source(
        "Fed d'Atlanta (GDPNow)", "PIB américain, sa prévision, dates américaines", False, "usage personnel et éducatif seulement",
        "https://www.atlantafed.org/research-and-data/data/gdpnow", "Source: Federal Reserve Bank of Atlanta, GDPNow."),
    "boe": Source(
        "Banque d'Angleterre", "taux à 2 ans, votes du comité", False, "usage personnel ou interne, sinon accord écrit",
        "https://www.bankofengland.co.uk/legal", "Source: Bank of England."),
    "bdc": Source(
        "Banque du Canada (CanDeal)", "taux à 2 ans", False, "propriété de CanDeal, redistribution interdite",
        "https://www.bankofcanada.ca/valet/observations/BD.CDN.2YR.DQ.YLD/json?recent=1",
        "Source: Bank of Canada, CanDeal Data and Analytics."),
    "bns": Source(
        "Banque nationale suisse", "taux à 2 ans, dates des décisions", False, "usage non commercial seulement",
        "https://www.snb.ch/en/srv/disclaimer_copyright", "Source: Swiss National Bank."),
    "boj": Source(
        "Banque du Japon", "dates des décisions et du Tankan", False, "copie non commerciale seulement, sans modification",
        "https://www.boj.or.jp/en/copyright.htm", "Source: Bank of Japan."),
    "enquetes": Source(
        "Enquêtes de confiance reprises par l'OCDE", "confiance des ménages, climat des affaires", False,
        "les instituts d'origine, parfois privés, gardent leurs droits",
        "https://www.oecd.org/en/about/terms-conditions.html", "Source: OECD, business tendency and consumer opinion surveys."),
}

# Toutes les sources qui entrent dans chaque série, dates et valeur attendue comprises.
ORIGINES = {
    "changes_h10": ("fed",), "changes_bce": ("bce",), "taux_directeurs": ("bri", "bce"),
    "2a_USD": ("fed",), "2a_EUR": ("bce",), "2a_GBP": ("boe",), "2a_JPY": ("mof",), "2a_CHF": ("bns",),
    "2a_CAD": ("bdc",), "2a_AUD": ("rba",),
    "USD.cpi": ("cleveland", "philadelphie"), "USD.nfp": ("philadelphie", "atlanta"), "USD.chomage": ("ocde", "atlanta"),
    "USD.pib": ("atlanta", "ocde"), "USD.production": ("philadelphie", "atlanta"), "USD.philly": ("philadelphie",),
    "USD.taux": ("fed", "bri"),
    "EUR.cpi": ("eurostat",), "EUR.chomage": ("eurostat",), "EUR.pib": ("eurostat",), "EUR.production": ("eurostat",),
    "EUR.ventes": ("eurostat",), "EUR.confiance": ("enquetes",), "EUR.taux": ("bce", "bri"),
    "GBP.cpi": ("ons",), "GBP.chomage": ("ocde", "ons"), "GBP.pib": ("ocde", "ons"), "GBP.confiance": ("enquetes",),
    "GBP.taux": ("boe",),
    "JPY.cpi": ("ocde",), "JPY.chomage": ("ocde",), "JPY.pib": ("ocde", "esri"), "JPY.tankan": ("enquetes", "boj"),
    "JPY.taux": ("boj", "bri", "mof"),
    "CHF.cpi": ("ocde", "ofs"), "CHF.pib": ("ocde",), "CHF.kof": ("enquetes",), "CHF.taux": ("bns", "bri"),
    "CAD.cpi": ("ocde", "statcan"), "CAD.chomage": ("ocde", "statcan"), "CAD.pib": ("ocde", "statcan"),
    "CAD.affaires": ("enquetes",), "CAD.taux": ("bri", "bdc"),  # l'écart de taux de la veille vient de CanDeal
    "AUD.cpi": ("ocde", "abs"), "AUD.chomage": ("ocde", "abs"), "AUD.pib": ("ocde", "abs"), "AUD.confiance": ("enquetes",),
    "AUD.taux": ("rba",),
    "NZD.cpi": ("ocde", "stats_nz"), "NZD.chomage": ("ocde", "stats_nz"), "NZD.pib": ("ocde", "stats_nz"),
    "NZD.affaires": ("enquetes",), "NZD.taux": ("bri",),
}


def republiable(serie: str) -> bool:
    return all(SOURCES[s].republiable for s in ORIGINES[serie])


def document() -> str:
    """Contenu de donnees/SOURCES.md, écrit par « python -m remanence livrer »."""
    def lignes(republiable_):
        return "\n".join(f"| {s.nom} | {s.usage} | [{s.conditions}]({s.lien}) | {s.mention} |"
                         for s in SOURCES.values() if s.republiable == republiable_)

    def series(dedans):
        return ", ".join(f"`{k}`" for k in ORIGINES if republiable(k) == dedans)
    tete = "| Organisme | Utilisé pour | Conditions officielles | Mention |\n|---|---|---|---|\n"
    return f"""# Sources des données et droits

Les données ne sont pas couvertes par la licence MIT du code : elles appartiennent aux organismes ci-dessous.
Conditions lues en décembre 2026. Ce relevé n'est pas un avis juridique.

*Data is not covered by the MIT licence. It belongs to the providers listed below, under the linked terms.*

## Dans le dépôt (`donnees/livrees/`)

Seulement des séries dont **toutes** les sources, dates comprises, autorisent la republication en citant la source.
Rémanence les a modifiées : sélection, conversion d'unités, calcul de variations, dates mises en temps universel.
Les surprises et les valeurs attendues sont des calculs de Rémanence. Aucun organisme ne les approuve ni n'en répond.

{tete}{lignes(True)}

Séries : {series(True)}.

## Téléchargées par l'application au premier lancement, jamais dans le dépôt

La republication est interdite, limitée à un usage non commercial, ou pas clairement autorisée. L'application va les
chercher chez l'organisme et les garde sur ton ordinateur (`donnees/instantane/` et `application/donnees/`, exclus de
git). Ne les republie pas.

{tete}{lignes(False)}

Séries : {series(False)}.

Une série est écartée en entier dès qu'une seule de ses sources n'est pas librement republiable. Exemple : le chômage
américain vient de l'OCDE, mais ses dates viennent de la Fed d'Atlanta.
"""
