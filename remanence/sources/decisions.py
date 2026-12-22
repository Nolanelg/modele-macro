"""Décisions de taux : toutes les réunions, y compris celles sans changement.

Le jour vient du site de chaque banque centrale, le niveau du taux de la BRI. Les
taux de la BRI prennent effet le jour même ou quelques jours après l'annonce : on
lit donc le niveau en vigueur juste avant la réunion suivante.
"""
from __future__ import annotations

import re

import pandas as pd

from . import http
from .calendriers import _brut, _serie, _utc, comite_boe, premiere_annee

HEURES = {
    "USD": ("14:00", "America/New_York"), "EUR": ("14:15", "Europe/Berlin"),
    "GBP": ("12:00", "Europe/London"), "JPY": ("12:00", "Asia/Tokyo"),
    "CHF": ("09:30", "Europe/Zurich"), "CAD": ("09:45", "America/Toronto"),
    "AUD": ("14:30", "Australia/Sydney"), "NZD": ("14:00", "Pacific/Auckland"),
}


def fomc() -> list[pd.Timestamp]:
    jours = set()
    page = http.texte("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm", validite=12 * 3600)
    jours |= set(re.findall(r"monetary(\d{8})a", page))
    an = pd.Timestamp.now().year
    for annee in range(premiere_annee(1999), an - 5):
        page = http.texte(f"https://www.federalreserve.gov/monetarypolicy/fomchistorical{annee}.htm",
                          validite=http.JAMAIS, accepter_404=True)
        if not page:
            continue
        trouves = set(re.findall(r"monetary(\d{8})a", page))
        trouves |= set(re.findall(r"press/(?:monetary|general)/(?:\d{4}/)?(\d{8})", page))
        jours |= trouves
    return sorted(pd.Timestamp(j) for j in jours)


def bce() -> list[pd.Timestamp]:
    jours, an = set(), pd.Timestamp.now().year
    for annee in range(premiere_annee(1999), an + 1):
        page = http.texte(f"https://www.ecb.europa.eu/press/govcdec/mopo/{annee}/html/index_include.en.html",
                          validite=http.JAMAIS if annee < an else 12 * 3600, accepter_404=True)
        for j in re.findall(r"(?:ecb\.mp|pr)(\d{6})", page):
            jours.add(pd.Timestamp(f"20{j}" if int(j[:2]) < 90 else f"19{j}"))
    return sorted(jours)


def boj() -> list[pd.Timestamp]:
    jours, an = set(), pd.Timestamp.now().year
    for annee in range(premiere_annee(1999), an + 1):
        page = _brut(http.texte(f"https://www.boj.or.jp/en/mopo/mpmdeci/state_{annee}/index.htm",
                                validite=http.JAMAIS if annee < an else 12 * 3600, accepter_404=True))
        for j in re.findall(r"([A-Z][a-z]{2,8}\.? \d{1,2}, \d{4}) (?!\()[^\[]{0,40}(?:Monetary|Guideline|Easing|Market)", page):
            jours.add(pd.to_datetime(j.replace(".", "").replace("Sept ", "Sep ")))
    return sorted(jours)


def bns() -> list[pd.Timestamp]:
    page = _brut(http.texte("https://www.snb.ch/en/the-snb/mandates-goals/monetary-policy/decisions",
                            validite=12 * 3600))
    jours = set()
    for j in re.findall(r"[Mm]onetary policy assessment of (\d{1,2} [A-Z][a-z]+ \d{4})", page):
        t = pd.to_datetime(j, errors="coerce", dayfirst=True)
        if pd.notna(t):
            jours.add(t)
    return sorted(jours)


def rba_taux() -> pd.Series:
    """Taux décidé à chaque réunion de la RBA, daté du jour de l'annonce.

    La page liste la date d'effet, lendemain de l'annonce depuis décembre 2007.
    """
    page = _brut(http.texte("https://www.rba.gov.au/statistics/cash-rate/", validite=12 * 3600))
    s = {}
    for j, taux in re.findall(r"(\d{1,2} [A-Z][a-z]{2} \d{4}) [+\-−]?\d\.\d\d (\d{1,2}\.\d\d)\b", page):
        t = pd.to_datetime(j)
        s[t - pd.offsets.BDay(1) if t >= pd.Timestamp("2007-12-01") else t] = float(taux)
    return pd.Series(s).sort_index()


def rba() -> list[pd.Timestamp]:
    return list(rba_taux().index)


def changements_bri(devise: str, taux: pd.DataFrame) -> list[pd.Timestamp]:
    """À défaut de calendrier accessible : seuls les jours où le taux a changé (BRI)."""
    s = taux[devise].dropna()
    return list(s.index[s.diff().abs() > 1e-9])


LISTES = {"USD": fomc, "EUR": bce, "JPY": boj, "CHF": bns, "AUD": rba}


def horodater(devise: str, jours) -> pd.Series:
    heure, fuseau = HEURES[devise]
    return _serie({pd.Timestamp(j): _utc(j, heure, fuseau) for j in jours})


__all__ = ["LISTES", "HEURES", "horodater", "comite_boe", "changements_bri"]
